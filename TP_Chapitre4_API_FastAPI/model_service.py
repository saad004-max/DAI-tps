"""Chargement et utilisation du modèle NLP préentraîné."""

MODEL_ID_DEFAUT = "MoritzLaurer/mDeBERTa-v3-base-mnli-xnli"


def charger_classificateur(model_id=MODEL_ID_DEFAUT):
    """Charge le pipeline Zero-Shot sur CPU."""
    # Import local : les tests n'ont pas besoin de charger Transformers.
    from transformers import pipeline

    return pipeline(task="zero-shot-classification", model=model_id, device=-1)


def classifier_texte(classificateur, texte, categories):
    resultat = classificateur(texte, candidate_labels=categories, multi_label=False)
    classement = [
        {"categorie": label, "score": round(float(score), 4)}
        for label, score in zip(resultat["labels"], resultat["scores"])
    ]
    return {
        "categorie": classement[0]["categorie"],
        "score": classement[0]["score"],
        "alternatives": classement[:3],
    }
