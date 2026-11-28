"""Client indépendant : utilise le package INSTALLÉ ``traffic-simulator``.

Ce fichier n'a besoin d'aucun fichier du projet source. Il illustre le scénario
demandé : charger un réseau, ajouter des véhicules, simuler, afficher un résultat.

    pip install traffic-simulator            # (ou depuis TestPyPI, voir README)
    python client.py
"""
import tempfile
from pathlib import Path

import simulateur
from simulateur import (ReseauRoutier, Route, Simulateur, Vehicule,
                        chemin_config_exemple)
from simulateur.exceptions import RouteInconnueError
from simulateur.out.affichage import afficher_console
from simulateur.out.export import exporter_json

print("Version du package :", simulateur.__version__)
print("Importé depuis     :", Path(simulateur.__file__).parent)

# 1. Charger le réseau d'exemple livré avec le package et le simuler
simu = Simulateur(chemin_config_exemple())
print(f"Réseau chargé : {len(simu.reseau.routes)} routes, "
      f"{len(simu.reseau.vehicules)} véhicules")

# 2. Ajouter des véhicules supplémentaires sur une route existante
for i in range(5):
    r = simu.reseau.routes["R1"]
    simu.reseau.ajouter_vehicule(Vehicule(f"extra{i}", r, position=0.1 * i), "R1")

# 3. Une route inexistante est refusée proprement
try:
    simu.reseau.ajouter_vehicule(Vehicule("x", simu.reseau.routes["R1"]), "R99")
except RouteInconnueError as erreur:
    print("Erreur attendue :", erreur)

# 4. Lancer la simulation (avec export d'états intermédiaires) et afficher
with tempfile.TemporaryDirectory() as tmp:
    analyseur = simu.lancer_simulation(n_tours=30, delta_t=60,
                                       exporter_toutes=10, dossier_export=tmp)
    print("États intermédiaires exportés :", sorted(p.name for p in Path(tmp).iterdir()))
    afficher_console(analyseur)
    exporter_json(analyseur, str(Path(tmp) / "resume.json"))

# 4 bis. Réseau construit à la main
reseau = ReseauRoutier(graine=1)
reseau.ajouter_route(Route("Rue1", 2.0, 50, "A", "B"))
reseau.generer_vehicules(3)
print("Réseau manuel :", {n: len(r.vehicules) for n, r in reseau.routes.items()})
