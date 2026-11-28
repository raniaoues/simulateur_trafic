"""Tests des feux de circulation (``TrafficLight``) et de leur effet sur les véhicules."""
import pytest

from simulateur import ReseauRoutier, Route, TrafficLight, Vehicule
from simulateur.models.traffic_lights import GREEN, ORANGE, RED


@pytest.fixture
def feu():
    """Feu valide : rouge 30 s, vert 40 s, orange 5 s, initialement rouge."""
    return TrafficLight("F1", red_duration=30, green_duration=40, orange_duration=5)


def route_avec_feu(etat):
    """Route de 3 km (60 km/h) dont le feu est dans l'état demandé."""
    r = Route("R1", 3.0, 60, "A", "B")
    r.installer_feu(TrafficLight("F", 30, 40, 5, state=etat))
    return r


# ----------------------------------------------------------------- création
def test_creation_avec_parametres_valides(feu):
    assert feu.light_id == "F1"
    assert feu.get_state() == RED
    assert (feu.red_duration, feu.green_duration, feu.orange_duration) == (30, 40, 5)
    assert feu.timer == 0


@pytest.mark.parametrize("champ", ["red_duration", "green_duration", "orange_duration"])
@pytest.mark.parametrize("valeur, erreur", [
    (0, ValueError),            # nulle
    (-5, ValueError),           # négative
    (-0.1, ValueError),         # négative décimale
    ("10", TypeError),          # mauvais type
])
def test_duree_invalide_rejetee(champ, valeur, erreur):
    durees = {"red_duration": 30, "green_duration": 40, "orange_duration": 5}
    durees[champ] = valeur
    with pytest.raises(erreur):
        TrafficLight("F", **durees)


@pytest.mark.parametrize("etat", ["BLUE", "red", "", None])
def test_etat_initial_invalide_rejete(etat):
    with pytest.raises(ValueError):
        TrafficLight("F", 30, 40, 5, state=etat)


@pytest.mark.parametrize("identifiant, erreur", [("", ValueError), (12, TypeError)])
def test_identifiant_invalide_rejete(identifiant, erreur):
    with pytest.raises(erreur):
        TrafficLight(identifiant, 30, 40, 5)


# ------------------------------------------------------------ changement d'état
@pytest.mark.parametrize("depart, attendu", [
    (RED, GREEN), (GREEN, ORANGE), (ORANGE, RED),
])
def test_change_state_suit_le_cycle(depart, attendu):
    f = TrafficLight("F", 30, 40, 5, state=depart)
    f.timer = 7
    f.change_state()
    assert f.get_state() == attendu
    assert f.timer == 0                      # le compteur est réinitialisé


def test_un_cycle_complet_revient_au_rouge(feu):
    for _ in range(3):
        feu.change_state()
    assert feu.get_state() == RED


# --------------------------------------------------- passage automatique (update)
@pytest.mark.parametrize("depart, ecoule, etat_attendu, timer_attendu", [
    (RED, 29, RED, 29),               # durée pas atteinte
    (RED, 30, GREEN, 0),              # durée exactement atteinte
    (RED, 35, GREEN, 5),              # dépassement : le reste est conservé
    (GREEN, 40, ORANGE, 0),
    (ORANGE, 5, RED, 0),
    (RED, 0, RED, 0),                 # temps nul : rien ne change
    (RED, 30 + 40, ORANGE, 0),        # traverse deux états d'un coup
    (RED, 30 + 40 + 5 + 3, RED, 3),   # cycle complet + 3 s
])
def test_update_change_automatiquement_d_etat(depart, ecoule, etat_attendu, timer_attendu):
    f = TrafficLight("F", 30, 40, 5, state=depart)
    f.update(ecoule)
    assert f.get_state() == etat_attendu
    assert f.timer == pytest.approx(timer_attendu)


def test_update_cumule_le_temps(feu):
    feu.update(10)
    feu.update(10)
    assert feu.timer == 20 and feu.get_state() == RED
    feu.update(10)
    assert feu.get_state() == GREEN


@pytest.mark.parametrize("valeur, erreur", [(-1, ValueError), ("5", TypeError), (None, TypeError)])
def test_update_temps_invalide(feu, valeur, erreur):
    with pytest.raises(erreur):
        feu.update(valeur)


# ------------------------------------------------------------------ can_pass
@pytest.mark.parametrize("etat, attendu", [(RED, False), (ORANGE, False), (GREEN, True)])
def test_can_pass_selon_l_etat(etat, attendu):
    assert TrafficLight("F", 30, 40, 5, state=etat).can_pass() is attendu


# --------------------------------------------------------------------- reset
@pytest.mark.parametrize("etat", [RED, GREEN, ORANGE])
def test_reset_revient_au_rouge_et_remet_le_compteur_a_zero(etat):
    f = TrafficLight("F", 30, 40, 5, state=etat)
    f.timer = 3.5
    f.reset()
    assert f.get_state() == RED and f.timer == 0


def test_etat_toujours_valide_apres_une_longue_simulation(feu):
    for _ in range(1000):
        feu.update(7)
        assert feu.get_state() in {RED, GREEN, ORANGE}


