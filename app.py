"""Flask REST API backed by MongoDB for the FarAlpha DevOps Intern Assignment."""

import logging
import os
from datetime import datetime, timezone

from flask import Flask, Response, jsonify, request
from pymongo import MongoClient
from pymongo.errors import PyMongoError

# Logging configuration (never log database URIs or credentials).
logging.basicConfig(
    level=os.environ.get("LOG_LEVEL", "INFO").upper(),
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)

# Database configuration loaded from environment variables.
MONGODB_URI = os.environ.get("MONGODB_URI", "mongodb://localhost:27017/")
DB_NAME = os.environ.get("DB_NAME", "flask_db")
COLLECTION_NAME = os.environ.get("COLLECTION_NAME", "data")

# Use lazy connection (connect=False) for Gunicorn pre-fork safety and bounded timeouts.
client = MongoClient(
    MONGODB_URI,
    connect=False,
    serverSelectionTimeoutMS=5000,
    connectTimeoutMS=5000,
    socketTimeoutMS=10000,
)
db = client[DB_NAME]
collection = db[COLLECTION_NAME]

app = Flask(__name__)


@app.get("/")
def index():
    """Return a welcome message containing the dynamically generated current UTC time."""
    current_time = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    message = f"Welcome to the Flask app! The current time is: {current_time}"
    return Response(message, status=200, mimetype="text/plain")


@app.post("/data")
def insert_data():
    """Insert an arbitrary JSON object into the MongoDB data collection."""
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return jsonify({"error": "Invalid JSON payload. Expected a JSON object."}), 400

    try:
        # Copy payload so PyMongo's injected _id does not mutate the parsed request dict.
        collection.insert_one(dict(payload))
    except PyMongoError as exc:
        logger.error("Failed to insert document into MongoDB (%s)", type(exc).__name__)
        return jsonify({"error": "Database unavailable. Please try again later."}), 503

    return jsonify({"status": "Data inserted"}), 201


@app.get("/data")
def get_data():
    """Retrieve all documents from the MongoDB data collection without internal _id fields."""
    try:
        documents = list(collection.find({}, {"_id": 0}))
    except PyMongoError as exc:
        logger.error("Failed to query documents from MongoDB (%s)", type(exc).__name__)
        return jsonify({"error": "Database unavailable. Please try again later."}), 503

    return jsonify(documents), 200


@app.get("/health")
def health():
    """Lightweight liveness check endpoint for container orchestration probes."""
    return jsonify({"status": "ok"}), 200


@app.get("/ready")
def ready():
    """Readiness check endpoint that verifies MongoDB connectivity."""
    try:
        client.admin.command("ping")
    except PyMongoError as exc:
        logger.warning("Readiness check failed (%s)", type(exc).__name__)
        return jsonify({"status": "not ready", "database": "unavailable"}), 503

    return jsonify({"status": "ready", "database": "connected"}), 200


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=False)
