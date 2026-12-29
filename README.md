# flask-mongodb-kubernetes

FarAlpha Technologies — DevOps Intern Assignment.

A Python Flask REST API backed by MongoDB, prepared for Docker containerization and Kubernetes deployment with liveness/readiness probes and environment-driven configuration.

## Project Overview

This repository provides a clean, maintainable Flask application (`app.py`) aligned with the assignment's mandatory API contract, automated unit tests using Python's built-in `unittest` framework, and reproducible local tooling targeting Python 3.10.11.

## Assignment Objective

Build, containerize, and deploy a Python Flask web service backed by MongoDB onto a Kubernetes cluster, demonstrating:

- Clean Python environment and dependency management
- REST API endpoints interacting with MongoDB via environment variables
- Containerization with Docker and hardened `.dockerignore` build contexts
- Kubernetes deployment, services, persistent storage, probes, and secrets management

## Technology Stack & Dependency Decisions

| Component | Standard Version / Value | Notes |
| --- | --- | --- |
| Python | `3.10.11` | Primary local virtual environment (`venv/`) |
| Flask | `2.0.2` | Assignment-specified web framework |
| Werkzeug | `2.0.3` | Assignment-specified WSGI utility |
| PyMongo | `4.10.1` | Upgraded for MongoDB 7.0 compatibility (see below) |
| Gunicorn | `23.0.0` | Listed in `requirements.txt` for Linux containers only |
| MongoDB | `7.0` | Target database version |
| Database / Collection | `flask_db` / `data` | Configurable via `DB_NAME` and `COLLECTION_NAME` |
| App Port | `5000` | Debug mode disabled by default |

### Why PyMongo `4.10.1` instead of `3.12.0`?

The original assignment pinned `pymongo==3.12.0`, which officially supports MongoDB up to **5.0** and is not compatible with **MongoDB 7.0** (the target database image in this project). Upgrading to `pymongo==4.10.1` provides official MongoDB 7.0 support, current wire-protocol/auth compatibility, and active security/bug fixes while preserving `Flask==2.0.2`, `Werkzeug==2.0.3`, and the full assignment API contract.

`gunicorn==23.0.0` is retained in `requirements.txt` for Linux Docker images and is intentionally not installed in the native Windows `venv/`.

## Environment Variable Configuration

| Variable | Default | Description |
| --- | --- | --- |
| `MONGODB_URI` | `mongodb://localhost:27017/` | MongoDB connection string. For Kubernetes/production, supply an authenticated URI via Secrets (e.g., `mongodb://<user>:<password>@<host>:27017/?authSource=admin`). |
| `DB_NAME` | `flask_db` | Target MongoDB database name. |
| `COLLECTION_NAME` | `data` | Target MongoDB collection name. |
| `LOG_LEVEL` | `INFO` | Optional Python logging level. Database URIs and credentials are never logged or returned in API errors. |

Copy `.env.example` to `.env` for local overrides (`.env` and `.env.*` are excluded from both Git and Docker build contexts):

```powershell
Copy-Item .env.example .env
```

> **Note on deferred infrastructure updates:**
> - `k8s/app-deployment.yaml` currently passes `MONGO_URI` instead of `MONGODB_URI`; this is recorded for correction during the Kubernetes deployment phase.
> - `Dockerfile` currently uses `FROM python:3.13-slim`; updating it to `python:3.10-slim` is deferred to Phase 4.

## API Endpoints

### `GET /`
Returns a plain-text welcome message with the dynamically generated current UTC timestamp.

- **Status:** `200 OK`
- **Content-Type:** `text/plain; charset=utf-8`
- **Response example:**
  ```text
  Welcome to the Flask app! The current time is: 2026-12-29 10:35:00 UTC
  ```

### `POST /data`
Accepts any valid JSON object (no required `name` field or fixed schema) and inserts it into the `data` collection.

- **Request headers:** `Content-Type: application/json`
- **Request example:**
  ```json
  {"sensor": "temp-1", "value": 24.5, "active": true}
  ```
- **Success response (`201 Created`):**
  ```json
  {"status": "Data inserted"}
  ```
- **Invalid/missing/non-object JSON (`400 Bad Request`):**
  ```json
  {"error": "Invalid JSON payload. Expected a JSON object."}
  ```
