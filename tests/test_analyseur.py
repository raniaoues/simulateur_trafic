"""Tests unitaires du module ``simulateur.core.analyseur``."""
import json

import pytest

from simulateur.core.analyseur import Analyseur
from simulateur.models.reseau import ReseauRoutier
from simulateur.models.route import Route
from simulateur.models.vehicule import Vehicule

CLES = {"tour", "temps_s", "route", "nb_vehicules", "densite", "vitesse"}


@pytest.fixture
def analyseur_rempli(reseau_lineaire):
    an = Analyseur()
    an.enregistrer(1, 60, reseau_lineaire)
    return an


# ---------------------------------------------------------------- cas nominaux
def test_enregistrer_ajoute_une_ligne_par_route(analyseur_rempli):
    assert len(analyseur_rempli.historique) == 2
    assert all(set(l) == CLES for l in analyseur_rempli.historique)


def test_vitesse_moyenne_globale_et_par_route(analyseur_rempli):
    assert analyseur_rempli.vitesse_moyenne() == pytest.approx(60)
    assert analyseur_rempli.vitesse_moyenne("R1") == pytest.approx(60)


def test_zone_de_congestion_detectee():
    reseau = ReseauRoutier(graine=1)
    route = Route("BOUCHON", 1, 50, "A", "B")
    reseau.ajouter_route(route)
    for i in range(12):                          # densité 12 > seuil 8
        route.ajouter_vehicule(Vehicule(i, route))
    an = Analyseur()
    an.enregistrer(1, 60, reseau)
    assert an.zones_congestion() == {"BOUCHON": 12.0}


def test_aucune_congestion_sur_reseau_fluide(analyseur_rempli):
    assert analyseur_rempli.zones_congestion() == {}


def test_temps_parcours_moyen(reseau_lineaire):
    v = Vehicule(1, reseau_lineaire.routes["R1"])
    v.historique = [("R1", 100), ("R2", 200)]
    reseau_lineaire.vehicules.append(v)
    an = Analyseur()
    an.enregistrer(1, 60, reseau_lineaire)
    assert an.temps_parcours_moyen() == pytest.approx(150)


def test_resume_contient_les_trois_indicateurs(analyseur_rempli):
    assert set(analyseur_rempli.resume()) == \
        {"vitesse_moyenne_kmh", "temps_parcours_moyen_s", "zones_congestion"}


# ----------------------------------------------------------------- cas limites
def test_vitesse_moyenne_sans_donnee():
    assert Analyseur().vitesse_moyenne() == 0.0


def test_vitesse_moyenne_route_inconnue(analyseur_rempli):
    assert analyseur_rempli.vitesse_moyenne("ZZZ") == 0.0


def test_zones_congestion_avant_toute_simulation():
    assert Analyseur().zones_congestion() == {}


def test_temps_parcours_moyen_avant_toute_simulation():
    assert Analyseur().temps_parcours_moyen() == 0.0


def test_temps_parcours_moyen_sans_trajet_termine(analyseur_rempli):
    assert analyseur_rempli.temps_parcours_moyen() == 0.0


def test_resume_avant_toute_simulation():
    assert Analyseur().resume() == {
        "vitesse_moyenne_kmh": 0.0, "temps_parcours_moyen_s": 0.0, "zones_congestion": {}}


def test_seuil_de_congestion_inclus():
    reseau = ReseauRoutier(graine=1)
    route = Route("S", 1, 50, "A", "B")
    reseau.ajouter_route(route)
    for i in range(8):
        route.ajouter_vehicule(Vehicule(i, route))
    an = Analyseur()
    an.enregistrer(1, 60, reseau)
    assert "S" in an.zones_congestion(seuil_densite=8)
    assert "S" not in an.zones_congestion(seuil_densite=8.5)


# --------------------------------------------------------------- cas invalides
@pytest.mark.parametrize("seuil", [-1, 0])
def test_seuil_de_congestion_non_positif_refuse(analyseur_rempli, seuil):
    with pytest.raises(ValueError):
        analyseur_rempli.zones_congestion(seuil_densite=seuil)


def test_seuil_de_congestion_non_numerique_refuse(analyseur_rempli):
    with pytest.raises(TypeError):
        analyseur_rempli.zones_congestion(seuil_densite="8")


# ------------------------------------------------------------------ cohérence
def test_le_resume_est_serialisable_en_json(config_path):
    from simulateur.core.simulateur import Simulateur
    an = Simulateur(config_path).lancer_simulation(10, 60)
    json.dumps(an.resume())


def test_vitesse_moyenne_comprise_entre_0_et_la_limite_max(config_path):
    from simulateur.core.simulateur import Simulateur
    simu = Simulateur(config_path)
    an = simu.lancer_simulation(20, 60)
    limite_max = max(r.limite_vitesse for r in simu.reseau.routes.values())
    assert 0 < an.vitesse_moyenne() <= limite_max


def test_moyenne_globale_est_entre_min_et_max_des_moyennes_par_route(config_path):
    from simulateur.core.simulateur import Simulateur
    simu = Simulateur(config_path)
    an = simu.lancer_simulation(15, 60)
    moyennes = [an.vitesse_moyenne(n) for n in simu.reseau.routes]
    assert min(moyennes) - 1e-9 <= an.vitesse_moyenne() <= max(moyennes) + 1e-9
