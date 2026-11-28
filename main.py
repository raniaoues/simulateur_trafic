"""Exemple d'utilisation : simule 60 minutes de trafic et exporte les résultats.

Lancer depuis la racine du projet :  python main.py
(après ``pip install -e .``, ou directement : le dossier ``src`` est ajouté
automatiquement au chemin de recherche si le package n'est pas installé).
"""
import os
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parent
try:
    import simulateur  # noqa: F401
except ImportError:  # package non installé : on utilise le layout src/
    sys.path.insert(0, str(RACINE / "src"))

from simulateur.core.simulateur import Simulateur
from simulateur.out.affichage import afficher_console, tracer_graphiques
from simulateur.out.export import exporter_csv, exporter_json

DOSSIER_SORTIE = RACINE / "resultats"

os.makedirs(DOSSIER_SORTIE, exist_ok=True)

simu = Simulateur(fichier_config=str(RACINE / "data" / "config_reseau.json"))
analyseur = simu.lancer_simulation(n_tours=60, delta_t=60, afficher_toutes=10)  # 60 pas de 1 min

afficher_console(analyseur)
tracer_graphiques(analyseur, str(DOSSIER_SORTIE / "resultats.png"))
exporter_csv(analyseur, str(DOSSIER_SORTIE / "resultats.csv"))
exporter_json(analyseur, str(DOSSIER_SORTIE / "resume.json"))
