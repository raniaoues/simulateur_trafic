# traffic-simulator (package `simulateur`)

Package Python qui simule le déplacement de véhicules sur un réseau routier :
chaque route ralentit quand le trafic augmente, les véhicules choisissent une
route à chaque intersection, et des statistiques (vitesse moyenne, zones de
congestion, temps de parcours) sont calculées puis exportées.

> **Deux noms, un seul projet.** On **installe** `traffic-simulator`
> (`pip install traffic-simulator`) et on **importe** `simulateur`
> (`import simulateur`).

## Fonctionnalités

- **Véhicules**, **routes à sens unique** et **réseau** d'intersections chargé
  depuis un fichier JSON.
- Ralentissement dû à la congestion (plancher : 10 % de la limite de vitesse).
- Simulation reproductible (graine) et exécutable en plusieurs étapes.
- Aucun véhicule n'est jamais perdu, même sur une intersection sans issue.
- Analyse : vitesse moyenne, zones de congestion, temps de parcours moyen.
- Sorties : rapport console, graphique PNG, CSV et JSON, **états intermédiaires**
  exportés pendant la simulation (`exporter_toutes`, `dossier_export`).
- Exceptions dédiées (`simulateur.exceptions`) : `ConfigurationError`,
  `FichierConfigIntrouvableError`, `RouteInconnueError`... toutes dérivent de
  `SimulateurError` et des exceptions standard (`ValueError`, `FileNotFoundError`).
- Configuration d'exemple livrée avec le package : `chemin_config_exemple()`.

## Prérequis

- Python **3.10 ou plus récent**
- `matplotlib` (installé automatiquement)

## Installation

```bash
# depuis PyPI (une fois publié)
pip install traffic-simulator

# depuis TestPyPI (matplotlib vient de l'index officiel)
pip install --index-url https://test.pypi.org/simple/ \
            --extra-index-url https://pypi.org/simple/ traffic-simulator

# depuis une wheel locale
pip install dist/traffic_simulator-1.0.0-py3-none-any.whl

# développement (dans le dossier du projet)
pip install -e ".[test]"
```

Extras : `[test]` (pytest, pytest-cov), `[perf]` (numpy, numba), `[dev]` (build, twine).

## Exemple d'utilisation

```python
from simulateur import Simulateur, chemin_config_exemple
from simulateur.out.affichage import afficher_console, tracer_graphiques
from simulateur.out.export import exporter_csv, exporter_json

simu = Simulateur(chemin_config_exemple())          # ou "data/config_reseau.json"
analyseur = simu.lancer_simulation(
    n_tours=60, delta_t=60,                          # 60 pas de 1 minute
    afficher_toutes=10,                              # console tous les 10 tours
    exporter_toutes=20, dossier_export="etats")      # etats/etat_tour_0020.json...

afficher_console(analyseur)
tracer_graphiques(analyseur, "resultats.png")
exporter_csv(analyseur, "resultats.csv")
exporter_json(analyseur, "resume.json")
```

`python main.py` (depuis la racine du projet) fait la même chose et écrit dans
`resultats/`. `client.py` montre l'usage du package **installé**.

Imports publics : `from simulateur import Simulateur, Route, Vehicule, ReseauRoutier, Analyseur`.

### Classes séparément

```python
from simulateur import Route, Vehicule

route = Route("R1", longueur=10, limite_vitesse=60, debut="A", fin="B")
v = Vehicule(1, route, vitesse=60)
route.ajouter_vehicule(v)
v.avancer(60)           # 60 s à 60 km/h
print(v.position)       # 1.0 (km)
```

### Format de configuration

```json
{
  "intersections": ["A", "B", "C"],
  "routes": [
    {"nom": "R1", "longueur": 3.0, "limite_vitesse": 50, "debut": "A", "fin": "B"}
  ],
  "vehicules": {"nombre": 60, "graine": 42}
}
```

`intersections` et `graine` sont facultatives. Unités : km, km/h, secondes.

## Règles du simulateur

- Déplacement : `distance (km) = vitesse (km/h) x durée (s) / 3600`.
- Vitesse d'une route : `limite x max(0,1 ; 1 - densité / 20)` (véhicules/km).
- En bout de route, le véhicule choisit au hasard une route partant de
  l'intersection et repart de la position 0 ; sans issue, il reste à l'arrêt.

## Tests

```bash
pytest -v                          # tous les tests (210 ; ceux de Numba sont ignorés s'il n'est pas installé)
pytest tests/test_vehicule.py -v   # un seul module
pytest -m integration -v           # tests d'intégration
pytest --cov                       # couverture (lignes non couvertes affichées)
```

## Structure du projet

```
simulateur_trafic/
├── src/simulateur/
│   ├── __init__.py            # imports publics, chemin_config_exemple()
│   ├── exceptions.py          # exceptions personnalisées
│   ├── _validation.py         # contrôles de paramètres (interne)
│   ├── _acceleration.py       # noyau numérique Python / Numba (optionnel)
│   ├── models/                # vehicule.py, route.py, reseau.py
│   ├── core/                  # simulateur.py, analyseur.py
│   ├── out/                   # affichage.py, export.py
│   └── data/config_reseau.json   # donnée du package (package-data)
├── tests/                     # pytest (test_simulateur.py = test d'intégration)
├── data/config_reseau.json    # configuration d'exemple (TP1)
├── docs/                      # rapports, réponses aux TP, profils
├── perf/                      # profilage cProfile, benchmark, extension Cython
├── main.py  client.py
├── pyproject.toml  requirements.txt  MANIFEST.in  LICENSE  README.md
```

## Distribution

```bash
python -m pip install --upgrade build twine
python -m build                       # -> dist/*.tar.gz et dist/*.whl
python -m twine check dist/*
python -m twine upload --repository testpypi dist/*   # jeton via ~/.pypirc ou TWINE_PASSWORD
```

Détails et réponses aux questions du TP : `docs/REPONSES_TP_DISTRIBUTION.md`.

## Limites connues

- L'excédent de distance au-delà de la fin d'une route est perdu au changement
  de route (simplification du modèle).
- La vitesse d'une route est calculée une fois par pas, d'après le nombre de
  véhicules présents au début du pas.
- La vitesse moyenne de l'analyseur est une moyenne simple des lignes
  enregistrées (non pondérée).

## Licence

MIT - voir `LICENSE`.