# ------------------------------------------------------ véhicule face à un feu
@pytest.mark.parametrize("etat", [RED, ORANGE])
def test_vehicule_s_arrete_au_feu_rouge_ou_orange(etat):
    route = route_avec_feu(etat)
    v = Vehicule("V1", route, position=2.9, vitesse=0)
    route.ajouter_vehicule(v)
    arrives = route.mettre_a_jour_vehicules(60)     # 1 km de marche possible
    assert arrives == []                            # il ne franchit pas le feu
    assert v.position == route.longueur             # arrêté à la ligne
    assert v.vitesse == 0
    assert v in route.vehicules


def test_vehicule_passe_au_feu_vert():
    route = route_avec_feu(GREEN)
    v = Vehicule("V1", route, position=2.9, vitesse=0)
    route.ajouter_vehicule(v)
    assert route.mettre_a_jour_vehicules(60) == [v]


@pytest.mark.parametrize("etat", [RED, ORANGE])
def test_vehicule_loin_du_feu_continue_d_avancer(etat):
    route = route_avec_feu(etat)
    v = Vehicule("V1", route, position=0.0, vitesse=0)
    route.ajouter_vehicule(v)
    vitesse = route.vitesse_courante                # fixée par la route avant le pas
    route.mettre_a_jour_vehicules(60)
    assert v.position == pytest.approx(vitesse * 60 / 3600)
    assert v.position < route.longueur


def test_un_vehicule_arrete_reste_arrete_tant_que_le_feu_est_rouge():
    route = route_avec_feu(RED)
    v = Vehicule("V1", route, position=3.0, vitesse=0)
    route.ajouter_vehicule(v)
    for _ in range(5):
        assert route.mettre_a_jour_vehicules(5) == []
    assert v.position == route.longueur


def test_sans_feu_le_comportement_est_inchange():
    route = Route("R1", 3.0, 60, "A", "B")
    v = Vehicule("V1", route, position=2.9, vitesse=0)
    route.ajouter_vehicule(v)
    assert route.feu is None
    assert route.mettre_a_jour_vehicules(60) == [v]


def test_installer_feu_refuse_un_objet_invalide():
    with pytest.raises(TypeError):
        Route("R1", 3.0, 60, "A", "B").installer_feu("rouge")


# --------------------------------------- scénario complet dans le réseau
def reseau_deux_routes(etat_feu=RED):
    reseau = ReseauRoutier(graine=1)
    r1, r2 = Route("R1", 3.0, 60, "A", "B"), Route("R2", 3.0, 60, "B", "C")
    r1.installer_feu(TrafficLight("F1", 30, 40, 5, state=etat_feu))
    reseau.ajouter_route(r1)
    reseau.ajouter_route(r2)
    return reseau, r1, r2


def test_scenario_vehicule_attend_le_rouge_puis_repart_au_vert():
    reseau, r1, r2 = reseau_deux_routes(RED)
    v = Vehicule("V1", r1, position=2.9, vitesse=0)
    reseau.ajouter_vehicule(v, "R1")

    for _ in range(2):                              # t = 10 s, 20 s : toujours rouge
        reseau.mettre_a_jour(10)
        assert r1.feu.get_state() == RED
        assert v.route is r1 and v.position == r1.longueur and v.vitesse == 0

    reseau.mettre_a_jour(10)                        # t = 30 s : le feu passe au vert
    assert r1.feu.get_state() == GREEN
    assert v.route is r1                            # il repart au pas suivant

    reseau.mettre_a_jour(10)
    assert v.route is r2                            # il a franchi le feu
    assert v.position == 0 or v.position < 1


def test_le_reseau_fait_evoluer_les_feux():
    reseau, r1, _ = reseau_deux_routes(RED)
    reseau.mettre_a_jour(30)
    assert r1.feu.get_state() == GREEN


def test_feu_declare_dans_la_configuration(ecrire_config):
    routes = [{"nom": "R1", "longueur": 3, "limite_vitesse": 50, "debut": "A", "fin": "B",
               "feu": {"red_duration": 20, "green_duration": 30, "orange_duration": 4}},
              {"nom": "R2", "longueur": 3, "limite_vitesse": 50, "debut": "B", "fin": "A"}]
    reseau = ReseauRoutier.depuis_config(ecrire_config(routes))
    assert reseau.routes["R1"].feu.red_duration == 20
    assert reseau.routes["R2"].feu is None


def test_feu_incomplet_dans_la_configuration(ecrire_config):
    routes = [{"nom": "R1", "longueur": 3, "limite_vitesse": 50, "debut": "A", "fin": "B",
               "feu": {"red_duration": 20}}]
    with pytest.raises(ValueError, match="feu incomplet"):
        ReseauRoutier.depuis_config(ecrire_config(routes))


def test_la_simulation_complete_fonctionne_avec_des_feux(config_path):
    from simulateur import Simulateur
    simu = Simulateur(config_path)
    for route in simu.reseau.routes.values():
        route.installer_feu(TrafficLight(f"F-{route.nom}", 30, 40, 5))
    nb = len(simu.reseau.vehicules)
    analyseur = simu.lancer_simulation(60, 60)
    assert sum(len(r.vehicules) for r in simu.reseau.routes.values()) == nb
    assert analyseur.vitesse_moyenne() >= 0


def test_repr_contient_l_identifiant_et_l_etat(feu):
    assert "F1" in repr(feu) and "RED" in repr(feu)