- **Database failure (`503 Service Unavailable`):**
  ```json
  {"error": "Database unavailable. Please try again later."}
  ```

### `GET /data`
Returns all documents from the `data` collection as a JSON array, excluding MongoDB's internal `_id` field.

- **Success response (`200 OK`):**
  ```json
  [{"sensor": "temp-1", "value": 24.5, "active": true}]
  ```
- **Empty collection (`200 OK`):**
  ```json
  []
  ```
- **Database failure (`503 Service Unavailable`):**
  ```json
  {"error": "Database unavailable. Please try again later."}
  ```

### `GET /health`
Lightweight liveness probe (does not query MongoDB).

- **Success response (`200 OK`):**
  ```json
  {"status": "ok"}
  ```

### `GET /ready`
Readiness probe that verifies MongoDB connectivity with `admin.command("ping")`.

- **Success response (`200 OK`):**
  ```json
  {"status": "ready", "database": "connected"}
  ```
- **Database unreachable (`503 Service Unavailable`):**
  ```json
  {"status": "not ready", "database": "unavailable"}
  ```

### Example Requests (PowerShell)

```powershell
# Welcome message
Invoke-RestMethod http://localhost:5000/

# Insert a document
Invoke-RestMethod -Method Post -Uri http://localhost:5000/data `
  -ContentType "application/json" `
  -Body '{"sensor": "temp-1", "value": 24.5}'

# Fetch all documents
Invoke-RestMethod http://localhost:5000/data

# Health and readiness probes
Invoke-RestMethod http://localhost:5000/health
Invoke-RestMethod http://localhost:5000/ready
```

## Local Environment Setup (Windows PowerShell)

1. **Create and activate the Python 3.10 virtual environment:**

   ```powershell
   py -3.10 -m venv venv
   .\venv\Scripts\Activate.ps1
   ```

2. **Install local development dependencies (excluding Linux-only `gunicorn`):**

   ```powershell
   .\venv\Scripts\python.exe -m pip install Flask==2.0.2 Werkzeug==2.0.3 pymongo==4.10.1
   ```

3. **Verify environment integrity:**

   ```powershell
   .\venv\Scripts\python.exe -m pip check
   ```

## Running Flask Locally

```powershell
$env:MONGODB_URI = "mongodb://localhost:27017/"
.\venv\Scripts\python.exe app.py
```

The server listens on `http://0.0.0.0:5000` with debug mode disabled by default.

## Running Unit & Integration Tests

Unit tests use Python's built-in `unittest` framework and mock MongoDB operations (no live database required):

```powershell
# Unit tests only (11 tests)
.\venv\Scripts\python.exe -m unittest tests/test_api.py -v

# Auto-discovery (runs unit tests; skips opt-in integration tests)
.\venv\Scripts\python.exe -m unittest discover -s tests -v
```

Integration tests (`tests/test_integration.py`) send real HTTP requests via Python's standard library (`urllib`) and are explicitly opt-in:

```powershell
$env:RUN_INTEGRATION_TESTS = "1"
$env:APP_BASE_URL = "http://127.0.0.1:5000"   # optional
.\venv\Scripts\python.exe -m unittest tests/test_integration.py -v
```

## Local MongoDB 7.0 Setup (Docker)

To run an isolated, loopback-only MongoDB 7.0 development database with persistent storage:

```powershell
docker pull mongo:7.0
docker volume create flask-mongodb-local-data

# Standard port 27017 (if free)
docker run -d --name flask-mongodb-local -p 127.0.0.1:27017:27017 -v flask-mongodb-local-data:/data/db mongo:7.0

# Alternative loopback port 27018 (used when host mongod occupies 27017)
docker run -d --name flask-mongodb-local -p 127.0.0.1:27018:27017 -v flask-mongodb-local-data:/data/db mongo:7.0
```

> **Note:** During Phase 3 verification on this machine, a pre-existing Windows `mongod` process (PID `5604`) was already bound to `127.0.0.1:27017`, so `flask-mongodb-local` was safely bound to `127.0.0.1:27018:27017` without touching the host service.

Verify readiness and inspect documents directly with `mongosh`:

