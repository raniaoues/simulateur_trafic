"""Package ``simulateur`` : simulation du trafic de véhicules sur un réseau routier.

Organisation (layout ``src/``) :

* :mod:`simulateur.models`  - :class:`Vehicule`, :class:`Route`, :class:`ReseauRoutier` ;
* :mod:`simulateur.core`    - :class:`Simulateur` (chef d'orchestre) et :class:`Analyseur` ;
* :mod:`simulateur.out`     - affichage console / graphiques et export CSV / JSON.

Les cinq classes principales sont importables directement depuis ``simulateur``.

Exemple :
    >>> from simulateur import Simulateur, chemin_config_exemple
    >>> analyseur = Simulateur(chemin_config_exemple()).lancer_simulation(10, 60)
    >>> analyseur.vitesse_moyenne() > 0
    True
"""
from importlib import resources

from simulateur.core.analyseur import Analyseur
from simulateur.core.simulateur import Simulateur
from simulateur.models.reseau import ReseauRoutier
from simulateur.models.route import Route
from simulateur.models.vehicule import Vehicule

__version__ = "1.0.0"
__all__ = ["Vehicule", "Route", "ReseauRoutier", "Analyseur", "Simulateur",
           "chemin_config_exemple"]


def chemin_config_exemple():
    """Renvoie le chemin de la configuration d'exemple livrée avec le package.

    Le fichier ``config_reseau.json`` est une donnée du package (package-data) :
    il reste accessible une fois le package installé, sans le dossier source.

    Returns:
        str: chemin absolu de ``config_reseau.json``.
    """
    return str(resources.files("simulateur") / "data" / "config_reseau.json")
