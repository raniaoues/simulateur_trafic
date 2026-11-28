"""Tests unitaires du module ``simulateur.core.simulateur``."""
import pytest

from simulateur import Analyseur, Simulateur

CONFIG_SANS_ISSUE = [
    {"nom": "R1", "longueur": 1.0, "limite_vitesse": 60, "debut": "A", "fin": "B"},
]


def total_sur_routes(simu):
    return sum(len(r.vehicules) for r in simu.reseau.routes.values())


# ---------------------------------------------------------------- cas nominaux
def test_simulation_valide_retourne_un_analyseur(config_path):
    an = Simulateur(config_path).lancer_simulation(n_tours=10, delta_t=60)
    assert isinstance(an, Analyseur)
    assert an.vitesse_moyenne() > 0


def test_historique_a_une_ligne_par_tour_et_par_route(config_path):
    simu = Simulateur(config_path)
    an = simu.lancer_simulation(10, 60)
    assert len(an.historique) == 10 * len(simu.reseau.routes)


def test_le_temps_simule_vaut_tours_fois_delta_t(config_path):
    an = Simulateur(config_path).lancer_simulation(7, 30)
    assert max(l["temps_s"] for l in an.historique) == 7 * 30
    assert max(l["tour"] for l in an.historique) == 7


def test_aucun_vehicule_perdu_pendant_la_simulation(config_path):
    simu = Simulateur(config_path)
    n = len(simu.reseau.vehicules)
    simu.lancer_simulation(30, 60)
    assert total_sur_routes(simu) == n


def test_affichage_periodique(config_path, capsys):
    Simulateur(config_path).lancer_simulation(10, 60, afficher_toutes=5)
    sortie = capsys.readouterr().out
    assert sortie.count("Tour") == 2


def test_aucun_affichage_par_defaut(config_path, capsys):
    Simulateur(config_path).lancer_simulation(10, 60)
    assert capsys.readouterr().out == ""


# ----------------------------------------------------------------- cas limites
def test_un_seul_tour(config_path):
    simu = Simulateur(config_path)
    an = simu.lancer_simulation(1, 60)
    assert len(an.historique) == len(simu.reseau.routes)


def test_tres_grand_pas_de_temps_reste_coherent(config_path):
    simu = Simulateur(config_path)
    n = len(simu.reseau.vehicules)
    simu.lancer_simulation(5, 36000)
    assert total_sur_routes(simu) == n
    for v in simu.reseau.vehicules:
        assert 0 <= v.position <= v.route.longueur


def test_tres_petit_pas_de_temps(config_path):
    an = Simulateur(config_path).lancer_simulation(3, 0.001)
    assert len(an.historique) > 0


def test_delta_t_flottant_accepte(config_path):
    Simulateur(config_path).lancer_simulation(2, 0.5)


def test_appels_successifs_continuent_la_simulation(config_path):
    simu = Simulateur(config_path)
    simu.lancer_simulation(5, 60)
    an = simu.lancer_simulation(5, 60)
    assert max(l["tour"] for l in an.historique) == 10
    assert max(l["temps_s"] for l in an.historique) == 600
    assert len(an.historique) == 10 * len(simu.reseau.routes)


def test_reseau_sans_issue_conserve_les_vehicules(ecrire_config):
    chemin = ecrire_config(CONFIG_SANS_ISSUE, nombre=3, graine=5)
    simu = Simulateur(chemin)
    simu.lancer_simulation(50, 600)             # tous les véhicules atteignent B
    assert total_sur_routes(simu) == 3
    for v in simu.reseau.vehicules:
        assert v.position <= v.route.longueur


# --------------------------------------------------------------- cas invalides
@pytest.mark.parametrize("n_tours", [0, -1, -100])
def test_nombre_de_tours_non_positif_refuse(config_path, n_tours):
    with pytest.raises(ValueError):
        Simulateur(config_path).lancer_simulation(n_tours, 60)


@pytest.mark.parametrize("n_tours", [2.5, "10", None])
def test_nombre_de_tours_non_entier_refuse(config_path, n_tours):
    with pytest.raises(TypeError):
        Simulateur(config_path).lancer_simulation(n_tours, 60)


