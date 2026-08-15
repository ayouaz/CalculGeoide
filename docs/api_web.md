# API REST et Couche Web

## Objectif

Ce document explique comment utiliser :

- la couche API REST pour lancer les workflows par HTTP ;
- la couche web pour piloter l'application depuis un navigateur.

## Demarrage

Depuis la racine du projet :

```bash
python run_api.py
```

Le serveur demarre sur :

```text
http://127.0.0.1:8000
```

## Endpoints REST

## 1. Etat de sante

```http
GET /api/v1/health
```

Reponse :

```json
{
  "status": "ok"
}
```

## 2. Workflow mock

```http
POST /api/v1/workflows/mock
Content-Type: application/json
```

Exemple de corps JSON :

```json
{
  "project_name": "Audit_LiDAR_Autoroute_Est_Ouest",
  "output_dir": "outputs_api",
  "database": "outputs_api/geoid_project.sqlite",
  "method": "kriging",
  "grid_step_m": 50.0,
  "bbox_margin_m": 250.0,
  "input_crs": "EPSG:32631",
  "working_crs": "EPSG:4326",
  "show_plot": false
}
```

Cette route :

- genere des donnees factices ;
- simule une entree en CRS source ;
- reprojette vers le CRS de travail ;
- calcule le geoide hybride ;
- retourne les chemins des artefacts et le rapport qualite.

## 3. Workflow avec donnees fournies

```http
POST /api/v1/workflows/from-data
Content-Type: application/json
```

Exemple de structure :

```json
{
  "project_name": "Projet Terrain",
  "output_dir": "outputs_terrain",
  "database": "outputs_terrain/geoid_project.sqlite",
  "method": "lsc",
  "grid_step_m": 50.0,
  "bbox_margin_m": 250.0,
  "input_crs": "EPSG:32631",
  "working_crs": "EPSG:4326",
  "show_plot": false,
  "gcps": [
    {
      "name": "GCP_01",
      "x": 405000.0,
      "y": 3985000.0,
      "h_gnss": 167.42,
      "h_niv": 134.81,
      "n_grav": 32.55,
      "sigma": 0.02
    }
  ],
  "trajectory": [
    {
      "station": 0.0,
      "x": 405000.0,
      "y": 3985000.0
    }
  ]
}
```

## Reponse type

La reponse contient :

- les chemins des artefacts produits ;
- un rapport qualite complet.

Extrait :

```json
{
  "database": "outputs_api/geoid_project.sqlite",
  "ascii_gcps": "outputs_api/input_gcps.csv",
  "gtx": "outputs_api/hybrid_geoid_grid.gtx",
  "quality_report": {
    "metrics": {
      "gcp_count": 11,
      "leave_one_out_rmse_m": 0.0246
    },
    "warnings": []
  }
}
```

## 4. Workflow avec upload de fichiers CSV

```http
POST /api/v1/workflows/from-files
Content-Type: multipart/form-data
```

Champs formulaire :

- `project_name`
- `output_dir`
- `database`
- `method`
- `grid_step_m`
- `bbox_margin_m`
- `input_crs`
- `working_crs`
- `gcps_file`
- `trajectory_file`

Le fichier `gcps_file` doit contenir :

- `name`
- `x`
- `y`
- `h_gnss`
- `h_niv`
- `n_grav`
- `sigma` optionnel

Le fichier `trajectory_file` doit contenir :

- `station`
- `x`
- `y`

La validation de schéma est effectuee avant le calcul. Si une colonne obligatoire manque, l'API repond en `400`.

## Couche web

La page web est accessible a la racine :

```text
GET /
```

Elle fournit :

- un formulaire de parametrage ;
- un mode `mock` et un mode `upload CSV` ;
- un appel automatique a l'API REST ;
- une zone d'affichage JSON des resultats.

## Architecture web

La couche web est volontairement simple :

- `web.py` gere le rendu HTML ;
- `templates/index.html` contient la page ;
- `static/style.css` contient le style ;
- `static/app.js` appelle l'API REST avec `fetch`.

## Cas d'usage pedagogiques

La couche web est utile pour :

1. montrer qu'un moteur scientifique peut etre expose sous forme de service ;
2. faire tester les parametres sans modifier le code Python ;
3. introduire progressivement la notion d'architecture multi-couches.
