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
> - `k8s/app-deployment.yaml` currently passes `MONGO_URI` instead of `MONGODB_URI` and points its readiness probe at `/health` instead of `/ready`; this is recorded for correction during Phase 5 (Kubernetes deployment).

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
# Stop / start containers
docker stop flask-app-local flask-mongodb-local
docker start flask-mongodb-local flask-app-local

# Remove only containers (keeps persistent volume intact)
docker rm -f flask-app-local flask-mongodb-local

# Remove the bridge network (after removing/disconnecting containers)
docker network rm flask-mongodb-network

# Inspect or remove the persistent volume (DESTRUCTIVE: deletes local dev data)
docker volume inspect flask-mongodb-local-data
# docker volume rm flask-mongodb-local-data
```

## Docker Containerization (Phase 4)

### Dockerfile Design Choices

- **Base image (`python:3.10-slim`):** Matches the local Python 3.10 development environment while keeping image size small (`204MB`).
- **Layer caching:** Copies `requirements.txt` and installs dependencies (`pip install --no-cache-dir`) before copying `app.py`, so code changes reuse cached dependency layers.
- **Minimal context:** `.dockerignore` excludes `.git`, `venv/`, `.venv/`, `__pycache__/`, `*.pyc`, `.env`, `.env.*`, `*.pem`, `*.key`, `.vscode/`, `k8s/`, and `screenshots/`. Only `requirements.txt` and `app.py` are copied into `/app`.
- **Non-root execution (`appuser`, UID/GID `10001`):** Limits blast radius if the application process is compromised and aligns with Kubernetes `runAsNonRoot` security contexts.
- **Gunicorn (2 workers, exec-form `CMD`):** Replaces Flask's single-threaded development server with a production WSGI server supporting concurrent requests. Exec-form `CMD` plus `STOPSIGNAL SIGTERM` ensures PID 1 receives shutdown signals directly for graceful worker termination (`--graceful-timeout 30`).
- **Logging & runtime hygiene:** `PYTHONUNBUFFERED=1`, `PYTHONDONTWRITEBYTECODE=1`, and Gunicorn `--access-logfile - --error-logfile -` stream logs cleanly to stdout/stderr. Zero database credentials are baked into the image.
- **Healthcheck:** Uses Python's standard-library `urllib` to probe `http://127.0.0.1:5000/health` without installing extra packages (`curl`).

### Build, Network & Run Commands

```powershell
# 1. Build versioned image
docker build -t flask-mongodb-app:v1.0.0 .

# 2. Create user-defined bridge network and attach MongoDB
docker network create flask-mongodb-network
docker network connect flask-mongodb-network flask-mongodb-local

# 3. Run containerized Flask app on host port 5001 (avoids native Flask on 5000)
docker run -d --name flask-app-local `
  --network flask-mongodb-network `
  -p 127.0.0.1:5001:5000 `
  -e MONGODB_URI=mongodb://flask-mongodb-local:27017/ `
  -e DB_NAME=flask_db `
  -e COLLECTION_NAME=data `
  flask-mongodb-app:v1.0.0
```

### Networking & Port Mapping

| Connection Path | Address | Purpose |
| --- | --- | --- |
| Host → Flask container | `http://127.0.0.1:5001` | Maps host loopback `5001` to container port `5000` (native Flask uses `5000`) |
| Host → MongoDB container | `127.0.0.1:27018` | Maps host loopback `27018` to container port `27017` (host `mongod` uses `27017`) |
| Flask container → MongoDB container | `mongodb://flask-mongodb-local:27017/` | Uses Docker bridge DNS on `flask-mongodb-network` and MongoDB's **internal** port `27017` (not `localhost` or `27018`) |

### Container Testing Commands

```powershell
# Run integration tests against the containerized app
$env:RUN_INTEGRATION_TESTS = "1"
$env:APP_BASE_URL = "http://127.0.0.1:5001"
.\venv\Scripts\python.exe -m unittest tests/test_integration.py -v

# Inspect non-root user, health status, and Gunicorn logs
docker exec flask-app-local id
docker inspect flask-app-local --format 'Status={{.State.Status}} Health={{.State.Health.Status}} User={{.Config.User}}'
docker logs --tail 25 flask-app-local
```

