# Architecture Technique

## Objectif

`CalculGeoide` est une application Python orientee objet pour :

- gerer un projet geodesique dans une base SQLite ;
- importer des GCPs depuis un fichier ASCII ;
- calculer un geoide hybride a partir de la relation `delta_N = (h - H) - N_grav` ;
- interpoler `delta_N` par krigeage ordinaire ou collocation par moindres carres ;
- produire une grille 2D reguliere et l'exporter en `BIN/HDR` et `GTX`.

Le cas d'usage cible est un audit topographique par LiDAR mobile sur un troncon autoroutier d'environ 25 km.

## Vue en couches

L'application suit une architecture en 8 couches.

1. Couche de presentation
   - fichier : `src/calculgeoide/app.py`
   - role : parser les arguments CLI, gerer les erreurs, afficher les artefacts produits.

2. Couche application
   - fichier : `src/calculgeoide/service.py`
   - role : orchestrer tout le workflow sans contenir les details mathematiques ni SQL.

3. Couche donnees
   - fichier : `src/calculgeoide/project_manager.py`
   - role : creer le schema SQLite, importer les GCPs, persister la trajectoire et les parametres de modelisation.

4. Couche de validation des uploads
   - fichier : `src/calculgeoide/uploads.py`
   - role : parser et valider les fichiers CSV/TXT envoyes via l'API ou la couche web avant tout calcul.

5. Couche de reprojection
   - fichier : `src/calculgeoide/reprojection.py`
   - role : convertir explicitement des donnees terrain depuis un CRS projete vers un CRS geographique de travail via `pyproj`.

6. Couche metier / mathematique
   - fichier : `src/calculgeoide/geoid_modeler.py`
   - role : generer la grille, convertir les coordonnees en repere metrique local, interpoler `delta_N`, reconstruire la surface hybride.

7. Couche validation qualite
   - fichier : `src/calculgeoide/quality.py`
   - role : produire des indicateurs de controle, dont le leave-one-out RMSE et le ratio de predictions sous 5 cm.

8. Couche export et restitution
   - fichiers : `src/calculgeoide/exporters.py`, `src/calculgeoide/visualization.py`
   - role : exporter les grilles et produire la figure de validation.

9. Couches API REST et web
   - fichiers : `src/calculgeoide/api.py`, `src/calculgeoide/web.py`
   - role : exposer les workflows en JSON et proposer une interface HTML/CSS simple.

## Organisation des modules

- `models.py`
  - structures de donnees partagees : metadata projet, parametres de modele, definition de grille, grille hybride.
- `exceptions.py`
  - exceptions metier centralisees.
- `mock_data.py`
  - generation d'un jeu de donnees fictif de 11 GCPs et d'une trajectoire MMS.
- `service.py`
  - objets `WorkflowRequest`, `WorkflowArtifacts` et `GeodeticWorkflowService`.
- `reprojection.py`
  - objets `ReprojectionConfig` et `ReprojectionService`.
- `uploads.py`
  - validation de schema pour les fichiers terrain uploades.
- `quality.py`
  - objet `QualityValidator` et rapport de qualite.

## Workflow logique

Le workflow complet est le suivant :

1. creation du projet et de la base SQLite ;
2. generation des donnees fictives ;
3. export des GCPs en CSV ;
4. import du CSV dans SQLite ;
5. reprojection explicite des donnees d'entree vers le CRS de travail ;
6. chargement des GCPs et de la trajectoire depuis SQLite ;
7. sauvegarde des parametres de modelisation ;
8. interpolation du residu `delta_N` ;
9. calcul de la grille hybride `N_hybride = N_grav + delta_N_interpole` ;
10. controle qualite du calcul ;
11. export des fichiers `BIN`, `HDR` et `GTX` ;
12. production d'une image de validation.

## Modele de donnees SQLite

La base contient les tables suivantes :

- `project_metadata`
  - stocke les metadonnees du projet sous forme cle / valeur.
- `gcps`
  - stocke les points d'appui : `name`, `x`, `y`, `h_gnss`, `h_niv`, `n_grav`, `sigma`.
- `trajectory`
  - stocke la trajectoire du MMS : `station`, `x`, `y`.
