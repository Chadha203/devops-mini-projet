# ---- Étape 1 : image de base légère avec Python ----
FROM python:3.14-slim

# Bonnes pratiques Python dans un conteneur
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

# ---- Étape 2 : dépendances (copiées AVANT le code pour profiter du cache) ----
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# ---- Étape 3 : le code de l'application ----
COPY app/ ./app/

# ---- Étape 4 : sécurité, on ne tourne pas en root ----
RUN useradd --create-home appuser
USER appuser

EXPOSE 5000

# Docker vérifie régulièrement que l'appli répond
HEALTHCHECK --interval=30s --timeout=3s \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:5000/health')" || exit 1

# ---- Étape 5 : commande de démarrage (serveur de production gunicorn) ----
CMD ["gunicorn", "--bind", "0.0.0.0:5000", "app.main:app"]
