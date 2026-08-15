# Guide Etudiants

## A qui s'adresse ce guide ?

Ce document est pense pour des etudiants en geomatique, topographie, geodesie ou SIG qui veulent :

- comprendre l'architecture d'une application geospatiale Python ;
- executer un workflow complet de modelisation de geoide hybride ;
- relier les equations geodesiques a un code Python concret.

## Ce que vous allez apprendre

A la fin de la prise en main, vous saurez :

- lancer l'application en ligne de commande ;
- comprendre comment l'application gere une reprojection explicite via `pyproj` ;
- identifier le role de chaque couche logicielle ;
- lire un rapport de validation qualite ;
- appeler un workflow via une API REST ;
- lancer l'interface web ;
- importer des donnees terrain via des fichiers CSV valides ;
- comprendre la difference entre `kriging` et `lsc` ;
- lire les artefacts generes (`SQLite`, `CSV`, `BIN/HDR`, `GTX`, `PNG`) ;
- modifier les parametres du projet pour faire vos propres essais.

## Prerequis

Avant de commencer, il faut connaitre les bases suivantes :

- Python niveau debutant a intermediaire ;
- structure d'un fichier CSV ;
- notions geodesiques :
  - hauteur ellipsoidale `h` ;
  - hauteur orthometrique `H` ;
  - ondulation du geoide `N` ;
  - relation `h = H + N`.

## Installation

Depuis le dossier du projet :

```bash
python -m pip install -r requirements.txt
```

## Premier lancement

Pour executer le workflow complet :

```bash
python main.py
```

L'application :

1. cree un projet geodesique ;
2. genere des GCPs fictifs et une trajectoire MMS ;
3. enregistre les donnees dans SQLite ;
4. calcule le geoide hybride ;
5. exporte les grilles ;
6. produit une carte de validation.

## Lancer avec l'autre methode

Pour utiliser la collocation par moindres carres :

```bash
python main.py --method lsc --output-dir outputs_lsc --database outputs_lsc/geoid_project.sqlite
```

## Lancer avec une entree declaree en CRS projete

Pour simuler un jeu de donnees terrain en coordonnees projetees, puis le normaliser vers un CRS geographique de travail :

```bash
python main.py --input-crs EPSG:32631 --working-crs EPSG:4326 --output-dir outputs_proj --database outputs_proj/geoid_project.sqlite
```

Ici :

- `EPSG:32631` represente un exemple de systeme projete UTM ;
- `EPSG:4326` reste le CRS de travail pour permettre l'export GTX.

## Parametres utiles

Vous pouvez modifier plusieurs parametres depuis la CLI :

- `--project-name`
  - nom du projet.
- `--output-dir`
  - dossier de sortie.
- `--database`
  - chemin du fichier SQLite.
- `--method`
  - `kriging` ou `lsc`.
- `--grid-step-m`
  - pas de grille en metres.
- `--bbox-margin-m`
  - marge autour de la trajectoire.
- `--show-plot`
  - affiche la figure Matplotlib a l'ecran.

## Importer des donnees terrain par CSV

L'application peut maintenant recevoir deux fichiers :

1. un fichier `GCP` ;
2. un fichier `trajectoire`.

Formats attendus :

### Fichier GCP

Colonnes obligatoires :

- `name`
- `x`
- `y`
- `h_gnss`
- `h_niv`
- `n_grav`

Colonne optionnelle :

- `sigma`

### Fichier trajectoire

Colonnes obligatoires :

- `station`
- `x`
- `y`

Cette validation est faite avant le calcul. Si une colonne obligatoire manque, le workflow est refuse avec un message clair.

## Comprendre la reprojection

La couche `reprojection.py` utilise `pyproj`.

Son role est simple :

1. lire des coordonnees d'entree dans un CRS source ;
2. transformer ces coordonnees vers un CRS cible ;
3. fournir au moteur de calcul un jeu de donnees coherent pour le workflow.

Pourquoi est-ce utile ?

Parce qu'en terrain, les donnees peuvent arriver en Lambert, UTM ou autre systeme projete, alors que l'export geodesique final peut exiger un systeme geographique.

Exemple :

```bash
python main.py --method kriging --grid-step-m 25 --bbox-margin-m 400 --show-plot
```

## Comment lire les fichiers produits ?

## 1. `input_gcps.csv`

Ce fichier contient les GCPs qui ont servi a l'import ASCII, qu'ils proviennent du mode mock ou d'un upload CSV.

Colonnes principales :

