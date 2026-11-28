"""Tests unitaires du module ``simulateur.models.reseau``."""
import json

import pytest

from simulateur.models.reseau import ReseauRoutier
from simulateur.models.route import Route
from simulateur.models.vehicule import Vehicule

ROUTE_A_B = {"nom": "R1", "longueur": 1, "limite_vitesse": 60, "debut": "A", "fin": "B"}


def placer(reseau, nom_route, position, identifiant=1):
    """Place manuellement un véhicule sur une route du réseau."""
    route = reseau.routes[nom_route]
    v = Vehicule(identifiant, route, position=position)
    route.ajouter_vehicule(v)
    reseau.vehicules.append(v)
    return v


# ---------------------------------------------------------------- cas nominaux
def test_ajouter_route_enregistre_route_et_intersections(reseau_lineaire):
    assert set(reseau_lineaire.routes) == {"R1", "R2"}
    assert [r.nom for r in reseau_lineaire.intersections["A"]] == ["R1"]
    assert [r.nom for r in reseau_lineaire.intersections["B"]] == ["R2"]
    assert reseau_lineaire.intersections["C"] == []      # cul-de-sac


def test_generer_vehicules_cree_le_bon_nombre(reseau_lineaire):
    reseau_lineaire.generer_vehicules(10)
    assert len(reseau_lineaire.vehicules) == 10
    assert sum(len(r.vehicules) for r in reseau_lineaire.routes.values()) == 10


def test_vehicules_generes_ont_des_positions_valides(reseau_lineaire):
    reseau_lineaire.generer_vehicules(25)
    for v in reseau_lineaire.vehicules:
        assert 0 <= v.position <= v.route.longueur
        assert v in v.route.vehicules


def test_depuis_config_charge_routes_et_vehicules(config_path):
    reseau = ReseauRoutier.depuis_config(config_path)
    assert len(reseau.routes) == 6
    assert len(reseau.vehicules) == 60


def test_vehicule_change_de_route_a_l_intersection(reseau_lineaire):
    v = placer(reseau_lineaire, "R1", 0.95)
    reseau_lineaire.mettre_a_jour(60)
    r1, r2 = reseau_lineaire.routes["R1"], reseau_lineaire.routes["R2"]
    assert v.route is r2 and v in r2.vehicules and v not in r1.vehicules
    assert v.position == 0
    assert [nom for nom, _ in v.historique] == ["R1"]


# ----------------------------------------------------------------- cas limites
def test_generer_zero_vehicule(reseau_lineaire):
    reseau_lineaire.generer_vehicules(0)
    assert reseau_lineaire.vehicules == []


def test_generer_un_seul_vehicule(reseau_lineaire):
    reseau_lineaire.generer_vehicules(1)
    assert len(reseau_lineaire.vehicules) == 1


def test_identifiants_uniques_apres_deux_generations(reseau_lineaire):
    reseau_lineaire.generer_vehicules(3)
    reseau_lineaire.generer_vehicules(3)
    ids = [v.identifiant for v in reseau_lineaire.vehicules]
    assert len(ids) == len(set(ids)) == 6


def test_meme_graine_meme_reseau(config_path):
    a = ReseauRoutier.depuis_config(config_path)
    b = ReseauRoutier.depuis_config(config_path)
    assert [(v.route.nom, v.position) for v in a.vehicules] == \
           [(v.route.nom, v.position) for v in b.vehicules]


def test_mise_a_jour_sans_vehicule(reseau_lineaire):
    reseau_lineaire.mettre_a_jour(60)          # ne doit pas lever d'exception
    assert reseau_lineaire.vehicules == []


def test_vehicule_arrive_en_cul_de_sac_n_est_pas_perdu(reseau_lineaire):
    v = placer(reseau_lineaire, "R2", 0.95)    # R2 mène à C, sans issue
    reseau_lineaire.mettre_a_jour(60)
    total = sum(len(r.vehicules) for r in reseau_lineaire.routes.values())
    assert total == len(reseau_lineaire.vehicules) == 1
    assert v in v.route.vehicules
    assert 0 <= v.position <= v.route.longueur


# --------------------------------------------------------------- cas invalides
def test_route_en_double_refusee(reseau_lineaire):
    with pytest.raises(ValueError):
        reseau_lineaire.ajouter_route(Route("R1", 2, 50, "X", "Y"))
    assert reseau_lineaire.routes["R1"].longueur == 1     # route d'origine intacte


