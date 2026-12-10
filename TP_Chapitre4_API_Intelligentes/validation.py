"""Validation des données reçues par l'API."""
CATEGORIES_PAR_DEFAUT = [
    "Problème de facturation", "Problème de livraison",
    "Problème technique", "Demande de remboursement",
    "Problème de service client", "Demande d'information"
]


def valider_requete(donnees, longueur_max=2000):
    if not isinstance(donnees, dict):
        raise ValueError("Le corps doit être un objet JSON.")
    texte = donnees.get("texte")
    if not isinstance(texte, str):
        raise ValueError("Le champ 'texte' est obligatoire et doit être une chaîne.")
    texte = texte.strip()
    if not texte:
        raise ValueError("Le texte ne peut pas être vide.")
    if len(texte) > longueur_max:
        raise ValueError(f"Le texte dépasse {longueur_max} caractères.")
    categories = donnees.get("categories", CATEGORIES_PAR_DEFAUT)
    if not isinstance(categories, list) or not 2 <= len(categories) <= 8:
        raise ValueError("Il faut fournir entre 2 et 8 catégories.")
    resultat = []
    for categorie in categories:
        if not isinstance(categorie, str) or not categorie.strip():
            raise ValueError("Chaque catégorie doit être une chaîne non vide.")
        categorie = categorie.strip()
        if len(categorie) > 80:
            raise ValueError("Une catégorie ne doit pas dépasser 80 caractères.")
        if categorie.casefold() not in [c.casefold() for c in resultat]:
            resultat.append(categorie)
    if len(resultat) < 2:
        raise ValueError("Les catégories doivent être distinctes.")
    return texte, resultat
