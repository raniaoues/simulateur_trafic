"""Module ``affichage`` : rapport en console et graphiques des résultats."""
import matplotlib
matplotlib.use("Agg")  # backend sans fenêtre : les graphiques sont enregistrés en fichier
import matplotlib.pyplot as plt

from simulateur.exceptions import DonneesInvalidesError


def afficher_console(analyseur):
    """Affiche un rapport textuel : indicateurs globaux et vitesse par route.

    Un analyseur vide produit un rapport sans ligne par route (aucune erreur).

    Args:
        analyseur (Analyseur): analyseur à présenter.
    """
    print("\n=== RAPPORT DE SIMULATION ===")
    resume = analyseur.resume()
    print(f"Vitesse moyenne      : {resume['vitesse_moyenne_kmh']} km/h")
    print(f"Temps moyen / route  : {resume['temps_parcours_moyen_s']} s")
    print(f"Zones de congestion  : {resume['zones_congestion'] or 'aucune'}")
    print("\nVitesse moyenne par route :")
    routes = analyseur.reseau.routes if analyseur.reseau is not None else {}
    for nom in routes:
        print(f"  {nom} : {analyseur.vitesse_moyenne(nom):.1f} km/h")


def tracer_graphiques(analyseur, fichier="resultats.png"):
    """Trace la vitesse et l'occupation de chaque route au cours du temps.

    Produit une image à deux graphiques superposés (vitesse en km/h, nombre de
    véhicules) enregistrée dans ``fichier``.

    Args:
        analyseur (Analyseur): analyseur contenant l'historique à tracer.
        fichier (str): chemin de l'image à créer (PNG par défaut).

    Raises:
        ValueError: si l'analyseur ne contient aucune donnée.
    """
    if analyseur.reseau is None or not analyseur.historique:
        raise DonneesInvalidesError("aucune donnée à tracer : lancez d'abord une simulation")
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(9, 7), sharex=True)
    for nom in analyseur.reseau.routes:
        lignes = [l for l in analyseur.historique if l["route"] == nom]
        minutes = [l["temps_s"] / 60 for l in lignes]
        ax1.plot(minutes, [l["vitesse"] for l in lignes], label=nom)
        ax2.plot(minutes, [l["nb_vehicules"] for l in lignes], label=nom)
    ax1.set_ylabel("Vitesse (km/h)")
    ax1.set_title("Vitesse par route")
    ax1.legend(ncol=3)
    ax2.set_ylabel("Nb de véhicules")
    ax2.set_xlabel("Temps (min)")
    ax2.set_title("Occupation par route")
    fig.tight_layout()
    fig.savefig(fichier)
    plt.close(fig)
    print(f"Graphique enregistré : {fichier}")
