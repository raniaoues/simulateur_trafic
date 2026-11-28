"""Test global d'intégration (TP1) : charge, simule, analyse et exporte.

Il vérifie que tous les composants du simulateur fonctionnent ensemble, depuis
la configuration JSON jusqu'aux fichiers de résultats.
"""
import csv
import json

import pytest

from simulateur import (Analyseur, ReseauRoutier, Route, Simulateur, Vehicule,
                        chemin_config_exemple)
from simulateur.out.affichage import afficher_console, tracer_graphiques
from simulateur.out.export import exporter_csv, exporter_json


@pytest.mark.integration
def test_scenario_complet_de_la_config_aux_fichiers(config_path, tmp_path, capsys):
    simu = Simulateur(fichier_config=config_path)
    nb_vehicules = len(simu.reseau.vehicules)
    assert nb_vehicules == 60

    analyseur = simu.lancer_simulation(n_tours=60, delta_t=60, afficher_toutes=20)
    assert isinstance(analyseur, Analyseur)
    assert len(analyseur.historique) == 60 * len(simu.reseau.routes)
    # aucun véhicule perdu, toutes les routes respectent leur limite
    assert sum(len(r.vehicules) for r in simu.reseau.routes.values()) == nb_vehicules
    assert all(l["vitesse"] <= simu.reseau.routes[l["route"]].limite_vitesse
               for l in analyseur.historique)

    afficher_console(analyseur)
    sortie = capsys.readouterr().out
    assert "RAPPORT DE SIMULATION" in sortie

    exporter_csv(analyseur, str(tmp_path / "r.csv"))
    exporter_json(analyseur, str(tmp_path / "r.json"))
    tracer_graphiques(analyseur, str(tmp_path / "r.png"))
    with open(tmp_path / "r.csv", encoding="utf-8") as f:
        assert len(list(csv.DictReader(f))) == len(analyseur.historique)
    resume = json.loads((tmp_path / "r.json").read_text(encoding="utf-8"))
    assert resume["vitesse_moyenne_kmh"] == round(analyseur.vitesse_moyenne(), 2)
    assert (tmp_path / "r.png").stat().st_size > 0


@pytest.mark.integration
def test_resultats_reproductibles_avec_la_meme_graine(config_path):
    a = Simulateur(config_path).lancer_simulation(30, 60)
    b = Simulateur(config_path).lancer_simulation(30, 60)
    assert a.historique == b.historique


@pytest.mark.integration
def test_noms_de_la_chaine_de_travail_du_tp1(route, vehicule):
    """Les noms de méthodes exigés par le TP1 existent."""
    assert callable(Vehicule.avancer) and callable(Vehicule.changer_de_route)
    assert callable(Route.ajouter_vehicule) and callable(Route.mettre_a_jour_vehicules)
    assert callable(Simulateur.lancer_simulation)
    route.ajouter_vehicule(vehicule)
    vitesse = route.vitesse_courante          # calculée avant le déplacement
    assert route.mettre_a_jour_vehicules(60) == []
    assert vehicule.position == pytest.approx(2.5 + vitesse * 60 / 3600)


@pytest.mark.integration
def test_export_des_etats_intermediaires(config_path, tmp_path):
    dossier = tmp_path / "etats"
    Simulateur(config_path).lancer_simulation(
        n_tours=10, delta_t=60, exporter_toutes=5, dossier_export=str(dossier))
    fichiers = sorted(p.name for p in dossier.iterdir())
    assert fichiers == ["etat_tour_0005.json", "etat_tour_0010.json"]
    etat = json.loads((dossier / "etat_tour_0010.json").read_text(encoding="utf-8"))
    assert etat["tour"] == 10 and etat["temps_s"] == 600
    assert len(etat["vehicules"]) == 60
    assert set(etat["routes"]) == {"R1", "R2", "R3", "R4", "R5", "R6"}


@pytest.mark.parametrize("kwargs, erreur", [
    ({"exporter_toutes": 5}, ValueError),                      # dossier manquant
    ({"exporter_toutes": -1, "dossier_export": "x"}, ValueError),
    ({"exporter_toutes": "5", "dossier_export": "x"}, TypeError),
])
def test_export_intermediaire_parametres_invalides(config_path, tmp_path, kwargs, erreur):
    simu = Simulateur(config_path)
    with pytest.raises(erreur):
        simu.lancer_simulation(5, 60, **kwargs)
    assert simu.tour_courant == 0          # rien n'a été simulé


def test_sans_export_aucun_fichier_n_est_cree(config_path, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    Simulateur(config_path).lancer_simulation(3, 60)
    assert list(tmp_path.iterdir()) == []


def test_config_exemple_du_package_est_utilisable():
    simu = Simulateur(chemin_config_exemple())
    assert len(simu.reseau.routes) == 6


def test_config_exemple_identique_a_celle_du_dossier_data(config_path):
    """La copie livrée dans le package ne doit pas diverger de data/."""
    with open(config_path, encoding="utf-8") as a, \
            open(chemin_config_exemple(), encoding="utf-8") as b:
        assert json.load(a) == json.load(b)


def test_imports_publics():
    import simulateur
    for nom in ("Simulateur", "Route", "Vehicule", "ReseauRoutier", "Analyseur"):
        assert hasattr(simulateur, nom)
    assert isinstance(ReseauRoutier(), ReseauRoutier)
