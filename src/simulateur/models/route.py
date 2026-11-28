"""Module ``route`` : route à sens unique et effet de la congestion sur la vitesse."""
from simulateur.exceptions import DonneesInvalidesError, VehiculeDejaPresentError
from simulateur._validation import verifier_nombre, verifier_texte
from simulateur.models.traffic_lights import TrafficLight


class Route:
    """Route à sens unique reliant deux intersections.

    Responsabilités :

    * conserver les véhicules qui la parcourent ;
    * calculer sa densité et la vitesse praticable, qui diminue quand le
      trafic augmente ;
    * faire avancer ses véhicules et signaler ceux qui arrivent au bout.

    Attributes:
        DENSITE_MAX (int): densité (véhicules/km) à partir de laquelle la
            vitesse est ramenée à son plancher (10 % de la limite).
        nom (str): nom unique de la route.
        longueur (float): longueur en km (> 0).
        limite_vitesse (float): vitesse maximale en km/h (> 0).
        debut (str): nom de l'intersection de départ.
        fin (str): nom de l'intersection d'arrivée.
        vehicules (list[Vehicule]): véhicules actuellement sur la route.
        feu (TrafficLight | None): feu situé en fin de route (``None`` : pas de feu).
    """

    DENSITE_MAX = 20

    def __init__(self, nom, longueur, limite_vitesse, debut, fin):
        """Crée une route.

        Args:
            nom (str): nom de la route (non vide).
            longueur (float): longueur en km, strictement positive.
            limite_vitesse (float): limite en km/h, strictement positive.
            debut (str): intersection de départ (non vide).
            fin (str): intersection d'arrivée (non vide).

        Raises:
            TypeError: si ``longueur`` ou ``limite_vitesse`` n'est pas un
                nombre, ou si un nom n'est pas une chaîne.
            ValueError: si ``longueur`` ou ``limite_vitesse`` est négative ou
                nulle, ou si un nom est vide.
        """
        verifier_texte(nom, "nom")
        verifier_texte(debut, "debut")
        verifier_texte(fin, "fin")
        verifier_nombre(longueur, "longueur", strictement_positif=True)
        verifier_nombre(limite_vitesse, "limite_vitesse", strictement_positif=True)
        self.nom = nom
        self.longueur = longueur
        self.limite_vitesse = limite_vitesse
        self.debut = debut
        self.fin = fin
        self.vehicules = []
        self._ids = set()  # id() des véhicules présents : test d'appartenance en O(1)
        self.feu = None    # feu de circulation en bout de route (facultatif)

    @property
    def densite(self):
        """float: nombre de véhicules par km."""
        return len(self.vehicules) / self.longueur

    @property
    def vitesse_courante(self):
        """float: vitesse praticable en km/h compte tenu du trafic.

        Vaut ``limite_vitesse * max(0.1, 1 - densite / DENSITE_MAX)`` : de la
        limite (route vide) jusqu'à 10 % de la limite (route saturée).
        """
        facteur = max(0.1, 1 - self.densite / self.DENSITE_MAX)
        return self.limite_vitesse * facteur

    def ajouter_vehicule(self, vehicule):
        """Place un véhicule sur la route et met à jour son attribut ``route``.

        Args:
            vehicule (Vehicule): véhicule à ajouter.

        Raises:
            ValueError: si ``vehicule`` est ``None`` ou déjà présent sur la route.
        """
        if vehicule is None:
            raise DonneesInvalidesError("vehicule ne peut pas être None")
        if id(vehicule) in self._ids:
            raise VehiculeDejaPresentError(f"{vehicule!r} est déjà sur la route {self.nom}")
        vehicule.route = self
        self.vehicules.append(vehicule)
        self._ids.add(id(vehicule))

    def installer_feu(self, feu):
        """Place un feu de circulation à la fin de la route (``None`` pour l'enlever).

        Args:
            feu (TrafficLight | None): feu qui contrôle le passage vers
                l'intersection d'arrivée.

        Raises:
            TypeError: si ``feu`` n'est ni ``None`` ni un ``TrafficLight``.
        """
        if feu is not None and not isinstance(feu, TrafficLight):
            raise TypeError(f"feu doit être un TrafficLight ou None, reçu {type(feu).__name__}")
        self.feu = feu

    def mettre_a_jour_vehicules(self, delta_t):
        """Fait avancer tous les véhicules d'un pas de ``delta_t`` secondes.

        Chaque véhicule reçoit d'abord la vitesse courante de la route (calculée
        une seule fois, avant le déplacement), puis avance. Ceux qui atteignent
        la fin de la route sont retirés de la route et retournés.

        Si la route a un feu qui ne laisse pas passer (rouge ou orange), les
        véhicules avancent mais s'arrêtent à la ligne (position = longueur,
        vitesse = 0) : aucun n'est retourné. Dès que le feu passe au vert, ceux
        qui attendent repartent au pas suivant.

        Args:
            delta_t (float): durée du pas en secondes (0 autorisé).

        Returns:
            list[Vehicule]: véhicules arrivés au bout de la route.

        Raises:
            ValueError: si ``delta_t`` est négatif.
            TypeError: si ``delta_t`` n'est pas un nombre.
        """
        verifier_nombre(delta_t, "delta_t")
        vitesse = self.vitesse_courante
        arrives = []
        restants = []
        bloquee = self.feu is not None and not self.feu.can_pass()
        for v in self.vehicules:
            v.vitesse = vitesse
            if bloquee:
                if v._deplacer(delta_t):         # franchirait la ligne : il s'arrête
                    v.position = self.longueur
                    v.vitesse = 0.0
                restants.append(v)
            else:
                (arrives if v._deplacer(delta_t) else restants).append(v)
        if arrives:
            # un seul passage au lieu d'un list.remove() par véhicule arrivé
            self.vehicules[:] = restants
            self._ids.difference_update(id(v) for v in arrives)
        return arrives
