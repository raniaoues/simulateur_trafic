"""Module ``vehicule`` : modélise un véhicule circulant sur une route.

Unités utilisées dans tout le package : distances en **km**, vitesses en
**km/h**, durées en **secondes**.
"""
from simulateur.exceptions import DonneesInvalidesError
from simulateur._validation import verifier_nombre


class Vehicule:
    """Véhicule qui roule sur une route.

    Responsabilités :

    * mémoriser sa position (km depuis le début de la route) et sa vitesse ;
    * avancer en fonction de sa vitesse et du temps écoulé ;
    * changer de route en conservant l'historique des routes déjà parcourues.

    Attributes:
        identifiant: identifiant du véhicule (libre, unique dans un réseau).
        route (Route): route sur laquelle se trouve le véhicule.
        position (float): distance parcourue sur la route actuelle, en km.
        vitesse (float): vitesse actuelle, en km/h.
        temps_sur_route (float): secondes passées sur la route actuelle.
        historique (list[tuple[str, float]]): couples ``(nom_route, secondes)``
            pour chaque route déjà quittée.
    """

    def __init__(self, identifiant, route, position=0.0, vitesse=0.0):
        """Crée un véhicule.

        Args:
            identifiant: identifiant du véhicule.
            route (Route): route de départ.
            position (float): position initiale en km, entre 0 et la longueur
                de la route (bornes incluses).
            vitesse (float): vitesse initiale en km/h, positive ou nulle.

        Raises:
            ValueError: si ``route`` est ``None``, si la position ou la vitesse
                est négative, ou si la position dépasse la longueur de la route.
            TypeError: si la position ou la vitesse n'est pas un nombre.
        """
        if route is None:
            raise DonneesInvalidesError("route ne peut pas être None")
        verifier_nombre(position, "position")
        verifier_nombre(vitesse, "vitesse")
        if position > route.longueur:
            raise DonneesInvalidesError(
                f"position ({position} km) supérieure à la longueur de la route "
                f"({route.longueur} km)")
        self.identifiant = identifiant
        self.route = route
        self.position = position
        self.vitesse = vitesse
        self.temps_sur_route = 0.0
        self.historique = []

    def avancer(self, delta_t):
        """Fait avancer le véhicule pendant ``delta_t`` secondes.

        La distance parcourue vaut ``vitesse * delta_t / 3600`` (en km). La
        position n'est pas plafonnée : c'est au réseau de traiter l'arrivée.

        Args:
            delta_t (float): durée du déplacement en secondes (0 autorisé).

        Returns:
            bool: ``True`` si la fin de la route est atteinte ou dépassée.

        Raises:
            ValueError: si ``delta_t`` est négatif (l'état n'est pas modifié).
            TypeError: si ``delta_t`` n'est pas un nombre.
        """
        verifier_nombre(delta_t, "delta_t")
        return self._deplacer(delta_t)

    def _deplacer(self, delta_t):
        """Déplacement sans validation (usage interne : ``delta_t`` déjà contrôlé).

        Évite de revalider ``delta_t`` pour chacun des véhicules d'une route
        (point chaud mis en évidence par le profilage).

        Args:
            delta_t (float): durée du déplacement en secondes, déjà validée.

        Returns:
            bool: ``True`` si la fin de la route est atteinte ou dépassée.
        """
        self.position += self.vitesse * delta_t / 3600
        self.temps_sur_route += delta_t
        return self.position >= self.route.longueur

    def changer_de_route(self, nouvelle_route):
        """Quitte la route actuelle pour ``nouvelle_route``.

        Le temps passé sur l'ancienne route est ajouté à l'historique, puis la
        position et le temps sur route sont remis à zéro. L'éventuel excédent de
        distance au-delà de la fin de l'ancienne route est volontairement perdu
        (simplification du modèle).

        Args:
            nouvelle_route (Route): route à emprunter.

        Raises:
            ValueError: si ``nouvelle_route`` est ``None`` (état inchangé).
        """
        if nouvelle_route is None:
            raise DonneesInvalidesError("nouvelle_route ne peut pas être None")
        self.historique.append((self.route.nom, self.temps_sur_route))
        self.route = nouvelle_route
        self.position = 0.0
        self.temps_sur_route = 0.0

    def __repr__(self):
        """Représentation lisible : ``Vehicule(id, route, position km)``."""
        return f"Vehicule({self.identifiant}, {self.route.nom}, {self.position:.2f} km)"
