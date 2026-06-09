from datetime import datetime


class Promotion:
    """Classe de base pour les promotions e-commerce."""

    def __init__(
        self,
        code: str,
        type_reduction: str,
        valeur: float,
        date_debut: str,
        date_fin: str,
        categories_cibles: list | None = None,
    ):
        self.code = code
        self.type_reduction = type_reduction
        self.valeur = valeur
        self.date_debut = date_debut
        self.date_fin = date_fin
        self.categories_cibles = categories_cibles or []

    def est_valide(self, categorie: str = "") -> bool:
        try:
            debut = datetime.strptime(self.date_debut, "%d/%m/%Y")
            fin = datetime.strptime(self.date_fin, "%d/%m/%Y")
            aujourd_hui = datetime.now()
        except ValueError:
            return False
        if not (debut <= aujourd_hui <= fin):
            return False
        if self.categories_cibles and categorie:
            return categorie in self.categories_cibles
        return True

    def appliquer(self, montant: float, quantite: int = 1) -> float:
        raise NotImplementedError("La sous-classe doit implémenter appliquer()")

    def to_dict(self) -> dict:
        return {
            "code": self.code,
            "type_reduction": self.type_reduction,
            "valeur": self.valeur,
            "date_debut": self.date_debut,
            "date_fin": self.date_fin,
            "categories_cibles": self.categories_cibles,
            "classe": self.__class__.__name__,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Promotion":
        nom_classe = data.get("classe", "PromotionPourcentage")
        code = data["code"]
        date_debut = data["date_debut"]
        date_fin = data["date_fin"]
        categories = data.get("categories_cibles", [])
        valeur = data["valeur"]

        if nom_classe == "PromotionMontantFixe":
            return PromotionMontantFixe(code, valeur, date_debut, date_fin, categories)
        if nom_classe == "Promotion2pour1":
            return Promotion2pour1(code, date_debut, date_fin, categories)
        return PromotionPourcentage(code, valeur, date_debut, date_fin, categories)


class PromotionPourcentage(Promotion):
    """Réduction en pourcentage sur le montant."""

    def __init__(
        self,
        code: str,
        valeur: float,
        date_debut: str,
        date_fin: str,
        categories_cibles: list | None = None,
    ):
        super().__init__(
            code, "pourcentage", valeur, date_debut, date_fin, categories_cibles
        )

    def appliquer(self, montant: float, quantite: int = 1) -> float:
        return round(montant * (1 - self.valeur / 100), 2)

    def get_reduction_pourcentage(self) -> float:
        return self.valeur


class PromotionMontantFixe(Promotion):
    """Réduction d'un montant fixe en euros."""

    def __init__(
        self,
        code: str,
        valeur: float,
        date_debut: str,
        date_fin: str,
        categories_cibles: list | None = None,
    ):
        super().__init__(
            code, "montant_fixe", valeur, date_debut, date_fin, categories_cibles
        )

    def appliquer(self, montant: float, quantite: int = 1) -> float:
        return round(max(0, montant - self.valeur), 2)

    def get_reduction_pourcentage(self, montant: float) -> float:
        if montant <= 0:
            return 0.0
        return round(min(100, (self.valeur / montant) * 100), 2)


class Promotion2pour1(Promotion):
    """Promotion 2 pour 1 : une unité gratuite par paire."""

    def __init__(
        self,
        code: str,
        date_debut: str,
        date_fin: str,
        categories_cibles: list | None = None,
    ):
        super().__init__(
            code, "2pour1", 50.0, date_debut, date_fin, categories_cibles
        )

    def appliquer(self, montant: float, quantite: int = 1) -> float:
        if quantite < 2:
            return montant
        unites_payantes = quantite - (quantite // 2)
        prix_unitaire = montant / quantite if quantite > 0 else 0
        return round(unites_payantes * prix_unitaire, 2)

    def get_reduction_pourcentage(self, quantite: int = 1) -> float:
        if quantite < 2:
            return 0.0
        return round((quantite // 2) / quantite * 100, 2)
