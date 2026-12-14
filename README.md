# QBan(o)

QBan(o) permet de géolocaliser vos adresses issues d'un fichier excel ou CSV. Il se sert de la base BAN (Base Adresse Nationale). Il localise aussi des parcelles cadastrales à partir de leur référence (IDU, ou code INSEE, section et numéro), grâce à l'API Carto cadastre de l'IGN.

QBan(o) a été publié pour la première fois en 2015 sous le nom de l'association CREASIG ; il est désormais développé et maintenu par l'AGAM (https://github.com/AGAM13002/qbano). Licence : GPL v2 ou ultérieure.

Nécessite QGIS 3.44 ou supérieur. Le fichier des adresses doit être ouvert dans QGIS. L'adresse doit être contenue dans une seule colonne (numero, rue, code postal, ville). Une fois la géolocalisation effectuée, une colonne "score" permet de connaitre la fiabilité de l'adresse, 1 étant la meilleure note (à partir de 0,5, la localisation est fiable).

V 2.2.3 - Corrections. Les algorithmes Processing sont recréés à chaque rechargement par QGIS (évite une erreur ou un plantage). Géocodage Processing : une adresse non trouvée ne garde plus la géométrie de la couche d'entrée. Géocodage inverse : les couches multipoints sont acceptées et les valeurs sont écrites par nom de champ (plus de colonnes décalées si la couche d'entrée a déjà ces champs). Géocodage parcellaire : une réponse vide de l'API ne provoque plus d'erreur. Fenêtre : les ligatures œ et æ deviennent oe et ae au lieu d'être supprimées (« Cœur » était envoyé « Cur »).

V 2.2.2 - Compatibilité Qt6 / QGIS 4 : valeurs d'énumération écrites avec leur nom complet (Qgis.ProcessingSourceType, Qgis.WkbType, Qgis.MessageLevel, QgsFeatureSink.Flag, énumérations de QNetworkRequest et QgsBlockingNetworkRequest), comme demandé par le contrôle Qt6 du dépôt des extensions. Aucun changement de fonctionnement.

V 2.2.1 - Le plugin s'affiche sous le nom QBan(o), comme sur sa page du dépôt des extensions QGIS : gestionnaire d'extensions, menu, barre d'outils, fenêtre, onglet du journal des messages, boîte à outils Processing et documentation intégrée. Les identifiants techniques ne changent pas (dossier du plugin et identifiant du fournisseur Processing `QBano`).

V 2.2 - QBano 2.x est désormais publié sur la page d'origine du plugin QBano dans le dépôt des extensions QGIS (version précédente sur cette page : 1.8). Développement et maintenance par l'AGAM ; code source, anomalies et suggestions sur https://github.com/AGAM13002/qbano. Si l'extension « QBano_AGAM » est installée, la désinstaller pour ne pas avoir le plugin en double.

V 2.1.2 - Description du plugin mise à jour (mention du géocodage parcellaire) ; historique du plugin précisé (ce n'est pas un fork : même auteur, première publication sous le nom de l'association CREASIG).

V 2.1.1 - Plugin renommé QBano (menus, fenêtre, documentation). L'identifiant du fournisseur Processing devient `QBano` (au lieu de `QBano_AGAM`) : les modèles et scripts qui appellent `QBano_AGAM:geocode`, `QBano_AGAM:reversegeocode` ou `QBano_AGAM:parcelle` doivent être mis à jour.

V 2.1 - Géocodage parcellaire : localisation de parcelles cadastrales à partir de leur IDU ou de leur référence (code INSEE, préfixe, section, numéro) via l'API Carto cadastre de l'IGN, dans un nouvel onglet « Parcelle » et dans l'algorithme Processing « Géocodage parcellaire ». Gestion des arrondissements de Paris, Marseille et Lyon, et des préfixes de quartier marseillais.

V 2.0 - Nouvelle adresse de l'API : https://data.geopf.fr/geocodage (l'ancienne api-adresse.data.gouv.fr est dépréciée), requêtes via le réseau de QGIS (proxy pris en compte), algorithmes Processing Géocodage et Géocodage inverse enregistrés. Compatibilité QGIS 3.44 et versions suivantes (API `qgis.PyQt`, `QMetaType`), suppression des dépendances externes (simplejson, requests), nettoyage du projet. Une adresse vide ne génère plus de point en (0,0) : la géométrie reste vide et le type vaut `empty` (`notfound` si la BAN ne trouve rien).

V 1.1 - Suppression automatique des guillemets, virgule, point virgule point et double point dans le champ adresse.

V 1.0 - Modification de la requête auprès de l'API BAN.

V 0.3 – Ajout de la colonne de la précision de l’adresse (colonne type); Indication lorsque la connexion internet n'existe pas; Pas de message d'erreur quand le champ adresse est vide, tout le traitement est effectué.

V 0.2 –  Ajout de la colonne score.
