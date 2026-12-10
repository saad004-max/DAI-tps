import tkinter as tk
from tkinter import ttk, messagebox
from threading import Thread, Lock
from time import perf_counter
from transformers import pipeline

from validation import LONGUEUR_MAX, valider_reclamation

# =========================================================
# 1. CONFIGURATION
# =========================================================
IDENTIFIANT_MODELE = "facebook/bart-large-mnli"

CATEGORIES = [
    "Problème de facturation",
    "Problème de livraison",
    "Problème technique",
    "Demande de remboursement",
    "Problème de service client",
    "Demande d'information",
]

classificateur = None
verrou_modele = Lock()
latences = []
nombre_predictions = 0


# =========================================================
# 2. CHARGEMENT DU MODELE EN ARRIERE-PLAN
# =========================================================
def charger_modele():
    """Charge le modèle sans bloquer la fenêtre Tkinter."""
    global classificateur
    try:
        modele = pipeline(
            task="zero-shot-classification",
            model=IDENTIFIANT_MODELE,
            device=-1
        )
        with verrou_modele:
            classificateur = modele
        fenetre.after(0, afficher_modele_pret)
    except Exception as erreur:
        fenetre.after(0, lambda e=str(erreur): afficher_erreur_chargement(e))


def afficher_modele_pret():
    etiquette_modele.config(
        text="Modèle chargé : application prête", foreground="green")
    bouton_classer.config(state="normal")
    bouton_charger.config(state="disabled")


def afficher_erreur_chargement(erreur):
    etiquette_modele.config(
        text="Échec du chargement du modèle", foreground="red")
    bouton_charger.config(state="normal")
    messagebox.showerror(
        "Erreur de chargement",
        "Impossible de charger le modèle.\n\n" + erreur)


def lancer_chargement():
    bouton_charger.config(state="disabled")
    bouton_classer.config(state="disabled")
    etiquette_modele.config(
        text="Chargement du modèle en cours...", foreground="orange")
    Thread(target=charger_modele, daemon=True).start()


# =========================================================
# 3. VALIDATION DE LA RECLAMATION
# =========================================================
def obtenir_reclamation():
    try:
        return valider_reclamation(zone_reclamation.get("1.0", "end-1c"))
    except ValueError as erreur:
        messagebox.showwarning("Saisie invalide", str(erreur))
        return None


# =========================================================
# 4. CLASSIFICATION DANS UN THREAD
# =========================================================
def lancer_classification():
    texte = obtenir_reclamation()
    if texte is None:
        return

    with verrou_modele:
        modele = classificateur

    if modele is None:
        messagebox.showwarning(
            "Modèle indisponible", "Chargez le modèle avant de classifier.")
        return

    bouton_classer.config(state="disabled")
    etiquette_resultat.config(text="Classification en cours...")

    Thread(target=classifier_en_arriere_plan,
           args=(texte, modele), daemon=True).start()


def classifier_en_arriere_plan(texte, modele):
    try:
        debut = perf_counter()
        resultat = modele(texte, candidate_labels=CATEGORIES, multi_label=False)
        duree_ms = (perf_counter() - debut) * 1000

        categorie = resultat["labels"][0]
        score = resultat["scores"][0]

        fenetre.after(0, lambda: afficher_resultat(categorie, score, duree_ms))
    except Exception as erreur:
        fenetre.after(0, lambda e=str(erreur): afficher_erreur_prediction(e))


def afficher_resultat(categorie, score, duree_ms):
    global nombre_predictions
    nombre_predictions += 1
    latences.append(duree_ms)
    moyenne = sum(latences) / len(latences)

    etiquette_resultat.config(
        text=f"Catégorie prédite : {categorie}", foreground="blue")
    etiquette_score.config(text=f"Score associé : {score:.2%}")
    etiquette_latence.config(text=f"Latence de prédiction : {duree_ms:.2f} ms")
    etiquette_statistiques.config(
        text=(
            f"Nombre de prédictions : {nombre_predictions}\n"
            f"Latence moyenne : {moyenne:.2f} ms\n"
            f"Latence minimale : {min(latences):.2f} ms\n"
            f"Latence maximale : {max(latences):.2f} ms"
        )
    )
    bouton_classer.config(state="normal")


def afficher_erreur_prediction(erreur):
    etiquette_resultat.config(
        text="La classification a échoué.", foreground="red")
    bouton_classer.config(state="normal")
    messagebox.showerror("Erreur de classification", erreur)