- `name` : identifiant du point ;
- `x`, `y` : position ;
- `h_gnss` : hauteur ellipsoidale ;
- `h_niv` : hauteur orthometrique ;
- `n_grav` : ondulation du geoide gravimetrique ;
- `sigma` : ecart-type de bruit.

## 2. `geoid_project.sqlite`

La base SQLite permet de voir comment un projet geodesique peut etre persiste proprement.

Vous pouvez l'ouvrir avec :

- DB Browser for SQLite ;
- un client SQLite ;
- ou un script Python.

Exemple de lecture rapide :

```python
import sqlite3

conn = sqlite3.connect("outputs/geoid_project.sqlite")
rows = conn.execute("SELECT name, x, y, h_gnss, h_niv, n_grav FROM gcps").fetchall()
for row in rows[:3]:
    print(row)
conn.close()
```

## 3. `hybrid_geoid_grid.bin` et `hybrid_geoid_grid.hdr`

Ces fichiers representent la grille reguliere.

- `.bin` contient les valeurs brutes ;
- `.hdr` decrit la taille, le pas et l'emprise.

Ils sont utiles pour :

- faire des tests ;
- verifier la forme matricielle ;
- importer la grille dans certains outils geospatiaux.

## 4. `hybrid_geoid_grid.gtx`

C'est un format geodesique de grille de correction verticale.

Pour les etudiants, l'interet principal est de comprendre qu'un modele geodesique exploitable ne se limite pas a une liste de points : il faut une grille reguliere 2D.

## 5. `hybrid_geoid_validation.png`

Cette image superpose :

- la grille hybride en couleurs ;
- la trajectoire du MMS ;
- les GCPs.

Elle sert a verifier visuellement :

- que la grille couvre bien la zone d'etude ;
- que les points de controle sont coherents ;
- que l'interpolation produit une surface continue.

## Comprendre les couches du projet

## Couche donnees

Fichier : `src/calculgeoide/project_manager.py`

Cette couche gere :

- le schema SQLite ;
- l'import ASCII ;
- la lecture et l'ecriture des donnees.

Question pedagogique :

Pourquoi separer cette couche ?

Parce que le stockage des donnees n'est pas la meme responsabilite que le calcul du geoide.

## Couche mathematique

Fichier : `src/calculgeoide/geoid_modeler.py`

Cette couche gere :

- le calcul des residus `delta_N` ;
- la generation de grille ;
- les strategies de prediction spatiale.

Question pedagogique :

Pourquoi utiliser une strategie ?

Parce qu'on peut changer d'algorithme sans recrire tout le workflow.

## Couche validation qualite

Fichier : `src/calculgeoide/quality.py`

Cette couche calcule des indicateurs pour juger la qualite du modele :

- moyenne et ecart-type des residus ;
- `RMSE` leave-one-out ;
- `MAE` leave-one-out ;
- ratio des erreurs inferieures ou egales a 5 cm ;
- avertissements sur la robustesse du modele.

Question pedagogique :

Pourquoi cette couche est importante ?

Parce qu'un resultat geodesique ne doit pas seulement etre calcule : il doit aussi etre controle.

## Couche application

Fichier : `src/calculgeoide/service.py`

Cette couche coordonne :

- la creation du projet ;
- l'appel aux imports ;
- la modelisation ;
- l'export ;
- la visualisation.

Question pedagogique :

Pourquoi cette couche est importante ?

Parce qu'elle rend le code plus lisible, plus maintenable, et plus simple a faire evoluer en TP.

## Couche presentation

Fichier : `src/calculgeoide/app.py`

Cette couche transforme les arguments de la ligne de commande en demande de workflow.

## Couche API REST

Fichier : `src/calculgeoide/api.py`

Cette couche expose le moteur de calcul via HTTP.

Exemples d'URLs :

- `GET /api/v1/health`
- `POST /api/v1/workflows/mock`
- `POST /api/v1/workflows/from-data`
- `POST /api/v1/workflows/from-files`

Elle est utile pour :

- brancher une application externe ;
- automatiser des traitements ;
- piloter l'application depuis une interface web.

## Couche web

Fichier : `src/calculgeoide/web.py`

Cette couche fournit une page HTML qui appelle l'API REST.

Pour la lancer :

```bash
python run_api.py
```

Puis ouvrir :

```text
http://127.0.0.1:8000
```

Dans l'interface web, vous pouvez :

1. rester en mode `mock` pour un essai rapide ;
2. passer en mode `upload CSV` ;
3. envoyer un fichier GCP et un fichier trajectoire ;
4. obtenir directement le rapport qualite et les chemins de sortie.

