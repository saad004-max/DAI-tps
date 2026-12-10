"""Schémas de requête et de réponse de l'API."""
from typing import Optional

from pydantic import BaseModel, Field, field_validator

CATEGORIES_PAR_DEFAUT = [
    "Problème de facturation",
    "Problème de livraison",
    "Problème technique",
    "Demande de remboursement",
    "Problème de service client",
    "Demande d'information",
]


class ClassificationRequest(BaseModel):
    texte: str = Field(..., min_length=1, max_length=2000)
    categories: Optional[list[str]] = Field(default=None, validate_default=True)

    @field_validator("texte")
    @classmethod
    def nettoyer_texte(cls, valeur: str) -> str:
        valeur = valeur.strip()
        if not valeur:
            raise ValueError("Le texte ne peut pas être vide.")
        return valeur

    @field_validator("categories")
    @classmethod
    def verifier_categories(cls, valeur):
        if valeur is None:
            return CATEGORIES_PAR_DEFAUT
        if not 2 <= len(valeur) <= 8:
            raise ValueError("Il faut fournir entre 2 et 8 catégories.")
        resultat = []
        for categorie in valeur:
            categorie = categorie.strip()
            if not categorie:
                raise ValueError("Une catégorie ne peut pas être vide.")
            if len(categorie) > 80:
                raise ValueError("Une catégorie ne doit pas dépasser 80 caractères.")
            if categorie.casefold() not in [c.casefold() for c in resultat]:
                resultat.append(categorie)
        if len(resultat) < 2:
            raise ValueError("Les catégories doivent être distinctes.")
        return resultat


class ClassificationData(BaseModel):
    id: str
    categorie: str
    score: float
    alternatives: list[dict]
    latence_ms: float
    modele: str


class ClassificationResponse(BaseModel):
    success: bool
    data: ClassificationData
    message: str
