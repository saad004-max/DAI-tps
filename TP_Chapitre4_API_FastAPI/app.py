"""API REST intelligente de classification des réclamations."""
import csv
import logging
import os
from datetime import datetime, timezone
from pathlib import Path
from threading import Lock
from time import perf_counter
from uuid import uuid4

from dotenv import load_dotenv
from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address

from model_service import charger_classificateur, classifier_texte
from schemas import ClassificationRequest, ClassificationResponse
from security import verifier_cle_api

load_dotenv()
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("api-classification")
verrou_csv = Lock()


def creer_application(classificateur=None, configuration=None):
    configuration = configuration or {}
    api_key = configuration.get("API_KEY", os.getenv("API_KEY", ""))
    rate_enabled = configuration.get(
        "RATE_LIMIT_ENABLED",
        os.getenv("RATE_LIMIT_ENABLED", "true").lower() == "true",
    )
    rate_limit = configuration.get("RATE_LIMIT", os.getenv("RATE_LIMIT", "20/minute"))
    history_file = configuration.get(
        "HISTORY_FILE", os.getenv("HISTORY_FILE", "data/historique.csv")
    )
    model_id = configuration.get(
        "MODEL_ID",
        os.getenv("MODEL_ID", "MoritzLaurer/mDeBERTa-v3-base-mnli-xnli"),
    )

    # La clé API identifie le client pour le quota.
    def identifier_client(request: Request):
        return request.headers.get("X-API-Key") or get_remote_address(request)

    limiter = Limiter(key_func=identifier_client, default_limits=[], enabled=rate_enabled)

    app = FastAPI(
        title="API intelligente de classification des réclamations",
        description="API REST FastAPI utilisant un modèle NLP Zero-Shot multilingue.",
        version="1.0.0",
    )
    app.state.limiter = limiter
    app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)
    app.state.classificateur = classificateur
    app.state.latences = []
    app.state.nombre_requetes = 0
    app.state.api_key = api_key
    app.state.history_file = history_file
    app.state.model_id = model_id

    def enregistrer_statistique(id_requete, categorie, score, latence_ms):
        chemin = Path(app.state.history_file)
        chemin.parent.mkdir(parents=True, exist_ok=True)
        with verrou_csv:
            nouveau = not chemin.exists()
            with chemin.open("a", newline="", encoding="utf-8") as fichier:
                writer = csv.writer(fichier)
                if nouveau:
                    writer.writerow(
                        ["date_utc", "id_requete", "categorie", "score", "latence_ms"]
                    )
                writer.writerow([
                    datetime.now(timezone.utc).isoformat(),
                    id_requete, categorie, score, round(latence_ms, 2),
                ])

    @app.get("/")
    def accueil():
        return {
            "service": "API intelligente de classification",
            "version": app.version,
            "documentation": "/docs",
        }

    @app.get("/api/v1/health")
    def health():
        charge = app.state.classificateur is not None
        return JSONResponse(
            status_code=200 if charge else 503,
            content={
                "success": charge,
                "service": "classification-reclamations",
                "model_loaded": charge,
                "model_id": app.state.model_id,
            },
        )

    @app.post("/api/v1/classifications", response_model=ClassificationResponse)
    @limiter.limit(rate_limit)
    def classifier(
        request: Request,
        donnees: ClassificationRequest,
        cle: str = Depends(verifier_cle_api),
    ):
        modele = app.state.classificateur
        if modele is None:
            raise HTTPException(status_code=503, detail="Le modèle IA n'est pas disponible.")

        identifiant = str(uuid4())
        debut = perf_counter()
        try:
            resultat = classifier_texte(modele, donnees.texte, donnees.categories)
        except Exception:
            logger.exception("Échec de l'inférence id=%s", identifiant)
            raise HTTPException(status_code=500, detail="Erreur pendant la classification.")

        latence = (perf_counter() - debut) * 1000
        app.state.latences.append(latence)
        app.state.nombre_requetes += 1

        try:
            enregistrer_statistique(
                identifiant, resultat["categorie"], resultat["score"], latence
            )
        except OSError:
            logger.exception("Échec d'écriture du fichier CSV")

        return {
            "success": True,
            "data": {
                "id": identifiant,
                "categorie": resultat["categorie"],
                "score": resultat["score"],
                "alternatives": resultat["alternatives"],
                "latence_ms": round(latence, 2),
                "modele": app.state.model_id,
            },
            "message": "Classification effectuée avec succès.",
        }

    @app.get("/api/v1/metrics")
    def metrics(cle: str = Depends(verifier_cle_api)):
        valeurs = app.state.latences
        moyenne = sum(valeurs) / len(valeurs) if valeurs else 0.0
        return {
            "success": True,
            "data": {
                "nombre_requetes": app.state.nombre_requetes,
                "latence_moyenne_ms": round(moyenne, 2),
                "latence_minimale_ms": round(min(valeurs), 2) if valeurs else 0.0,
                "latence_maximale_ms": round(max(valeurs), 2) if valeurs else 0.0,
            },
        }

    return app


if __name__ == "__main__":
    import uvicorn

    identifiant = os.getenv("MODEL_ID", "MoritzLaurer/mDeBERTa-v3-base-mnli-xnli")
    print("Chargement du modèle IA. Le premier lancement peut être long...")
    modele = charger_classificateur(identifiant)
    application = creer_application(modele)
    print("API disponible sur http://127.0.0.1:8000")
    uvicorn.run(application, host="127.0.0.1", port=8000)
