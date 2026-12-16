"""Petite API "todo" pour apprendre Docker et le CI/CD."""
import os

from flask import Flask, jsonify, request

app = Flask(__name__)

# Stockage en mémoire : suffisant pour apprendre (les données disparaissent au redémarrage).
TODOS = []


@app.get("/health")
def health():
    """Point de contrôle utilisé par Docker (HEALTHCHECK) et par le pipeline."""
    return jsonify(status="ok", version=os.getenv("APP_VERSION", "dev"))


@app.get("/todos")
def list_todos():
    return jsonify(TODOS)


@app.post("/todos")
def add_todo():
    data = request.get_json(silent=True) or {}
    title = (data.get("title") or "").strip()
    if not title:
        return jsonify(error="Le champ 'title' est obligatoire"), 400
    todo = {"id": len(TODOS) + 1, "title": title, "done": False}
    TODOS.append(todo)
    return jsonify(todo), 201


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", "5000")))
