class LigneCommande:
    """Ligne d'une commande associant un produit, une quantité et une réduction."""

    def __init__(
        self,
        produit_id: str,
        quantite: int,
        prix_unitaire: float,
        reduction: float = 0.0,
        nom_produit: str = "",
    ):
        self.produit_id = produit_id
        self.quantite = quantite
        self.prix_unitaire = prix_unitaire
        self.reduction = reduction
        self.nom_produit = nom_produit

    def calculer_sous_total(self) -> float:
        return round(self.quantite * self.prix_unitaire * (1 - self.reduction / 100), 2)

    def to_dict(self) -> dict:
        return {
            "produit_id": self.produit_id,
            "quantite": self.quantite,
            "prix_unitaire": self.prix_unitaire,
            "reduction": self.reduction,
            "nom_produit": self.nom_produit,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "LigneCommande":
        return cls(
            produit_id=data["produit_id"],
            quantite=data["quantite"],
            prix_unitaire=data["prix_unitaire"],
            reduction=data.get("reduction", 0.0),
            nom_produit=data.get("nom_produit", ""),
        )
