# Guide Etudiants

## A qui s'adresse ce guide ?

Ce document est pense pour des etudiants en geomatique, topographie, geodesie ou SIG qui veulent :

- comprendre l'architecture d'une application geospatiale Python ;
- executer un workflow complet de modelisation de geoide hybride ;
- relier les equations geodesiques a un code Python concret.

## Ce que vous allez apprendre

A la fin de la prise en main, vous saurez :

- lancer l'application en ligne de commande ;
- identifier le role de chaque couche logicielle ;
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

Exemple :

```bash
python main.py --method kriging --grid-step-m 25 --bbox-margin-m 400 --show-plot
```

## Comment lire les fichiers produits ?

## 1. `mock_gcps.csv`

Ce fichier contient les GCPs qui ont servi a l'import ASCII.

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
