"""Règles de validation d'une réclamation (indépendantes de l'interface)."""
LONGUEUR_MAX = 2000


def valider_reclamation(texte):
    """Retourne le texte nettoyé ou lève ValueError."""
    texte = texte.strip()
    if not texte:
        raise ValueError("Veuillez saisir une réclamation.")
    if len(texte) > LONGUEUR_MAX:
        raise ValueError(
            f"La réclamation ne doit pas dépasser {LONGUEUR_MAX} "
            f"caractères. Longueur actuelle : {len(texte)}."
        )
    return texte