### Phase 4 Verification Results

- **Image:** `flask-mongodb-app:v1.0.0` (`4c90ed4728c9`, `204MB`), Python `3.10.22`, `Flask 2.0.2`, `Werkzeug 2.0.3`, `pymongo 4.10.1`, `gunicorn 23.0.0`, `pip check` clean
- **Build context:** `3.44kB`; `/app` contains only `app.py` and `requirements.txt`
- **Non-root & health:** `uid=10001(appuser) gid=10001(appgroup)`, all Gunicorn master/worker processes run as UID `10001`, health status `healthy`
- **Docker DNS:** `flask-mongodb-local` resolved to `172.25.0.2` (`flask-app-local` at `172.25.0.3`)
- **Tests:** 11/11 unit tests passed (`0.129s`), 6/6 live integration tests passed against `http://127.0.0.1:5001` (`0.147s`), previous Phase 3 data (`persist-check-phase3`) and Phase 4 marker (`phase4-container-001`) returned without `_id` (`total_docs=11`)
- **Reliability:** Clean `SIGTERM` shutdown and worker reboot on `docker restart flask-app-local`; outage returned `GET /health` `200`, `GET /ready` `503`, `GET /data` `503` without leaking credentials; auto-recovered to `200` on MongoDB restart without restarting Flask

### Registry Preparation (Docker Hub & Minikube Alternative)

To publish to Docker Hub (run manually once you have an account; do not commit credentials):

```powershell
docker login
docker tag flask-mongodb-app:v1.0.0 YOUR_DOCKERHUB_USERNAME/flask-mongodb-app:v1.0.0
docker push YOUR_DOCKERHUB_USERNAME/flask-mongodb-app:v1.0.0
```

Alternative for local Kubernetes with Minikube (no registry push required):

```powershell
minikube image load flask-mongodb-app:v1.0.0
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

## Kubernetes Environment Setup (Phase 5)

### Core Concepts (Quick Reference)

- **Minikube:** Runs a single-node local Kubernetes cluster inside a Docker container (or VM) for development and testing.
- **`kubectl`:** The CLI tool used to inspect and manage Kubernetes clusters and resources.
- **Node:** A worker/control-plane machine (here `faralpha`, running Kubernetes `v1.37.0` on `containerd 2.3.4`) that hosts pods.
- **Namespace:** A logical partition inside a cluster that isolates project resources (`faralpha`).
- **CoreDNS:** The cluster's internal DNS server (`10.96.0.10`) resolving Services such as `<service>.<namespace>.svc.cluster.local`.
- **Metrics Server:** Collects real-time CPU/memory usage from nodes and pods so `kubectl top` and Horizontal Pod Autoscaling (HPA) can operate.

### Docker Container DNS vs. Kubernetes Service DNS

- **Docker DNS:** Resolves container names (`flask-mongodb-local`) to container IPs on a single host's user-defined bridge network (`flask-mongodb-network`).
- **Kubernetes Service DNS:** Resolves stable Service names (`mongo.faralpha.svc.cluster.local` or `mongo` within the `faralpha` namespace) to virtual ClusterIPs or headless pod records across nodes, decoupled from ephemeral pod IPs and restarts.

### Prerequisites & Installation (Windows PowerShell)

```powershell
# Install Minikube (kubectl is already bundled with Docker Desktop)
winget install -e --id Kubernetes.minikube
# If kubectl is missing:
winget install -e --id Kubernetes.kubectl

minikube version
kubectl version --client
```

### Cluster Creation & Context Safety

Always pass `--context faralpha` (or `-p faralpha`) to avoid accidentally modifying unrelated clusters:

```powershell
minikube start -p faralpha --driver=docker --cpus=4 --memory=4096
minikube -p faralpha addons enable metrics-server