# =========================================================
# 5. EXEMPLES DE RECLAMATIONS
# =========================================================
def remplir_exemple(texte):
    zone_reclamation.delete("1.0", tk.END)
    zone_reclamation.insert("1.0", texte)
    actualiser_longueur()


def vider_interface():
    zone_reclamation.delete("1.0", tk.END)
    etiquette_resultat.config(text="")
    etiquette_score.config(text="")
    etiquette_latence.config(text="")
    actualiser_longueur()


# =========================================================
# 6. CONSTRUCTION DE L'INTERFACE
# =========================================================
fenetre = tk.Tk()
fenetre.title("Classification intelligente des réclamations")
fenetre.geometry("850x760")
fenetre.minsize(700, 650)

cadre = ttk.Frame(fenetre, padding=20)
cadre.pack(fill="both", expand=True)

ttk.Label(cadre, text="GESTION INTELLIGENTE DES RÉCLAMATIONS",
          font=("Arial", 16, "bold")).pack(pady=(0, 8))
ttk.Label(cadre, text="Modèle : facebook/bart-large-mnli",
          font=("Arial", 10)).pack(pady=(0, 10))

etiquette_modele = ttk.Label(
    cadre, text="Modèle non chargé", foreground="orange")
etiquette_modele.pack(pady=5)

bouton_charger = ttk.Button(
    cadre, text="Charger / réessayer le chargement du modèle",
    command=lancer_chargement)
bouton_charger.pack(pady=5)

ttk.Label(cadre, text="Saisissez la réclamation du client :",
          font=("Arial", 11, "bold")).pack(anchor="w", pady=(15, 5))

zone_reclamation = tk.Text(cadre, height=7, wrap="word", font=("Arial", 11))
zone_reclamation.pack(fill="x")

etiquette_longueur = ttk.Label(cadre, text="Limite : 2 000 caractères")
etiquette_longueur.pack(anchor="e", pady=3)


def actualiser_longueur(event=None):
    texte = zone_reclamation.get("1.0", "end-1c")
    etiquette_longueur.config(text=f"{len(texte)} / {LONGUEUR_MAX} caractères")


zone_reclamation.bind("<KeyRelease>", actualiser_longueur)

ttk.Label(cadre, text="Exemples de réclamations :",
          font=("Arial", 10, "bold")).pack(anchor="w", pady=(10, 5))

exemples = ttk.Frame(cadre)
exemples.pack(fill="x")

for titre, exemple in [
    ("Facturation", "J'ai été débité deux fois pour le même achat."),
    ("Livraison", "Ma commande n'est toujours pas arrivée."),
    ("Technique", "L'application se ferme chaque fois que je me connecte."),
    ("Remboursement", "Je souhaite récupérer mon argent après l'annulation."),
]:
    ttk.Button(
        exemples, text=titre,
        command=lambda t=exemple: remplir_exemple(t)
    ).pack(side="left", padx=3)

actions = ttk.Frame(cadre)
actions.pack(pady=12)

bouton_classer = ttk.Button(
    actions, text="Classifier la réclamation",
    command=lancer_classification, state="disabled")
bouton_classer.pack(side="left", padx=5)

ttk.Button(actions, text="Effacer", command=vider_interface).pack(
    side="left", padx=5)

ttk.Separator(cadre).pack(fill="x", pady=10)

ttk.Label(cadre, text="Résultat de la classification",
          font=("Arial", 12, "bold")).pack(anchor="w")

etiquette_resultat = ttk.Label(cadre, text="", font=("Arial", 11, "bold"))
etiquette_resultat.pack(anchor="w", pady=5)

etiquette_score = ttk.Label(cadre, text="")
etiquette_score.pack(anchor="w", pady=3)

etiquette_latence = ttk.Label(cadre, text="")
etiquette_latence.pack(anchor="w", pady=3)

ttk.Separator(cadre).pack(fill="x", pady=10)

ttk.Label(cadre, text="Statistiques des performances",
          font=("Arial", 11, "bold")).pack(anchor="w")

etiquette_statistiques = ttk.Label(
    cadre, text="Aucune prédiction effectuée.", justify="left")
etiquette_statistiques.pack(anchor="w", pady=5)

# La fenêtre démarre avant le chargement asynchrone du modèle.
fenetre.after(300, lancer_chargement)
fenetre.mainloop()
