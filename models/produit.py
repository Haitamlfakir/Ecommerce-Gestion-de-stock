class Produit:
    """Représente un produit du catalogue e-commerce."""

    def __init__(
        self,
        id_produit: str,
        nom: str,
        description: str,
        prix: float,
        categorie: str,
        stock: int = 0,
        seuil_stock: int = 5,
        ventes_total: int = 0,
        tags: list | None = None,
    ):
        self._id = id_produit
        self._nom = nom
        self._description = description
        self._prix = prix
        self._categorie = categorie
        self._stock = stock
        self._seuil_stock = seuil_stock
        self._ventes_total = ventes_total
        self._tags = tags or []

    @property
    def id(self) -> str:
        return self._id

    @property
    def nom(self) -> str:
        return self._nom

    @nom.setter
    def nom(self, value: str):
        self._nom = value

    @property
    def description(self) -> str:
        return self._description

    @description.setter
    def description(self, value: str):
        self._description = value

    @property
    def prix(self) -> float:
        return self._prix

    @prix.setter
    def prix(self, value: float):
        if value <= 0:
            raise ValueError("Le prix doit être strictement positif.")
        self._prix = value

    @property
    def categorie(self) -> str:
        return self._categorie

    @categorie.setter
    def categorie(self, value: str):
        self._categorie = value

    @property
    def stock(self) -> int:
        return self._stock

    @property
    def seuil_stock(self) -> int:
        return self._seuil_stock

    @seuil_stock.setter
    def seuil_stock(self, value: int):
        self._seuil_stock = max(0, value)

    @property
    def ventes_total(self) -> int:
        return self._ventes_total

    @property
    def tags(self) -> list:
        return self._tags

    @tags.setter
    def tags(self, value: list):
        self._tags = value

    def _set_stock(self, quantite: int):
        """Modification interne réservée au StockManager."""
        if quantite < 0:
            raise ValueError("Le stock ne peut pas être négatif.")
        self._stock = quantite

    def _ajouter_ventes(self, quantite: int):
        """Incrémente le compteur de ventes (appelé par StockManager)."""
        self._ventes_total += quantite

    def est_en_rupture(self) -> bool:
        return self._stock <= 0

    def est_sous_seuil(self) -> bool:
        return 0 < self._stock <= self._seuil_stock

    def niveau_stock(self) -> str:
        if self.est_en_rupture():
            return "rupture"
        if self.est_sous_seuil():
            return "alerte"
        return "ok"

    def appliquer_reduction(self, pourcentage: float) -> float:
        return round(self._prix * (1 - pourcentage / 100), 2)

    def to_dict(self) -> dict:
        return {
            "id": self._id,
            "nom": self._nom,
            "description": self._description,
            "prix": self._prix,
            "categorie": self._categorie,
            "stock": self._stock,
            "seuil_stock": self._seuil_stock,
            "ventes_total": self._ventes_total,
            "tags": self._tags,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Produit":
        produit = cls(
            id_produit=data["id"],
            nom=data["nom"],
            description=data.get("description", ""),
            prix=data["prix"],
            categorie=data["categorie"],
            stock=data.get("stock", 0),
            seuil_stock=data.get("seuil_stock", 5),
            ventes_total=data.get("ventes_total", 0),
            tags=data.get("tags", []),
        )
        return produit

    def __repr__(self) -> str:
        return f"Produit({self._id}, {self._nom}, {self._prix}€)"
