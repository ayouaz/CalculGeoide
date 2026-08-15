# CalculGeoide

Application Python OOP pour la gestion de projet geodesique, la modelisation d'un geoide hybride et l'export de grilles regulieres.

## Fonctionnalites

- gestion de projet via SQLite
- import ASCII des GCPs avec `pandas`
- modelisation du residu `delta_N = (h - H) - N_grav`
- interpolation par krigeage ordinaire (`PyKrige`) ou collocation par moindres carres (`NumPy` / `SciPy`)
- generation d'une grille 2D reguliere autour de la trajectoire MMS
- reprojection explicite des donnees terrain via `pyproj`
- validation qualite avec rapport de metriques et leave-one-out
- export `BIN/HDR` et `GTX`
- generation d'une figure de validation `Matplotlib`
- couche application dediee pour orchestrer le workflow complet
- couche API REST avec `FastAPI`
- couche web HTML/CSS pour piloter un workflow depuis le navigateur
- import de donnees terrain via upload CSV valide avant calcul

## Lancement

```bash
python main.py
```

Execution avec la methode LSC :

```bash
python main.py --method lsc --output-dir outputs_lsc --database outputs_lsc/geoid_project.sqlite
```

Execution avec donnees d'entree declarees en coordonnees projetees :

```bash
python main.py --input-crs EPSG:32631 --working-crs EPSG:4326 --output-dir outputs_proj --database outputs_proj/geoid_project.sqlite
```

Lancer l'API REST et la couche web :

```bash
python run_api.py
```

Upload terrain via API REST :

```text
POST /api/v1/workflows/from-files
```

## Structure

- `src/calculgeoide/project_manager.py` : couche donnees et persistence
- `src/calculgeoide/geoid_modeler.py` : logique mathematique et strategies
- `src/calculgeoide/reprojection.py` : couche de reprojection explicite via pyproj
- `src/calculgeoide/quality.py` : couche validation qualite et controle des calculs
- `src/calculgeoide/uploads.py` : validation des fichiers CSV/TXT uploades
- `src/calculgeoide/service.py` : couche application / orchestration
- `src/calculgeoide/exporters.py` : export des grilles
- `src/calculgeoide/mock_data.py` : generation des donnees factices
- `src/calculgeoide/visualization.py` : validation graphique
- `src/calculgeoide/api.py` : couche API REST FastAPI
- `src/calculgeoide/web.py` : couche web HTML
- `src/calculgeoide/app.py` : workflow CLI complet

## Documentation

- `docs/architecture_technique.md` : architecture logicielle et choix techniques
- `docs/guide_etudiants.md` : guide pas a pas pour apprendre a utiliser l'application
- `docs/api_web.md` : usage de l'API REST et de l'interface web

## Dependances

Installer les dependances avec :

```bash
python -m pip install -r requirements.txt
```
