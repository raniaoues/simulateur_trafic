"""TP3 : fixtures, tests paramétrés et gestion des exceptions personnalisées."""
import pytest

from simulateur import Analyseur, ReseauRoutier, Route, Simulateur, Vehicule
from simulateur.exceptions import (ConfigurationError, DonneesInvalidesError,
                                   FichierConfigIntrouvableError,
                                   RouteDejaExistanteError, RouteInconnueError,
                                   SimulateurError, VehiculeDejaPresentError)


# ------------------------------------------------- fixtures (route, vehicule)
def test_fixture_route_est_une_route_valide(route):
    assert route.longueur == 10 and route.limite_vitesse == 60
    assert route.vehicules == []


def test_fixture_vehicule_est_pose_sur_la_route_de_la_fixture(vehicule, route):
    assert vehicule.route is route
    assert vehicule.position == 2.5 and vehicule.vitesse == 40


def test_avancer_avec_les_fixtures(vehicule):
    arrive = vehicule.avancer(3600)            # 40 km/h pendant 1 h = 40 km
    assert arrive is True
    assert vehicule.position == pytest.approx(42.5)


# ------------------------------------------- test paramétré : validation vitesse
@pytest.mark.parametrize("vitesse, attendu", [
    (50, 50),                        # cas normal (entier)
    (90.5, 90.5),                    # cas normal (flottant)
    (0, 0),                          # cas limite : à l'arrêt
    (-1, ValueError),                # invalide : négative
    ("rapide", TypeError),           # invalide : mauvais type
    (float("nan"), ValueError),      # particulier : NaN
    (float("inf"), ValueError),      # particulier : infinie
    (True, TypeError),               # particulier : un booléen n'est pas une vitesse
])
def test_validation_de_la_vitesse_d_un_vehicule(route, vitesse, attendu):
    if isinstance(attendu, type) and issubclass(attendu, Exception):
        with pytest.raises(attendu):
            Vehicule("V", route, vitesse=vitesse)
    else:
        assert Vehicule("V", route, vitesse=vitesse).vitesse == attendu


@pytest.mark.parametrize("longueur, limite, erreur", [
    (5, 50, None),                   # normal
    (0.001, 130, None),              # limite : très courte route
    (0, 50, ValueError),             # longueur nulle
    (-3, 50, ValueError),            # longueur négative
    (5, 0, ValueError),              # limite nulle
    ("5", 50, TypeError),            # type invalide
])
def test_creation_d_une_route(longueur, limite, erreur):
    if erreur is None:
        r = Route("R", longueur, limite, "A", "B")
        assert r.longueur == longueur and r.limite_vitesse == limite
    else:
        with pytest.raises(erreur):
            Route("R", longueur, limite, "A", "B")


# ------------------------------------------------ exceptions personnalisées
@pytest.mark.parametrize("classe, parent", [
    (DonneesInvalidesError, ValueError),
    (ConfigurationError, ValueError),
    (RouteDejaExistanteError, ValueError),
    (RouteInconnueError, ValueError),
    (VehiculeDejaPresentError, ValueError),
    (FichierConfigIntrouvableError, FileNotFoundError),
])
def test_hierarchie_des_exceptions(classe, parent):
    assert issubclass(classe, SimulateurError)
    assert issubclass(classe, parent)


def test_fichier_de_configuration_manquant(tmp_path):
    with pytest.raises(FileNotFoundError, match="introuvable") as info:
        Simulateur(str(tmp_path / "absent.json"))
    assert isinstance(info.value, FichierConfigIntrouvableError)


def test_json_invalide_leve_configuration_error(tmp_path):
    f = tmp_path / "mauvais.json"
    f.write_text("{ pas du json", encoding="utf-8")
    with pytest.raises(ConfigurationError, match="JSON invalide"):
        ReseauRoutier.depuis_config(str(f))


def test_ajout_sur_route_inexistante(route, vehicule):
    reseau = ReseauRoutier()
    reseau.ajouter_route(route)
    with pytest.raises(RouteInconnueError, match="Z9"):
        reseau.ajouter_vehicule(vehicule, "Z9")
    assert reseau.vehicules == [] and route.vehicules == []


def test_ajout_sur_route_existante(route, vehicule):
    reseau = ReseauRoutier()
    reseau.ajouter_route(route)
    reseau.ajouter_vehicule(vehicule, "T")
    assert reseau.vehicules == [vehicule] and route.vehicules == [vehicule]


def test_vehicule_deja_present(route, vehicule):
    route.ajouter_vehicule(vehicule)
    with pytest.raises(VehiculeDejaPresentError):
        route.ajouter_vehicule(vehicule)


def test_route_deja_existante(route):
    reseau = ReseauRoutier()
    reseau.ajouter_route(route)
    with pytest.raises(RouteDejaExistanteError):
        reseau.ajouter_route(Route("T", 1, 50, "A", "B"))


def test_toute_erreur_du_simulateur_est_interceptable_d_un_seul_except(tmp_path):
    with pytest.raises(SimulateurError):
        Simulateur(str(tmp_path / "absent.json"))
    with pytest.raises(SimulateurError):
        Route("R", 0, 50, "A", "B")


def test_vitesse_moyenne_sans_donnees_ne_divise_pas_par_zero():
    an = Analyseur()
    assert an.vitesse_moyenne() == 0.0          # pas de ZeroDivisionError
    assert an.temps_parcours_moyen() == 0.0
    assert an.zones_congestion() == {}


def test_nombre_de_tours_invalide(config_path):
    simu = Simulateur(config_path)
    with pytest.raises(ValueError):
        simu.lancer_simulation(0, 60)
    with pytest.raises(ValueError):
        simu.lancer_simulation(5, 0)


# ---------------------------------------- cas limites complémentaires (couverture)
def test_nom_de_route_de_mauvais_type():
    with pytest.raises(TypeError):
        Route(123, 5, 50, "A", "B")


def test_vehicule_sans_route():
    with pytest.raises(DonneesInvalidesError):
        Vehicule("V", None)


def test_route_ajoutee_apres_l_enregistrement_est_ignoree_par_la_congestion(reseau_lineaire):
    an = Analyseur()
    an.enregistrer(1, 60, reseau_lineaire)
    reseau_lineaire.ajouter_route(Route("R9", 1, 50, "C", "D"))   # sans historique
    assert an.zones_congestion(seuil_densite=1) == {}


@pytest.mark.parametrize("routes, extra", [
    ([{"nom": "R1"}], {}),                                                    # clés manquantes
    ([{"nom": "R1", "longueur": 1, "limite_vitesse": 50, "debut": "A", "fin": "Z"}],
     {"intersections": ["A", "B"]}),                                          # intersection non déclarée
])
def test_configuration_incoherente(ecrire_config, routes, extra):
    with pytest.raises(ConfigurationError):
        ReseauRoutier.depuis_config(ecrire_config(routes, **extra))


def test_vehicule_deja_connu_du_reseau_n_est_pas_enregistre_deux_fois(reseau_lineaire, vehicule):
    reseau_lineaire.vehicules.append(vehicule)
    reseau_lineaire.ajouter_vehicule(vehicule, "R1")
    assert reseau_lineaire.vehicules.count(vehicule) == 1


def test_configuration_sans_section_vehicules(tmp_path):
    f = tmp_path / "cfg.json"
    f.write_text('{"routes": []}', encoding="utf-8")
    with pytest.raises(ConfigurationError, match="vehicules"):
        ReseauRoutier.depuis_config(str(f))
