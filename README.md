# Mini-projet DevOps : Docker + CI/CD

Une petite API « todo » en Python (Flask), mise dans un conteneur Docker et
testée/publiée automatiquement par un pipeline GitHub Actions.

L'application est volontairement minuscule : le but n'est pas le code, mais
tout ce qui l'entoure (conteneur, tests automatiques, pipeline, registre d'images).

```
devops-mini-projet/
├── app/main.py                 # l'API (3 routes)
├── tests/test_main.py          # tests automatiques (pytest)
├── requirements.txt            # dépendances pour faire tourner l'appli
├── requirements-dev.txt        # + outils de dev (pytest, ruff)
├── Dockerfile                  # recette pour construire l'image
├── .dockerignore               # fichiers à ne pas mettre dans l'image
├── docker-compose.yml          # lancer l'appli en une commande
└── .github/workflows/ci-cd.yml # le pipeline CI/CD
```

---

## Les notions en 1 minute

| Notion | En clair |
|---|---|
| **Image Docker** | Un « paquet » figé qui contient l'OS minimal, Python, les dépendances et ton code. |
| **Conteneur** | Une image en train de tourner. On peut en lancer plusieurs à partir d'une seule image. |
| **Dockerfile** | La recette, étape par étape, pour fabriquer l'image. |
| **Registre** | Un entrepôt d'images (Docker Hub, GitHub Container Registry `ghcr.io`…). |
| **CI** (intégration continue) | À chaque `push`, une machine vérifie automatiquement le code : lint, tests, build. |
| **CD** (livraison/déploiement continu) | Si tout est vert, le pipeline livre automatiquement le résultat (ici : publie l'image). |
| **Pipeline** | L'enchaînement de ces étapes. Si une étape échoue, la suite ne s'exécute pas. |

---

## Étape 1 : faire tourner l'appli sans Docker

Prérequis : Python 3.12+.

```bash
python -m venv .venv
source .venv/bin/activate          # Windows : .venv\Scripts\activate
pip install -r requirements-dev.txt

pytest -v                          # lance les 3 tests
ruff check .                       # vérifie le style du code
python -m app.main                 # démarre l'API sur http://localhost:5000
```

Essaie dans un autre terminal :

```bash
curl http://localhost:5000/health
curl -X POST -H "Content-Type: application/json" -d '{"title":"Apprendre Docker"}' http://localhost:5000/todos
curl http://localhost:5000/todos
```

👉 Ce que tu apprends : « ça marche sur ma machine »… mais il a fallu installer
Python, créer un venv, installer les dépendances. Docker va empaqueter tout ça.

---

## Étape 2 : Docker

Prérequis : [Docker Desktop](https://www.docker.com/products/docker-desktop/) installé et lancé.

### Le Dockerfile ligne par ligne

| Instruction | Rôle |
|---|---|
| `FROM python:3.12-slim` | Part d'une image officielle qui contient déjà Python (version « slim » = plus légère). |
| `ENV ...` | Variables d'environnement : pas de fichiers `.pyc`, logs affichés immédiatement. |
| `WORKDIR /app` | Dossier de travail dans le conteneur. |
| `COPY requirements.txt .` puis `RUN pip install` | Installe les dépendances. On copie ce fichier **avant** le code : tant qu'il ne change pas, Docker réutilise cette couche en cache et le build est beaucoup plus rapide. |
| `COPY app/ ./app/` | Copie le code. |
| `RUN useradd ...` / `USER appuser` | Le conteneur ne tourne pas en `root` : bonne pratique de sécurité. |
| `EXPOSE 5000` | Documente le port utilisé par l'appli. |
| `HEALTHCHECK` | Docker interroge `/health` toutes les 30 s et marque le conteneur `healthy` ou `unhealthy`. |
| `CMD [...gunicorn...]` | Commande lancée au démarrage. `gunicorn` est un vrai serveur de production (le serveur intégré de Flask ne l'est pas). |

`.dockerignore` fonctionne comme `.gitignore` : il évite d'envoyer `.git`, les
caches ou les tests dans l'image.

### Commandes à essayer

```bash
docker build -t devops-mini-projet .          # construire l'image
docker images                                  # la voir dans la liste
docker run -d --name api -p 5000:5000 devops-mini-projet   # la lancer
docker ps                                      # conteneurs actifs (regarde la colonne STATUS : healthy)
curl http://localhost:5000/health
docker logs api                                # les logs de l'appli
docker exec -it api sh                         # « entrer » dans le conteneur (tape exit pour sortir)
docker stop api && docker rm api               # arrêter et supprimer
```

`-p 5000:5000` signifie « le port 5000 de ma machine → le port 5000 du conteneur ».

### Avec docker compose

`docker-compose.yml` décrit la même chose dans un fichier, ce qui évite de
retenir les options. C'est indispensable dès qu'on a plusieurs services
(appli + base de données, par exemple).

```bash
docker compose up --build -d     # construire et lancer
docker compose logs -f           # suivre les logs (Ctrl+C pour quitter)
docker compose down              # tout arrêter
```

---

## Étape 3 : le pipeline CI/CD (GitHub Actions)

Le fichier `.github/workflows/ci-cd.yml` est lu automatiquement par GitHub.
Il contient trois **jobs** qui s'enchaînent grâce à `needs:` :

```
push / pull request
        │
        ▼
 ┌─────────────┐    ┌──────────────────────┐    ┌───────────────────────────┐
 │ test        │ ─► │ docker               │ ─► │ publish (seulement main)  │
 │ ruff + pytest│   │ build + smoke test   │    │ push de l'image sur ghcr  │
 └─────────────┘    └──────────────────────┘    └───────────────────────────┘
        CI                    CI                            CD
```

- **`on:`** : quand le pipeline se déclenche (push sur `main`, et toute pull request vers `main`).
- **`test`** : installe Python sur une machine Ubuntu fournie par GitHub, lance `ruff` puis `pytest`. Si un test échoue, tout s'arrête là.
- **`docker`** : construit l'image, lance un conteneur et vérifie que `/health` répond (« smoke test » : on vérifie juste que ça démarre).
- **`publish`** : uniquement sur un push vers `main` (pas sur les pull requests). Se connecte à GitHub Container Registry avec le jeton automatique `GITHUB_TOKEN` (aucun secret à créer) et pousse l'image avec deux tags : `latest` et le hash du commit.

---

## Étape 4 : mettre le projet sur GitHub et voir le pipeline tourner

1. Crée un dépôt vide sur GitHub (bouton **New repository**), par exemple `devops-mini-projet`, sans README.
2. Dans le dossier du projet :

   ```bash
   git init
   git add .
   git commit -m "Premier commit : API + Docker + CI/CD"
   git branch -M main
   git remote add origin https://github.com/<ton-login>/devops-mini-projet.git
   git push -u origin main
   ```

3. Ouvre l'onglet **Actions** du dépôt : le workflow **CI/CD** démarre. Clique dessus pour voir chaque job et chaque étape avec ses logs.
4. Quand tout est vert, l'image apparaît dans la section **Packages** de ton profil GitHub. Tu peux la récupérer de n'importe où :

   ```bash
   docker pull ghcr.io/<ton-login>/devops-mini-projet:latest
   ```

   (Si le package est privé, fais d'abord `docker login ghcr.io`. Tu peux aussi le rendre public dans ses paramètres.)

---

## Étape 5 : exercices pour vraiment comprendre

1. **Casser un test volontairement.** Dans `tests/test_main.py`, change `200` en `201` dans `test_health`, puis fais un push. Observe : le job `test` est rouge, et `docker` / `publish` ne se lancent pas. Remets la bonne valeur.
2. **Travailler par pull request.** `git checkout -b ma-feature`, modifie quelque chose, push, ouvre une PR. Le pipeline tourne sur la PR, mais `publish` est sauté (`skipped`). Merge, et `publish` se lance sur `main`.
3. **Ajouter une route** `DELETE /todos/<id>` avec son test. Vois le pipeline valider ta fonctionnalité.
4. **Observer le cache Docker.** Modifie seulement `app/main.py` et relance `docker build` : l'étape `pip install` affiche `CACHED`. Modifie `requirements.txt` : elle est refaite.
5. **Ajouter un badge** en haut de ce README :
   `![CI/CD](https://github.com/<ton-login>/devops-mini-projet/actions/workflows/ci-cd.yml/badge.svg)`
6. **Ajouter une base de données.** Ajoute un service `redis` dans `docker-compose.yml` et stocke les todos dedans (indice : `pip install redis`, et l'hôte s'appelle simplement `redis` dans le réseau compose).
7. **Aller plus loin côté CD :** déployer automatiquement l'image sur un hébergeur gratuit (Render, Fly.io…) après le job `publish`.

---

## Dépannage

- **`port is already allocated`** : un autre programme utilise le port 5000 (sur macOS, souvent AirPlay). Utilise `-p 8000:5000` puis `http://localhost:8000`.
- **`Cannot connect to the Docker daemon`** : Docker Desktop n'est pas lancé.
- **Le job `publish` échoue avec `denied`** : dans le dépôt, *Settings → Actions → General → Workflow permissions*, choisis *Read and write permissions*.
