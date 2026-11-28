"""Tests unitaires du module ``simulateur.models.vehicule``."""
import pytest

from simulateur.models.route import Route
from simulateur.models.vehicule import Vehicule


# ---------------------------------------------------------------- cas nominaux
def test_creation_valeurs_par_defaut(route):
    v = Vehicule(1, route)
    assert v.identifiant == 1
    assert v.route is route
    assert v.position == 0.0 and v.vitesse == 0.0
    assert v.temps_sur_route == 0.0 and v.historique == []


def test_avancer_une_minute_a_60_kmh_parcourt_1_km(route):
    v = Vehicule(1, route, vitesse=60)
    v.avancer(60)
    assert v.position == pytest.approx(1.0)
    assert v.temps_sur_route == 60


def test_avancer_retourne_false_avant_la_fin(route):
    v = Vehicule(1, route, vitesse=60)
    assert v.avancer(60) is False


def test_avancer_retourne_true_quand_la_fin_est_depassee(route):
    v = Vehicule(1, route, position=9.5, vitesse=60)
    assert v.avancer(60) is True


def test_temps_sur_route_s_accumule(route):
    v = Vehicule(1, route, vitesse=10)
    for _ in range(3):
        v.avancer(20)
    assert v.temps_sur_route == 60


def test_changer_de_route_enregistre_historique_et_reinitialise():
    r1, r2 = Route("R1", 1, 50, "A", "B"), Route("R2", 1, 50, "B", "C")
    v = Vehicule(1, r1, vitesse=50)
    v.avancer(30)
    v.changer_de_route(r2)
    assert v.route is r2
    assert v.position == 0 and v.temps_sur_route == 0
    assert v.historique == [("R1", 30)]


def test_repr_contient_identifiant_route_et_position(route):
    assert repr(Vehicule(7, route, position=1.5)) == "Vehicule(7, T, 1.50 km)"


# ----------------------------------------------------------------- cas limites
def test_avancer_avec_delta_t_nul_ne_deplace_pas(route):
    v = Vehicule(1, route, vitesse=60)
    assert v.avancer(0) is False
    assert v.position == 0 and v.temps_sur_route == 0


def test_vehicule_arrete_ne_se_deplace_pas(route):
    v = Vehicule(1, route, position=3, vitesse=0)
    v.avancer(3600)
    assert v.position == 3


def test_arrivee_exacte_en_fin_de_route(route):
    v = Vehicule(1, route, vitesse=60)
    assert v.avancer(600) is True          # 60 km/h pendant 10 min = 10 km
    assert v.position == pytest.approx(route.longueur)


def test_position_initiale_aux_bornes_acceptee(route):
    assert Vehicule(1, route, position=0).position == 0
    assert Vehicule(2, route, position=route.longueur).position == route.longueur


def test_delta_t_tres_petit(route):
    v = Vehicule(1, route, vitesse=60)
    v.avancer(1e-6)
    assert v.position > 0


def test_changer_de_route_sans_deplacement_enregistre_zero_seconde():
    r1, r2 = Route("R1", 1, 50, "A", "B"), Route("R2", 1, 50, "B", "C")
    v = Vehicule(1, r1)
    v.changer_de_route(r2)
    assert v.historique == [("R1", 0.0)]


# --------------------------------------------------------------- cas invalides
@pytest.mark.parametrize("position", [-0.1, -100])
def test_position_negative_refusee(route, position):
    with pytest.raises(ValueError):
        Vehicule(1, route, position=position)


def test_position_au_dela_de_la_route_refusee(route):
    with pytest.raises(ValueError):
        Vehicule(1, route, position=route.longueur + 0.001)


@pytest.mark.parametrize("vitesse", [-1, -0.001])
def test_vitesse_negative_refusee(route, vitesse):
    with pytest.raises(ValueError):
        Vehicule(1, route, vitesse=vitesse)


@pytest.mark.parametrize("valeur", ["rapide", None, [1]])
def test_vitesse_non_numerique_refusee(route, valeur):
    with pytest.raises(TypeError):
        Vehicule(1, route, vitesse=valeur)


def test_position_non_numerique_refusee(route):
    with pytest.raises(TypeError):
        Vehicule(1, route, position="0")


@pytest.mark.parametrize("delta_t", [-1, -0.5])
def test_avancer_delta_t_negatif_refuse(route, delta_t):
    v = Vehicule(1, route, vitesse=60)
    with pytest.raises(ValueError):
        v.avancer(delta_t)
    assert v.position == 0          # l'état n'a pas été modifié


def test_avancer_delta_t_non_numerique_refuse(route):
    with pytest.raises(TypeError):
        Vehicule(1, route, vitesse=60).avancer("60")


def test_changer_de_route_vers_none_refuse(route):
    v = Vehicule(1, route)
    with pytest.raises(ValueError):
        v.changer_de_route(None)
    assert v.route is route and v.historique == []


# ------------------------------------------------------------------ cohérence
@pytest.mark.parametrize("vitesse,delta_t", [(30, 120), (50, 36), (90, 3600), (0, 10)])
def test_distance_egale_vitesse_fois_temps(vitesse, delta_t):
    longue = Route("L", 1000, 100, "A", "B")
    v = Vehicule(1, longue, vitesse=vitesse)
    v.avancer(delta_t)
    assert v.position == pytest.approx(vitesse * delta_t / 3600)


def test_la_position_ne_diminue_jamais(route):
    v = Vehicule(1, route, vitesse=25)
    precedente = v.position
    for dt in (0, 1, 5, 30, 0, 60):
        v.avancer(dt)
        assert v.position >= precedente
        precedente = v.position


def test_somme_des_temps_de_l_historique_egale_temps_total():
    r1, r2, r3 = (Route(n, 1, 50, a, b) for n, a, b in
                  [("R1", "A", "B"), ("R2", "B", "C"), ("R3", "C", "A")])
    v = Vehicule(1, r1, vitesse=50)
    total = 0
    for suivante, dt in ((r2, 10), (r3, 20), (r1, 30)):
        v.avancer(dt)
        total += dt
        v.changer_de_route(suivante)
    assert sum(t for _, t in v.historique) == total
    assert [n for n, _ in v.historique] == ["R1", "R2", "R3"]