## Explication geodesique simple

L'idee du modele hybride est la suivante :

1. on part d'un modele gravimetrique `N_grav` ;
2. on compare ce modele aux observations de terrain ;
3. on calcule l'ecart `delta_N` ;
4. on interpole cet ecart dans toute la zone ;
5. on ajoute cet ecart interpole au modele gravimetrique de fond.

Donc :

```text
N_hybride = N_grav + delta_N_interpole
```

## Difference entre `kriging` et `lsc`

## Kriging

- tres connu en geostatistique ;
- base sur un variogramme ;
- simple a experimenter dans un cours d'introduction.

## LSC

- plus proche des formulations geodesiques classiques ;
- manipule explicitement une matrice de covariance ;
- utile pour enseigner les notions de signal, bruit et regularisation.

## Exercice 1

Lancez l'application avec :

```bash
python main.py --method kriging
```

Puis observez :

- le nombre de GCPs dans SQLite ;
- la taille de la grille ;
- l'image finale.

## Exercice 2

Relancez avec :

```bash
python main.py --method lsc --grid-step-m 25
```

Comparez :

- le temps de calcul ;
- la densite de la grille ;
- l'aspect de la surface.

## Exercice 3

Modifiez `mock_data.py` pour :

- ajouter plus de GCPs ;
- augmenter le bruit ;
- deformer davantage la trajectoire.

Puis analysez l'effet sur l'interpolation.

## Exercice 4

Lancez le serveur web :

```bash
python run_api.py
```

Puis :

1. ouvrez l'interface dans le navigateur ;
2. lancez un workflow ;
3. observez le JSON de sortie ;
4. identifiez les metriques qualite les plus importantes.

## Exercice 5

Preparez deux petits CSV terrain :

1. un fichier GCP valide ;
2. un fichier trajectoire valide.

Lancez ensuite l'interface web et verifiez :

- que l'upload fonctionne ;
- que la validation refuse un mauvais schema ;
- que le rapport qualite est toujours genere.

## Bonnes pratiques a retenir

- toujours separer donnees, logique metier et presentation ;
- enregistrer les parametres d'execution ;
- travailler avec des structures typees ;
- verifier les dimensions d'une grille avant export ;
- documenter les formules geodesiques dans le code.

## Pour aller plus loin

Une progression conseillée pour un TP avancé :

1. remplacer les donnees fictives par des donnees de terrain ;
2. ajouter une validation croisee ;
3. calculer des indicateurs d'erreur ;
4. brancher une interface web ou une API ;
5. produire un modele exploitable dans une chaine SIG complete.

## Rappel mathematique

## Harmoniques spheriques

Les harmoniques spheriques sont des fonctions definies sur la sphere. Elles servent a representer un champ global, par exemple le potentiel de gravite terrestre, en somme de composantes de plus en plus fines.

Dans l'esprit, on ecrit un champ comme une somme :

```text
V(r, theta, lambda) = somme de termes dependants de n et m
```

Chaque terme apporte une structure spatiale particuliere.

## Fonction de Legendre

Les fonctions de Legendre, et surtout les fonctions de Legendre associees, apparaissent dans la partie angulaire des harmoniques spheriques.

Elles decrivent comment le signal varie avec la colatitude ou la latitude. En geodesie, elles interviennent naturellement dans les developpements du potentiel.

On rencontre souvent :

```text
P_n(x)
```

pour les fonctions de Legendre, et :

```text
P_n^m(x)
```

pour les fonctions de Legendre associees.

## Degre n

Le degre `n` controle le niveau de detail spatial.

- petit `n` : structures globales, longues longueurs d'onde ;
- grand `n` : structures plus fines, courtes longueurs d'onde.

En pratique, augmenter `n` revient a enrichir la resolution du modele spectral.

## Ordre m

L'ordre `m` decrit la variation selon la longitude.

Pour un degre donne `n`, l'ordre `m` varie de `0` a `n`.

- `m = 0` : terme zonal ;
- `0 < m < n` : terme tesseral ;
- `m = n` : terme sectoriel.

## Lecture geodesique simple

Dans un developpement harmonique du geoide ou du potentiel :

- `n` indique l'echelle du phenomene ;
- `m` indique comment ce phenomene varie autour de l'axe terrestre ;
- les fonctions de Legendre relient ces termes a la dependance en latitude.

Ce projet n'implemente pas un modele complet par harmoniques spheriques, mais ce rappel est utile pour comprendre l'arriere-plan theorique des modeles geodesiques globaux et des geoides gravimetriques utilises comme surface de fond.
