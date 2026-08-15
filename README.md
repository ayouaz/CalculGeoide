# CalculGeoide

Application Python OOP pour la gestion de projet geodesique, la modelisation d'un geoide hybride et l'export de grilles regulieres.

## Fonctionnalites

- gestion de projet via SQLite
- import ASCII des GCPs avec `pandas`
- modelisation du residu `delta_N = (h - H) - N_grav`
- interpolation par krigeage ordinaire (`PyKrige`) ou collocation par moindres carres (`NumPy` / `SciPy`)
- generation d'une grille 2D reguliere autour de la trajectoire MMS
- export `BIN/HDR` et `GTX`
- generation d'une figure de validation `Matplotlib`
- couche application dediee pour orchestrer le workflow complet

## Lancement

```bash
python main.py
```

Execution avec la methode LSC :

```bash
python main.py --method lsc --output-dir outputs_lsc --database outputs_lsc/geoid_project.sqlite
```

## Structure

- `src/calculgeoide/project_manager.py` : couche donnees et persistence
- `src/calculgeoide/geoid_modeler.py` : logique mathematique et strategies
- `src/calculgeoide/service.py` : couche application / orchestration
- `src/calculgeoide/exporters.py` : export des grilles
- `src/calculgeoide/mock_data.py` : generation des donnees factices
- `src/calculgeoide/visualization.py` : validation graphique
- `src/calculgeoide/app.py` : workflow CLI complet

## Documentation

- `docs/architecture_technique.md` : architecture logicielle et choix techniques
- `docs/guide_etudiants.md` : guide pas a pas pour apprendre a utiliser l'application

## Dependances

Installer les dependances avec :

```bash
python -m pip install -r requirements.txt
```