minikube status -p faralpha
kubectl config get-contexts
kubectl --context faralpha get nodes -o wide
kubectl --context faralpha get pods -A
```

### Metrics Server, CoreDNS & Storage Verification

```powershell
# Metrics Server
kubectl --context faralpha get deployment metrics-server -n kube-system
kubectl --context faralpha get apiservice v1beta1.metrics.k8s.io
kubectl --context faralpha top nodes
kubectl --context faralpha top pods -A

# CoreDNS (non-interactive temporary pod)
kubectl --context faralpha run dns-check --restart=Never --image=busybox:1.36 -- nslookup kubernetes.default.svc.cluster.local
kubectl --context faralpha wait --for=jsonpath='{.status.phase}'=Succeeded pod/dns-check -n default --timeout=60s
kubectl --context faralpha logs dns-check -n default
kubectl --context faralpha delete pod dns-check -n default

# StorageClass & PVCs
kubectl --context faralpha get storageclass
kubectl --context faralpha get pv
kubectl --context faralpha get pvc -A
```

### Namespace & Local Image Loading

```powershell
# Create dedicated project namespace
kubectl --context faralpha apply -f k8s/namespace.yaml
kubectl --context faralpha get namespace faralpha

# Load verified Docker image directly into Minikube (no Docker Hub push needed)
minikube -p faralpha image load flask-mongodb-app:v1.0.0
minikube -p faralpha image ls
```

### Phase 5 Verification Results

- **Tools:** `minikube v1.39.0`, `kubectl v1.34.1` (Docker Desktop bundle; cluster runs `v1.37.0`)
- **Cluster `faralpha`:** `Ready`, `4` CPUs, `4096` MB RAM, `containerd://2.3.4`, `192.168.49.2`
- **Enabled addons:** `default-storageclass`, `metrics-server`, `storage-provisioner`
- **System pods:** All 9 `kube-system` pods `1/1 Running` (`coredns`, `etcd`, `kindnet`, `kube-apiserver`, `kube-controller-manager`, `kube-proxy`, `kube-scheduler`, `metrics-server`, `storage-provisioner`)
- **Metrics Server:** `v1beta1.metrics.k8s.io` `AVAILABLE=True`; `top nodes` reported `faralpha 361m (3%) / 603Mi (7%)`
- **CoreDNS:** `kubernetes.default.svc.cluster.local` resolved to `10.96.0.1` via `10.96.0.10:53`; temporary pod removed
- **Storage:** Default StorageClass `standard` (`k8s.io/minikube-hostpath`, `Delete`, `Immediate`); temp `100Mi` PVC bound and mounted (`phase5-storage-ok`), then cleaned up
- **Namespace:** `faralpha` `Active`
- **Image loaded:** `docker.io/library/flask-mongodb-app:v1.0.0`
- **Evidence:** Saved in `screenshots/phase5-evidence.txt`

### Cluster Lifecycle & Troubleshooting

```powershell
minikube stop -p faralpha
minikube start -p faralpha
minikube dashboard -p faralpha            # optional UI if enabled
kubectl --context faralpha get events -A --sort-by='.lastTimestamp'
kubectl --context faralpha logs -n kube-system deployment/metrics-server
```

## Kubernetes MongoDB StatefulSet (Phase 6)

### Architecture Overview

MongoDB 7.0 runs inside the `faralpha` namespace as a single-replica `StatefulSet` (`mongo`) rather than a `Deployment`:

- **Why StatefulSet instead of Deployment:** StatefulSets provide stable network identity (`mongo-0`), deterministic startup/shutdown ordering, and per-pod persistent storage via `volumeClaimTemplates` (`mongo-data-mongo-0`).
- **Headless Service (`mongo-headless`, `clusterIP: None`):** Governing Service for the StatefulSet giving `mongo-0` the stable DNS record `mongo-0.mongo-headless.faralpha.svc.cluster.local`.
- **Client-facing ClusterIP Service (`mongo`):** Internal virtual IP (`27017/TCP`) used by Flask via `mongo.faralpha.svc.cluster.local:27017`. MongoDB is never exposed through `NodePort`, `LoadBalancer`, or `Ingress`.
- **Dynamic PV/PVC Provisioning:** `volumeClaimTemplates` (`mongo-data`, `1Gi`, `ReadWriteOnce`, `storageClassName: standard`) triggers Minikube's `storage-provisioner` to automatically create PVC `mongo-data-mongo-0` and bind a dynamic PV mounted at `/data/db`.
  > **Local storage limitation:** `standard` (`k8s.io/minikube-hostpath`) stores data on the single Minikube node's filesystem. It works for local development and pod-recreation persistence, but is **not** production-grade distributed or replicated storage.

