"""Compare le noyau de déplacement en Python pur, Cython et Numba.

Prérequis : ``pip install numpy numba cython`` puis, dans
``perf/cython_kernels/`` :  ``python setup.py build_ext --inplace``.

Usage (depuis la racine) :  python perf/benchmark_kernels.py
"""
import sys
import time
from pathlib import Path

import numpy as np

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent / "cython_kernels"))

from simulateur._acceleration import deplacer_flotte, deplacer_python  # noqa: E402

N, PAS, DELTA_T, LONGUEUR = 200_000, 20, 60.0, 1e9


def jeu_de_donnees():
    rng = np.random.default_rng(42)
    return rng.uniform(0, 5, N), rng.uniform(10, 90, N)


def mesurer(fonction, repetitions=3):
    """Meilleur temps (s) de PAS pas de simulation ; renvoie (temps, positions finales)."""
    meilleur, final = float("inf"), None
    for _ in range(repetitions):
        pos, vit = jeu_de_donnees()
        t0 = time.perf_counter()
        for _ in range(PAS):
            fonction(pos, vit)
        meilleur = min(meilleur, time.perf_counter() - t0)
        final = pos
    return meilleur, final


if __name__ == "__main__":
    candidats = {"Python pur": lambda p, v: deplacer_python(p, v, LONGUEUR, DELTA_T)}
    try:
        from kernels_cy import deplacer_cython
        candidats["Cython"] = lambda p, v: deplacer_cython(p, v, LONGUEUR, DELTA_T)
    except ImportError:
        print("(Cython non compilé : voir perf/cython_kernels/setup.py)")
    try:
        import numba  # noqa: F401
        pos, vit = jeu_de_donnees()
        deplacer_flotte(pos, vit, LONGUEUR, DELTA_T, "numba")   # compilation JIT hors mesure
        candidats["Numba"] = lambda p, v: deplacer_flotte(p, v, LONGUEUR, DELTA_T, "numba")
    except ImportError:
        print("(Numba non installé)")

    print(f"{N:,} véhicules x {PAS} pas\n")
    base, ref = mesurer(candidats["Python pur"])
    print(f"{'moteur':<12}{'temps (s)':>12}{'accélération':>15}{'identique':>12}")
    for nom, f in candidats.items():
        t, fin = mesurer(f)
        print(f"{nom:<12}{t:>12.4f}{base / t:>14.1f}x{str(np.array_equal(ref, fin)):>12}")
