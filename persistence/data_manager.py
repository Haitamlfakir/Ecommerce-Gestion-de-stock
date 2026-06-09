import csv
import json
import os
from pathlib import Path

from models import (
    Client,
    Commande,
    Promotion,
    Promotion2pour1,
    PromotionMontantFixe,
    PromotionPourcentage,
    Produit,
    StockManager,
)


class DataManager:
    """Singleton — gestion centralisée de la persistance des données."""

    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if self._initialized:
            return
        self._initialized = True
        self.base_dir = Path(__file__).parent.parent / "data"
        self.base_dir.mkdir(exist_ok=True)
        self.stock_manager = StockManager()
        self.clients: dict[str, Client] = {}
        self.commandes: dict[str, Commande] = {}
        self.promotions: dict[str, Promotion] = {}
        self._historique_stock: list[dict] = []

    def _chemin(self, nom: str) -> Path:
        return self.base_dir / nom

    def charger_tout(self) -> None:
        self._charger_produits()
        self._charger_clients()
        self._charger_commandes()
        self._charger_promotions()
        self._charger_historique()
        if not self.stock_manager.produits:
            self._initialiser_donnees_demo()

    def _charger_produits(self) -> None:
        path = self._chemin("produits.json")
        if path.exists():
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            self.stock_manager.charger_produits(data)

    def _charger_clients(self) -> None:
        path = self._chemin("clients.json")
        if path.exists():
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            self.clients = {c["id"]: Client.from_dict(c) for c in data}

    def _charger_commandes(self) -> None:
        path = self._chemin("commandes.json")
        if path.exists():
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            max_num = 0
            for cmd_data in data:
                cmd = Commande.from_dict(cmd_data)
                self.commandes[cmd.numero] = cmd
                try:
                    num = int(cmd.numero.split("-")[-1])
                    max_num = max(max_num, num)
                except ValueError:
                    pass
                client = self.clients.get(cmd.client_id)
                if client and cmd not in client.historique_commandes:
                    client.historique_commandes.append(cmd)
            Commande.init_compteur(max_num)

    def _charger_promotions(self) -> None:
        path = self._chemin("promotions.json")
        if path.exists():
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            for p_data in data:
                promo = Promotion.from_dict(p_data)
                self.promotions[promo.code] = promo

    def _charger_historique(self) -> None:
        path = self._chemin("historique_stock.json")
        if path.exists():
            with open(path, "r", encoding="utf-8") as f:
                self._historique_stock = json.load(f)
            self.stock_manager._historique = list(self._historique_stock)

    def sauvegarder_tout(self) -> None:
        self._sauvegarder_produits()
        self._sauvegarder_clients()
        self._sauvegarder_commandes()
        self._sauvegarder_promotions()
        self._sauvegarder_historique()

    def _sauvegarder_produits(self) -> None:
        with open(self._chemin("produits.json"), "w", encoding="utf-8") as f:
            json.dump(self.stock_manager.exporter_produits(), f, indent=2, ensure_ascii=False)

    def _sauvegarder_clients(self) -> None:
        with open(self._chemin("clients.json"), "w", encoding="utf-8") as f:
            json.dump([c.to_dict() for c in self.clients.values()], f, indent=2, ensure_ascii=False)

    def _sauvegarder_commandes(self) -> None:
        with open(self._chemin("commandes.json"), "w", encoding="utf-8") as f:
            json.dump([c.to_dict() for c in self.commandes.values()], f, indent=2, ensure_ascii=False)

    def _sauvegarder_promotions(self) -> None:
        with open(self._chemin("promotions.json"), "w", encoding="utf-8") as f:
            json.dump([p.to_dict() for p in self.promotions.values()], f, indent=2, ensure_ascii=False)

    def _sauvegarder_historique(self) -> None:
        with open(self._chemin("historique_stock.json"), "w", encoding="utf-8") as f:
            json.dump(self.stock_manager.get_historique()[::-1], f, indent=2, ensure_ascii=False)

    def ajouter_produit(self, produit: Produit) -> None:
        self.stock_manager.ajouter_produit(produit)
        self._sauvegarder_produits()

    def supprimer_produit(self, produit_id: str) -> None:
        self.stock_manager.supprimer_produit(produit_id)
        self._sauvegarder_produits()

    def ajouter_client(self, client: Client) -> None:
        self.clients[client.id] = client
        self._sauvegarder_clients()

    def ajouter_commande(self, commande: Commande) -> None:
        self.commandes[commande.numero] = commande
        client = self.clients.get(commande.client_id)
        if client:
            client.ajouter_commande(commande)
        self._sauvegarder_commandes()
        self._sauvegarder_clients()
        self._sauvegarder_produits()
        self._sauvegarder_historique()

    def mettre_a_jour_commande(self, commande: Commande) -> None:
        self.commandes[commande.numero] = commande
        self._sauvegarder_commandes()
        self._sauvegarder_produits()
        self._sauvegarder_historique()

    def reapprovisionner(self, produit_id: str, quantite: int, motif: str) -> bool:
        ok = self.stock_manager.reapprovisionner(produit_id, quantite, motif)
        if ok:
            self._sauvegarder_produits()
            self._sauvegarder_historique()
        return ok

    def exporter_catalogue_csv(self, chemin: str) -> None:
        with open(chemin, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f, delimiter=";")
            writer.writerow(
                ["ID", "Nom", "Description", "Prix", "Catégorie", "Stock", "Seuil", "Ventes", "Tags"]
            )
            for p in self.stock_manager.produits.values():
                writer.writerow(
                    [
                        p.id,
                        p.nom,
                        p.description,
                        f"{p.prix:.2f}",
                        p.categorie,
                        p.stock,
                        p.seuil_stock,
                        p.ventes_total,
                        ", ".join(p.tags),
                    ]
                )

    def exporter_rapport_ventes_csv(self, chemin: str) -> None:
        with open(chemin, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f, delimiter=";")
            writer.writerow(
                ["N° Commande", "Date", "Client", "Statut", "Total TTC", "Code Promo"]
            )
            for cmd in sorted(self.commandes.values(), key=lambda c: c.date, reverse=True):
                if cmd.statut != "Annulée":
                    writer.writerow(
                        [
                            cmd.numero,
                            cmd.date,
                            cmd.nom_client,
                            cmd.statut,
                            f"{cmd.calculer_total():.2f}",
                            cmd.code_promo,
                        ]
                    )

    def exporter_inventaire_csv(self, chemin: str) -> None:
        with open(chemin, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f, delimiter=";")
            writer.writerow(["ID", "Nom", "Catégorie", "Stock", "Seuil", "Niveau", "Valeur Stock"])
            for p in self.stock_manager.produits.values():
                writer.writerow(
                    [
                        p.id,
                        p.nom,
                        p.categorie,
                        p.stock,
                        p.seuil_stock,
                        p.niveau_stock(),
                        f"{p.stock * p.prix:.2f}",
                    ]
                )

    def _initialiser_donnees_demo(self) -> None:
        produits_demo = [
            Produit("P001", "Smartphone XPro", "Smartphone 6.5\" 128Go", 699.99, "Électronique", 25, 5, 42, ["tech", "mobile"]),
            Produit("P002", "Casque Bluetooth", "Casque sans fil ANC", 149.99, "Électronique", 3, 10, 78, ["audio"]),
            Produit("P003", "T-shirt Coton Bio", "T-shirt unisexe 100% coton", 29.99, "Vêtements", 50, 15, 120, ["mode", "bio"]),
            Produit("P004", "Jean Slim Fit", "Jean stretch confortable", 59.99, "Vêtements", 0, 8, 95, ["mode"]),
            Produit("P005", "Café Arabica 1kg", "Café en grains premium", 18.50, "Alimentation", 30, 10, 200, ["bio", "café"]),
            Produit("P006", "Lampe LED Design", "Lampe de bureau LED dimmable", 45.00, "Maison", 12, 5, 35, ["déco"]),
            Produit("P007", "Raquette Tennis Pro", "Raquette graphite légère", 189.00, "Sport", 8, 3, 22, ["tennis"]),
            Produit("P008", "Montre Connectée", "Montre fitness GPS", 249.99, "Électronique", 15, 5, 56, ["tech", "sport"]),
        ]
        for p in produits_demo:
            self.stock_manager.ajouter_produit(p)

        clients_demo = [
            Client("C001", "Dupont", "Marie", "marie.dupont@email.com", "0612345678", 85),
            Client("C002", "Martin", "Pierre", "pierre.martin@email.com", "0698765432", 220),
            Client("C003", "Bernard", "Sophie", "sophie.bernard@email.com", "0655443322", 510),
        ]
        for c in clients_demo:
            self.clients[c.id] = c

        promos_demo = [
            PromotionPourcentage("PROMO10", 10, "01/01/2025", "31/12/2026", ["Électronique"]),
            PromotionMontantFixe("REDUC20", 20, "01/01/2025", "31/12/2026"),
            Promotion2pour1("DEUXPOUR1", "01/01/2025", "31/12/2026", ["Vêtements"]),
        ]
        for promo in promos_demo:
            self.promotions[promo.code] = promo

        self.sauvegarder_tout()
