# Membre 4 : CI/CD et Azure

## Fichiers
| Fichier | Rôle |
| --- | --- |
| `.github/workflows/ci-cd.yml` | Nouveau : qualité → évaluation → API → paquet → déploiement |
| `.github/workflows/model-evaluation.yml` | Modifié : ajout de `workflow_call` uniquement |
| `scripts/azure-setup.sh` | Nouveau : crée les ressources Azure et l'identité OIDC |

## 1. Azure (une seule fois)
1. Activer Azure for Students et vérifier le prix du plan B1 sur le portail.
2. Ouvrir Cloud Shell (Bash) sur portal.azure.com et téléverser `azure-setup.sh`.
3. Lancer `bash azure-setup.sh capstone-restauration-VOTRE-NOM`.
4. Si la région est refusée : `LOCATION=autre-region bash azure-setup.sh NOM`.

## 2. GitHub (Settings > Secrets and variables > Actions)
Il faut des droits d'administration sur le dépôt.

| Type | Nom | Valeur | Qui |
| --- | --- | --- | --- |
| Secret | `AZURE_CLIENT_ID`, `AZURE_TENANT_ID`, `AZURE_SUBSCRIPTION_ID` | Affichées par le script | Membre 4 |
| Variable | `AZURE_WEBAPP_NAME`, `AZURE_WEBAPP_URL` | Affichées par le script (URL sans `/` final) | Membre 4 |
| Variable | `MODEL_TAG` | `model-v1` | Membre 1 |
| Variable | `MODEL_SHA256` | `1ca81f39e08051736db512bc6c18bef5af98314a088b403ad761d111aa2fc4a1` | Membre 1 |
| Variable | `EVAL_SHA256` | `f350be9401251dbd22cee168c6583fcafc7523043e5e3fa7808fcf00f7484283` | Membre 1 |
| Secret | `SONAR_TOKEN` | Jeton SonarQube Cloud | Membre 3 |
| Variables | `SONAR_PROJECT_KEY`, `SONAR_ORGANIZATION` | Clés affichées par Sonar | Membre 3 |

Sur un `push`, le job Sonar exige `SONAR_TOKEN`. Désactiver aussi l'analyse automatique dans SonarQube Cloud.

## 3. Lancer
Créer la branche `ci/pipeline`, y copier les fichiers, ouvrir une pull request, puis fusionner.
La fusion dans `main` déclenche le pipeline.

## En cas d'erreur
- `AADSTS700213` au login : le message donne le sujet reçu. Le recopier dans l'identifiant fédéré de `id-capstone-github`.
- `/health` en 503 : le fichier `models/best.pt` manque dans le paquet.
- Application qui ne démarre pas : `az webapp log tail -g rg-capstone -n NOM`.

## Après la soutenance
`az group delete -n rg-capstone` supprime les ressources et arrête la consommation du crédit.