- `model_runs`
  - historise les parametres utilises pour chaque execution.

## Modele mathematique

## 1. Residus geoidaux

Pour chaque GCP :

```text
delta_N = (h_gnss - h_niv) - N_grav
```

Avec :

- `h_gnss` : hauteur ellipsoidale ;
- `h_niv` : hauteur orthometrique issue du nivellement ;
- `N_grav` : ondulation du geoide gravimetrique.

## 2. Geoide hybride

Pour chaque noeud de la grille :

```text
N_hybride = N_grav_surface + delta_N_interpole
```

L'application reconstruit une surface gravimetrique de fond par tendance plane, puis y ajoute le residu interpole.

## 3. Strategies d'interpolation

### Krigeage ordinaire

- implementation : `OrdinaryKrigingStrategy`
- bibliotheque : `PyKrige`
- variogramme : `spherical`
- usage : bonne option pedagogique pour introduire la geostatistique appliquee.

### Collocation par moindres carres

- implementation : `LeastSquaresCollocationStrategy`
- bibliotheques : `NumPy`, `SciPy`
- matrice de covariance calculee avec `scipy.spatial.distance.cdist`
- ajout d'une matrice de bruit diagonale `D`.

La forme generale du systeme est :

```text
(C + D) w = delta_N
```

Puis la prediction sur la grille est obtenue par :

```text
delta_N_interpole = C_pg w
```

## Grille reguliere 2D

La grille est construite a partir de la bounding box de la trajectoire, avec une marge configurable et un pas en metres.

Points importants :

- la trajectoire et les GCPs sont stockes ici en coordonnees geographiques ;
- les calculs de distance sont realises dans un repere metrique local ;
- la grille finale conserve des coordonnees compatibles avec l'export GTX.

## Exports

## BIN / HDR

Le module `GridExporter` produit :

- un fichier `.bin` contenant les valeurs flottantes en binaire brut ;
- un fichier `.hdr` decrivant la structure de la matrice.

Ce couple est pratique pour :

- charger la grille dans un outil SIG ;
- faire des tests numeriques ;
- valider les dimensions et la georeference.

## GTX

L'export GTX ecrit :

- un en-tete binaire de 40 octets ;
- des valeurs `float32` ;
- un encodage Big Endian conforme a l'usage NOAA / PROJ.

Le format GTX est pertinent pour les grilles de correction verticale et les usages de transformation geodesique.

## Reprojection explicite

La couche `reprojection.py` permet de brancher des donnees terrain exprimees dans un CRS projete, par exemple `EPSG:32631`, puis de les normaliser vers un CRS geographique de travail, par defaut `EPSG:4326`.

Cette etape est importante car :

- le calcul des distances reste coherent ;
- l'export GTX exige des coordonnees geographiques ;
- on peut garder une interface simple pour les utilisateurs terrain.

## Validation qualite

La couche `quality.py` produit un rapport comprenant :

- nombre de GCPs ;
- nombre de points de trajectoire ;
- dimensions de la grille ;
- statistiques sur les residus ;
- `RMSE` leave-one-out ;
- `MAE` leave-one-out ;
- ratio des predictions sous 5 cm ;
- messages d'avertissement.

Ce rapport est expose par la CLI, l'API REST et la couche web.

## API REST et couche web

L'API REST expose notamment :

- `GET /api/v1/health`
- `POST /api/v1/workflows/mock`
- `POST /api/v1/workflows/from-data`

La couche web fournit une page HTML simple qui appelle cette API pour lancer un workflow et afficher le rapport de sortie.

## Choix de conception importants

- typage statique complet avec `typing` ;
- docstrings Google sur les fonctions et methodes ;
- vectorisation des calculs de grille et de covariance ;
- gestion d'erreurs metier dediees ;
- couche application distincte pour mieux separer orchestration et logique.

## Extension du projet

Quelques pistes de travail pour les etudiants :

1. remplacer les donnees fictives par des donnees terrain ;
2. ajouter une reprojection explicite avec `pyproj` ;
3. integrer une validation croisee leave-one-out ;
4. ajouter un export GeoTIFF ;
5. comparer quantitativement krigeage et LSC sur le meme jeu de points.
