"""Fixtures partagées par tous les tests du package ``simulateur``."""
import json
from pathlib import Path

import pytest

from simulateur.models.reseau import ReseauRoutier
from simulateur.models.route import Route
from simulateur.models.vehicule import Vehicule

CONFIG = Path(__file__).resolve().parent.parent / "data" / "config_reseau.json"


@pytest.fixture
def config_path():
    """Chemin absolu de la configuration d'exemple fournie avec le package."""
    return str(CONFIG)


@pytest.fixture
def route():
    """Route de 10 km limitée à 60 km/h, de A vers B."""
    return Route("T", 10, 60, "A", "B")


@pytest.fixture
def vehicule(route):
    """Véhicule valide posé sur la fixture ``route`` : km 2,5, à 40 km/h."""
    return Vehicule("V1", route, position=2.5, vitesse=40)


@pytest.fixture
def reseau_lineaire():
    """Réseau minimal sans véhicule : R1 (A->B, 1 km) puis R2 (B->C, 1 km)."""
    reseau = ReseauRoutier(graine=1)
    reseau.ajouter_route(Route("R1", 1, 60, "A", "B"))
    reseau.ajouter_route(Route("R2", 1, 60, "B", "C"))
    return reseau


@pytest.fixture
def ecrire_config(tmp_path):
    """Fabrique un fichier de configuration JSON temporaire et renvoie son chemin."""
    def _ecrire(routes, nombre=0, graine=1, **extra):
        cfg = {"routes": routes, "vehicules": {"nombre": nombre, "graine": graine}}
        cfg.update(extra)
        chemin = tmp_path / "cfg.json"
        chemin.write_text(json.dumps(cfg), encoding="utf-8")
        return str(chemin)
    return _ecrire
