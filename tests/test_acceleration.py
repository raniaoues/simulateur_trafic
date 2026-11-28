"""Tests du noyau numérique ``simulateur._acceleration`` (Python pur et Numba)."""
import pytest

from simulateur._acceleration import deplacer_flotte, deplacer_python, numba_disponible

np = pytest.importorskip("numpy")


def donnees():
    return np.array([0.0, 1.0, 9.9]), np.array([60.0, 60.0, 60.0])


def test_deplacer_python_avance_et_compte_les_arrivees():
    pos, vit = donnees()
    arrives = deplacer_python(pos, vit, 10.0, 60)      # +1 km chacun
    assert list(pos) == [1.0, 2.0, 10.9]
    assert arrives == 1


def test_deplacer_python_accepte_des_listes():
    pos = [0.0, 5.0]
    assert deplacer_python(pos, [60.0, 60.0], 5.5, 60) == 1
    assert pos == [1.0, 6.0]


@pytest.mark.parametrize("moteur", ["auto", "python"])
def test_deplacer_flotte_moteurs_disponibles(moteur):
    pos, vit = donnees()
    assert deplacer_flotte(pos, vit, 10.0, 60, moteur=moteur) == 1


def test_moteur_inconnu():
    pos, vit = donnees()
    with pytest.raises(ValueError, match="moteur inconnu"):
        deplacer_flotte(pos, vit, 10.0, 60, moteur="gpu")


def test_numba_donne_exactement_le_meme_resultat_que_python():
    pytest.importorskip("numba")
    assert numba_disponible()
    rng = np.random.default_rng(0)
    p1, v = rng.uniform(0, 5, 1000), rng.uniform(10, 90, 1000)
    p2 = p1.copy()
    a1 = deplacer_python(p1, v, 5.0, 60)
    a2 = deplacer_flotte(p2, v, 5.0, 60, moteur="numba")
    assert a1 == a2
    assert np.array_equal(p1, p2)


def test_sans_numba_le_moteur_auto_retombe_sur_python(monkeypatch):
    import sys
    monkeypatch.setitem(sys.modules, "numba", None)     # simule « numba non installé »
    assert numba_disponible() is False
    pos, vit = donnees()
    assert deplacer_flotte(pos, vit, 10.0, 60, moteur="auto") == 1
