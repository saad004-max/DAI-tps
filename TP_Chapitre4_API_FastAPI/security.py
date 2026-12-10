"""Dépendance de sécurité par clé API."""
from fastapi import Depends, HTTPException, Request, status
from fastapi.security import APIKeyHeader

entete_api_key = APIKeyHeader(name="X-API-Key", auto_error=False)


def verifier_cle_api(
    request: Request,
    cle_recue: str | None = Depends(entete_api_key),
):
    # La clé configurée est stockée dans l'état de l'application.
    cle_attendue = request.app.state.api_key

    if not cle_attendue:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Service non configuré : définissez API_KEY dans .env.",
        )
    if not cle_recue or cle_recue != cle_attendue:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Clé API absente ou invalide.",
        )
    return cle_recue
