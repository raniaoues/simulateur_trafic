"""Fonctions utilitaires de validation des paramètres (usage interne au package).

Convention appliquée partout dans le package :

* mauvais **type** (texte, ``None``, booléen...) -> ``TypeError`` ;
* bon type mais **valeur** hors des bornes autorisées (négative, nulle,
  infinie, NaN...) -> ``ValueError``.
"""
import math

from simulateur.exceptions import DonneesInvalidesError


def verifier_nombre(valeur, nom, *, strictement_positif=False):
    """Vérifie qu'une valeur est un nombre réel fini et positif ou nul.

    Args:
        valeur: valeur à contrôler.
        nom (str): nom du paramètre, utilisé dans le message d'erreur.
        strictement_positif (bool): si ``True``, la valeur nulle est refusée.

    Returns:
        float | int: la valeur contrôlée, inchangée.

    Raises:
        TypeError: si ``valeur`` n'est ni un ``int`` ni un ``float``
            (les booléens sont refusés).
        ValueError: si ``valeur`` est NaN, infinie, négative, ou nulle alors
            que ``strictement_positif`` vaut ``True``.
    """
    if isinstance(valeur, bool) or not isinstance(valeur, (int, float)):
        raise TypeError(f"{nom} doit être un nombre, reçu {type(valeur).__name__}")
    if not math.isfinite(valeur):
        raise DonneesInvalidesError(f"{nom} doit être un nombre fini, reçu {valeur}")
    if strictement_positif and valeur <= 0:
        raise DonneesInvalidesError(f"{nom} doit être strictement positif, reçu {valeur}")
    if valeur < 0:
        raise DonneesInvalidesError(f"{nom} ne peut pas être négatif, reçu {valeur}")
    return valeur


def verifier_entier(valeur, nom, minimum=0):
    """Vérifie qu'une valeur est un entier supérieur ou égal à ``minimum``.

    Args:
        valeur: valeur à contrôler.
        nom (str): nom du paramètre, utilisé dans le message d'erreur.
        minimum (int): borne inférieure incluse (0 par défaut).

    Returns:
        int: la valeur contrôlée, inchangée.

    Raises:
        TypeError: si ``valeur`` n'est pas un ``int`` (booléens refusés).
        ValueError: si ``valeur`` est inférieure à ``minimum``.
    """
    if isinstance(valeur, bool) or not isinstance(valeur, int):
        raise TypeError(f"{nom} doit être un entier, reçu {type(valeur).__name__}")
    if valeur < minimum:
        raise DonneesInvalidesError(f"{nom} doit être >= {minimum}, reçu {valeur}")
    return valeur


def verifier_texte(valeur, nom):
    """Vérifie qu'une valeur est une chaîne non vide (espaces exclus).

    Args:
        valeur: valeur à contrôler.
        nom (str): nom du paramètre, utilisé dans le message d'erreur.

    Returns:
        str: la valeur contrôlée, inchangée.

    Raises:
        TypeError: si ``valeur`` n'est pas une chaîne.
        ValueError: si la chaîne est vide ou composée uniquement d'espaces.
    """
    if not isinstance(valeur, str):
        raise TypeError(f"{nom} doit être une chaîne, reçu {type(valeur).__name__}")
    if not valeur.strip():
        raise DonneesInvalidesError(f"{nom} ne peut pas être vide")
    return valeur
