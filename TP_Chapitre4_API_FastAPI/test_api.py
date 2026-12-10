"""Tests de l'API avec un faux modèle (aucun téléchargement)."""
import pytest
from fastapi.testclient import TestClient

from app import creer_application

URL = "/api/v1/classifications"
ENTETES = {"X-API-Key": "cle-test"}
TEXTE = {"texte": "J'ai été débité deux fois."}


def faux_modele(texte, candidate_labels, multi_label):
    n = len(candidate_labels)
    return {"labels": list(candidate_labels), "scores": [0.9] + [0.1 / (n - 1)] * (n - 1)}


def creer_client(tmp_path, modele=faux_modele, **options):
    configuration = {
        "API_KEY": "cle-test",
        "RATE_LIMIT_ENABLED": False,
        "HISTORY_FILE": str(tmp_path / "historique.csv"),
        **options,
    }
    return TestClient(creer_application(modele, configuration))


@pytest.fixture
def client(tmp_path):
    return creer_client(tmp_path)


def test_accueil_et_health(client):
    assert client.get("/").status_code == 200
    assert client.get("/api/v1/health").json()["model_loaded"] is True


def test_health_sans_modele(tmp_path):
    assert creer_client(tmp_path, modele=None).get("/api/v1/health").status_code == 503


def test_classification_et_metriques(client, tmp_path):
    reponse = client.post(URL, json=TEXTE, headers=ENTETES)
    assert reponse.status_code == 200
    assert reponse.json()["data"]["categorie"] == "Problème de facturation"
    assert len(reponse.json()["data"]["alternatives"]) == 3
    assert (tmp_path / "historique.csv").exists()
    metriques = client.get("/api/v1/metrics", headers=ENTETES).json()
    assert metriques["data"]["nombre_requetes"] == 1


@pytest.mark.parametrize("entetes", [{}, {"X-API-Key": "fausse"}])
def test_cle_refusee(client, entetes):
    assert client.post(URL, json=TEXTE, headers=entetes).status_code == 401


@pytest.mark.parametrize("corps", [
    {"texte": " "},
    {"message": "Bonjour"},
    {"texte": 123},
    {"texte": "Bonjour", "categories": [f"c{i}" for i in range(9)]},
    {"texte": "Bonjour", "categories": ["a", "A"]},
])
def test_donnees_invalides(client, corps):
    assert client.post(URL, json=corps, headers=ENTETES).status_code == 422


def test_methode_et_endpoint(client):
    assert client.get(URL).status_code == 405
    assert client.get("/api/v1/inconnue").status_code == 404


def test_erreur_du_modele(tmp_path):
    def modele_en_panne(*args, **kwargs):
        raise RuntimeError("panne")

    client = creer_client(tmp_path, modele=modele_en_panne)
    assert client.post(URL, json=TEXTE, headers=ENTETES).status_code == 500


def test_quota_depasse(tmp_path):
    client = creer_client(tmp_path, RATE_LIMIT_ENABLED=True, RATE_LIMIT="2/minute")
    codes = [client.post(URL, json=TEXTE, headers=ENTETES).status_code for _ in range(3)]
    assert codes == [200, 200, 429]
