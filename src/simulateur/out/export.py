"""Module ``export`` : écriture des résultats de simulation en CSV et en JSON."""
import csv
import json
import os

CHAMPS_CSV = ["tour", "temps_s", "route", "nb_vehicules", "densite", "vitesse"]


def exporter_csv(analyseur, fichier="resultats.csv"):
    """Écrit l'historique de l'analyseur dans un fichier CSV (UTF-8).

    Le fichier contient toujours l'en-tête, même si l'historique est vide.

    Args:
        analyseur (Analyseur): analyseur dont l'historique est exporté.
        fichier (str): chemin du fichier à créer ou écraser.

    Raises:
        FileNotFoundError: si le dossier du fichier n'existe pas.
    """
    with open(fichier, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=CHAMPS_CSV)
        writer.writeheader()
        writer.writerows(analyseur.historique)
    print(f"CSV enregistré : {fichier}")


def exporter_json(analyseur, fichier="resume.json"):
    """Écrit le résumé statistique de l'analyseur dans un fichier JSON (UTF-8).

    Args:
        analyseur (Analyseur): analyseur dont le résumé est exporté.
        fichier (str): chemin du fichier à créer ou écraser.

    Raises:
        FileNotFoundError: si le dossier du fichier n'existe pas.
    """
    with open(fichier, "w", encoding="utf-8") as f:
        json.dump(analyseur.resume(), f, indent=2, ensure_ascii=False)
    print(f"JSON enregistré : {fichier}")


def exporter_etat(reseau, tour, temps, dossier):
    """Écrit l'état instantané du réseau dans ``dossier/etat_tour_NNNN.json``.

    Le fichier décrit chaque route (nombre de véhicules, densité, vitesse
    praticable) et chaque véhicule (route, position, vitesse). Le dossier est
    créé s'il n'existe pas. Rien n'est affiché dans la console.

    Args:
        reseau (ReseauRoutier): réseau dont l'état est exporté.
        tour (int): numéro du tour (sert à nommer le fichier).
        temps (float): temps simulé écoulé, en secondes.
        dossier (str | os.PathLike): dossier de destination.

    Returns:
        str: chemin du fichier créé.
    """
    os.makedirs(dossier, exist_ok=True)
    etat = {
        "tour": tour,
        "temps_s": temps,
        "routes": {
            r.nom: {"nb_vehicules": len(r.vehicules),
                    "densite": round(r.densite, 3),
                    "vitesse": round(r.vitesse_courante, 2)}
            for r in reseau.routes.values()
        },
        "vehicules": [
            {"id": v.identifiant, "route": v.route.nom,
             "position_km": round(v.position, 4), "vitesse_kmh": round(v.vitesse, 2)}
            for v in reseau.vehicules
        ],
    }
    chemin = os.path.join(os.fspath(dossier), f"etat_tour_{tour:04d}.json")
    with open(chemin, "w", encoding="utf-8") as f:
        json.dump(etat, f, indent=2, ensure_ascii=False)
    return chemin
