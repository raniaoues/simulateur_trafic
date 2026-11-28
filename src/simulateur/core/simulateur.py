"""Module ``simulateur`` : exécution d'une simulation de trafic complète."""
from simulateur._validation import verifier_entier, verifier_nombre
from simulateur.core.analyseur import Analyseur
from simulateur.exceptions import DonneesInvalidesError
from simulateur.models.reseau import ReseauRoutier
from simulateur.out.export import exporter_etat


class Simulateur:
    """Chef d'orchestre : charge le réseau, l'exécute tour par tour et analyse.

    Responsabilités :

    * construire le réseau à partir d'un fichier de configuration ;
    * valider les paramètres d'une simulation puis la dérouler ;
    * transmettre l'état de chaque tour à l'analyseur ;
    * permettre d'enchaîner plusieurs appels sans remettre le temps à zéro.

    Attributes:
        reseau (ReseauRoutier): réseau simulé.
        analyseur (Analyseur): collecteur de statistiques.
        tour_courant (int): nombre total de tours déjà simulés.
        temps_ecoule (float): temps simulé total en secondes (entier tant que
            les pas sont entiers).
    """

    def __init__(self, fichier_config):
        """Charge le réseau et prépare l'analyseur.

        Args:
            fichier_config (str): chemin du fichier JSON de configuration
                (voir :meth:`ReseauRoutier.depuis_config`).

        Raises:
            FileNotFoundError: si le fichier n'existe pas.
            ValueError: si la configuration est invalide.
        """
        self.reseau = ReseauRoutier.depuis_config(fichier_config)
        self.analyseur = Analyseur()
        self.tour_courant = 0
        self.temps_ecoule = 0

    def lancer_simulation(self, n_tours, delta_t, afficher_toutes=0,
                          exporter_toutes=0, dossier_export=None):
        """Simule ``n_tours`` pas de ``delta_t`` secondes.

        Les paramètres sont validés avant tout calcul : en cas d'erreur, l'état
        du réseau et de l'analyseur reste intact. Des appels successifs
        prolongent la simulation (la numérotation des tours et le temps
        continuent).

        Args:
            n_tours (int): nombre de tours à simuler, au moins 1.
            delta_t (float): durée d'un tour en secondes, strictement positive.
            afficher_toutes (int): affiche le nombre de véhicules par route
                tous les N tours ; 0 (défaut) pour ne rien afficher.
            exporter_toutes (int): exporte l'état complet du réseau (fichier
                JSON ``etat_tour_NNNN.json``) tous les N tours ; 0 (défaut)
                pour ne rien exporter.
            dossier_export (str | None): dossier recevant ces fichiers (créé si
                besoin) ; obligatoire quand ``exporter_toutes`` > 0.

        Returns:
            Analyseur: l'analyseur contenant l'historique de la simulation.

        Raises:
            TypeError: si ``n_tours``, ``afficher_toutes`` ou
                ``exporter_toutes`` n'est pas un entier, ou si ``delta_t`` n'est
                pas un nombre.
            ValueError: si ``n_tours`` < 1, ``delta_t`` <= 0,
                ``afficher_toutes`` < 0, ``exporter_toutes`` < 0, ou si
                ``exporter_toutes`` > 0 sans ``dossier_export``.
        """
        verifier_entier(n_tours, "n_tours", minimum=1)
        verifier_nombre(delta_t, "delta_t", strictement_positif=True)
        verifier_entier(afficher_toutes, "afficher_toutes", minimum=0)
        verifier_entier(exporter_toutes, "exporter_toutes", minimum=0)
        if exporter_toutes and dossier_export is None:
            raise DonneesInvalidesError(
                "dossier_export est obligatoire quand exporter_toutes > 0")

        for i in range(1, n_tours + 1):
            self.tour_courant += 1
            self.temps_ecoule += delta_t
            self.reseau.mettre_a_jour(delta_t)
            self.analyseur.enregistrer(self.tour_courant, self.temps_ecoule, self.reseau)
            if afficher_toutes and i % afficher_toutes == 0:
                etat = {r.nom: len(r.vehicules) for r in self.reseau.routes.values()}
                print(f"Tour {self.tour_courant:3d} | véhicules par route : {etat}")
            if exporter_toutes and i % exporter_toutes == 0:
                exporter_etat(self.reseau, self.tour_courant, self.temps_ecoule,
                              dossier_export)
        return self.analyseur
