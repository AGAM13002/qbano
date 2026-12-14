# -*- coding: utf-8 -*-
"""
Algorithme Processing « Géocodage parcellaire » : référence cadastrale ->
parcelle (polygone) ou point dans la parcelle, via l'API Carto cadastre (IGN).
"""
from time import sleep

from qgis.PyQt.QtCore import QCoreApplication, QMetaType
from qgis.core import (Qgis, QgsCoordinateReferenceSystem, QgsCoordinateTransform,
                       QgsExpression, QgsFeatureSink, QgsField, QgsGeometry,
                       QgsProcessingAlgorithm,
                       QgsProcessingException,
                       QgsProcessingParameterEnum,
                       QgsProcessingParameterExpression,
                       QgsProcessingParameterFeatureSink,
                       QgsProcessingParameterFeatureSource)

from .. import ban, cadastre

PAUSE = 0.05  # secondes entre deux requêtes


def _renseignee(expression):
    return bool(expression) and expression.strip().upper() != 'NULL'


class Parcelle(QgsProcessingAlgorithm):
    INPUT = 'INPUT'
    IDU = 'IDU'
    INSEE_COM = 'INSEE_COM'
    PREFIXE = 'PREFIXE'
    SECTION = 'SECTION'
    NUMERO = 'NUMERO'
    GEOMETRIE = 'GEOMETRIE'
    OUTPUT = 'OUTPUT'

    def tr(self, string):
        return QCoreApplication.translate('Processing', string)

    def createInstance(self):
        return Parcelle()

    def name(self):
        return 'parcelle'

    def displayName(self):
        return self.tr('Géocodage parcellaire')

    def group(self):
        return self.tr('Géocodage')

    def groupId(self):
        return 'geocode'

    def shortHelpString(self):
        return self.tr(
            """Localiser des parcelles cadastrales à partir de leur référence, grâce à l'API Carto cadastre de l'IGN (Parcellaire Express).
        <p>Renseigner <b>soit</b> l'identifiant parcellaire (IDU, 14 caractères, ex. 132108550A0012), <b>soit</b> le code INSEE, la section et le numéro (le préfixe est facultatif).
        <p>Paris, Marseille, Lyon : utiliser le code INSEE d'arrondissement (ex. 13210). À Marseille, renseigner le préfixe (numéro de quartier) pour lever les ambiguïtés.
        <dl><h3>Champs retournés</h3>
        <dt>cad_idu</dt><dd>Identifiant de la parcelle trouvée</dd>
        <dt>cad_contenance</dt><dd>Surface cadastrale (m²)</dd>
        <dt>cad_nb</dt><dd>Nombre de parcelles correspondant à la référence</dd>
        <dt>cad_statut</dt><dd>trouve, ambigu (plusieurs parcelles, pas de géométrie), introuvable, invalide ou vide</dd>
        </dl>
        <p>La géométrie de sortie est en Lambert-93 (EPSG:2154).
        """)

    def initAlgorithm(self, config=None):
        self.addParameter(QgsProcessingParameterFeatureSource(
            self.INPUT, self.tr('Couche en entrée'), [Qgis.ProcessingSourceType.Vector]))
        for nom, libelle in ((self.IDU, 'Identifiant parcellaire (IDU)'),
                             (self.INSEE_COM, 'Code INSEE'),
                             (self.PREFIXE, 'Préfixe (facultatif)'),
                             (self.SECTION, 'Section'),
                             (self.NUMERO, 'Numéro de parcelle')):
            self.addParameter(QgsProcessingParameterExpression(
                nom, self.tr(libelle), defaultValue='NULL',
                parentLayerParameterName=self.INPUT, optional=True))
        self.addParameter(QgsProcessingParameterEnum(
            self.GEOMETRIE, self.tr('Géométrie en sortie'),
            options=[self.tr('Parcelle (polygone)'),
                     self.tr('Point à l\'intérieur de la parcelle')],
            defaultValue=0))
        self.addParameter(QgsProcessingParameterFeatureSink(
            self.OUTPUT, self.tr('Parcelles'), Qgis.ProcessingSourceType.VectorAnyGeometry))

    def processAlgorithm(self, parameters, context, feedback):
        source = self.parameterAsSource(parameters, self.INPUT, context)
        if source is None:
            raise QgsProcessingException(self.invalidSourceError(parameters, self.INPUT))

        textes = {nom: self.parameterAsExpression(parameters, nom, context)
                  for nom in (self.IDU, self.INSEE_COM, self.PREFIXE,
                              self.SECTION, self.NUMERO)}
        par_idu = _renseignee(textes[self.IDU])
        if not par_idu and not all(_renseignee(textes[n]) for n in
                                   (self.INSEE_COM, self.SECTION, self.NUMERO)):
            raise QgsProcessingException(self.tr(
                "Renseignez l'IDU, ou bien le code INSEE, la section et le numéro."))
        en_point = self.parameterAsEnum(parameters, self.GEOMETRIE, context) == 1

        fields = source.fields()
        n_source = fields.count()
        for nom, type_, kwargs in (
                ('cad_idu', QMetaType.Type.QString, {'len': 14}),
                ('cad_contenance', QMetaType.Type.Int, {}),
                ('cad_nb', QMetaType.Type.Int, {}),
                ('cad_statut', QMetaType.Type.QString, {'len': 12})):
            if not fields.append(QgsField(nom, type_, **kwargs)):
                feedback.reportError(
                    "Le champ {} existe déjà, son contenu sera remplacé".format(nom))

        l93 = QgsCoordinateReferenceSystem('EPSG:2154')
        (sink, dest_id) = self.parameterAsSink(
            parameters, self.OUTPUT, context, fields,
            Qgis.WkbType.Point if en_point else Qgis.WkbType.MultiPolygon, l93)
        if sink is None:
            raise QgsProcessingException(self.invalidSinkError(parameters, self.OUTPUT))
        transform = QgsCoordinateTransform(QgsCoordinateReferenceSystem('EPSG:4326'),
                                           l93, context.transformContext())

        expr_context = self.createExpressionContext(parameters, context, source)
        expressions = {}
        for nom, texte in textes.items():
            if _renseignee(texte) and (nom == self.IDU) == par_idu:
                expressions[nom] = QgsExpression(texte)
                expressions[nom].prepare(expr_context)

        cles = {self.IDU: 'idu', self.INSEE_COM: 'code_insee', self.PREFIXE: 'prefixe',
                self.SECTION: 'section', self.NUMERO: 'numero'}
        compteur = {}
        total = 100.0 / source.featureCount() if source.featureCount() else 0
        for current, feature in enumerate(source.getFeatures()):
            if feedback.isCanceled():
                break

            expr_context.setFeature(feature)
            reference = {cles[nom]: expr.evaluate(expr_context)
                         for nom, expr in expressions.items()}
            try:
                res = cadastre.localiser(**reference)
            except ban.ErreurReseau as e:
                raise QgsProcessingException(
                    "Erreur de connexion à l'API Carto cadastre : {}".format(e))
            if res['message']:
                feedback.pushInfo('Entité {} : {}'.format(feature.id(), res['message']))
            compteur[res['statut']] = compteur.get(res['statut'], 0) + 1

            attr = feature.attributes()[:n_source]
            attr += [None] * (fields.count() - len(attr))
            feature.setFields(fields)
            feature.setAttributes(attr)
            for nom, valeur in (('cad_idu', res['idu'] or None),
                                ('cad_contenance', res['contenance']),
                                ('cad_nb', res['nb']),
                                ('cad_statut', res['statut'])):
                feature.setAttribute(nom, valeur)
            geom = QgsGeometry()
            if res['geometrie']:
                geom = cadastre.geometrie_qgis(res['geometrie'])
                geom.transform(transform)
                if en_point:
                    geom = geom.pointOnSurface()
            feature.setGeometry(geom)
            sink.addFeature(feature, QgsFeatureSink.Flag.FastInsert)

            if res['statut'] not in (cadastre.VIDE, cadastre.INVALIDE):
                sleep(PAUSE)
            feedback.setProgress(int(current * total))

        feedback.pushInfo('Bilan : ' + ', '.join(
            '{} {}'.format(n, s) for s, n in sorted(compteur.items())))
        return {self.OUTPUT: dest_id}
