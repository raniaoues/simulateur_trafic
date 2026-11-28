"""Profilage cProfile du simulateur sur un scénario volontairement lourd.

Usage (depuis la racine du projet) ::

    python perf/profilage.py                 # affiche le top 12
    python perf/profilage.py --out docs/profil.prof   # + sauvegarde (snakeviz)
"""
import argparse
import cProfile
import io
import json
import pstats
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from simulateur import Simulateur  # noqa: E402


def config_lourde(nb_vehicules=3000, graine=42):
    """Écrit une config (réseau d'exemple + beaucoup de véhicules) et renvoie son chemin."""
    base = json.loads((Path(__file__).resolve().parent.parent / "data"
                       / "config_reseau.json").read_text(encoding="utf-8"))
    base["vehicules"] = {"nombre": nb_vehicules, "graine": graine}
    chemin = Path(tempfile.mkdtemp()) / "config_lourde.json"
    chemin.write_text(json.dumps(base), encoding="utf-8")
    return str(chemin)


def scenario(n_tours=300, delta_t=60):
    """Simulation + indicateurs : le code réellement exercé par un utilisateur."""
    simu = Simulateur(config_lourde())
    an = simu.lancer_simulation(n_tours, delta_t)
    an.resume()
    for nom in simu.reseau.routes:
        an.vitesse_moyenne(nom)
    return an


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", help="fichier .prof à écrire")
    ap.add_argument("--top", type=int, default=12)
    args = ap.parse_args()
    pr = cProfile.Profile()
    pr.enable()
    scenario()
    pr.disable()
    if args.out:
        pr.dump_stats(args.out)
    s = io.StringIO()
    pstats.Stats(pr, stream=s).sort_stats("tottime").print_stats(args.top)
    print(s.getvalue())
