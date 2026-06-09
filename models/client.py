class Client:
    """Client de la plateforme avec historique de commandes et fidélité."""

    def __init__(
        self,
        id_client: str,
        nom: str,
        prenom: str,
        email: str,
        telephone: str = "",
        points_fidelite: int = 0,
        historique_commandes: list | None = None,
    ):
        self.id = id_client
        self.nom = nom
        self.prenom = prenom
        self.email = email
        self.telephone = telephone
        self.points_fidelite = points_fidelite
        self.historique_commandes = historique_commandes or []
        self._panier_actif: list = []

    @property
    def nom_complet(self) -> str:
        return f"{self.prenom} {self.nom}"

    def ajouter_commande(self, commande) -> None:
        self.historique_commandes.append(commande)
        points = int(commande.total / 10)
        self.points_fidelite += points

    def calculer_statut_vip(self) -> str:
        if self.points_fidelite >= 500:
            return "Platinum"
        if self.points_fidelite >= 200:
            return "Gold"
        if self.points_fidelite >= 50:
            return "Silver"
        return "Standard"

    def get_panier_actif(self) -> list:
        return self._panier_actif

    def vider_panier(self) -> None:
        self._panier_actif.clear()

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "nom": self.nom,
            "prenom": self.prenom,
            "email": self.email,
            "telephone": self.telephone,
            "points_fidelite": self.points_fidelite,
            "historique_numeros": [c.numero for c in self.historique_commandes],
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Client":
        return cls(
            id_client=data["id"],
            nom=data["nom"],
            prenom=data["prenom"],
            email=data["email"],
            telephone=data.get("telephone", ""),
            points_fidelite=data.get("points_fidelite", 0),
        )
