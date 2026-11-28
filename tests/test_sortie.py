"""Tests des modules de sortie ``simulateur.out.export`` et ``simulateur.out.affichage``."""
import csv
import json
import os

import pytest

from simulateur import Analyseur, Simulateur
from simulateur.out.affichage import afficher_console, tracer_graphiques
from simulateur.out.export import exporter_csv, exporter_json


@pytest.fixture
def analyseur(config_path):
    return Simulateur(config_path).lancer_simulation(10, 60)


# --------------------------------------------------------------------- export
def test_export_csv_contient_en_tete_et_toutes_les_lignes(analyseur, tmp_path):
    f = tmp_path / "r.csv"
    exporter_csv(analyseur, str(f))
    with open(f, encoding="utf-8", newline="") as fh:
        lignes = list(csv.DictReader(fh))
    assert len(lignes) == len(analyseur.historique)
    assert set(lignes[0]) == {"tour", "temps_s", "route", "nb_vehicules", "densite", "vitesse"}


def test_export_json_reprend_le_resume(analyseur, tmp_path):
    f = tmp_path / "r.json"
    exporter_json(analyseur, str(f))
    assert json.loads(f.read_text(encoding="utf-8")) == json.loads(json.dumps(analyseur.resume()))


def test_export_csv_historique_vide_ne_plante_pas(tmp_path):
    f = tmp_path / "vide.csv"
    exporter_csv(Analyseur(), str(f))
    assert f.read_text(encoding="utf-8").startswith("tour,temps_s,route")


def test_export_vers_dossier_inexistant(analyseur, tmp_path):
    with pytest.raises(FileNotFoundError):
        exporter_csv(analyseur, str(tmp_path / "absent" / "r.csv"))


# ------------------------------------------------------------------ affichage
def test_console_affiche_le_rapport(analyseur, capsys):
    afficher_console(analyseur)
    sortie = capsys.readouterr().out
    assert "RAPPORT DE SIMULATION" in sortie
    for nom in analyseur.reseau.routes:
        assert nom in sortie


def test_console_analyseur_vide_ne_plante_pas(capsys):
    afficher_console(Analyseur())
    assert "RAPPORT DE SIMULATION" in capsys.readouterr().out


def test_graphique_cree_un_fichier_image(analyseur, tmp_path):
    f = tmp_path / "g.png"
    tracer_graphiques(analyseur, str(f))
    assert f.exists() and os.path.getsize(f) > 0


def test_graphique_sans_donnees_refuse(tmp_path):
    with pytest.raises(ValueError):
        tracer_graphiques(Analyseur(), str(tmp_path / "g.png"))