### Authentication & Least-Privilege Secrets

Two separate Kubernetes Secrets are generated imperatively via `scripts/create-mongo-secrets.ps1` (CSPRNG passwords piped over stdin — never hardcoded, printed, or committed):

- **`mongo-admin-secret`** (`username`, `password`): Administrative root account used only for MongoDB initialization and admin tasks.
- **`mongo-app-secret`** (`username`, `password`, `uri`): Dedicated application account granted **only** `readWrite` on `flask_db` by `k8s/mongo-init-configmap.yaml` (`/docker-entrypoint-initdb.d/init-app-user.js`). Contains the URL-encoded connection URI targeting `mongo.faralpha.svc.cluster.local:27017/flask_db?authSource=flask_db`.

> **Security note:** Kubernetes Secrets are base64-encoded by default and are **not** automatically encrypted at rest in every cluster configuration. Enable KMS/encryption-at-rest and RBAC restrictions in production. Also note that `/docker-entrypoint-initdb.d/` runs **only** when `/data/db` is empty on first startup.

See `k8s/secret.example.yaml` for a redacted placeholder template.

### Exact Resource Configuration

```yaml
resources:
  requests:
    cpu: "200m"
    memory: "250M"
  limits:
    cpu: "500m"
    memory: "500M"
```

MongoDB is started with `--auth --wiredTigerCacheSizeGB=0.25 --bind_ip_all` to enforce authentication and cap the WiredTiger cache inside the `500M` container limit.

### Deployment Commands (Explicit Order)

Use Minikube-managed `kubectl` to avoid version skew with Kubernetes `v1.37.0`:

```powershell
minikube -p faralpha image load mongo:7.0
minikube -p faralpha kubectl -- --context faralpha apply -f k8s/namespace.yaml
.\scripts\create-mongo-secrets.ps1 -Profile faralpha -Context faralpha -Namespace faralpha
minikube -p faralpha kubectl -- --context faralpha apply -f k8s/mongo-init-configmap.yaml
minikube -p faralpha kubectl -- --context faralpha apply -f k8s/mongo-headless-service.yaml
minikube -p faralpha kubectl -- --context faralpha apply -f k8s/mongo-service.yaml
minikube -p faralpha kubectl -- --context faralpha apply -f k8s/mongo-statefulset.yaml
minikube -p faralpha kubectl -- --context faralpha rollout status statefulset/mongo -n faralpha
```

### Verification & Persistence Commands

```powershell
minikube -p faralpha kubectl -- --context faralpha get statefulset,pod,svc,endpointslices,pvc,secret -n faralpha -o wide
minikube -p faralpha kubectl -- --context faralpha get pv
minikube -p faralpha kubectl -- --context faralpha top pod mongo-0 -n faralpha

# Delete only pod mongo-0 to verify StatefulSet recreation and PVC persistence
minikube -p faralpha kubectl -- --context faralpha delete pod mongo-0 -n faralpha
minikube -p faralpha kubectl -- --context faralpha rollout status statefulset/mongo -n faralpha
```

### Phase 6 Verification Results

