"""Module ``analyseur`` : collecte et calcul des statistiques de simulation."""
from simulateur._validation import verifier_nombre


class Analyseur:
    """Collecte l'état du réseau à chaque tour et en tire des indicateurs.

    Responsabilités :

    * enregistrer, pour chaque tour et chaque route, le nombre de véhicules,
      la densité et la vitesse praticable ;
    * calculer la vitesse moyenne, les zones de congestion et le temps de
      parcours moyen ;
    * produire un résumé sérialisable en JSON.

    Attributes:
        historique (list[dict]): une ligne par couple (tour, route) avec les
            clés ``tour``, ``temps_s``, ``route``, ``nb_vehicules``,
            ``densite`` et ``vitesse``.
        reseau (ReseauRoutier | None): dernier réseau observé (``None`` tant
            qu'aucun tour n'a été enregistré).
    """

    def __init__(self):
        """Crée un analyseur vide."""
        self.historique = []
        self.reseau = None

    def enregistrer(self, tour, temps, reseau):
        """Enregistre l'état de toutes les routes du réseau pour un tour.

        Args:
            tour (int): numéro du tour (à partir de 1).
            temps (float): temps simulé écoulé, en secondes.
            reseau (ReseauRoutier): réseau à observer.
        """
        self.reseau = reseau
        for route in reseau.routes.values():
            self.historique.append({
                "tour": tour,
                "temps_s": temps,
                "route": route.nom,
                "nb_vehicules": len(route.vehicules),
                "densite": round(route.densite, 3),
                "vitesse": round(route.vitesse_courante, 2),
            })

    def vitesse_moyenne(self, route=None):
        """Calcule la moyenne des vitesses enregistrées.

        Il s'agit de la moyenne simple des lignes de l'historique (chaque ligne
        compte pour 1, quel que soit le nombre de véhicules).

        Args:
            route (str | None): nom d'une route ; ``None`` pour toutes.

        Returns:
            float: vitesse moyenne en km/h, ou 0.0 s'il n'y a aucune donnée
            (historique vide ou route inconnue).
        """
        lignes = [l for l in self.historique if route is None or l["route"] == route]
        return sum(l["vitesse"] for l in lignes) / len(lignes) if lignes else 0.0

    def zones_congestion(self, seuil_densite=8):
        """Détecte les routes dont la densité moyenne atteint le seuil.

        Args:
            seuil_densite (float): densité moyenne minimale (véhicules/km),
                strictement positive ; le seuil est inclus.

        Returns:
            dict[str, float]: ``{nom_route: densité_moyenne}`` des routes
            congestionnées (dictionnaire vide si aucune ou sans données).

        Raises:
            TypeError: si ``seuil_densite`` n'est pas un nombre.
            ValueError: si ``seuil_densite`` est négatif ou nul.
        """
        verifier_nombre(seuil_densite, "seuil_densite", strictement_positif=True)
        resultat = {}
        if self.reseau is None:
            return resultat
        for nom in self.reseau.routes:
            dens = [l["densite"] for l in self.historique if l["route"] == nom]
            if not dens:
                continue
            moyenne = sum(dens) / len(dens)
            if moyenne >= seuil_densite:
                resultat[nom] = round(moyenne, 2)
        return resultat

    def temps_parcours_moyen(self):
        """Calcule le temps moyen passé sur une route avant de la quitter.

        Seuls les tronçons terminés (présents dans l'historique des véhicules)
        sont pris en compte.

        Returns:
            float: temps moyen en secondes, ou 0.0 si aucun tronçon n'est
            terminé ou si aucun tour n'a été enregistré.
        """
        if self.reseau is None:
            return 0.0
        temps = [t for v in self.reseau.vehicules for (_, t) in v.historique]
        return sum(temps) / len(temps) if temps else 0.0

    def resume(self):
        """Synthétise les indicateurs principaux.

        Returns:
            dict: clés ``vitesse_moyenne_kmh`` (float), ``temps_parcours_moyen_s``
            (float) et ``zones_congestion`` (dict), directement sérialisable
            en JSON.
        """
        return {
            "vitesse_moyenne_kmh": round(self.vitesse_moyenne(), 2),
            "temps_parcours_moyen_s": round(self.temps_parcours_moyen(), 1),
            "zones_congestion": self.zones_congestion(),
        }
