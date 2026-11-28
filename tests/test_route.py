"""Tests unitaires du module ``simulateur.models.route``."""
import pytest

from simulateur.models.route import Route
from simulateur.models.vehicule import Vehicule


def remplir(route, n):
    """Ajoute n véhicules immobiles au début de la route."""
    for i in range(n):
        route.ajouter_vehicule(Vehicule(i, route))


# ---------------------------------------------------------------- cas nominaux
def test_creation_conserve_les_attributs(route):
    assert (route.nom, route.longueur, route.limite_vitesse) == ("T", 10, 60)
    assert (route.debut, route.fin) == ("A", "B")
    assert route.vehicules == []


def test_densite_est_nombre_de_vehicules_par_km(route):
    remplir(route, 5)
    assert route.densite == pytest.approx(0.5)


def test_route_vide_roule_a_la_limite(route):
    assert route.vitesse_courante == 60


def test_ajouter_vehicule_met_a_jour_la_route_du_vehicule(route):
    autre = Route("X", 1, 50, "B", "C")
    v = Vehicule(1, autre)
    route.ajouter_vehicule(v)
    assert v.route is route and v in route.vehicules


def test_mettre_a_jour_fait_avancer_et_fixe_la_vitesse(route):
    v = Vehicule(1, route)
    route.ajouter_vehicule(v)
    arrives = route.mettre_a_jour_vehicules(60)
    assert arrives == []
    assert v.vitesse == pytest.approx(route.vitesse_courante)
    assert v.position == pytest.approx(v.vitesse * 60 / 3600)


def test_mettre_a_jour_retire_et_retourne_les_vehicules_arrives():
    r = Route("C", 1, 60, "A", "B")
    proche = Vehicule(1, r, position=0.99)
    loin = Vehicule(2, r, position=0.0)
    r.ajouter_vehicule(proche)
    r.ajouter_vehicule(loin)
    arrives = r.mettre_a_jour_vehicules(60)
    assert arrives == [proche]
    assert r.vehicules == [loin]


# ----------------------------------------------------------------- cas limites
def test_vitesse_plancher_a_10_pourcent_de_la_limite():
    r = Route("P", 1, 100, "A", "B")
    remplir(r, 50)                       # densité 50 >> DENSITE_MAX
    assert r.vitesse_courante == pytest.approx(10)


def test_densite_egale_a_densite_max_donne_le_plancher():
    r = Route("P", 1, 100, "A", "B")
    remplir(r, Route.DENSITE_MAX)
    assert r.vitesse_courante == pytest.approx(10)


def test_mettre_a_jour_route_vide_retourne_liste_vide(route):
    assert route.mettre_a_jour_vehicules(60) == []


def test_mettre_a_jour_avec_delta_t_nul(route):
    v = Vehicule(1, route)
    route.ajouter_vehicule(v)
    assert route.mettre_a_jour_vehicules(0) == []
    assert v.position == 0


def test_tous_les_vehicules_arrivent_en_meme_temps():
    r = Route("C", 1, 60, "A", "B")
    for i in range(3):
        r.ajouter_vehicule(Vehicule(i, r, position=0.999))
    assert len(r.mettre_a_jour_vehicules(60)) == 3
    assert r.vehicules == []


def test_route_tres_courte_acceptee():
    assert Route("c", 0.001, 50, "A", "B").densite == 0


# --------------------------------------------------------------- cas invalides
@pytest.mark.parametrize("longueur", [0, -1, -0.5])
def test_longueur_non_positive_refusee(longueur):
    with pytest.raises(ValueError):
        Route("T", longueur, 50, "A", "B")


@pytest.mark.parametrize("limite", [0, -10])
def test_limite_de_vitesse_non_positive_refusee(limite):
    with pytest.raises(ValueError):
        Route("T", 1, limite, "A", "B")


def test_longueur_non_numerique_refusee():
    with pytest.raises(TypeError):
        Route("T", "3 km", 50, "A", "B")


def test_limite_non_numerique_refusee():
    with pytest.raises(TypeError):
        Route("T", 3, None, "A", "B")


@pytest.mark.parametrize("nom", ["", "   "])
def test_nom_vide_refuse(nom):
    with pytest.raises(ValueError):
        Route(nom, 1, 50, "A", "B")


@pytest.mark.parametrize("debut,fin", [("", "B"), ("A", "")])
def test_intersection_vide_refusee(debut, fin):
    with pytest.raises(ValueError):
        Route("T", 1, 50, debut, fin)


def test_ajouter_none_refuse(route):
    with pytest.raises(ValueError):
        route.ajouter_vehicule(None)


def test_ajouter_deux_fois_le_meme_vehicule_refuse(route):
    v = Vehicule(1, route)
    route.ajouter_vehicule(v)
    with pytest.raises(ValueError):
        route.ajouter_vehicule(v)
    assert route.vehicules.count(v) == 1


def test_mettre_a_jour_delta_t_negatif_refuse(route):
    with pytest.raises(ValueError):
        route.mettre_a_jour_vehicules(-5)


def test_mettre_a_jour_delta_t_non_numerique_refuse(route):
    with pytest.raises(TypeError):
        route.mettre_a_jour_vehicules("60")


# ------------------------------------------------------------------ cohérence
def test_la_vitesse_decroit_avec_le_nombre_de_vehicules():
    r = Route("T", 1, 100, "A", "B")
    precedente = r.vitesse_courante
    for i in range(30):
        r.ajouter_vehicule(Vehicule(i, r))
        assert r.vitesse_courante <= precedente
        precedente = r.vitesse_courante


def test_la_vitesse_reste_entre_10_pourcent_et_100_pourcent_de_la_limite():
    r = Route("T", 2, 80, "A", "B")
    for i in range(60):
        r.ajouter_vehicule(Vehicule(i, r))
        assert 0.1 * r.limite_vitesse - 1e-9 <= r.vitesse_courante <= r.limite_vitesse


def test_tous_les_vehicules_recoivent_la_meme_vitesse():
    r = Route("T", 5, 90, "A", "B")
    for i in range(4):
        r.ajouter_vehicule(Vehicule(i, r))
    vitesse_attendue = r.vitesse_courante
    r.mettre_a_jour_vehicules(30)
    assert all(v.vitesse == pytest.approx(vitesse_attendue) for v in r.vehicules)


def test_les_vehicules_arrives_ont_atteint_la_fin():
    r = Route("T", 1, 60, "A", "B")
    for i, pos in enumerate((0.0, 0.5, 0.97, 1.0)):
        r.ajouter_vehicule(Vehicule(i, r, position=pos))
    for v in r.mettre_a_jour_vehicules(60):
        assert v.position >= r.longueur
    assert all(v.position < r.longueur for v in r.vehicules)
