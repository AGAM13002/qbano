# -*- coding: utf-8 -*-
"""
Localisation de parcelles cadastrales via l'API Carto « cadastre » de l'IGN
(données Parcellaire Express - PCI).

Une parcelle est désignée soit par son identifiant unique (IDU, 14 caractères :
département 2 + commune 3 + préfixe 3 + section 2 + numéro 4), soit par sa
référence décomposée (code INSEE, préfixe facultatif, section, numéro).

Paris, Marseille et Lyon : le cadastre est découpé par arrondissement. Le code
INSEE d'arrondissement (75107, 13210, 69383...) est accepté et converti en
commune + arrondissement. À Marseille, le préfixe (numéro de quartier, ex. 855)
est presque toujours nécessaire pour distinguer les parcelles homonymes.
"""
import re

from qgis.core import NULL, QgsGeometry, QgsPointXY

from . import ban

APICARTO_PARCELLE_URL = 'https://apicarto.ign.fr/api/cadastre/parcelle'
LIMITE = 10  # au-delà d'une parcelle, la référence est de toute façon ambiguë

# Statuts renvoyés par localiser()
TROUVE = 'trouve'
AMBIGU = 'ambigu'
INTROUVABLE = 'introuvable'
INVALIDE = 'invalide'
VIDE = 'vide'

# Communes à arrondissements : département -> (code INSEE commune, arrondissements)
_PLM = {
    '75': ('75056', range(101, 121)),
    '13': ('13055', range(201, 217)),
    '69': ('69123', range(381, 390)),
}


class ReferenceInvalide(ValueError):
    """La référence cadastrale est mal formée."""


def _brut(valeur):
    """Valeur d'attribut -> texte sans espaces ('' si vide/NULL, 12.0 -> '12')."""
    if valeur is None or valeur == NULL:
        return ''
    if isinstance(valeur, float) and valeur.is_integer():
        valeur = int(valeur)
    texte = re.sub(r'^(\d+)\.0+$', r'\1', str(valeur).strip())
    return ''.join(texte.split()).upper()


def _arrondissement(code_insee):
    """'13210' -> ('13055', '210') ; commune ordinaire -> (code_insee, None)."""
    dep, com = code_insee[:2], code_insee[2:]
    if dep in _PLM and com.isdigit() and int(com) in _PLM[dep][1]:
        return _PLM[dep][0], com
    return code_insee, None


def parametres(idu='', code_insee='', prefixe='', section='', numero=''):
    """Construit les paramètres de requête API Carto. Lève ReferenceInvalide."""
    idu = _brut(idu)
    if idu:
        if not re.fullmatch(r'[0-9][0-9AB][0-9]{3}[0-9]{3}[0-9A-Z]{2}[0-9]{4}', idu):
            raise ReferenceInvalide('IDU « {} » : 14 caractères attendus '
                                    '(ex. 132108550A0012)'.format(idu))
        code_insee, prefixe = idu[:5], idu[5:8]
        section, numero = idu[8:10], idu[10:14]
    else:
        code_insee, prefixe = _brut(code_insee), _brut(prefixe)
        section, numero = _brut(section), _brut(numero)
        if re.fullmatch(r'[0-9]{4}', code_insee):  # zéro initial perdu (Excel)
            code_insee = '0' + code_insee
        if not re.fullmatch(r'[0-9][0-9AB][0-9]{3}', code_insee):
            raise ReferenceInvalide('code INSEE « {} » invalide'.format(code_insee))
        if not re.fullmatch(r'[0-9A-Z]{1,2}', section):
            raise ReferenceInvalide('section « {} » invalide (1 ou 2 caractères)'.format(section))
        if not re.fullmatch(r'[0-9]{1,4}', numero):
            raise ReferenceInvalide('numéro « {} » invalide (1 à 4 chiffres)'.format(numero))
        if prefixe and not re.fullmatch(r'[0-9]{1,3}', prefixe):
            raise ReferenceInvalide('préfixe « {} » invalide (1 à 3 chiffres)'.format(prefixe))
        section, numero = section.rjust(2, '0'), numero.zfill(4)
        prefixe = prefixe.zfill(3) if prefixe else ''

    commune, arrondissement = _arrondissement(code_insee)
    params = {'code_insee': commune, 'section': section, 'numero': numero,
              '_limit': LIMITE}
    if arrondissement:
        params['code_arr'] = arrondissement
    if prefixe:
        params['com_abs'] = prefixe
    return params


def localiser(**reference):
    """Localise une parcelle.

    reference : idu, ou code_insee + section + numero (+ prefixe).
    Retourne un dict : statut, idu, contenance, nb, geometrie (GeoJSON WGS84
    ou None), message. Lève ban.ErreurReseau si l'API est injoignable.
    """
    resultat = {'statut': VIDE, 'idu': '', 'contenance': None, 'nb': 0,
                'geometrie': None, 'message': ''}
    if not any(_brut(v) for v in reference.values()):
        return resultat
    try:
        params = parametres(**reference)
    except ReferenceInvalide as e:
        resultat.update(statut=INVALIDE, message=str(e))
        return resultat
    try:
        data = ban.get_json(APICARTO_PARCELLE_URL, params)
    except ban.ErreurRequete as e:  # 4xx : la référence est refusée par l'API
        resultat.update(statut=INVALIDE, message=str(e))
        return resultat

    data = data or {}
    features = data.get('features') or []
    nb = data.get('numberMatched') or len(features)
    resultat['nb'] = nb
    if not features:
        resultat['statut'] = INTROUVABLE
    elif nb > 1:
        resultat.update(statut=AMBIGU, message='{} parcelles correspondent ({}{}) : '
                        'précisez le préfixe'.format(
                            nb, ', '.join(f['properties'].get('idu', '') for f in features[:3]),
                            '…' if nb > 3 else ''))
    else:
        props = features[0]['properties']
        resultat.update(statut=TROUVE, idu=props.get('idu', ''),
                        contenance=props.get('contenance'),
                        geometrie=features[0].get('geometry'))
    return resultat


def geometrie_qgis(geojson):
    """Géométrie GeoJSON (Polygon / MultiPolygon) -> QgsGeometry multipolygone."""
    if not geojson:
        return QgsGeometry()
    coords = geojson.get('coordinates') or []
    if geojson.get('type') == 'Polygon':
        coords = [coords]
    elif geojson.get('type') != 'MultiPolygon':
        return QgsGeometry()
    return QgsGeometry.fromMultiPolygonXY(
        [[[QgsPointXY(x, y) for x, y, *_ in anneau] for anneau in polygone]
         for polygone in coords])
