"""Module ``reseau`` : réseau routier (routes, intersections et véhicules)."""
import json
import random

from simulateur._validation import verifier_entier, verifier_nombre
from simulateur.exceptions import (
    ConfigurationError, DonneesInvalidesError, FichierConfigIntrouvableError,
    RouteDejaExistanteError, RouteInconnueError)
from simulateur.models.route import Route
from simulateur.models.traffic_lights import TrafficLight
from simulateur.models.vehicule import Vehicule

CLES_ROUTE = ("nom", "longueur", "limite_vitesse", "debut", "fin")


class ReseauRoutier:
    """Réseau orienté de routes reliées par des intersections.

    Responsabilités :

    * enregistrer les routes et en déduire les intersections ;
    * générer des véhicules à des positions aléatoires (reproductibles grâce à
      une graine) ;
    * charger un réseau depuis un fichier JSON ;
    * faire avancer tous les véhicules et leur faire choisir une route à
      chaque intersection, sans jamais en perdre.

    Attributes:
        routes (dict[str, Route]): routes indexées par leur nom.
        intersections (dict[str, list[Route]]): pour chaque intersection, les
            routes qui en partent (liste vide pour un cul-de-sac).
        vehicules (list[Vehicule]): tous les véhicules du réseau.
        rng (random.Random): générateur aléatoire du réseau.
    """

    def __init__(self, graine=None):
        """Crée un réseau vide.

        Args:
            graine (int | None): graine du générateur aléatoire ; ``None`` pour
                un comportement non reproductible.
        """
        self.routes = {}
        self.intersections = {}
        self.vehicules = []
        self.rng = random.Random(graine)
        self._prochain_identifiant = 1

    def ajouter_route(self, route):
        """Ajoute une route et enregistre ses deux intersections.

        Args:
            route (Route): route à ajouter.

        Raises:
            TypeError: si ``route`` n'est pas une instance de :class:`Route`.
            ValueError: si une route de même nom existe déjà (le réseau reste
                inchangé).
        """
        if not isinstance(route, Route):
            raise TypeError(f"route doit être une Route, reçu {type(route).__name__}")
        if route.nom in self.routes:
            raise RouteDejaExistanteError(f"la route {route.nom!r} existe déjà")
        self.routes[route.nom] = route
        self.intersections.setdefault(route.debut, []).append(route)
        self.intersections.setdefault(route.fin, [])

    def generer_vehicules(self, nombre):
        """Crée ``nombre`` véhicules sur des routes et positions aléatoires.

        Les identifiants sont uniques, même si la méthode est appelée plusieurs
        fois.

        Args:
            nombre (int): nombre de véhicules à créer (0 autorisé).

        Raises:
            TypeError: si ``nombre`` n'est pas un entier.
            ValueError: si ``nombre`` est négatif, ou si le réseau n'a aucune
                route alors que ``nombre`` > 0.
        """
        verifier_entier(nombre, "nombre", minimum=0)
        if nombre > 0 and not self.routes:
            raise DonneesInvalidesError(
                "impossible de générer des véhicules : le réseau n'a aucune route")
        routes = list(self.routes.values())
        for _ in range(nombre):
            route = self.rng.choice(routes)
            v = Vehicule(self._prochain_identifiant, route,
                         position=self.rng.uniform(0, route.longueur))
            self._prochain_identifiant += 1
            route.ajouter_vehicule(v)
            self.vehicules.append(v)

    @classmethod
    def depuis_config(cls, fichier):
        """Construit un réseau à partir d'un fichier de configuration JSON.

        Format attendu::

            {"intersections": ["A", "B"],            (facultatif)
             "routes": [{"nom": "R1", "longueur": 3.0, "limite_vitesse": 50,
                         "debut": "A", "fin": "B"}],
             "vehicules": {"nombre": 60, "graine": 42}}   (graine facultative)

        Si ``intersections`` est présent, chaque route doit relier deux
        intersections déclarées.

        Args:
            fichier (str): chemin du fichier JSON.

        Returns:
            ReseauRoutier: réseau prêt à simuler, véhicules inclus.

        Raises:
            FichierConfigIntrouvableError: (sous-classe de ``FileNotFoundError``)
                si le fichier n'existe pas.
            ConfigurationError: (sous-classe de ``ValueError``) si le JSON est invalide, si une section ou une clé est
                manquante, si une valeur est hors bornes (longueur nulle,
                nombre de véhicules négatif...) ou si une route référence une
                intersection non déclarée.
        """
        try:
            with open(fichier, encoding="utf-8") as f:
                cfg = json.load(f)
        except FileNotFoundError as erreur:
            raise FichierConfigIntrouvableError(
                f"fichier de configuration introuvable : {fichier}") from erreur
        except json.JSONDecodeError as erreur:
            raise ConfigurationError(f"JSON invalide dans {fichier} : {erreur}") from erreur

        if not isinstance(cfg, dict) or not isinstance(cfg.get("routes"), list):
            raise ConfigurationError("la configuration doit contenir une liste 'routes'")
        if not isinstance(cfg.get("vehicules"), dict) or "nombre" not in cfg["vehicules"]:
            raise ConfigurationError(
                "la configuration doit contenir 'vehicules' avec une clé 'nombre'")

        declarees = cfg.get("intersections")
        reseau = cls(graine=cfg["vehicules"].get("graine"))
        for r in cfg["routes"]:
            manquantes = [c for c in CLES_ROUTE if not isinstance(r, dict) or c not in r]
            if manquantes:
                raise ConfigurationError(f"route incomplète, clés manquantes : {manquantes}")
            if declarees is not None and not {r["debut"], r["fin"]} <= set(declarees):
                raise ConfigurationError(
                    f"la route {r['nom']!r} utilise une intersection non déclarée")
            route = Route(r["nom"], r["longueur"], r["limite_vitesse"], r["debut"], r["fin"])
            if "feu" in r:                      # feu de circulation facultatif
                f = r["feu"]
                if not isinstance(f, dict) or not {"red_duration", "green_duration",
                                                   "orange_duration"} <= set(f):
                    raise ConfigurationError(
                        f"feu incomplet pour la route {r['nom']!r} : "
                        "red_duration, green_duration et orange_duration requis")
                route.installer_feu(TrafficLight(
                    f"F-{r['nom']}", f["red_duration"], f["green_duration"],
                    f["orange_duration"]))
            reseau.ajouter_route(route)
        reseau.generer_vehicules(cfg["vehicules"]["nombre"])
        return reseau

    def ajouter_vehicule(self, vehicule, nom_route):
        """Place un véhicule sur la route désignée par son nom et l'enregistre.

        Args:
            vehicule (Vehicule): véhicule à ajouter au réseau.
            nom_route (str): nom d'une route déjà ajoutée au réseau.

        Raises:
            RouteInconnueError: (sous-classe de ``ValueError``) si ``nom_route``
                n'existe pas dans le réseau ; le réseau reste inchangé.
            VehiculeDejaPresentError: si le véhicule est déjà sur cette route.
        """
        try:
            route = self.routes[nom_route]
        except (KeyError, TypeError):
            raise RouteInconnueError(f"route inconnue : {nom_route!r}") from None
        route.ajouter_vehicule(vehicule)
        if not any(v is vehicule for v in self.vehicules):
            self.vehicules.append(vehicule)

    def mettre_a_jour(self, delta_t):
        """Effectue un pas de simulation de ``delta_t`` secondes.

        Toutes les routes font d'abord avancer leurs véhicules. Ensuite, chaque
        véhicule arrivé en bout de route choisit au hasard une route partant de
        l'intersection d'arrivée et repart de sa position 0, à la vitesse de la
        nouvelle route. Sur une intersection sans issue, le véhicule reste
        immobile au bout de sa route : aucun véhicule n'est jamais perdu.

        Les feux de circulation sont mis à jour en fin de pas.

        Args:
            delta_t (float): durée du pas en secondes (0 autorisé).

        Raises:
            ValueError: si ``delta_t`` est négatif.
            TypeError: si ``delta_t`` n'est pas un nombre.
        """
        verifier_nombre(delta_t, "delta_t")
        arrives = []
        for route in self.routes.values():
            arrives.extend(route.mettre_a_jour_vehicules(delta_t))
        for v in arrives:
            ancienne = v.route
            sorties = self.intersections[ancienne.fin]
            if sorties:
                nouvelle = self.rng.choice(sorties)
                v.changer_de_route(nouvelle)
                nouvelle.ajouter_vehicule(v)
                v.vitesse = nouvelle.vitesse_courante
            else:
                v.position = ancienne.longueur
                v.vitesse = 0.0
                ancienne.ajouter_vehicule(v)
        # les feux évoluent après le déplacement : les véhicules obéissent à l'état
        # du feu au début du pas, et repartent au pas qui suit son passage au vert
        for route in self.routes.values():
            if route.feu is not None:
                route.feu.update(delta_t)
