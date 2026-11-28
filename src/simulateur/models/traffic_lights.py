"""Module ``traffic_lights`` : feux de circulation (RED -> GREEN -> ORANGE -> RED).

Un :class:`TrafficLight` contrôle le passage des véhicules à la fin d'une route
(voir :meth:`simulateur.models.route.Route.installer_feu`). Il se comporte comme
une petite machine à états : il reste un certain temps dans chaque état puis passe
à l'état suivant du cycle.

Exemple :
    >>> feu = TrafficLight("F1", red_duration=30, green_duration=40, orange_duration=5)
    >>> feu.get_state(), feu.can_pass()
    ('RED', False)
    >>> feu.update(30)
    >>> feu.get_state(), feu.can_pass()
    ('GREEN', True)
"""
from simulateur._validation import verifier_nombre, verifier_texte
from simulateur.exceptions import DonneesInvalidesError

RED = "RED"
GREEN = "GREEN"
ORANGE = "ORANGE"
ETATS = (RED, GREEN, ORANGE)
_SUIVANT = {RED: GREEN, GREEN: ORANGE, ORANGE: RED}


class TrafficLight:
    """Feu de circulation à trois états qui se succèdent selon un cycle fixe.

    Responsabilités :

    * mémoriser l'état courant et le temps écoulé dans cet état ;
    * passer automatiquement à l'état suivant quand la durée est atteinte ;
    * indiquer si un véhicule peut passer (uniquement au vert).

    Attributes:
        light_id (str): identifiant du feu.
        state (str): état courant, toujours dans ``{"RED", "GREEN", "ORANGE"}``.
        red_duration (float): durée de l'état rouge, en secondes (> 0).
        green_duration (float): durée de l'état vert, en secondes (> 0).
        orange_duration (float): durée de l'état orange, en secondes (> 0).
        timer (float): temps écoulé dans l'état courant, en secondes (>= 0).
    """

    def __init__(self, light_id, red_duration, green_duration, orange_duration,
                 state=RED):
        """Crée un feu.

        Args:
            light_id (str): identifiant du feu (chaîne non vide).
            red_duration (float): durée du rouge en secondes, strictement positive.
            green_duration (float): durée du vert en secondes, strictement positive.
            orange_duration (float): durée de l'orange en secondes, strictement positive.
            state (str): état initial, ``"RED"`` par défaut.

        Raises:
            TypeError: si ``light_id`` n'est pas une chaîne ou si une durée n'est
                pas un nombre.
            ValueError: si ``light_id`` est vide, si une durée est négative ou
                nulle, ou si ``state`` n'est pas RED, GREEN ou ORANGE.
        """
        verifier_texte(light_id, "light_id")
        verifier_nombre(red_duration, "red_duration", strictement_positif=True)
        verifier_nombre(green_duration, "green_duration", strictement_positif=True)
        verifier_nombre(orange_duration, "orange_duration", strictement_positif=True)
        if state not in ETATS:
            raise DonneesInvalidesError(
                f"state doit appartenir à {ETATS}, reçu {state!r}")
        self.light_id = light_id
        self.red_duration = red_duration
        self.green_duration = green_duration
        self.orange_duration = orange_duration
        self._etat_initial = RED          # reset() revient toujours au rouge
        self.state = state
        self.timer = 0.0

    def _duree(self, etat):
        """Renvoie la durée configurée pour ``etat``."""
        return {RED: self.red_duration, GREEN: self.green_duration,
                ORANGE: self.orange_duration}[etat]

    def change_state(self):
        """Passe à l'état suivant du cycle RED -> GREEN -> ORANGE -> RED.

        Le compteur de temps est remis à zéro.
        """
        self.state = _SUIVANT[self.state]
        self.timer = 0.0

    def update(self, elapsed_time):
        """Fait avancer le temps et change d'état quand la durée est atteinte.

        Si ``elapsed_time`` est assez grand pour traverser plusieurs états, ils
        sont tous franchis ; le temps restant est conservé dans ``timer``, ce
        qui garde un cycle exact même avec un grand pas de simulation.

        Args:
            elapsed_time (float): temps écoulé en secondes (0 autorisé).

        Raises:
            TypeError: si ``elapsed_time`` n'est pas un nombre.
            ValueError: si ``elapsed_time`` est négatif.
        """
        verifier_nombre(elapsed_time, "elapsed_time")
        self.timer += elapsed_time
        while self.timer >= self._duree(self.state):
            reste = self.timer - self._duree(self.state)
            self.change_state()
            self.timer = reste

    def can_pass(self):
        """Indique si un véhicule peut passer.

        Returns:
            bool: ``True`` uniquement quand le feu est vert.
        """
        return self.state == GREEN

    def reset(self):
        """Remet le feu au rouge et le compteur à zéro."""
        self.state = self._etat_initial
        self.timer = 0.0

    def get_state(self):
        """Renvoie l'état courant.

        Returns:
            str: ``"RED"``, ``"GREEN"`` ou ``"ORANGE"``.
        """
        return self.state

    def __repr__(self):
        return f"TrafficLight({self.light_id!r}, {self.state}, timer={self.timer})"