def test_ajouter_un_objet_qui_n_est_pas_une_route(reseau_lineaire):
    with pytest.raises(TypeError):
        reseau_lineaire.ajouter_route("R9")


def test_generer_nombre_negatif_refuse(reseau_lineaire):
    with pytest.raises(ValueError):
        reseau_lineaire.generer_vehicules(-1)


@pytest.mark.parametrize("nombre", [2.5, "10", None])
def test_generer_nombre_non_entier_refuse(reseau_lineaire, nombre):
    with pytest.raises(TypeError):
        reseau_lineaire.generer_vehicules(nombre)


def test_generer_sans_route_refuse():
    with pytest.raises(ValueError):
        ReseauRoutier(graine=1).generer_vehicules(5)


def test_config_inexistante():
    with pytest.raises(FileNotFoundError):
        ReseauRoutier.depuis_config("n_existe_pas.json")


def test_config_json_invalide(tmp_path):
    f = tmp_path / "mauvais.json"
    f.write_text("{ pas du json", encoding="utf-8")
    with pytest.raises(ValueError):
        ReseauRoutier.depuis_config(str(f))


def test_config_sans_section_routes(tmp_path):
    f = tmp_path / "c.json"
    f.write_text(json.dumps({"vehicules": {"nombre": 1}}), encoding="utf-8")
    with pytest.raises(ValueError):
        ReseauRoutier.depuis_config(str(f))


def test_config_route_incomplete(ecrire_config):
    chemin = ecrire_config([{"nom": "R1", "longueur": 1}], nombre=0)
    with pytest.raises(ValueError):
        ReseauRoutier.depuis_config(chemin)


def test_config_nombre_de_vehicules_negatif(ecrire_config):
    with pytest.raises(ValueError):
        ReseauRoutier.depuis_config(ecrire_config([ROUTE_A_B], nombre=-3))


def test_config_route_avec_longueur_nulle(ecrire_config):
    route = dict(ROUTE_A_B, longueur=0)
    with pytest.raises(ValueError):
        ReseauRoutier.depuis_config(ecrire_config([route]))


def test_mettre_a_jour_delta_t_negatif(reseau_lineaire):
    with pytest.raises(ValueError):
        reseau_lineaire.mettre_a_jour(-1)


# ------------------------------------------------------------------ cohérence
def test_les_vehicules_sont_conserves_a_chaque_pas(config_path):
    reseau = ReseauRoutier.depuis_config(config_path)
    for _ in range(40):
        reseau.mettre_a_jour(60)
        sur_routes = [v for r in reseau.routes.values() for v in r.vehicules]
        assert len(sur_routes) == len(reseau.vehicules)
        assert {id(v) for v in sur_routes} == {id(v) for v in reseau.vehicules}


def test_un_vehicule_n_est_que_sur_une_seule_route(config_path):
    reseau = ReseauRoutier.depuis_config(config_path)
    for _ in range(25):
        reseau.mettre_a_jour(120)
        for v in reseau.vehicules:
            presences = sum(v in r.vehicules for r in reseau.routes.values())
            assert presences == 1


def test_le_vehicule_prend_une_route_partant_de_l_intersection_d_arrivee(config_path):
    reseau = ReseauRoutier.depuis_config(config_path)
    for _ in range(40):
        reseau.mettre_a_jour(120)
    for v in reseau.vehicules:
        noms = [n for n, _ in v.historique] + [v.route.nom]
        for a, b in zip(noms, noms[1:]):
            assert reseau.routes[a].fin == reseau.routes[b].debut


def test_config_route_vers_intersection_non_declaree(tmp_path):
    cfg = {"intersections": ["A"], "routes": [ROUTE_A_B], "vehicules": {"nombre": 0}}
    f = tmp_path / "c.json"
    f.write_text(json.dumps(cfg), encoding="utf-8")
    with pytest.raises(ValueError):
        ReseauRoutier.depuis_config(str(f))


def test_vitesse_du_vehicule_adaptee_a_la_nouvelle_route():
    reseau = ReseauRoutier(graine=1)
    reseau.ajouter_route(Route("RAPIDE", 1, 100, "A", "B"))
    reseau.ajouter_route(Route("LENTE", 1, 30, "B", "C"))
    v = placer(reseau, "RAPIDE", 0.95)
    reseau.mettre_a_jour(60)
    assert v.route.nom == "LENTE"
    assert v.vitesse <= v.route.limite_vitesse
