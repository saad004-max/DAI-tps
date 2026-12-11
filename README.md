# TPs : Développement d’applications intelligentes (EMSI, 5IIR-IADATA)

| Dossier | Contenu |
|---|---|
| `TP_Chapitre2` | Analyse de sentiments (console) |
| `TP_Chapitre3_Integration_IA_2` | Classification des réclamations (Tkinter) |
| `TP_Chapitre4_API_Intelligentes` | API REST avec Flask |
| `TP_Chapitre4_API_FastAPI` | API REST avec FastAPI |

## Installation (Windows, PowerShell)

Prérequis : Python 3.11, une connexion Internet et plusieurs Go d’espace libre.
Depuis la racine du projet :

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install torch --index-url https://download.pytorch.org/whl/cpu
Get-ChildItem TP_*\requirements.txt | ForEach-Object { python -m pip install -r $_.FullName }
```

Si PowerShell bloque l’activation :

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```

Le premier lancement de chaque TP télécharge son modèle.

## Configuration des API (chapitre 4)

Dans **chacun** des deux dossiers d’API, copier le fichier d’exemple :

```powershell
copy .env.example .env
python -c "import secrets; print(secrets.token_urlsafe(32))"
```

Coller la clé générée après `API_KEY=` dans `.env`. Ne jamais publier ce fichier.

## Lancement

Entrer d’abord dans le dossier du TP (`cd NOM_DU_DOSSIER`).

| TP | Tests | Lancement |
|---|---|---|
| Chapitre 2 | `python -m unittest -v test_tp.py` | `python main.py` |
| Chapitre 3 | `python -m unittest -v test_tp.py` | `python main.py` |
| Flask | `python -m pytest -v` | `python app.py` |
| FastAPI | `python -m pytest -v` | `python app.py` |

## Utilisation des API

**Flask** (http://127.0.0.1:5000) : tester avec Postman.

**FastAPI** (http://127.0.0.1:8000) : tester avec Swagger sur http://127.0.0.1:8000/docs, bouton **Authorize**.

Pour les deux :

- Requête : `POST /api/v1/classifications`
- En-tête : `X-API-Key: votre_clé`
- Corps JSON :

```json
{"texte": "J'ai été débité deux fois pour le même achat."}
```

### Test de charge (FastAPI)

Avec le serveur lancé, dans un second terminal (environnement activé, dossier FastAPI) :

```powershell
locust -f locustfile.py --host http://127.0.0.1:8000
```

Puis ouvrir http://localhost:8089.
