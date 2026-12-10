"""API REST intelligente de classification des réclamations."""
import csv
import logging
import os
from datetime import datetime, timezone
from functools import wraps
from pathlib import Path
from threading import Lock
from time import perf_counter
from uuid import uuid4

from dotenv import load_dotenv
from flask import Flask, jsonify, request
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from werkzeug.exceptions import RequestEntityTooLarge

from model_service import charger_classificateur, classifier_texte
from validation import valider_requete

load_dotenv()
limiteur = Limiter(key_func=get_remote_address, default_limits=[])
verrou_csv = Lock()


def creer_application(classificateur=None, configuration=None):
    app = Flask(__name__)
    app.config.update(
        API_KEY=os.getenv("API_KEY", ""),
        MODEL_ID=os.getenv("MODEL_ID", "MoritzLaurer/mDeBERTa-v3-base-mnli-xnli"),
        MAX_TEXT_LENGTH=int(os.getenv("MAX_TEXT_LENGTH", "2000")),
        HISTORY_FILE=os.getenv("HISTORY_FILE", "data/historique.csv"),
        MAX_CONTENT_LENGTH=32 * 1024,
        RATELIMIT_ENABLED=True,
        TESTING=False,
    )
    if configuration:
        app.config.update(configuration)

    app.extensions["classificateur"] = classificateur
    app.extensions["latences"] = []
    app.extensions["nombre_requetes"] = 0
    logging.basicConfig(level=logging.INFO,
                        format="%(asctime)s | %(levelname)s | %(message)s")
    limiteur.init_app(app)

    def erreur(code, message, details=None):
        contenu = {"success": False, "error": {"code": code, "message": message}}
        if details:
            contenu["error"]["details"] = details
        return jsonify(contenu), code

    def cle_api_requise(fonction):
        @wraps(fonction)
        def wrapper(*args, **kwargs):
            attendue = app.config.get("API_KEY")
            recue = request.headers.get("X-API-Key")
            if not attendue:
                return erreur(503, "Service non configuré",
                              "Définissez API_KEY dans le fichier .env.")
            if recue != attendue:
                return erreur(401, "Clé API absente ou invalide.")
            return fonction(*args, **kwargs)
        return wrapper

    def enregistrer_statistique(id_requete, categorie, score, latence_ms):
        # Le texte personnel de la réclamation n'est jamais écrit dans le CSV.
        chemin = Path(app.config["HISTORY_FILE"])
        chemin.parent.mkdir(parents=True, exist_ok=True)
        with verrou_csv:
            nouveau = not chemin.exists()
            with chemin.open("a", newline="", encoding="utf-8") as fichier:
                writer = csv.writer(fichier)
                if nouveau:
                    writer.writerow(["date_utc", "id_requete", "categorie",
                                     "score", "latence_ms"])
                writer.writerow([datetime.now(timezone.utc).isoformat(),
                                 id_requete, categorie, score, round(latence_ms, 2)])

    @app.get("/")
    def accueil():
        return jsonify({"service": "API intelligente de classification",
                        "version": "1.0",
                        "documentation": "Consulter openapi.yaml"}), 200

    @app.get("/api/v1/health")
    def health():
        charge = app.extensions["classificateur"] is not None
        return jsonify({"success": True, "service": "classification-reclamations",
                        "model_loaded": charge, "model_id": app.config["MODEL_ID"]}), (
            200 if charge else 503)

    @app.post("/api/v1/classifications")
    @limiteur.limit("20 per minute")
    @cle_api_requise
    def classifier():
        if not request.is_json:
            return erreur(400, "Format non accepté",
                          "Utilisez Content-Type: application/json.")
        try:
            donnees = request.get_json(silent=False)
            texte, categories = valider_requete(
                donnees, app.config["MAX_TEXT_LENGTH"])
        except RequestEntityTooLarge:
            raise
        except (ValueError, TypeError) as exc:
            return erreur(400, "Données invalides", str(exc))
        except Exception:
            return erreur(400, "Corps JSON invalide.")

        modele = app.extensions["classificateur"]
        if modele is None:
            return erreur(503, "Modèle indisponible",
                          "Le modèle IA n'a pas été chargé.")
        identifiant = str(uuid4())
        debut = perf_counter()
        try:
            resultat = classifier_texte(modele, texte, categories)
        except Exception:
            app.logger.exception("Échec de l'inférence id=%s", identifiant)
            return erreur(500, "Erreur pendant la classification",
                          "Consultez les journaux du serveur.")
        latence = (perf_counter() - debut) * 1000
        app.extensions["latences"].append(latence)
        app.extensions["nombre_requetes"] += 1
        try:
            enregistrer_statistique(identifiant, resultat["categorie"],
                                    resultat["score"], latence)
        except OSError:
            app.logger.exception("Échec d'écriture du fichier CSV")
        app.logger.info("id=%s categorie=%s latence_ms=%.2f",
                        identifiant, resultat["categorie"], latence)
        return jsonify({
            "success": True,
            "data": {"id": identifiant,
                     "categorie": resultat["categorie"],
                     "score": resultat["score"],
                     "alternatives": resultat["alternatives"],
                     "latence_ms": round(latence, 2),
                     "modele": app.config["MODEL_ID"]},
            "message": "Classification effectuée avec succès."
        }), 200

    @app.get("/api/v1/metrics")
    @cle_api_requise
    def metrics():
        valeurs = app.extensions["latences"]
        moyenne = sum(valeurs) / len(valeurs) if valeurs else 0.0
        minimum = min(valeurs) if valeurs else 0.0
        maximum = max(valeurs) if valeurs else 0.0
        return jsonify({"success": True, "data": {
            "nombre_requetes": app.extensions["nombre_requetes"],
            "latence_moyenne_ms": round(moyenne, 2),
            "latence_minimale_ms": round(minimum, 2),
            "latence_maximale_ms": round(maximum, 2)}}), 200

    @app.errorhandler(404)
    def introuvable(_):
        return erreur(404, "Endpoint introuvable.")

    @app.errorhandler(405)
    def methode_non_autorisee(_):
        return erreur(405, "Méthode HTTP non autorisée.")

    @app.errorhandler(413)
    def trop_volumineux(_):
        return erreur(413, "Corps de requête trop volumineux.")

    @app.errorhandler(429)
    def quota_depasse(_):
        return erreur(429, "Quota dépassé. Réessayez plus tard.")

    @app.errorhandler(500)
    def erreur_interne(_):
        return erreur(500, "Erreur interne du serveur.")

    return app


if __name__ == "__main__":
    identifiant = os.getenv("MODEL_ID", "MoritzLaurer/mDeBERTa-v3-base-mnli-xnli")
    print("Chargement du modèle IA. Le premier lancement peut être long...")
    classificateur = charger_classificateur(identifiant)
    application = creer_application(classificateur)
    print("API disponible sur http://127.0.0.1:5000")
    application.run(host="127.0.0.1", port=5000, debug=False)
