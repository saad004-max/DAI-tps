"""Tests automatisés : le modèle réel n'est pas téléchargé."""
import pytest
from app import creer_application


class FauxClassificateur:
    def __call__(self, texte, candidate_labels, multi_label=False):
        scores = [0.82] + [0.18 / (len(candidate_labels) - 1)] * (
            len(candidate_labels) - 1)
        return {"labels": candidate_labels, "scores": scores}


@pytest.fixture
def client(tmp_path):
    app = creer_application(
        classificateur=FauxClassificateur(),
        configuration={"TESTING": True, "API_KEY": "cle-test-123",
                       "HISTORY_FILE": str(tmp_path / "historique.csv"),
                       "RATELIMIT_ENABLED": False})
    return app.test_client()


def headers():
    return {"X-API-Key": "cle-test-123"}


def test_health(client):
    rep = client.get("/api/v1/health")
    assert rep.status_code == 200
    assert rep.get_json()["model_loaded"] is True


def test_classification_valide(client):
    rep = client.post("/api/v1/classifications",
                      json={"texte": "J'ai été débité deux fois."},
                      headers=headers())
    assert rep.status_code == 200
    data = rep.get_json()["data"]
    assert data["categorie"]
    assert 0 <= data["score"] <= 1
    assert data["latence_ms"] >= 0


def test_texte_vide(client):
    rep = client.post("/api/v1/classifications",
                      json={"texte": "   "}, headers=headers())
    assert rep.status_code == 400


def test_cle_absente(client):
    rep = client.post("/api/v1/classifications",
                      json={"texte": "Ma commande est en retard."})
    assert rep.status_code == 401


def test_type_incorrect(client):
    rep = client.post("/api/v1/classifications",
                      json={"texte": 123}, headers=headers())
    assert rep.status_code == 400


def test_metrics(client):
    client.post("/api/v1/classifications",
                json={"texte": "Le paiement a échoué."}, headers=headers())
    rep = client.get("/api/v1/metrics", headers=headers())
    assert rep.status_code == 200
    assert rep.get_json()["data"]["nombre_requetes"] == 1
