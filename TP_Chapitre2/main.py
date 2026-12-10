import time
import logging
from typing import Any

from transformers import pipeline

# ============================================================
# CONFIGURATION DE L'APPLICATION
# ============================================================

IDENTIFIANT_MODELE = (
    "lxyuan/distilbert-base-multilingual-cased-sentiments-student"
)

LONGUEUR_MAX_CARACTERES = 2000
LONGUEUR_MAX_TOKENS = 256
SEUIL_CONFIANCE = 0.60

logging.basicConfig(
    level=logging.INFO,
    format="%(levelname)s - %(message)s"
)

logger = logging.getLogger(__name__)


# ============================================================
# CLASSE RESPONSABLE DE L'INTEGRATION DU MODELE
# ============================================================

class AnalyseurSentiments:

    def __init__(self):
        self.classificateur = None
        self.temps_chargement = 0.0

    def charger_modele(self):
        """Charge le modèle une seule fois."""
        debut = time.perf_counter()
        logger.info("Chargement du modèle d'IA...")

        self.classificateur = pipeline(
            task="text-classification",
            model=IDENTIFIANT_MODELE,
            device=-1
        )

        self.temps_chargement = time.perf_counter() - debut
        logger.info(
            "Modèle chargé en %.2f secondes.",
            self.temps_chargement
        )

    @staticmethod
    def nettoyer_texte(texte: str) -> str:
        """Nettoie les espaces et les caractères de contrôle."""
        caracteres_nettoyes = []

        for caractere in texte:
            if caractere in "\n\t\r":
                caracteres_nettoyes.append(" ")
            elif caractere.isprintable():
                caracteres_nettoyes.append(caractere)

        texte = "".join(caracteres_nettoyes)
        texte = " ".join(texte.split())

        return texte

    def valider_texte(self, texte: Any) -> str:
        """Vérifie que le texte respecte les contraintes."""
        if not isinstance(texte, str):
            raise TypeError("L'entrée doit être une chaîne de caractères.")

        texte = self.nettoyer_texte(texte)

        if not texte:
            raise ValueError("Le commentaire ne doit pas être vide.")

        if len(texte) > LONGUEUR_MAX_CARACTERES:
            raise ValueError(
                f"Le commentaire ne doit pas dépasser "
                f"{LONGUEUR_MAX_CARACTERES} caractères."
            )

        return texte

    def analyser(self, texte: Any) -> dict:
        """Effectue une prédiction et mesure sa latence."""
        if self.classificateur is None:
            raise RuntimeError("Le modèle n'est pas encore chargé.")

        texte = self.valider_texte(texte)

        debut = time.perf_counter()

        resultats = self.classificateur(
            texte,
            truncation=True,
            max_length=LONGUEUR_MAX_TOKENS,
            top_k=None
        )

        latence_ms = (time.perf_counter() - debut) * 1000

        # Certaines versions peuvent renvoyer une liste imbriquée.
        if resultats and isinstance(resultats[0], list):
            resultats = resultats[0]

        if not resultats:
            raise RuntimeError("Le modèle n'a retourné aucun résultat.")

        # Vérifier la structure de chaque résultat.
        for resultat in resultats:
            if not isinstance(resultat, dict):
                raise RuntimeError("Format de sortie inattendu.")

            if "label" not in resultat or "score" not in resultat:
                raise RuntimeError("Résultat incomplet du modèle.")

            score = resultat["score"]

            if not isinstance(score, (int, float)):
                raise RuntimeError("Score de prédiction invalide.")

            if not 0.0 <= score <= 1.0:
                raise RuntimeError("Score hors de l'intervalle attendu.")

        meilleur_resultat = max(
            resultats,
            key=lambda resultat: resultat["score"]
        )

        scores = {
            resultat["label"]: resultat["score"]
            for resultat in resultats
        }

        score_maximal = meilleur_resultat["score"]

        if score_maximal < SEUIL_CONFIANCE:
            interpretation = "À vérifier par un humain"
        else:
            interpretation = "Prédiction exploitable à titre indicatif"

        return {
            "texte": texte,
            "sentiment": meilleur_resultat["label"],
            "score": score_maximal,
            "scores": scores,
            "interpretation": interpretation,
            "latence_ms": latence_ms
        }


# ============================================================
# AFFICHAGE DES RESULTATS
# ============================================================

def afficher_resultat(resultat: dict):
    print("\n" + "=" * 55)
    print("RESULTAT DE L'ANALYSE")
    print("=" * 55)
    print("Commentaire :", resultat["texte"])
    print("Sentiment :", resultat["sentiment"])
    print("Score maximal : {:.2%}".format(resultat["score"]))
    print("Interprétation :", resultat["interpretation"])
    print("\nScores par classe :")

    for classe, score in resultat["scores"].items():
        print(f"  {classe:<12} : {score:.2%}")

    print(f"\nLatence de prédiction : {resultat['latence_ms']:.2f} ms")
    print("=" * 55)


# ============================================================
# MESURE DES PERFORMANCES
# ============================================================

def mesurer_performances(analyseur, nombre_tests=5):
    """Mesure la latence de plusieurs prédictions."""
    if nombre_tests < 1:
        raise ValueError("Le nombre de tests doit être positif.")

    texte_test = "Le service est satisfaisant et la réponse a été rapide."

    # Prédiction de chauffe non incluse dans les mesures.
    analyseur.analyser(texte_test)

    latences = []

    for _ in range(nombre_tests):
        resultat = analyseur.analyser(texte_test)
        latences.append(resultat["latence_ms"])

    moyenne = sum(latences) / len(latences)

    print("\n--- Bilan des performances ---")
    print(f"Nombre de tests : {nombre_tests}")
    print(f"Latence moyenne : {moyenne:.2f} ms")
    print(f"Latence minimale : {min(latences):.2f} ms")
    print(f"Latence maximale : {max(latences):.2f} ms")


# ============================================================
# PROGRAMME PRINCIPAL
# ============================================================

def main():
    analyseur = AnalyseurSentiments()

    # Chargement unique au démarrage.
    try:
        analyseur.charger_modele()
    except Exception:
        logger.exception(
            "Impossible de charger le modèle. Vérifiez la connexion, "
            "l'installation et l'espace disque."
        )
        return

    while True:
        print("\nAPPLICATION D'ANALYSE DE SENTIMENTS")
        print("1. Analyser un commentaire")
        print("2. Mesurer les performances")
        print("0. Quitter")

        choix = input("Votre choix : ").strip()

        if choix == "0":
            print("Fin de l'application.")
            break

        elif choix == "1":
            texte = input("\nSaisissez un commentaire : ")

            try:
                resultat = analyseur.analyser(texte)
                afficher_resultat(resultat)
            except (TypeError, ValueError, RuntimeError) as erreur:
                print("Erreur de saisie ou de traitement :", erreur)
            except Exception:
                logger.exception("Une erreur inattendue est survenue.")
                print("L'analyse n'a pas pu être terminée.")

        elif choix == "2":
            try:
                mesurer_performances(analyseur)
            except Exception:
                logger.exception("Impossible de mesurer les performances.")
                print("La mesure n'a pas pu être terminée.")

        else:
            print("Choix invalide. Veuillez réessayer.")


if __name__ == "__main__":
    main()