- **StatefulSet / Pod:** `statefulset.apps/mongo` `1/1`, `mongo-0` `1/1 Running`, `0` restarts, IP `10.244.0.7`
- **Services & EndpointSlices:** `mongo` (`ClusterIP`, `10.100.74.165`) and `mongo-headless` (`None`) both resolve to `10.244.0.7:27017`
- **Storage:** `pvc/mongo-data-mongo-0` (`1Gi`, `RWO`, `standard`) `Bound` to `pv/pvc-5c91a02d-0900-4239-857b-ee2b0ec235f9`
- **Auth & RBAC:** Unauthenticated `find`/`listDatabases` rejected (`code=13`); wrong credentials rejected (`code=18`); admin auth succeeded; app user granted only `[{"role":"readWrite","db":"flask_db"}]`; admin ops (`listDatabases` with `authorizedDatabases:false`, `serverStatus`, `admin.system.users`, `hostInfo`) all rejected (`code=13`)
- **DNS & PyMongo:** `mongo` / `mongo.faralpha.svc.cluster.local` → `10.100.74.165`; `mongo-0.mongo-headless.faralpha.svc.cluster.local` → `10.244.0.7`; PyMongo 4.10.1 ping `{'ok': 1.0}` and marker readback succeeded
- **Persistence:** Deleting `mongo-0` changed pod UID (`51fe7771-...` → `90284c98-...`) while PVC UID (`5c91a02d-...`) and PV name stayed identical; `phase6-persist-marker-001` survived
- **Metrics:** `requests={cpu: 200m, memory: 250M}`, `limits={cpu: 500m, memory: 500M}`; actual usage `319m` CPU / `112Mi` RAM, zero `OOMKilled`
- **Evidence:** Saved in `screenshots/phase6-evidence.txt`

### Troubleshooting

```powershell
minikube -p faralpha kubectl -- --context faralpha describe statefulset mongo -n faralpha
minikube -p faralpha kubectl -- --context faralpha describe pod mongo-0 -n faralpha
minikube -p faralpha kubectl -- --context faralpha logs mongo-0 -n faralpha --tail=50
minikube -p faralpha kubectl -- --context faralpha get events -n faralpha --sort-by='.lastTimestamp'
```

## Kubernetes Flask Deployment (Phase 7)

### Core Kubernetes Resource Differences

- **Pod:** Smallest deployable unit running one or more containers (e.g., `mongo-0` or `flask-app-...`). Ephemeral — replaced pods get new names/UIDs/IPs.
- **ReplicaSet:** Ensures a specified number of identical stateless Pod replicas are always running (`flask-app-59657bf7b`).
- **Deployment:** Manages ReplicaSets declaratively, enabling rolling updates (`maxUnavailable: 0`, `maxSurge: 1`), rollbacks (`revisionHistoryLimit: 3`), and self-healing for stateless apps like Flask.
- **StatefulSet:** Similar controller for stateful workloads (`mongo`) providing stable pod identity (`mongo-0`), ordered lifecycle, and persistent per-pod storage (`volumeClaimTemplates`).
- **Service:** Stable virtual endpoint and DNS name routing traffic to matching pods (`flask-service` `NodePort 30080` for external access; `mongo` `ClusterIP` and `mongo-headless` for internal DB access).

### Architecture & Configuration

- **Deployment:** `flask-app` in namespace `faralpha`, `2` replicas, image `flask-mongodb-app:v1.0.0` (`imagePullPolicy: IfNotPresent`), port `5000`, `RollingUpdate` (`maxUnavailable: 0`, `maxSurge: 1`), `terminationGracePeriodSeconds: 40`.
- **Authenticated MongoDB connectivity:** `MONGODB_URI` injected via `secretKeyRef` from `mongo-app-secret` (`uri` key) pointing to `mongo.faralpha.svc.cluster.local:27017` using the restricted `readWrite` account (never root). `DB_NAME=flask_db`, `COLLECTION_NAME=data`.
- **Exact resource configuration (per replica):**
  - Requests: `cpu: "200m"`, `memory: "250M"` (Phase 8 HPA CPU utilization % will be calculated against the **`200m`** CPU request).
  - Limits: `cpu: "500m"`, `memory: "500M"`.
- **Security:** `automountServiceAccountToken: false`; container `securityContext` enforces `runAsNonRoot: true`, `runAsUser: 10001`, `runAsGroup: 10001`, `allowPrivilegeEscalation: false`, `capabilities.drop: ["ALL"]`, `seccompProfile.type: RuntimeDefault`.
- **Probes:**
  - `startupProbe` / `livenessProbe`: `HTTP GET /health:5000` (keeps container alive during temporary DB outages).
  - `readinessProbe`: `HTTP GET /ready:5000` (`timeoutSeconds: 8`, `periodSeconds: 10`, `failureThreshold: 2`) — removes pods from Service routing during DB outages without restarting them.
