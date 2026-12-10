"""Test de charge de l'API avec Locust."""
import os

from dotenv import load_dotenv
from locust import HttpUser, between, task

load_dotenv()


class UtilisateurAPI(HttpUser):
    wait_time = between(1, 3)

    @task(3)
    def classifier(self):
        self.client.post(
            "/api/v1/classifications",
            json={"texte": "Mon colis n'est toujours pas arrivé."},
            headers={"X-API-Key": os.getenv("API_KEY", "")},
        )

    @task(1)
    def health(self):
        self.client.get("/api/v1/health")