@pytest.mark.parametrize("delta_t", [0, -1, -60])
def test_delta_t_non_positif_refuse(config_path, delta_t):
    with pytest.raises(ValueError):
        Simulateur(config_path).lancer_simulation(5, delta_t)


@pytest.mark.parametrize("delta_t", ["60", None])
def test_delta_t_non_numerique_refuse(config_path, delta_t):
    with pytest.raises(TypeError):
        Simulateur(config_path).lancer_simulation(5, delta_t)


def test_afficher_toutes_negatif_refuse(config_path):
    with pytest.raises(ValueError):
        Simulateur(config_path).lancer_simulation(5, 60, afficher_toutes=-1)


def test_parametres_invalides_ne_modifient_pas_l_etat(config_path):
    simu = Simulateur(config_path)
    avant = [(v.route.nom, v.position) for v in simu.reseau.vehicules]
    with pytest.raises(ValueError):
        simu.lancer_simulation(5, -60)
    assert [(v.route.nom, v.position) for v in simu.reseau.vehicules] == avant
    assert simu.analyseur.historique == []


def test_fichier_de_configuration_inexistant():
    with pytest.raises(FileNotFoundError):
        Simulateur("introuvable.json")


# ---------------------------------------------- règles de déplacement des véhicules
def test_deplacement_vitesse_fois_temps(config_path):
    """Un véhicule qui reste sur sa route avance de vitesse_route * delta_t."""
    simu = Simulateur(config_path)
    delta_t = 30
    avant = {v.identifiant: (v.route, v.position, v.route.vitesse_courante)
             for v in simu.reseau.vehicules}
    simu.lancer_simulation(1, delta_t)
    for v in simu.reseau.vehicules:
        route0, pos0, vitesse0 = avant[v.identifiant]
        if v.route is route0:
            assert v.position == pytest.approx(pos0 + vitesse0 * delta_t / 3600)
        else:                                       # a changé de route -> repart de 0
            assert v.position == 0
            assert v.historique[-1][0] == route0.nom


def test_un_vehicule_ne_recule_jamais_sur_sa_route(config_path):
    simu = Simulateur(config_path)
    for _ in range(30):
        avant = {v.identifiant: (v.route, v.position) for v in simu.reseau.vehicules}
        simu.lancer_simulation(1, 60)
        for v in simu.reseau.vehicules:
            route0, pos0 = avant[v.identifiant]
            if v.route is route0:
                assert v.position >= pos0


def test_la_simulation_est_reproductible(config_path):
    a = Simulateur(config_path).lancer_simulation(20, 60).historique
    b = Simulateur(config_path).lancer_simulation(20, 60).historique
    assert a == b


# ------------------------------------------ contraintes du réseau routier
def test_positions_et_vitesses_respectent_les_limites_du_reseau(config_path):
    simu = Simulateur(config_path)
    for _ in range(40):
        simu.lancer_simulation(1, 60)
        for v in simu.reseau.vehicules:
            assert 0 <= v.position <= v.route.longueur
            assert 0 <= v.vitesse <= v.route.limite_vitesse
            assert v in v.route.vehicules


def test_trajets_consecutifs_sont_connectes_par_une_intersection(config_path):
    simu = Simulateur(config_path)
    simu.lancer_simulation(60, 60)
    routes = simu.reseau.routes
    for v in simu.reseau.vehicules:
        parcours = [n for n, _ in v.historique] + [v.route.nom]
        for a, b in zip(parcours, parcours[1:]):
            assert routes[a].fin == routes[b].debut


def test_vitesses_enregistrees_respectent_les_limites(config_path):
    simu = Simulateur(config_path)
    an = simu.lancer_simulation(30, 60)
    for ligne in an.historique:
        route = simu.reseau.routes[ligne["route"]]
        assert 0.1 * route.limite_vitesse - 0.01 <= ligne["vitesse"] <= route.limite_vitesse


def test_nombre_de_vehicules_enregistres_egale_nombre_total(config_path):
    simu = Simulateur(config_path)
    an = simu.lancer_simulation(15, 60)
    n = len(simu.reseau.vehicules)
    for tour in range(1, 16):
        assert sum(l["nb_vehicules"] for l in an.historique if l["tour"] == tour) == n
