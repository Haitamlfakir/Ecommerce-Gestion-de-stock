from datetime import datetime

from .produit import Produit


class StockManager:
    """Gestionnaire centralisé du stock — seul point d'accès pour modifier les quantités."""

    def __init__(self):
        self._produits: dict[str, Produit] = {}
        self._historique: list[dict] = []

    @property
    def produits(self) -> dict[str, Produit]:
        return self._produits

    def ajouter_produit(self, produit: Produit) -> None:
        self._produits[produit.id] = produit

    def supprimer_produit(self, produit_id: str) -> bool:
        if produit_id in self._produits:
            del self._produits[produit_id]
            return True
        return False

    def get_produit(self, produit_id: str) -> Produit | None:
        return self._produits.get(produit_id)

    def verifier_stock(self, produit_id: str, quantite: int) -> bool:
        produit = self._produits.get(produit_id)
        if not produit:
            return False
        return produit.stock >= quantite

    def deduire_stock(self, produit_id: str, quantite: int, motif: str = "Vente") -> bool:
        produit = self._produits.get(produit_id)
        if not produit or produit.stock < quantite:
            return False
        produit._set_stock(produit.stock - quantite)
        produit._ajouter_ventes(quantite)
        self._enregistrer_mouvement(produit_id, "vente", quantite, motif)
        return True

    def reapprovisionner(
        self, produit_id: str, quantite: int, motif: str = "Réapprovisionnement"
    ) -> bool:
        produit = self._produits.get(produit_id)
        if not produit or quantite <= 0:
            return False
        produit._set_stock(produit.stock + quantite)
        self._enregistrer_mouvement(produit_id, "reappro", quantite, motif)
        return True

    def _enregistrer_mouvement(
        self, produit_id: str, type_mvt: str, quantite: int, motif: str
    ) -> None:
        produit = self._produits.get(produit_id)
        nom = produit.nom if produit else produit_id
        self._historique.append(
            {
                "date": datetime.now().strftime("%d/%m/%Y %H:%M:%S"),
                "produit_id": produit_id,
                "produit_nom": nom,
                "type": type_mvt,
                "quantite": quantite,
                "motif": motif,
                "stock_apres": produit.stock if produit else 0,
            }
        )

    def get_alertes(self) -> list[Produit]:
        alertes = []
        for produit in self._produits.values():
            if produit.est_en_rupture() or produit.est_sous_seuil():
                alertes.append(produit)
        return sorted(alertes, key=lambda p: p.stock)

    def get_historique(self) -> list[dict]:
        return list(reversed(self._historique))

    def charger_produits(self, produits_data: list[dict]) -> None:
        self._produits.clear()
        for data in produits_data:
            produit = Produit.from_dict(data)
            self._produits[produit.id] = produit

    def exporter_produits(self) -> list[dict]:
        return [p.to_dict() for p in self._produits.values()]

    def get_categories(self) -> list[str]:
        cats = sorted({p.categorie for p in self._produits.values()})
        return cats
