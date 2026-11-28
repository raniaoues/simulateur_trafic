"""Module ``exceptions`` : exceptions personnalisées du package ``simulateur``.

Toutes héritent de :class:`SimulateurError`, ce qui permet à l'utilisateur du
package d'intercepter toute erreur du simulateur en un seul ``except``. Elles
héritent **aussi** d'une exception standard (``ValueError`` ou
``FileNotFoundError``) : le code qui attendait ces exceptions standard continue
donc de fonctionner.

Hiérarchie ::

    SimulateurError
    ├── DonneesInvalidesError (ValueError)
    │   ├── ConfigurationError            configuration JSON invalide
    │   ├── RouteDejaExistanteError       nom de route déjà utilisé
    │   ├── RouteInconnueError            route absente du réseau
    │   └── VehiculeDejaPresentError      véhicule déjà sur la route
    └── FichierConfigIntrouvableError (FileNotFoundError)
"""


class SimulateurError(Exception):
    """Classe de base de toutes les erreurs du simulateur."""


class DonneesInvalidesError(SimulateurError, ValueError):
    """Une donnée a le bon type mais une valeur inacceptable (hors bornes, vide...)."""


class ConfigurationError(DonneesInvalidesError):
    """Le fichier de configuration du réseau est mal formé ou incomplet."""


class RouteDejaExistanteError(DonneesInvalidesError):
    """Une route portant ce nom est déjà enregistrée dans le réseau."""


class RouteInconnueError(DonneesInvalidesError):
    """La route demandée n'existe pas dans le réseau."""


class VehiculeDejaPresentError(DonneesInvalidesError):
    """Le véhicule est déjà présent sur la route."""


class FichierConfigIntrouvableError(SimulateurError, FileNotFoundError):
    """Le fichier de configuration du réseau est introuvable."""
