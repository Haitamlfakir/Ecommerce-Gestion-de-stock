from datetime import datetime

from .ligne_commande import LigneCommande

TVA_TAUX = 0.20
FRAIS_PORT = 5.90
STATUTS = ["En attente", "Confirmée", "Expédiée", "Livrée", "Annulée"]


class Commande:
    """Commande client avec lignes, promotions et calcul de totaux."""

    _compteur = 0

    def __init__(
        self,
        client_id: str,
        lignes: list | None = None,
        numero: str | None = None,
        date: str | None = None,
        statut: str = "En attente",
        code_promo: str = "",
        reduction: float = 0.0,
        tva: float = TVA_TAUX,
        total: float = 0.0,
        nom_client: str = "",
    ):
        if numero is None:
            Commande._compteur += 1
            self.numero = f"CMD-{datetime.now().strftime('%Y%m%d')}-{Commande._compteur:04d}"
        else:
            self.numero = numero
        self.client_id = client_id
        self.nom_client = nom_client
        self.date = date or datetime.now().strftime("%d/%m/%Y %H:%M")
        self.lignes: list[LigneCommande] = lignes or []
        self.statut = statut
        self.code_promo = code_promo
        self.reduction = reduction
        self.tva = tva
        self.total = total

    @classmethod
    def init_compteur(cls, valeur: int):
        cls._compteur = valeur

    def calculer_sous_total_ht(self) -> float:
        return round(sum(ligne.calculer_sous_total() for ligne in self.lignes), 2)

    def calculer_reduction_montant(self) -> float:
        return round(self.calculer_sous_total_ht() * self.reduction / 100, 2)

    def calculer_total_ht(self) -> float:
        return round(self.calculer_sous_total_ht() - self.calculer_reduction_montant(), 2)

    def calculer_montant_tva(self) -> float:
        return round(self.calculer_total_ht() * self.tva, 2)

    def calculer_total(self) -> float:
        if self.statut == "Annulée":
            self.total = 0.0
            return 0.0
        self.total = round(
            self.calculer_total_ht() + self.calculer_montant_tva() + FRAIS_PORT, 2
        )
        return self.total

    def valider(self, stock_manager) -> bool:
        if self.statut != "En attente":
            return False
        for ligne in self.lignes:
            if not stock_manager.verifier_stock(ligne.produit_id, ligne.quantite):
                return False
        for ligne in self.lignes:
            stock_manager.deduire_stock(
                ligne.produit_id, ligne.quantite, f"Vente commande {self.numero}"
            )
        self.statut = "Confirmée"
        self.calculer_total()
        return True

    def annuler(self, stock_manager=None) -> bool:
        if self.statut in ("Annulée", "Livrée"):
            return False
        if self.statut == "Confirmée" and stock_manager:
            for ligne in self.lignes:
                stock_manager.reapprovisionner(
                    ligne.produit_id,
                    ligne.quantite,
                    f"Annulation commande {self.numero}",
                )
        self.statut = "Annulée"
        self.total = 0.0
        return True

    def generer_facture(self) -> str:
        self.calculer_total()
        lignes_txt = []
        for i, ligne in enumerate(self.lignes, 1):
            sous_total = ligne.calculer_sous_total()
            lignes_txt.append(
                f"  {i:2d}. {ligne.nom_produit:<30} "
                f"x{ligne.quantite:<3} {ligne.prix_unitaire:>8.2f}€ "
                f"= {sous_total:>8.2f}€"
            )

        reduction_txt = ""
        if self.reduction > 0:
            reduction_txt = (
                f"  Réduction promo ({self.code_promo}) : "
                f"-{self.calculer_reduction_montant():.2f}€\n"
            )

        facture = f"""
╔══════════════════════════════════════════════════════════════╗
║                    TECHSHOP E-COMMERCE                       ║
║              123 Avenue du Commerce, 75001 Paris             ║
║              Tel: 01 23 45 67 89 | SIRET: 123456789        ║
╠══════════════════════════════════════════════════════════════╣
║  FACTURE N° {self.numero:<47} ║
║  Date     : {self.date:<47} ║
║  Client   : {self.nom_client:<47} ║
║  Statut   : {self.statut:<47} ║
╠══════════════════════════════════════════════════════════════╣
║  DÉTAIL DES ARTICLES                                         ║
╠══════════════════════════════════════════════════════════════╣
{chr(10).join(lignes_txt)}
╠══════════════════════════════════════════════════════════════╣
  Sous-total HT          : {self.calculer_sous_total_ht():>10.2f}€
{reduction_txt}  Total HT               : {self.calculer_total_ht():>10.2f}€
  TVA ({int(self.tva * 100)}%)                  : {self.calculer_montant_tva():>10.2f}€
  Frais de port          : {FRAIS_PORT:>10.2f}€
  ─────────────────────────────────────────
  TOTAL TTC              : {self.total:>10.2f}€
╠══════════════════════════════════════════════════════════════╣
║  Merci pour votre confiance !                                ║
╚══════════════════════════════════════════════════════════════╝
"""
        return facture.strip()

    def to_dict(self) -> dict:
        return {
            "numero": self.numero,
            "client_id": self.client_id,
            "nom_client": self.nom_client,
            "date": self.date,
            "lignes": [l.to_dict() for l in self.lignes],
            "statut": self.statut,
            "code_promo": self.code_promo,
            "reduction": self.reduction,
            "tva": self.tva,
            "total": self.total,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Commande":
        lignes = [LigneCommande.from_dict(l) for l in data.get("lignes", [])]
        return cls(
            client_id=data["client_id"],
            lignes=lignes,
            numero=data["numero"],
            date=data.get("date"),
            statut=data.get("statut", "En attente"),
            code_promo=data.get("code_promo", ""),
            reduction=data.get("reduction", 0.0),
            tva=data.get("tva", TVA_TAUX),
            total=data.get("total", 0.0),
            nom_client=data.get("nom_client", ""),
        )