```powershell
docker exec flask-mongodb-local mongosh --quiet --eval "db.adminCommand('ping')"
docker exec flask-mongodb-local mongosh --quiet --eval "db.getSiblingDB('flask_db').getCollection('data').find().toArray()"
```

Configure Flask in PowerShell and start the server:

```powershell
$env:MONGODB_URI = "mongodb://localhost:27018/"   # use 27017 if bound there
$env:DB_NAME = "flask_db"
$env:COLLECTION_NAME = "data"
.\venv\Scripts\python.exe app.py
```

### Phase 3 Verification Results

- **MongoDB container:** `flask-mongodb-local` (`mongo:7.0`, server `7.0.50`) on `127.0.0.1:27018->27017/tcp`, volume `flask-mongodb-local-data`
- **Unit tests (`tests/test_api.py`):** 11/11 passed (`0.063s`)
- **Discovery (`unittest discover -s tests`):** 11 passed, 6 skipped (integration tests opt-in)
- **Integration tests (`tests/test_integration.py`):** 6/6 passed (`0.215s`) against live Flask + MongoDB 7.0
- **Failure & auto-recovery:** While `flask-mongodb-local` was stopped, `GET /health` returned `200`, while `GET /ready`, `GET /data`, and `POST /data` returned `503` with generic JSON messages (no leaked credentials or URIs). After restarting the container, Flask (PID `7316`) reconnected automatically without restarting.
- **Persistence:** Marker document `persist-check-phase3` and all 7 total documents survived both container restart and full container recreation (`951769f84557` → `3b528d03937b`) mounted to `flask-mongodb-local-data`.

### Container Management & Cleanup

```powershell
# Stop / start the local MongoDB container
docker stop flask-mongodb-local
docker start flask-mongodb-local

# Remove only the container (keeps persistent volume intact)
docker rm -f flask-mongodb-local

# Inspect or remove the persistent volume (DESTRUCTIVE: deletes local dev data)
docker volume inspect flask-mongodb-local-data
# docker volume rm flask-mongodb-local-data
```

## Benefits of Python Virtual Environments

- **Dependency isolation:** Keeps project packages separate from the global Python installation.
- **Version reproducibility:** Matches exact pinned versions (`Flask==2.0.2`, `Werkzeug==2.0.3`, `pymongo==4.10.1`).
- **Cleaner troubleshooting:** Prevents conflicts with system-level packages.
- **IDE integration:** VS Code points directly to `venv\Scripts\python.exe` via `.vscode/settings.json`.

## Project Structure

```text
flask-mongodb-kubernetes/
├── app.py
├── requirements.txt
├── Dockerfile
├── .gitignore
├── .dockerignore
├── .env.example
├── README.md
├── .vscode/
│   └── settings.json      # Local only (ignored by Git & Docker)
├── k8s/                   # Existing manifests (ignored by Docker; secret.yaml ignored by Git)
├── tests/
│   └── test_api.py
├── screenshots/           # Ignored by Docker
└── venv/                  # Local Python 3.10.11 env (ignored by Git & Docker)
```

## Development Roadmap

- [x] **Phase 1 — Project Initialization & Environment Setup:** Verify tools, install Python 3.10.11, create `venv/`, initialize Git, configure `.gitignore` and `.env.example`.
- [x] **Phase 2 — Flask REST API & Assignment Compliance:** Upgrade to `pymongo==4.10.1`, implement `/`, `POST /data`, `GET /data`, `/health`, and `/ready`, harden `.dockerignore`, add unit tests in `tests/test_api.py`, and update documentation.
- [x] **Phase 3 — MongoDB Integration & Local End-to-End Testing:** Verified against real `mongo:7.0` (`7.0.50`) in Docker with `flask-mongodb-local-data`, added opt-in `tests/test_integration.py`, verified outage/recovery and persistence across container recreation.
- [ ] **Phase 4 — Docker Containerization:** Update `Dockerfile` to `python:3.10-slim`, build and verify the Gunicorn container image.
- [ ] **Phase 5 — Kubernetes Deployment & Final Verification:** Update `k8s/app-deployment.yaml` to use `MONGODB_URI`, configure probes, apply manifests, and capture verification screenshots.
