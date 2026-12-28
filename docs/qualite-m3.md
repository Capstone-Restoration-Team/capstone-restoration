# Qualité et tests du capstone

**Responsable** — Farid Farchi, membre 3. Le lot couvre les jobs 01 à 03 du guide de déploiement.

| Job | Vérification | Preuve dans GitHub Actions |
| --- | --- | --- |
| 01 · Code Quality | Ruff contrôle les erreurs Python et les imports. Black vérifie le format sur 88 caractères. Les deux contrôles portent sur les fichiers Python du dépôt. | Artifact `quality-report` avec `ruff.txt` et `black.txt` |
| 02 · Unit Tests | Pytest vérifie le backend sur CPU et le contrat HTTP. La couverture inclut `backend/model.py`. | Artifact `test-reports` avec `coverage.xml` et `pytest-report.xml` |
| 03 · Quality Gate | Sur une PR en analyse automatique, le job attend le verdict officiel de SonarQube Cloud pour le commit testé. En mode scanner, Sonar importe les rapports de couverture et de tests. Les jobs 01 et 02 doivent avoir réussi. | Log du scanner et tableau de bord du projet Sonar |

### Exécution locale sous Windows

À la racine du dépôt, dans PowerShell, créer l’environnement puis installer les outils de qualité.

```powershell
py -3.11 -m venv .venv
$py = ".\.venv\Scripts\python.exe"
& $py -m pip install -r requirements-quality.txt
& $py -m ruff check .
& $py -m black --check .
```

**Dès maintenant, sur le modèle du membre 1.** Les deux premières commandes installent ses dépendances CPU. Les tests construisent un petit checkpoint temporaire à partir du vrai RestoreNet.

```powershell
& $py -m pip install torch==2.5.1+cpu --index-url https://download.pytorch.org/whl/cpu
& $py -m pip install numpy==1.26.4 pillow==11.3.0
$env:OMP_NUM_THREADS = "2"
$env:MKL_NUM_THREADS = "2"
& $py -m pytest tests/test_inference.py -v --cov=backend --cov-report=term-missing --cov-report=xml:coverage.xml --junitxml=pytest-report.xml
```

**Après intégration de l’API du membre 2.** Installer les dépendances de production puis lancer la suite complète. Elle utilise les routes FastAPI du dépôt, sa page d’accueil et un modèle identité en mémoire pour les requêtes HTTP.

```powershell
& $py -m pip install -r requirements.txt
& $py -m pytest -v --continue-on-collection-errors --cov=backend --cov-report=term-missing --cov-report=xml:coverage.xml --junitxml=pytest-report.xml
```

Les tests vérifient les pixels et la taille du PNG produit depuis un JPEG ou un PNG, le padding par réplication jusqu’au multiple de 16, les bornes 0 et 1, la limite de 512 × 512 pixels, les réponses 400, 413, 415, 422 et 503, la santé de l’API et l’incrément des métriques après une restauration réussie. Le backend du membre 2 est intégré. Le job 02 exige 80 % de couverture globale du backend. Sonar attend la réussite de la suite complète.

### Raccorder SonarQube Cloud

Le dépôt utilise déjà l’application GitHub SonarQube Cloud. En analyse automatique, le job 03 vérifie l’identité de cette application et attend son verdict sur le SHA exact de la PR. Un verdict rouge ou absent bloque la suite. La couverture Pytest est appliquée dans le job 02 et publiée en artifact. Pour afficher cette couverture dans le tableau de bord Sonar et analyser également hors PR, activer le mode scanner ci-dessous.

1. Depuis le compte Sonar autorisé par l’équipe, importer le dépôt `hafsaLagmihi/capstone-restoration` et choisir l’analyse avec GitHub Actions. Désactiver l’analyse automatique si elle est active.
2. Dans GitHub, ouvrir **Settings → Secrets and variables → Actions**. Dans **Variables**, renseigner `SONAR_PROJECT_KEY` et `SONAR_ORGANIZATION` avec les clés affichées par Sonar. Dans **Secrets**, enregistrer le jeton d’analyse sous `SONAR_TOKEN`. Pour une instance Cloud hors de la région européenne, renseigner également la variable `SONAR_HOST_URL` avec l’URL du service de l’équipe.
3. Dans **Quality Gates**, associer au projet une gate qui exige, sur le nouveau code, au moins **80 %** de couverture, au plus **3 %** de duplication, **0** nouveau bug et **0** nouvelle vulnérabilité, selon les conditions disponibles sur le plan. Les seuils se règlent sur le serveur. `sonar.qualitygate.wait=true` rend le résultat bloquant dans Actions.
4. Une fois la première analyse de la branche principale disponible, ouvrir la dernière analyse concernée et capturer le verdict avec les conditions évaluées. Sonar peut ignorer les conditions de couverture et de duplication sur de très petits changements. Vérifier la section **New Code** de l’analyse.

[Documentation SonarQube Cloud sur les Quality Gates](https://docs.sonarsource.com/sonarqube-cloud/managing-your-projects/project-analysis/changing-quality-gate)

### Raccordement au workflow du membre 4

Le fichier `.github/workflows/quality-m3.yml` est réutilisable. Il accepte aussi un lancement manuel depuis **Actions** après son arrivée sur la branche par défaut. Dans le workflow principal, le membre 4 ajoute le job suivant sous `jobs`.

```yaml
  qualite_m3:
    uses: ./.github/workflows/quality-m3.yml
    secrets:
      SONAR_TOKEN: ${{ secrets.SONAR_TOKEN }}
```

Dans le job existant `model_evaluation` (04), ajouter ces deux clés au même niveau que `runs-on`.

```yaml
    needs: qualite_m3
    if: needs.qualite_m3.outputs.quality_gate == 'success'
```

Les jobs 01 et 02 tournent en parallèle. Le job 03 attend les deux. Sur une pull request issue d’un fork, 01 et 02 s’exécutent, le scan avec le secret est ignoré et la condition du job 04 reste fausse.
