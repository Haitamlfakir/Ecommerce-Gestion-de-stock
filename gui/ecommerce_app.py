import tkinter as tk
from tkinter import ttk, messagebox, filedialog

from models import (
    Client,
    Commande,
    LigneCommande,
    Produit,
    Promotion2pour1,
    PromotionMontantFixe,
    PromotionPourcentage,
)
from persistence.data_manager import DataManager


class ECommerceApp:
    """Application principale Tkinter — plateforme e-commerce avec gestion de stock."""

    COULEURS = {
        "rupture": "#ffcccc",
        "alerte": "#fff3cd",
        "ok": "#d4edda",
        "statut": {
            "En attente": "#fff3cd",
            "Confirmée": "#cce5ff",
            "Expédiée": "#d1ecf1",
            "Livrée": "#d4edda",
            "Annulée": "#f8d7da",
        },
    }

    def __init__(self):
        self.dm = DataManager()
        self.dm.charger_tout()
        self.stock = self.dm.stock_manager
        self.promotions = self.dm.promotions
        self.panier: list[LigneCommande] = []
        self.client_commande = None
        self.reduction_promo = 0.0
        self.code_promo_actif = ""
        self._tri_colonne = {}
        self._tri_asc = True
        self._alerte_visible = True

        self.root = tk.Tk()
        self.root.title("Ecommerce & Gestion de Stock")
        self.root.geometry("1280x780")
        self.root.minsize(1100, 650)

        self._creer_styles()
        self._creer_interface()
        self.actualiser_catalogue()
        self._demarrer_alertes()

    def _creer_styles(self):
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("Title.TLabel", font=("Segoe UI", 14, "bold"))
        style.configure("KPI.TLabel", font=("Segoe UI", 11, "bold"), foreground="#2c3e50")
        style.configure("Alert.TLabel", font=("Segoe UI", 10, "bold"), foreground="red")
        style.configure("Treeview", rowheight=26, font=("Segoe UI", 9))
        style.configure("Treeview.Heading", font=("Segoe UI", 9, "bold"))

    def _creer_interface(self):
        header = ttk.Frame(self.root, padding=8)
        header.pack(fill=tk.X)
        ttk.Label(header, text="TechShop E-Commerce", style="Title.TLabel").pack(side=tk.LEFT)
        self.lbl_alerte = ttk.Label(header, text="", style="Alert.TLabel")
        self.lbl_alerte.pack(side=tk.RIGHT, padx=10)
        ttk.Button(header, text="Sauvegarder", command=self._sauvegarder).pack(side=tk.RIGHT)

        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill=tk.BOTH, expand=True, padx=8, pady=(0, 4))

        self._onglet_catalogue()
        self._onglet_stock()
        self._onglet_clients()
        self._onglet_commandes()
        self._onglet_statistiques()

        self._frame_panier()

    def _frame_panier(self):
        frame = ttk.LabelFrame(self.root, text="Panier (double-clic catalogue pour ajouter)", padding=6)
        frame.pack(fill=tk.X, padx=8, pady=4)

        inner = ttk.Frame(frame)
        inner.pack(fill=tk.X)

        self.listbox_panier = tk.Listbox(inner, height=3, font=("Segoe UI", 9))
        self.listbox_panier.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 8))

        ctrl = ttk.Frame(inner)
        ctrl.pack(side=tk.RIGHT)

        ttk.Label(ctrl, text="Qté:").grid(row=0, column=0, padx=2)
        self.spin_qte_panier = ttk.Spinbox(ctrl, from_=1, to=99, width=5)
        self.spin_qte_panier.set(1)
        self.spin_qte_panier.grid(row=0, column=1, padx=2)

        ttk.Button(ctrl, text="Retirer", command=self._retirer_du_panier).grid(row=0, column=2, padx=4)
        ttk.Button(ctrl, text="Vider", command=self._vider_panier).grid(row=0, column=3, padx=2)
        ttk.Button(ctrl, text="Commander →", command=self._ouvrir_formulaire_commande).grid(
            row=0, column=4, padx=4
        )

        self.lbl_total_panier = ttk.Label(frame, text="Total panier HT : 0.00 €", font=("Segoe UI", 10, "bold"))
        self.lbl_total_panier.pack(anchor=tk.E, pady=(4, 0))

    # ── ONGLET CATALOGUE ──────────────────────────────────────────────

    def _onglet_catalogue(self):
        tab = ttk.Frame(self.notebook, padding=8)
        self.notebook.add(tab, text="  Catalogue  ")

        filtres = ttk.Frame(tab)
        filtres.pack(fill=tk.X, pady=(0, 6))

        ttk.Label(filtres, text="Catégorie:").pack(side=tk.LEFT)
        self.combo_cat = ttk.Combobox(filtres, width=15, state="readonly")
        self.combo_cat.pack(side=tk.LEFT, padx=4)
        self.combo_cat.bind("<<ComboboxSelected>>", lambda e: self.actualiser_catalogue())

        ttk.Label(filtres, text="Recherche:").pack(side=tk.LEFT, padx=(12, 0))
        self.entry_recherche = ttk.Entry(filtres, width=25)
        self.entry_recherche.pack(side=tk.LEFT, padx=4)
        self.entry_recherche.bind("<KeyRelease>", lambda e: self.actualiser_catalogue())

        ttk.Label(filtres, text="Prix min:").pack(side=tk.LEFT, padx=(12, 0))
        self.entry_prix_min = ttk.Entry(filtres, width=8)
        self.entry_prix_min.pack(side=tk.LEFT, padx=2)
        self.entry_prix_min.bind("<KeyRelease>", lambda e: self.actualiser_catalogue())

        ttk.Label(filtres, text="max:").pack(side=tk.LEFT)
        self.entry_prix_max = ttk.Entry(filtres, width=8)
        self.entry_prix_max.pack(side=tk.LEFT, padx=2)
        self.entry_prix_max.bind("<KeyRelease>", lambda e: self.actualiser_catalogue())

        btns = ttk.Frame(filtres)
        btns.pack(side=tk.RIGHT)
        ttk.Button(btns, text="Ajouter", command=self._ajouter_produit_dialog).pack(side=tk.LEFT, padx=2)
        ttk.Button(btns, text="Modifier", command=self._modifier_produit_dialog).pack(side=tk.LEFT, padx=2)
        ttk.Button(btns, text="Supprimer", command=self._supprimer_produit).pack(side=tk.LEFT, padx=2)
        ttk.Button(btns, text="Export CSV", command=self._export_catalogue).pack(side=tk.LEFT, padx=2)

        content = ttk.Frame(tab)
        content.pack(fill=tk.BOTH, expand=True)

        cols = ("id", "nom", "prix", "categorie", "stock", "ventes", "tags")
        self.tree_catalogue = ttk.Treeview(content, columns=cols, show="headings", selectmode="browse")
        headers = {
            "id": ("ID", 60),
            "nom": ("Nom", 200),
            "prix": ("Prix (€)", 80),
            "categorie": ("Catégorie", 110),
            "stock": ("Stock", 60),
            "ventes": ("Ventes", 70),
            "tags": ("Tags", 150),
        }
        for col, (text, width) in headers.items():
            self.tree_catalogue.heading(col, text=text, command=lambda c=col: self._trier_treeview(self.tree_catalogue, c))
            self.tree_catalogue.column(col, width=width, anchor=tk.CENTER if col != "nom" else tk.W)

        scroll = ttk.Scrollbar(content, orient=tk.VERTICAL, command=self.tree_catalogue.yview)
        self.tree_catalogue.configure(yscrollcommand=scroll.set)
        self.tree_catalogue.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scroll.pack(side=tk.RIGHT, fill=tk.Y)

        self.tree_catalogue.bind("<<TreeviewSelect>>", self._apercu_produit)
        self.tree_catalogue.bind("<Double-1>", self._ajouter_au_panier_depuis_catalogue)

        apercu_frame = ttk.LabelFrame(tab, text="Aperçu produit", padding=6)
        apercu_frame.pack(fill=tk.X, pady=(6, 0))
        self.text_apercu = tk.Text(apercu_frame, height=4, font=("Segoe UI", 9), state=tk.DISABLED, wrap=tk.WORD)
        self.text_apercu.pack(fill=tk.X)

    def actualiser_catalogue(self):
        cats = ["Toutes"] + self.stock.get_categories()
        self.combo_cat["values"] = cats
        if not self.combo_cat.get():
            self.combo_cat.set("Toutes")

        recherche = self.entry_recherche.get().lower().strip()
        cat_filtre = self.combo_cat.get()
        prix_min = self._parse_float(self.entry_prix_min.get(), 0)
        prix_max = self._parse_float(self.entry_prix_max.get(), float("inf"))

        for item in self.tree_catalogue.get_children():
            self.tree_catalogue.delete(item)

        for produit in self.stock.produits.values():
            if cat_filtre != "Toutes" and produit.categorie != cat_filtre:
                continue
            if recherche and recherche not in produit.nom.lower() and recherche not in produit.categorie.lower():
                if not any(recherche in t.lower() for t in produit.tags):
                    continue
            if not (prix_min <= produit.prix <= prix_max):
                continue

            tags = ", ".join(produit.tags)
            niveau = produit.niveau_stock()
            self.tree_catalogue.insert(
                "",
                tk.END,
                iid=produit.id,
                values=(
                    produit.id,
                    produit.nom,
                    f"{produit.prix:.2f}",
                    produit.categorie,
                    produit.stock,
                    produit.ventes_total,
                    tags,
                ),
                tags=(niveau,),
            )

        self.tree_catalogue.tag_configure("rupture", background=self.COULEURS["rupture"])
        self.tree_catalogue.tag_configure("alerte", background=self.COULEURS["alerte"])
        self.tree_catalogue.tag_configure("ok", background=self.COULEURS["ok"])

    def _apercu_produit(self, event=None):
        sel = self.tree_catalogue.selection()
        if not sel:
            return
        produit = self.stock.get_produit(sel[0])
        if not produit:
            return
        texte = (
            f"{produit.nom} — {produit.prix:.2f}€ | Stock: {produit.stock} "
            f"(seuil: {produit.seuil_stock}) | {produit.categorie}\n"
            f"{produit.description}\n"
            f"Tags: {', '.join(produit.tags) or 'aucun'} | "
            f"Statut: {'RUPTURE' if produit.est_en_rupture() else 'Sous seuil' if produit.est_sous_seuil() else 'OK'}"
        )
        self.text_apercu.config(state=tk.NORMAL)
        self.text_apercu.delete("1.0", tk.END)
        self.text_apercu.insert(tk.END, texte)
        self.text_apercu.config(state=tk.DISABLED)

    def _ajouter_produit_dialog(self):
        self._dialogue_produit()

    def _modifier_produit_dialog(self):
        sel = self.tree_catalogue.selection()
        if not sel:
            messagebox.showwarning("Sélection", "Sélectionnez un produit à modifier.")
            return
        produit = self.stock.get_produit(sel[0])
        if produit:
            self._dialogue_produit(produit)

    def _dialogue_produit(self, produit: Produit | None = None):
        dlg = tk.Toplevel(self.root)
        dlg.title("Modifier produit" if produit else "Ajouter produit")
        dlg.geometry("420x420")
        dlg.transient(self.root)
        dlg.grab_set()

        fields = {}
        labels = [
            ("ID", "id", produit.id if produit else f"P{len(self.stock.produits)+1:03d}"),
            ("Nom", "nom", produit.nom if produit else ""),
            ("Description", "description", produit.description if produit else ""),
            ("Prix (€)", "prix", str(produit.prix) if produit else ""),
            ("Catégorie", "categorie", produit.categorie if produit else "Électronique"),
            ("Stock", "stock", str(produit.stock) if produit else "0"),
            ("Seuil stock", "seuil", str(produit.seuil_stock) if produit else "5"),
            ("Tags (virgules)", "tags", ", ".join(produit.tags) if produit else ""),
        ]

        for i, (label, key, default) in enumerate(labels):
            ttk.Label(dlg, text=label).grid(row=i, column=0, padx=8, pady=4, sticky=tk.W)
            entry = ttk.Entry(dlg, width=35)
            entry.insert(0, default)
            if produit and key == "id":
                entry.config(state=tk.DISABLED)
            entry.grid(row=i, column=1, padx=8, pady=4)
            fields[key] = entry

        def sauver():
            try:
                prix = float(fields["prix"].get())
                stock_val = int(fields["stock"].get())
                seuil = int(fields["seuil"].get())
                if prix <= 0:
                    raise ValueError("Le prix doit être > 0")
                if stock_val < 0:
                    raise ValueError("Le stock doit être >= 0")
                tags = [t.strip() for t in fields["tags"].get().split(",") if t.strip()]

                if produit:
                    produit.nom = fields["nom"].get()
                    produit.description = fields["description"].get()
                    produit.prix = prix
                    produit.categorie = fields["categorie"].get()
                    produit.seuil_stock = seuil
                    produit.tags = tags
                    if stock_val != produit.stock:
                        diff = stock_val - produit.stock
                        if diff > 0:
                            self.stock.reapprovisionner(produit.id, diff, "Ajustement manuel")
                        else:
                            self.stock.deduire_stock(produit.id, -diff, "Ajustement manuel")
                else:
                    pid = fields["id"].get()
                    if pid in self.stock.produits:
                        messagebox.showerror("Erreur", "Cet ID existe déjà.")
                        return
                    nouveau = Produit(
                        pid,
                        fields["nom"].get(),
                        fields["description"].get(),
                        prix,
                        fields["categorie"].get(),
                        stock_val,
                        seuil,
                        tags=tags,
                    )
                    self.dm.ajouter_produit(nouveau)

                self.dm.sauvegarder_tout()
                self.actualiser_catalogue()
                self._actualiser_stock()
                dlg.destroy()
            except ValueError as e:
                messagebox.showerror("Validation", str(e))

        ttk.Button(dlg, text="Enregistrer", command=sauver).grid(row=len(labels), column=0, columnspan=2, pady=12)

    def _supprimer_produit(self):
        sel = self.tree_catalogue.selection()
        if not sel:
            messagebox.showwarning("Sélection", "Sélectionnez un produit.")
            return
        if messagebox.askyesno("Confirmation", "Supprimer ce produit ?"):
            self.dm.supprimer_produit(sel[0])
            self.actualiser_catalogue()
            self._actualiser_stock()

    def _export_catalogue(self):
        path = filedialog.asksaveasfilename(
            defaultextension=".csv", filetypes=[("CSV", "*.csv")], title="Exporter le catalogue"
        )
        if path:
            self.dm.exporter_catalogue_csv(path)
            messagebox.showinfo("Export", f"Catalogue exporté :\n{path}")

    # ── ONGLET STOCK ──────────────────────────────────────────────────

    def _onglet_stock(self):
        tab = ttk.Frame(self.notebook, padding=8)
        self.notebook.add(tab, text="  Stock  ")

        top = ttk.Frame(tab)
        top.pack(fill=tk.X, pady=(0, 6))
        ttk.Button(top, text="Réapprovisionner", command=self._reapprovisionner_dialog).pack(side=tk.LEFT)
        ttk.Button(top, text="Export inventaire CSV", command=self._export_inventaire).pack(side=tk.LEFT, padx=8)

        cols = ("id", "nom", "stock", "seuil", "niveau", "valeur")
        self.tree_stock = ttk.Treeview(tab, columns=cols, show="headings", height=10)
        for col, text, w in [
            ("id", "ID", 60),
            ("nom", "Produit", 220),
            ("stock", "Stock", 70),
            ("seuil", "Seuil", 70),
            ("niveau", "Niveau", 90),
            ("valeur", "Valeur (€)", 100),
        ]:
            self.tree_stock.heading(col, text=text)
            self.tree_stock.column(col, width=w, anchor=tk.CENTER)

        self.tree_stock.pack(fill=tk.BOTH, expand=True)

        hist_frame = ttk.LabelFrame(tab, text="Historique des mouvements", padding=6)
        hist_frame.pack(fill=tk.BOTH, expand=True, pady=(8, 0))

        cols_h = ("date", "produit", "type", "qte", "motif", "stock_apres")
        self.tree_historique = ttk.Treeview(hist_frame, columns=cols_h, show="headings", height=8)
        for col, text, w in [
            ("date", "Date", 130),
            ("produit", "Produit", 180),
            ("type", "Type", 80),
            ("qte", "Quantité", 70),
            ("motif", "Motif", 200),
            ("stock_apres", "Stock après", 80),
        ]:
            self.tree_historique.heading(col, text=text)
            self.tree_historique.column(col, width=w)

        scroll_h = ttk.Scrollbar(hist_frame, orient=tk.VERTICAL, command=self.tree_historique.yview)
        self.tree_historique.configure(yscrollcommand=scroll_h.set)
        self.tree_historique.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scroll_h.pack(side=tk.RIGHT, fill=tk.Y)

        self._actualiser_stock()

    def _actualiser_stock(self):
        for item in self.tree_stock.get_children():
            self.tree_stock.delete(item)

        for produit in self.stock.produits.values():
            niveau = produit.niveau_stock()
            labels = {"rupture": "RUPTURE", "alerte": "ALERTE", "ok": "OK"}
            self.tree_stock.insert(
                "",
                tk.END,
                iid=produit.id,
                values=(
                    produit.id,
                    produit.nom,
                    produit.stock,
                    produit.seuil_stock,
                    labels[niveau],
                    f"{produit.stock * produit.prix:.2f}",
                ),
                tags=(niveau,),
            )

        self.tree_stock.tag_configure("rupture", background=self.COULEURS["rupture"])
        self.tree_stock.tag_configure("alerte", background=self.COULEURS["alerte"])
        self.tree_stock.tag_configure("ok", background=self.COULEURS["ok"])

        for item in self.tree_historique.get_children():
            self.tree_historique.delete(item)

        for mvt in self.stock.get_historique()[:100]:
            self.tree_historique.insert(
                "",
                tk.END,
                values=(
                    mvt["date"],
                    mvt["produit_nom"],
                    mvt["type"].upper(),
                    mvt["quantite"],
                    mvt["motif"],
                    mvt["stock_apres"],
                ),
            )

        self._mettre_a_jour_alerte()

    def _reapprovisionner_dialog(self):
        sel = self.tree_stock.selection()
        if not sel:
            messagebox.showwarning("Sélection", "Sélectionnez un produit dans le stock.")
            return
        produit = self.stock.get_produit(sel[0])
        if not produit:
            return

        dlg = tk.Toplevel(self.root)
        dlg.title(f"Réapprovisionner — {produit.nom}")
        dlg.geometry("350x180")
        dlg.transient(self.root)
        dlg.grab_set()

        ttk.Label(dlg, text=f"Produit : {produit.nom} (stock actuel : {produit.stock})").pack(pady=8)
        frame = ttk.Frame(dlg)
        frame.pack(pady=4)
        ttk.Label(frame, text="Quantité:").grid(row=0, column=0, padx=4)
        spin = ttk.Spinbox(frame, from_=1, to=9999, width=8)
        spin.set(10)
        spin.grid(row=0, column=1, padx=4)
        ttk.Label(frame, text="Motif:").grid(row=1, column=0, padx=4, pady=6)
        entry_motif = ttk.Entry(frame, width=25)
        entry_motif.insert(0, "Réapprovisionnement")
        entry_motif.grid(row=1, column=1, padx=4, pady=6)

        def valider():
            qte = int(spin.get())
            motif = entry_motif.get() or "Réapprovisionnement"
            if self.dm.reapprovisionner(produit.id, qte, motif):
                self._actualiser_stock()
                self.actualiser_catalogue()
                dlg.destroy()
                messagebox.showinfo("Stock", f"+{qte} unités ajoutées à {produit.nom}")

        ttk.Button(dlg, text="Valider", command=valider).pack(pady=10)

    def _export_inventaire(self):
        path = filedialog.asksaveasfilename(
            defaultextension=".csv", filetypes=[("CSV", "*.csv")], title="Exporter l'inventaire"
        )
        if path:
            self.dm.exporter_inventaire_csv(path)
            messagebox.showinfo("Export", f"Inventaire exporté :\n{path}")

    # ── ONGLET CLIENTS ────────────────────────────────────────────────

    def _onglet_clients(self):
        tab = ttk.Frame(self.notebook, padding=8)
        self.notebook.add(tab, text="  Clients  ")

        btns = ttk.Frame(tab)
        btns.pack(fill=tk.X, pady=(0, 6))
        ttk.Button(btns, text="Ajouter client", command=self._ajouter_client_dialog).pack(side=tk.LEFT)
        ttk.Button(btns, text="Modifier", command=self._modifier_client_dialog).pack(side=tk.LEFT, padx=4)

        cols = ("id", "nom", "email", "telephone", "points", "statut", "commandes")
        self.tree_clients = ttk.Treeview(tab, columns=cols, show="headings")
        for col, text, w in [
            ("id", "ID", 60),
            ("nom", "Nom complet", 180),
            ("email", "Email", 200),
            ("telephone", "Téléphone", 110),
            ("points", "Points fidélité", 100),
            ("statut", "Statut VIP", 90),
            ("commandes", "Nb commandes", 100),
        ]:
            self.tree_clients.heading(col, text=text)
            self.tree_clients.column(col, width=w)

        self.tree_clients.pack(fill=tk.BOTH, expand=True)
        self.tree_clients.bind("<<TreeviewSelect>>", self._profil_client)

        profil = ttk.LabelFrame(tab, text="Profil client", padding=6)
        profil.pack(fill=tk.X, pady=(6, 0))
        self.lbl_profil = ttk.Label(profil, text="Sélectionnez un client", wraplength=900)
        self.lbl_profil.pack(anchor=tk.W)

        self._actualiser_clients()

    def _actualiser_clients(self):
        for item in self.tree_clients.get_children():
            self.tree_clients.delete(item)
        for client in self.dm.clients.values():
            self.tree_clients.insert(
                "",
                tk.END,
                iid=client.id,
                values=(
                    client.id,
                    client.nom_complet,
                    client.email,
                    client.telephone,
                    client.points_fidelite,
                    client.calculer_statut_vip(),
                    len(client.historique_commandes),
                ),
            )

    def _profil_client(self, event=None):
        sel = self.tree_clients.selection()
        if not sel:
            return
        client = self.dm.clients.get(sel[0])
        if not client:
            return
        total_depense = sum(c.total for c in client.historique_commandes if c.statut != "Annulée")
        self.lbl_profil.config(
            text=(
                f"{client.nom_complet} | {client.email} | {client.telephone}\n"
                f"Points fidélité : {client.points_fidelite} (1 pt / 10€) | "
                f"Statut VIP : {client.calculer_statut_vip()} | "
                f"Total dépensé : {total_depense:.2f}€ | "
                f"Commandes : {len(client.historique_commandes)}"
            )
        )

    def _ajouter_client_dialog(self):
        self._dialogue_client()

    def _modifier_client_dialog(self):
        sel = self.tree_clients.selection()
        if not sel:
            messagebox.showwarning("Sélection", "Sélectionnez un client.")
            return
        client = self.dm.clients.get(sel[0])
        if client:
            self._dialogue_client(client)

    def _dialogue_client(self, client: Client | None = None):
        dlg = tk.Toplevel(self.root)
        dlg.title("Modifier client" if client else "Ajouter client")
        dlg.geometry("380x280")
        dlg.transient(self.root)
        dlg.grab_set()

        fields = {}
        data = [
            ("ID", "id", client.id if client else f"C{len(self.dm.clients)+1:03d}"),
            ("Nom", "nom", client.nom if client else ""),
            ("Prénom", "prenom", client.prenom if client else ""),
            ("Email", "email", client.email if client else ""),
            ("Téléphone", "telephone", client.telephone if client else ""),
        ]
        for i, (label, key, default) in enumerate(data):
            ttk.Label(dlg, text=label).grid(row=i, column=0, padx=8, pady=4, sticky=tk.W)
            e = ttk.Entry(dlg, width=30)
            e.insert(0, default)
            if client and key == "id":
                e.config(state=tk.DISABLED)
            e.grid(row=i, column=1, padx=8, pady=4)
            fields[key] = e

        def sauver():
            if client:
                client.nom = fields["nom"].get()
                client.prenom = fields["prenom"].get()
                client.email = fields["email"].get()
                client.telephone = fields["telephone"].get()
            else:
                cid = fields["id"].get()
                if cid in self.dm.clients:
                    messagebox.showerror("Erreur", "Cet ID existe déjà.")
                    return
                self.dm.ajouter_client(
                    Client(
                        cid,
                        fields["nom"].get(),
                        fields["prenom"].get(),
                        fields["email"].get(),
                        fields["telephone"].get(),
                    )
                )
            self.dm.sauvegarder_tout()
            self._actualiser_clients()
            dlg.destroy()

        ttk.Button(dlg, text="Enregistrer", command=sauver).grid(row=len(data), column=0, columnspan=2, pady=12)

    # ── ONGLET COMMANDES ──────────────────────────────────────────────

    def _onglet_commandes(self):
        tab = ttk.Frame(self.notebook, padding=8)
        self.notebook.add(tab, text="  Commandes  ")

        top = ttk.Frame(tab)
        top.pack(fill=tk.X, pady=(0, 6))
        ttk.Button(top, text="Nouvelle commande", command=self._ouvrir_formulaire_commande).pack(side=tk.LEFT)
        ttk.Button(top, text="Export ventes CSV", command=self._export_ventes).pack(side=tk.LEFT, padx=8)

        cols = ("numero", "date", "client", "statut", "total", "promo")
        self.tree_commandes = ttk.Treeview(tab, columns=cols, show="headings", height=12)
        for col, text, w in [
            ("numero", "N° Commande", 160),
            ("date", "Date", 130),
            ("client", "Client", 160),
            ("statut", "Statut", 100),
            ("total", "Total TTC", 90),
            ("promo", "Code promo", 100),
        ]:
            self.tree_commandes.heading(col, text=text)
            self.tree_commandes.column(col, width=w)

        self.tree_commandes.pack(fill=tk.BOTH, expand=True)

        ctrl = ttk.Frame(tab)
        ctrl.pack(fill=tk.X, pady=6)
        ttk.Label(ctrl, text="Changer statut:").pack(side=tk.LEFT)
        self.combo_statut = ttk.Combobox(
            ctrl, values=["En attente", "Confirmée", "Expédiée", "Livrée", "Annulée"], width=12, state="readonly"
        )
        self.combo_statut.pack(side=tk.LEFT, padx=4)
        ttk.Button(ctrl, text="Appliquer", command=self._changer_statut_commande).pack(side=tk.LEFT, padx=4)
        ttk.Button(ctrl, text="Facture", command=self._afficher_facture).pack(side=tk.LEFT, padx=8)
        ttk.Button(ctrl, text="Annuler commande", command=self._annuler_commande).pack(side=tk.LEFT)

        for statut, couleur in self.COULEURS["statut"].items():
            self.tree_commandes.tag_configure(statut, background=couleur)

        self._actualiser_commandes()

    def _actualiser_commandes(self):
        for item in self.tree_commandes.get_children():
            self.tree_commandes.delete(item)
        for cmd in sorted(self.dm.commandes.values(), key=lambda c: c.date, reverse=True):
            cmd.calculer_total()
            self.tree_commandes.insert(
                "",
                tk.END,
                iid=cmd.numero,
                values=(
                    cmd.numero,
                    cmd.date,
                    cmd.nom_client,
                    cmd.statut,
                    f"{cmd.total:.2f} €",
                    cmd.code_promo or "—",
                ),
                tags=(cmd.statut,),
            )

    def _ouvrir_formulaire_commande(self):
        if not self.panier:
            messagebox.showwarning("Panier vide", "Ajoutez des produits au panier d'abord.")
            return

        dlg = tk.Toplevel(self.root)
        dlg.title("Nouvelle commande")
        dlg.geometry("520x480")
        dlg.transient(self.root)
        dlg.grab_set()

        ttk.Label(dlg, text="Client:").grid(row=0, column=0, padx=8, pady=6, sticky=tk.W)
        clients_list = [f"{c.id} — {c.nom_complet}" for c in self.dm.clients.values()]
        combo_client = ttk.Combobox(dlg, values=clients_list, width=40, state="readonly")
        if clients_list:
            combo_client.set(clients_list[0])
        combo_client.grid(row=0, column=1, padx=8, pady=6)

        ttk.Label(dlg, text="Articles du panier:").grid(row=1, column=0, columnspan=2, padx=8, sticky=tk.W)
        listbox = tk.Listbox(dlg, height=8, width=60)
        listbox.grid(row=2, column=0, columnspan=2, padx=8, pady=4)

        for ligne in self.panier:
            listbox.insert(
                tk.END,
                f"{ligne.nom_produit} x{ligne.quantite} — {ligne.calculer_sous_total():.2f}€",
            )

        promo_frame = ttk.Frame(dlg)
        promo_frame.grid(row=3, column=0, columnspan=2, padx=8, pady=6, sticky=tk.W)
        ttk.Label(promo_frame, text="Code promo:").pack(side=tk.LEFT)
        entry_promo = ttk.Entry(promo_frame, width=15)
        entry_promo.pack(side=tk.LEFT, padx=4)

        lbl_totaux = ttk.Label(dlg, text="", font=("Segoe UI", 10))
        lbl_totaux.grid(row=4, column=0, columnspan=2, padx=8, pady=6, sticky=tk.W)

        reduction = [0.0]
        code_applique = [""]

        def recalculer():
            sous_total = sum(l.calculer_sous_total() for l in self.panier)
            red_montant = sous_total * reduction[0] / 100
            ht = sous_total - red_montant
            tva = ht * 0.20
            ttc = ht + tva + 5.90
            lbl_totaux.config(
                text=(
                    f"Sous-total HT : {sous_total:.2f}€\n"
                    f"Réduction ({reduction[0]:.0f}%) : -{red_montant:.2f}€\n"
                    f"Total HT : {ht:.2f}€ | TVA 20% : {tva:.2f}€ | Port : 5.90€\n"
                    f"TOTAL TTC : {ttc:.2f}€"
                )
            )

        def appliquer_promo():
            code = entry_promo.get().strip().upper()
            promo = self.promotions.get(code)
            if not promo or not promo.est_valide():
                messagebox.showerror("Promo", "Code promo invalide ou expiré.")
                return
            sous_total = sum(l.calculer_sous_total() for l in self.panier)
            if isinstance(promo, PromotionPourcentage):
                reduction[0] = promo.get_reduction_pourcentage()
            elif isinstance(promo, PromotionMontantFixe):
                reduction[0] = promo.get_reduction_pourcentage(sous_total)
            elif isinstance(promo, Promotion2pour1):
                total_red = 0
                for l in self.panier:
                    p = self.stock.get_produit(l.produit_id)
                    if p and promo.est_valide(p.categorie):
                        montant = l.calculer_sous_total()
                        reduit = promo.appliquer(montant, l.quantite)
                        total_red += montant - reduit
                if sous_total > 0:
                    reduction[0] = (total_red / sous_total) * 100
            code_applique[0] = code
            recalculer()
            messagebox.showinfo("Promo", f"Code {code} appliqué ! Réduction : {reduction[0]:.1f}%")

        ttk.Button(promo_frame, text="Appliquer", command=appliquer_promo).pack(side=tk.LEFT, padx=4)
        recalculer()

        def valider_commande():
            if not combo_client.get():
                messagebox.showerror("Erreur", "Sélectionnez un client.")
                return
            client_id = combo_client.get().split(" — ")[0]
            client = self.dm.clients.get(client_id)
            if not client:
                return

            for ligne in self.panier:
                if not self.stock.verifier_stock(ligne.produit_id, ligne.quantite):
                    p = self.stock.get_produit(ligne.produit_id)
                    messagebox.showerror(
                        "Stock insuffisant",
                        f"Stock insuffisant pour {p.nom if p else ligne.produit_id}",
                    )
                    return

            cmd = Commande(
                client_id=client_id,
                lignes=list(self.panier),
                code_promo=code_applique[0],
                reduction=reduction[0],
                nom_client=client.nom_complet,
            )
            if cmd.valider(self.stock):
                self.dm.ajouter_commande(cmd)
                self._vider_panier()
                self._actualiser_commandes()
                self._actualiser_stock()
                self.actualiser_catalogue()
                self._actualiser_clients()
                self._actualiser_statistiques()
                dlg.destroy()
                messagebox.showinfo("Commande", f"Commande {cmd.numero} validée !\nTotal : {cmd.total:.2f}€ TTC")
            else:
                messagebox.showerror("Erreur", "Impossible de valider la commande.")

        ttk.Button(dlg, text="Valider la commande", command=valider_commande).grid(
            row=5, column=0, columnspan=2, pady=12
        )

    def _changer_statut_commande(self):
        sel = self.tree_commandes.selection()
        if not sel:
            messagebox.showwarning("Sélection", "Sélectionnez une commande.")
            return
        nouveau = self.combo_statut.get()
        if not nouveau:
            return
        cmd = self.dm.commandes.get(sel[0])
        if not cmd:
            return
        if nouveau == "Annulée":
            cmd.annuler(self.stock)
        else:
            cmd.statut = nouveau
        self.dm.mettre_a_jour_commande(cmd)
        self._actualiser_commandes()
        self._actualiser_stock()
        self.actualiser_catalogue()

    def _annuler_commande(self):
        sel = self.tree_commandes.selection()
        if not sel:
            return
        cmd = self.dm.commandes.get(sel[0])
        if cmd and messagebox.askyesno("Annulation", f"Annuler la commande {cmd.numero} ?"):
            cmd.annuler(self.stock)
            self.dm.mettre_a_jour_commande(cmd)
            self._actualiser_commandes()
            self._actualiser_stock()
            self.actualiser_catalogue()

    def _afficher_facture(self):
        sel = self.tree_commandes.selection()
        if not sel:
            messagebox.showwarning("Sélection", "Sélectionnez une commande.")
            return
        cmd = self.dm.commandes.get(sel[0])
        if not cmd:
            return

        dlg = tk.Toplevel(self.root)
        dlg.title(f"Facture — {cmd.numero}")
        dlg.geometry("620x520")

        text = tk.Text(dlg, font=("Courier New", 10), wrap=tk.NONE, state=tk.DISABLED)
        scroll_y = ttk.Scrollbar(dlg, orient=tk.VERTICAL, command=text.yview)
        scroll_x = ttk.Scrollbar(dlg, orient=tk.HORIZONTAL, command=text.xview)
        text.configure(yscrollcommand=scroll_y.set, xscrollcommand=scroll_x.set)

        text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scroll_y.pack(side=tk.RIGHT, fill=tk.Y)
        scroll_x.pack(side=tk.BOTTOM, fill=tk.X)

        facture = cmd.generer_facture()
        text.config(state=tk.NORMAL)
        text.insert(tk.END, facture)
        text.config(state=tk.DISABLED)

        def exporter():
            path = filedialog.asksaveasfilename(
                defaultextension=".txt",
                filetypes=[("Texte", "*.txt")],
                initialfile=f"facture_{cmd.numero}.txt",
                title="Exporter la facture",
            )
            if path:
                with open(path, "w", encoding="utf-8") as f:
                    f.write(facture)
                messagebox.showinfo("Export", f"Facture exportée :\n{path}")

        ttk.Button(dlg, text="Exporter TXT", command=exporter).pack(pady=6)

    def _export_ventes(self):
        path = filedialog.asksaveasfilename(
            defaultextension=".csv", filetypes=[("CSV", "*.csv")], title="Exporter rapport ventes"
        )
        if path:
            self.dm.exporter_rapport_ventes_csv(path)
            messagebox.showinfo("Export", f"Rapport exporté :\n{path}")

    # ── ONGLET STATISTIQUES ───────────────────────────────────────────

    def _onglet_statistiques(self):
        tab = ttk.Frame(self.notebook, padding=8)
        self.notebook.add(tab, text="  Statistiques  ")

        kpi_frame = ttk.Frame(tab)
        kpi_frame.pack(fill=tk.X, pady=(0, 8))

        self.lbl_kpi_ca = ttk.Label(kpi_frame, text="CA Total : 0 €", style="KPI.TLabel")
        self.lbl_kpi_ca.pack(side=tk.LEFT, padx=15)
        self.lbl_kpi_cmd = ttk.Label(kpi_frame, text="Commandes : 0", style="KPI.TLabel")
        self.lbl_kpi_cmd.pack(side=tk.LEFT, padx=15)
        self.lbl_kpi_panier = ttk.Label(kpi_frame, text="Panier moyen : 0 €", style="KPI.TLabel")
        self.lbl_kpi_panier.pack(side=tk.LEFT, padx=15)
        self.lbl_kpi_clients = ttk.Label(kpi_frame, text="Clients : 0", style="KPI.TLabel")
        self.lbl_kpi_clients.pack(side=tk.LEFT, padx=15)

        chart_frame = ttk.LabelFrame(tab, text="Chiffre d'affaires par mois", padding=6)
        chart_frame.pack(fill=tk.BOTH, expand=True, pady=4)
        self.canvas_ca = tk.Canvas(chart_frame, height=200, bg="white")
        self.canvas_ca.pack(fill=tk.BOTH, expand=True)

        top_frame = ttk.LabelFrame(tab, text="Top produits (ventes)", padding=6)
        top_frame.pack(fill=tk.BOTH, expand=True, pady=4)

        cols = ("rang", "produit", "categorie", "ventes", "ca")
        self.tree_top = ttk.Treeview(top_frame, columns=cols, show="headings", height=6)
        for col, text, w in [
            ("rang", "#", 40),
            ("produit", "Produit", 220),
            ("categorie", "Catégorie", 120),
            ("ventes", "Unités vendues", 110),
            ("ca", "CA généré", 100),
        ]:
            self.tree_top.heading(col, text=text)
            self.tree_top.column(col, width=w)

        self.tree_top.pack(fill=tk.BOTH, expand=True)
        ttk.Button(tab, text="Actualiser statistiques", command=self._actualiser_statistiques).pack(pady=4)

        self._actualiser_statistiques()

    def _actualiser_statistiques(self):
        commandes_valides = [c for c in self.dm.commandes.values() if c.statut != "Annulée"]
        ca_total = sum(c.calculer_total() for c in commandes_valides)
        nb_cmd = len(commandes_valides)
        panier_moyen = ca_total / nb_cmd if nb_cmd else 0

        self.lbl_kpi_ca.config(text=f"CA Total : {ca_total:,.2f} €".replace(",", " "))
        self.lbl_kpi_cmd.config(text=f"Commandes : {nb_cmd}")
        self.lbl_kpi_panier.config(text=f"Panier moyen : {panier_moyen:.2f} €")
        self.lbl_kpi_clients.config(text=f"Clients : {len(self.dm.clients)}")

        ca_par_mois: dict[str, float] = {}
        for cmd in commandes_valides:
            try:
                mois = cmd.date.split(" ")[0].split("/")[1] + "/" + cmd.date.split(" ")[0].split("/")[2]
            except IndexError:
                mois = "N/A"
            ca_par_mois[mois] = ca_par_mois.get(mois, 0) + cmd.total

        self.canvas_ca.delete("all")
        if ca_par_mois:
            mois_sorted = sorted(ca_par_mois.keys())
            max_ca = max(ca_par_mois.values()) or 1
            bar_w = 60
            gap = 30
            x = 40
            h_canvas = 180
            for mois in mois_sorted:
                ca = ca_par_mois[mois]
                bar_h = (ca / max_ca) * (h_canvas - 40)
                y0 = h_canvas - 20 - bar_h
                self.canvas_ca.create_rectangle(x, y0, x + bar_w, h_canvas - 20, fill="#3498db", outline="#2980b9")
                self.canvas_ca.create_text(x + bar_w / 2, h_canvas - 8, text=mois, font=("Segoe UI", 8))
                self.canvas_ca.create_text(
                    x + bar_w / 2, y0 - 10, text=f"{ca:.0f}€", font=("Segoe UI", 8, "bold")
                )
                x += bar_w + gap

        for item in self.tree_top.get_children():
            self.tree_top.delete(item)

        produits_tries = sorted(
            self.stock.produits.values(), key=lambda p: p.ventes_total, reverse=True
        )[:10]
        for i, p in enumerate(produits_tries, 1):
            if p.ventes_total > 0:
                self.tree_top.insert(
                    "",
                    tk.END,
                    values=(i, p.nom, p.categorie, p.ventes_total, f"{p.ventes_total * p.prix:.2f} €"),
                )

    # ── PANIER ────────────────────────────────────────────────────────

    def gerer_panier(self):
        self._actualiser_panier()

    def _ajouter_au_panier_depuis_catalogue(self, event=None):
        sel = self.tree_catalogue.selection()
        if not sel:
            return
        produit = self.stock.get_produit(sel[0])
        if not produit:
            return
        if produit.est_en_rupture():
            messagebox.showwarning("Rupture", f"{produit.nom} est en rupture de stock.")
            return

        qte = int(self.spin_qte_panier.get())
        if not self.stock.verifier_stock(produit.id, qte):
            messagebox.showwarning("Stock", f"Stock insuffisant ({produit.stock} disponibles).")
            return

        for ligne in self.panier:
            if ligne.produit_id == produit.id:
                nouvelle_qte = ligne.quantite + qte
                if not self.stock.verifier_stock(produit.id, nouvelle_qte):
                    messagebox.showwarning("Stock", "Quantité totale dépasse le stock disponible.")
                    return
                ligne.quantite = nouvelle_qte
                self._actualiser_panier()
                return

        self.panier.append(
            LigneCommande(produit.id, qte, produit.prix, nom_produit=produit.nom)
        )
        self._actualiser_panier()

    def _actualiser_panier(self):
        self.listbox_panier.delete(0, tk.END)
        total = 0.0
        for ligne in self.panier:
            st = ligne.calculer_sous_total()
            total += st
            self.listbox_panier.insert(
                tk.END, f"{ligne.nom_produit} x{ligne.quantite} — {st:.2f}€"
            )
        self.lbl_total_panier.config(text=f"Total panier HT : {total:.2f} €")

    def _retirer_du_panier(self):
        sel = self.listbox_panier.curselection()
        if sel:
            del self.panier[sel[0]]
            self._actualiser_panier()

    def _vider_panier(self):
        self.panier.clear()
        self._actualiser_panier()

    # ── UTILITAIRES ───────────────────────────────────────────────────

    def _trier_treeview(self, tree, col):
        items = [(tree.set(item, col), item) for item in tree.get_children("")]
        reverse = self._tri_colonne.get(col, True)
        self._tri_colonne[col] = not reverse

        def sort_key(val):
            v = val[0]
            try:
                return float(v.replace("€", "").strip())
            except ValueError:
                return v.lower()

        items.sort(key=sort_key, reverse=reverse)
        for index, (_, item) in enumerate(items):
            tree.move(item, "", index)

    def _parse_float(self, text: str, default):
        try:
            return float(text) if text.strip() else default
        except ValueError:
            return default

    def _demarrer_alertes(self):
        self._mettre_a_jour_alerte()
        self._clignoter_alerte()

    def _mettre_a_jour_alerte(self):
        alertes = self.stock.get_alertes()
        if alertes:
            noms = ", ".join(p.nom for p in alertes[:3])
            extra = f" (+{len(alertes)-3})" if len(alertes) > 3 else ""
            self.lbl_alerte.config(text=f"⚠ ALERTE STOCK : {noms}{extra}")
        else:
            self.lbl_alerte.config(text="")

    def _clignoter_alerte(self):
        if self.stock.get_alertes():
            if self._alerte_visible:
                self.lbl_alerte.config(foreground="red")
            else:
                self.lbl_alerte.config(foreground="#cc0000" if self._alerte_visible else "white")
            self._alerte_visible = not self._alerte_visible
        self.root.after(600, self._clignoter_alerte)

    def _sauvegarder(self):
        self.dm.sauvegarder_tout()
        messagebox.showinfo("Sauvegarde", "Données sauvegardées avec succès.")

    def demarrer(self):
        self.root.protocol("WM_DELETE_WINDOW", self._quitter)
        self.root.mainloop()

    def _quitter(self):
        self.dm.sauvegarder_tout()
        self.root.destroy()


def lancer_application():
    app = ECommerceApp()
    app.demarrer()