- **Service:** `flask-service` (`NodePort`, `5000:30080/TCP`) in `faralpha`.

### Deployment & Validation Commands

```powershell
# Server-side dry-run validation
minikube -p faralpha kubectl -- --context faralpha apply --dry-run=server -f k8s/app-deployment.yaml
minikube -p faralpha kubectl -- --context faralpha apply --dry-run=server -f k8s/app-service.yaml

# Apply manifests & wait for rollout
minikube -p faralpha kubectl -- --context faralpha apply -f k8s/app-deployment.yaml
minikube -p faralpha kubectl -- --context faralpha apply -f k8s/app-service.yaml
minikube -p faralpha kubectl -- --context faralpha -n faralpha rollout status deployment/flask-app --timeout=180s

# Inspect resources & metrics
minikube -p faralpha kubectl -- --context faralpha get deployment,replicaset,statefulset,pod,svc,endpointslices -n faralpha -o wide
minikube -p faralpha kubectl -- --context faralpha top pods -n faralpha
```

### Accessing Flask from Windows (Docker Driver)

Because the Docker driver isolates the Minikube node IP on Windows, use one of these two supported methods:

1. **Minikube Service Tunnel (exposes NodePort via a local loopback URL while terminal stays open):**
   ```powershell
   minikube -p faralpha service flask-service -n faralpha --url
   ```
   *(Phase 7 active URL: `http://127.0.0.1:55152`)*
2. **`kubectl port-forward` (forwards a chosen local port directly to the Service):**
   ```powershell
   minikube -p faralpha kubectl -- --context faralpha -n faralpha port-forward service/flask-service 5002:5000
   ```

### Phase 7 Verification Results

- **Rollout:** `deployment.apps/flask-app` `2/2` (`replicaset/flask-app-59657bf7b`), `service/flask-service` `NodePort 5000:30080/TCP`, EndpointSlice updated with both ready pods
- **API & tests (`http://127.0.0.1:55152`):** `GET /`, `/health`, `/ready`, `POST /data` (`201`, `{}` `201`, invalid `400`), `GET /data` (excludes `_id`, includes Phase 6 marker) all passed; **11/11** unit tests (`0.159s`) and **6/6** integration tests (`0.986s`) passed
- **Shared DB & traffic:** Both replicas served requests (`k8j2f`: 30 log lines, `wg9h7`: 24 log lines); document `cross-replica-phase7-001` written via `k8j2f` was retrieved via `wg9h7` without `_id`
- **Self-healing:** Deleting `k8j2f` triggered replacement pod `cxtrl` (new UID/IP); **57/57** `GET /health` probes succeeded (`fail=0`) during replacement
- **Security & metrics:** Both replicas run as UID/GID `10001`, `automountServiceAccountToken=false`, `drop: ["ALL"]`, `RuntimeDefault` seccomp; actual usage `98m/68Mi` and `58m/68Mi` (`mongo-0`: `136m/328Mi`)
- **Controlled DB outage (`statefulset/mongo` → `0` → `1`):** Both Flask pods stayed `Running` (`0/1`, `0` restarts) and dropped to `ready: false`/`serving: false` in EndpointSlice; direct pod requests returned `/health 200`, `/ready 503`, `/data 503` (zero leaked credentials); restoring `mongo` to `1` auto-recovered Flask to `2/2`
- **Evidence:** Saved in `screenshots/phase7-evidence.txt`

## Horizontal Pod Autoscaler (Phase 8)

### Architecture & Configuration

`k8s/app-hpa.yaml` configures an `autoscaling/v2` `HorizontalPodAutoscaler` (`flask-hpa`) targeting `Deployment/flask-app` in namespace `faralpha`:

