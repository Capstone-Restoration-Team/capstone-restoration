# Restaurer une photo avec FastAPI

Depuis la racine du dépôt, utiliser Python 3.11 et télécharger les poids de la release de l’équipe. Exemple sous PowerShell avec GitHub CLI installé.

```powershell
py -3.11 -m venv .venv
$py = ".\.venv\Scripts\python.exe"
& $py -m pip install -r requirements.txt
gh release download model-v1 --pattern best.pt --dir models
& $py -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

Ouvrir l’interface sur <http://127.0.0.1:8000> ou tester les routes dans [Swagger](http://127.0.0.1:8000/docs). Dans un deuxième terminal, lancer le test de bout en bout.

```powershell
.\.venv\Scripts\python.exe -m scripts.smoke_test --url http://127.0.0.1:8000
```

Le script vérifie la disponibilité du modèle, envoie `samples/sample.png` et enregistre `restored.png` après validation du type PNG, des dimensions et de l’en-tête `X-Method: model`. Pour tester une autre photo, passer `--sample chemin/vers/photo.jpg`. Le même script accepte l’URL du déploiement Azure pour le job 09.

| Route | Contrat |
| --- | --- |
| `GET /health` | 200 avec `{"status":"UP"}` quand le modèle est chargé. Sans poids, le service renvoie 503. |
| `POST /api/restore` | Champ multipart `file`, JPEG ou PNG, 5 Mio et 262 144 pixels maximum. Réponse PNG aux dimensions d’origine. |
| `GET /metrics` | Compteur `restorations_total`, histogramme `restoration_seconds` et métriques HTTP. |

Le job **05 - Real API Integration** télécharge les poids de `model-v1`, vérifie leur SHA-256 et lance le test sur un serveur CPU. Le fichier d’exemple correspond à `evaluation/degraded/028.png` de la même release.

### Preuves d’exécution

![Comparaison avant et après une inférence avec les poids de la release](restauration.png)

![Contrat de restauration dans Swagger](swagger.png)
