# -*- coding: utf-8 -*-
"""
QBano - contenu de l'onglet « Documentation » de la boîte de dialogue.

Licence : GNU GPL v2 ou ultérieure.
"""

DOCUMENTATION_HTML = """
<h2>QBan(o) - géocodage avec la Base Adresse Nationale</h2>
<p>QBan(o) transforme des adresses (fichier CSV, Excel ou table de couche) en points
sur la carte, grâce au service de géocodage de la Géoplateforme (BAN).
Une connexion internet est nécessaire.</p>

<h3>Utilisation pas à pas</h3>
<ol>
  <li>Ouvrez votre fichier d'adresses dans QGIS (par exemple via
      <i>Couche &gt; Ajouter une couche &gt; Ajouter une couche de texte
      délimité</i>, en choisissant « Aucune géométrie »).</li>
  <li>Dans l'onglet <b>Géocodage</b>, cliquez sur <b>Recharger les couches du
      projet</b>, puis choisissez la couche à géocoder.</li>
  <li>Choisissez le <b>champ adresse</b>. L'adresse doit être contenue dans une
      seule colonne (numéro, rue, code postal, ville).</li>
  <li>Facultatif : indiquez les champs <b>code postal</b>, <b>code INSEE</b>
      ou <b>ville</b> si ces informations sont dans des colonnes séparées.
      Elles servent à affiner la recherche.</li>
  <li>Cliquez sur <b>Géocoder</b>. Une couche de points temporaire est ajoutée
      au projet.</li>
</ol>

<h3>Couche obtenue</h3>
<p>La couche de points temporaire est en WGS84 (EPSG:4326). Elle reprend tous
les champs de la couche d'origine et ajoute trois colonnes :</p>
<table border="1" cellpadding="4" cellspacing="0">
  <tr><th>Colonne</th><th>Contenu</th></tr>
  <tr><td><code>adresse_trouvee</code></td><td>Adresse telle qu'elle figure dans la BAN</td></tr>
  <tr><td><code>score</code></td><td>Fiabilité de la correspondance, de 0 à 1 (1 = meilleure note)</td></tr>
  <tr><td><code>type</code></td><td>Précision du résultat renvoyée par la BAN (<code>housenumber</code> &gt; <code>street</code> &gt; <code>municipality</code>), ou <code>empty</code> / <code>notfound</code> (voir ci-dessous)</td></tr>
</table>
<p>Si un champ de même nom existe déjà dans votre couche, un numéro est ajouté
(par exemple <code>score_2</code>) pour ne rien écraser.</p>

<h3>Interpréter le score</h3>
<p>À partir de <b>0,5</b>, la localisation est généralement fiable. En dessous,
vérifiez l'adresse trouvée avant de l'utiliser.</p>

<h3>Cas particuliers</h3>
<ul>
  <li><b>Adresse vide</b> : aucun point n'est créé, <code>type</code> vaut
      <code>empty</code>.</li>
  <li><b>Adresse introuvable</b> : aucun point n'est créé, <code>type</code> vaut
      <code>notfound</code>, <code>score</code> vaut 0.</li>
  <li><b>Erreur de connexion</b> : un message s'affiche et le géocodage
      s'arrête, sans ajouter de couche.</li>
  <li>Les accents et la ponctuation de l'adresse sont nettoyés avant l'envoi.</li>
</ul>

<h3>Localiser des parcelles cadastrales (onglet Parcelle)</h3>
<p>L'onglet <b>Parcelle</b> localise des parcelles à partir de leur référence
cadastrale, grâce à l'API Carto cadastre de l'IGN (Parcellaire Express).
Désignez la parcelle :</p>
<ul>
  <li><b>soit</b> par son identifiant parcellaire (<b>IDU</b>, 14 caractères :
      département, commune, préfixe, section, numéro, par exemple
      <code>132108550A0012</code>) ;</li>
  <li><b>soit</b> par le <b>code INSEE</b>, la <b>section</b> et le
      <b>numéro</b>, avec un <b>préfixe</b> facultatif. Section et numéro
      peuvent être saisis sans zéros (<code>A</code>, <code>12</code>).</li>
</ul>
<p>Paris, Marseille et Lyon : utilisez le code INSEE d'arrondissement (par
exemple <code>13210</code>). À Marseille, le préfixe (numéro de quartier, par
exemple <code>855</code>) est presque toujours nécessaire : sans lui, une même
section et un même numéro désignent plusieurs parcelles.</p>
<p>La couche obtenue (polygones ou points situés à l'intérieur des parcelles,
en WGS84) ajoute les colonnes <code>cad_idu</code>, <code>cad_contenance</code>
(surface cadastrale en m²), <code>cad_nb</code> (nombre de parcelles
correspondant à la référence) et <code>cad_statut</code> : <code>trouve</code>,
<code>ambigu</code> (plusieurs parcelles, aucune géométrie), <code>introuvable</code>,
<code>invalide</code> (référence mal formée) ou <code>vide</code>. Le détail des
références ambiguës ou invalides est écrit dans le journal des messages
(onglet QBan(o)).</p>

<h3>Algorithmes de la boîte à outils Processing</h3>
<p>QBan(o) ajoute trois algorithmes dans le groupe <b>Géocodage</b> de la boîte à
outils Processing, utilisables dans le modeleur graphique et par lots :</p>
<ul>
  <li><b>Géocodage</b> : l'adresse est fournie par une expression (une colonne
      ou une concaténation de colonnes), avec un code INSEE facultatif. Il ajoute
      les champs <code>ban_label</code>, <code>ban_citycode</code>,
      <code>ban_score</code> et <code>ban_type</code>. La sortie est en
      Lambert-93 (EPSG:2154).</li>
  <li><b>Géocodage inverse</b> : retrouve l'adresse la plus proche d'un point.</li>
  <li><b>Géocodage parcellaire</b> : même fonctionnement que l'onglet Parcelle,
      avec des expressions pour l'IDU ou la référence décomposée. Sortie en
      Lambert-93 (EPSG:2154).</li>
</ul>

<h3>Bon à savoir</h3>
<ul>
  <li>Les requêtes passent par le réseau de QGIS : le proxy configuré dans QGIS
      est respecté.</li>
  <li>En cas de dépassement de quota du service, QBan(o) patiente et réessaie
      jusqu'à trois fois.</li>
  <li>Le résultat dépend de la qualité de vos adresses : vérifiez toujours les
      scores faibles.</li>
</ul>

<h3>À propos</h3>
<p>Source, signalement d'anomalies et suggestions :
<a href="https://github.com/AGAM13002/qbano">github.com/AGAM13002/qbano</a>
(onglet <i>Issues</i>).<br/>
Licence : GNU GPL v2 ou ultérieure.<br/>
QBan(o) a été publié pour la première fois en 2015 sous le nom de l'association
CREASIG ; il est désormais développé et maintenu par l'AGAM.</p>
"""