- **`minReplicas`:** `2` | **`maxReplicas`:** `5`
- **Target metric:** `cpu` `averageUtilization: 70`
- **CPU request vs. CPU limit:** HPA computes utilization relative to the **`200m` CPU request**, **not** the `500m` limit. Therefore, `70%` utilization equals **`140m` average CPU per Flask pod**.
- **Scaling formula:**
  ```text
  desiredReplicas = ceil(currentReplicas * (currentMetricValue / desiredMetricValue))
  ```
  Actual scaling is also governed by tolerance (default `±10%`), pod readiness, missing metrics, stabilization windows (`0s` up / `300s` down by default), and scale-up rate limits.
- **Metrics Server dependency:** Requires `v1beta1.metrics.k8s.io` (`AVAILABLE=True`) to supply live pod CPU metrics.
- **Important caveat:** Re-applying `k8s/app-deployment.yaml` while it contains `replicas: 2` can temporarily reset an HPA-managed replica count until the next HPA reconciliation cycle.

### Apply & Monitor HPA

```powershell
minikube -p faralpha kubectl -- --context faralpha apply --dry-run=server -f k8s/app-hpa.yaml
minikube -p faralpha kubectl -- --context faralpha apply -f k8s/app-hpa.yaml
minikube -p faralpha kubectl -- --context faralpha -n faralpha get hpa flask-hpa -w
minikube -p faralpha kubectl -- --context faralpha -n faralpha describe hpa flask-hpa
minikube -p faralpha kubectl -- --context faralpha -n faralpha top pods
```

### Reusable Load Generator

Run bounded HTTP load against internal Service DNS (`http://flask-service.faralpha.svc.cluster.local:5000/`) using `scripts/run-load-test.ps1` (cleans up its temporary pod and ConfigMap automatically):

```powershell
.\scripts\run-load-test.ps1 -Concurrency 24 -DurationSeconds 180
```

### Phase 8 Observed Results (vs. Expected Behavior)

- **Baseline (`2026-12-29T13:53:30Z`):** `2/2` replicas, `cpu: 1% (3m) / 70%`, `69Mi` RAM per Flask pod, `mongo-0` `156m / 180Mi`
- **Load test (`13:53:45Z–13:56:46Z`, `24` concurrent threads, `180.09s`):** **`79,663`** requests, **`79,663` succeeded (`0` failed)**, **`442.36` RPS**, avg latency **`54.24ms`**, p95 **`95.5ms`**, status `200: 79663`
- **Scale-up (automatic):**
  - Peak CPU: **`192% (384m)`** average across 2 pods (`ceil(2 * 384 / 140) = 6`, capped at `maxReplicas: 5`)
  - `13:55:24Z`: HPA scaled **`2 → 4`** (`cpu above target`)
  - `13:55:35Z`: HPA scaled **`4 → 5`** (`cpu above target`, `ScalingLimited=True/TooManyReplicas`)
  - `13:55:47Z`: **`5/5 Ready`**, `0` restarts; peak aggregate Flask usage **`1174m` CPU / `343Mi` RAM** (`219m–248m` and `67Mi–70Mi` per pod)
  - Expected vs. observed note: Kubernetes default scale-up policy stepped `2 → 4` (+100%) before adding the 5th pod 15s later.
- **Scale-down (automatic, default `300s` stabilization window):**
  - Load stopped at `13:56:46Z`; CPU dropped to `1% (2m)` by `13:58:32Z`
  - `14:03:03Z`: HPA scaled **`5 → 2`** (`All metrics below target`)
  - `14:03:24Z`: **`2/2 Ready`**, `cpu: 1% (2m)`, `69Mi` RAM per pod
- **Observed MongoDB behavior:** `mongo-0` stayed healthy (`0` restarts, zero `OOMKilled`), peaking at `221m / 288Mi`; two transient `5s` `mongosh` probe timeouts occurred under peak node load (candidate to raise `timeoutSeconds` from `5` to `10` in hardening).
- **Post-scaling verification:** All 4 database markers (`phase6-persist-marker-001`, `phase7-k8s-001`, `cross-replica-phase7-001`, `phase8-scale-001`) intact; `pvc/mongo-data-mongo-0` `Bound`; **11/11** unit tests (`0.088s`) and **6/6** integration tests (`0.982s`) passed.
- **Evidence:** `screenshots/phase8-evidence.txt` and `screenshots/phase8-scaling-metrics.csv`.

### Troubleshooting `<unknown>` CPU Metrics

```powershell
# 1. Confirm Metrics Server APIService is Available=True
minikube -p faralpha kubectl -- --context faralpha get apiservice v1beta1.metrics.k8s.io
# 2. Check Metrics Server pod & logs
minikube -p faralpha kubectl -- --context faralpha logs -n kube-system deployment/metrics-server
# 3. Verify target Deployment containers specify resources.requests.cpu
minikube -p faralpha kubectl -- --context faralpha -n faralpha get deployment flask-app -o yaml | Select-String 'requests:' -Context 0,3
```

### Manual Screenshot Moments (if GUI screenshots are needed)

1. `minikube -p faralpha kubectl -- --context faralpha -n faralpha describe hpa flask-hpa` (shows all 3 `SuccessfulRescale` events)
2. `minikube -p faralpha kubectl -- --context faralpha -n faralpha top pods` (baseline & peak)
3. `Get-Content screenshots\phase8-scaling-metrics.csv` (full time-series table)

## Development Roadmap

- [x] **Phase 1 — Project Initialization & Environment Setup:** Verify tools, install Python 3.10.11, create `venv/`, initialize Git, configure `.gitignore` and `.env.example`.
- [x] **Phase 2 — Flask REST API & Assignment Compliance:** Upgrade to `pymongo==4.10.1`, implement `/`, `POST /data`, `GET /data`, `/health`, and `/ready`, harden `.dockerignore`, add unit tests in `tests/test_api.py`, and update documentation.
- [x] **Phase 3 — MongoDB Integration & Local End-to-End Testing:** Verified against real `mongo:7.0` (`7.0.50`) in Docker with `flask-mongodb-local-data`, added opt-in `tests/test_integration.py`, verified outage/recovery and persistence across container recreation.
- [x] **Phase 4 — Docker Containerization:** Refactored `Dockerfile` (`python:3.10-slim`, non-root `appuser`, Gunicorn 2 workers, `SIGTERM` graceful shutdown, stdlib `HEALTHCHECK`), built `flask-mongodb-app:v1.0.0` (`204MB`), verified Docker DNS, API/unit/integration tests, restart, and outage recovery.
- [x] **Phase 5 — Kubernetes Environment Setup:** Installed `minikube v1.39.0`, created `faralpha` cluster (`v1.37.0`), verified Metrics Server, CoreDNS, default StorageClass (`standard`), created `faralpha` namespace, loaded `flask-mongodb-app:v1.0.0`, and audited existing `k8s/` manifests.
- [x] **Phase 6 — Kubernetes Database Deployment:** Deployed `mongo:7.0` `StatefulSet` (`mongo-headless` + `mongo` ClusterIP, `volumeClaimTemplates` `1Gi`, exact `200m/250M` req & `500m/500M` lim), imperative least-privilege Secrets (`readWrite` on `flask_db`), verified auth, DNS, PyMongo connectivity, and persistence across `mongo-0` recreation.
- [x] **Phase 7 — Kubernetes Application Deployment:** Deployed `flask-app` (`2/2`, `flask-mongodb-app:v1.0.0`, `MONGODB_URI` from `mongo-app-secret`, `/health` + `/ready` probes, non-root `10001`, exact `200m/250M` req & `500m/500M` lim) and `flask-service` (`NodePort 30080`), verified shared DB, `57/57` self-healing probes, and controlled DB outage/recovery.
- [x] **Phase 8 — Autoscaling & Verification:** Deployed `flask-hpa` (`min: 2`, `max: 5`, `70%` CPU of `200m` request), ran `79,663` requests (`442.36` RPS, `0` failed), verified automatic `2 → 4 → 5` scale-up and `5 → 2` scale-down after `300s` stabilization, saved CSV/evidence, and passed all 17 tests.
