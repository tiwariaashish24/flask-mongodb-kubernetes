# flask-mongodb-kubernetes

Containerized Flask REST API with authenticated MongoDB 7.0, Kubernetes persistent storage, health/readiness probes, Horizontal Pod Autoscaling (HPA), and verified load-testing results for the **FarAlpha Technologies DevOps Intern Assignment**.

**Author:** Ashish Kumar Tiwari

## Project Overview & Objectives

- **REST API:** Python Flask service with schema-free JSON persistence, sanitized error handling, and dedicated liveness (`/health`) and readiness (`/ready`) endpoints.
- **Containerization:** Hardened `python:3.10-slim` Docker image running Gunicorn (2 sync workers) as non-root UID/GID `10001` with graceful `SIGTERM` shutdown.
- **Database:** Authenticated MongoDB 7.0 `StatefulSet` with a least-privilege `readWrite` app user, internal-only Services, and dynamically provisioned `1Gi` persistent storage.
- **Orchestration & Autoscaling:** 2-replica `Deployment`, `NodePort` Service (`30080`), exact `200m/250M` requests and `500m/500M` limits, and `autoscaling/v2` HPA scaling automatically between **2 and 5 replicas** at 70% CPU utilization.

## System Architecture

```mermaid
flowchart LR
    Client["Client / Evaluator (Windows)"] -->|"NodePort 30080 / Minikube Tunnel"| Svc["Service: flask-service (NodePort)"]
    Svc --> Pods["Deployment: flask-app (2-5 pods, UID 10001, Gunicorn)"]
    HPA["HPA: flask-hpa (70% CPU of 200m)"] -.->|"Scales 2-5"| Pods
    MS["Metrics Server (v1beta1.metrics.k8s.io)"] -.->|"CPU / Mem"| HPA
    Pods -->|"MONGODB_URI via mongo-app-secret"| MSvc["Service: mongo (ClusterIP :27017)"]
    MSvc --> Mongo["StatefulSet: mongo-0 (mongo:7.0, --auth)"]
    HSvc["Service: mongo-headless (None)"] -.->|"Stable DNS"| Mongo
    Mongo --> PVC["PVC: mongo-data-mongo-0 (1Gi RWO, standard)"]
```

- **Namespace:** `faralpha` isolates all application and database resources.
- **Internal DNS:** Flask connects via `mongo.faralpha.svc.cluster.local:27017`. The `StatefulSet` pod maintains stable DNS `mongo-0.mongo-headless.faralpha.svc.cluster.local`.

## Technology Stack

| Layer | Version / Config | Notes |
| --- | --- | --- |
| Python | `3.10.11` (local `venv/`) / `3.10.22` (image) | Preferred runtime for assignment pins |
| Flask | `2.0.2` | Exact assignment pin |
| Werkzeug | `2.0.3` | Exact assignment pin |
| PyMongo | `4.10.1` | Intentional upgrade for MongoDB 7.0 (see below) |
| Gunicorn | `23.0.0` | Linux container WSGI server (2 workers) |
| MongoDB | `7.0` (`7.0.50`) | `--auth`, `--wiredTigerCacheSizeGB=0.25` |
| Docker | `29.2.1` | Image `flask-mongodb-app:v1.0.0` (`204MB`) |
| Kubernetes | Minikube `v1.39.0` (K8s `v1.37.0`) | Profile `faralpha`, `containerd 2.3.4` |
| `kubectl` | `v1.34.1` (host) / `v1.37.0` (Minikube) | Prefer `minikube -p faralpha kubectl --` |

> **Why PyMongo `4.10.1` instead of `3.12.0`?** The original assignment listed `pymongo==3.12.0`, which officially supports only up to **MongoDB 5.0**. Because this deployment runs **MongoDB 7.0**, `pymongo==4.10.1` is required for official wire-protocol, authentication, and security compatibility. `Flask==2.0.2` and `Werkzeug==2.0.3` remain pinned to the exact assignment versions.

## Project Directory Structure

```text
flask-mongodb-kubernetes/
├── app.py                                           # Flask REST API (/, /data, /health, /ready)
├── requirements.txt                                 # Pinned Python dependencies
├── Dockerfile                                       # python:3.10-slim, UID 10001, Gunicorn
├── .dockerignore                                    # Excludes secrets, venvs, k8s/, screenshots/
├── .gitignore                                       # Excludes venvs, caches, .env*, k8s/secret.yaml
├── .env.example                                     # Local env template (no real credentials)
├── README.md
├── docs/
│   └── assignment-compliance.md                     # Requirement-by-requirement PASS/FAIL matrix
├── k8s/
│   ├── namespace.yaml                               # Namespace: faralpha
│   ├── mongo-init-configmap.yaml                    # Env-driven readWrite user init script
│   ├── mongo-headless-service.yaml                  # Headless Service: mongo-headless
│   ├── mongo-service.yaml                           # ClusterIP Service: mongo
│   ├── mongo-statefulset.yaml                       # MongoDB 7.0 StatefulSet + 1Gi template
│   ├── app-deployment.yaml                          # Flask Deployment (2 replicas, non-root)
│   ├── app-service.yaml                             # NodePort Service: flask-service (30080)
│   ├── app-hpa.yaml                                 # HPA (min 2, max 5, 70% CPU of 200m)
│   └── secret.example.yaml                          # Placeholder Secret template only
├── scripts/
│   ├── create-mongo-secrets.ps1                     # CSPRNG Secret generator (stdin only)
│   ├── load-test-flask.py                           # Stdlib HTTP load generator (RPS, p95)
│   └── run-load-test.ps1                            # Temporary in-cluster load test runner
├── tests/
│   ├── test_api.py                                  # 11 mocked unit tests
│   └── test_integration.py                          # 6 opt-in live HTTP integration tests
└── screenshots/
    ├── INDEX.md                                     # Screenshot & evidence guide
    ├── 01-hpa-baseline.jpg                          # Primary screenshots (01-07)
    ├── 02-hpa-load-test-evidence.jpg
    ├── 03-hpa-scale-up.jpg
    ├── 04-five-flask-pods-running.jpg
    ├── 05-hpa-scale-down.jpg
    ├── 06-hpa-rescale-events.png
    ├── 07-persistent-storage-and-resource-metrics.jpg
    ├── 08-five-pods-watch.jpg                       # Supplementary screenshots (08-10)
    ├── 09-hpa-five-replicas-after-load.jpg
    ├── 10-hpa-three-replicas.jpg
    ├── phase5-evidence.txt                          # Plain-text verification logs
    ├── phase6-evidence.txt
    ├── phase7-evidence.txt
    ├── phase8-evidence.txt
    ├── phase8-scaling-metrics.csv                   # 39-row timestamped autoscaling dataset
    └── phase9-evidence.txt
```

## Prerequisites & Installation (Windows PowerShell)

- Windows 10/11 with PowerShell 5.1+
- Python 3.10 (`py -3.10`)
- Docker Desktop (running)
- Git
- Minikube (`winget install -e --id Kubernetes.minikube`) and `kubectl` (bundled with Docker Desktop)

> **Windows PATH note:** If `minikube` is not recognized in a new PowerShell window, call `"C:\Program Files\Kubernetes\Minikube\minikube.exe"` directly or refresh `PATH`:
> ```powershell
> $env:Path += ";C:\Program Files\Kubernetes\Minikube"
> ```

## Python Virtual Environment Setup & Benefits

```powershell
py -3.10 -m venv venv
.\venv\Scripts\Activate.ps1
.\venv\Scripts\python.exe -m pip install Flask==2.0.2 Werkzeug==2.0.3 pymongo==4.10.1
.\venv\Scripts\python.exe -m pip check
```

*(Note: `gunicorn==23.0.0` is listed in `requirements.txt` for Linux containers only and is not installed on native Windows.)*

**Why use a virtual environment?**
- Isolates project dependencies from global Python installations.
- Guarantees reproducible versions (`Flask==2.0.2`, `Werkzeug==2.0.3`, `pymongo==4.10.1`).
- Prevents version conflicts across projects and integrates cleanly with VS Code (`venv\Scripts\python.exe`).

## Local Flask & MongoDB Setup

```powershell
# Start isolated loopback-only MongoDB 7.0 (use host port 27018 if 27017 is occupied)
docker volume create flask-mongodb-local-data
docker run -d --name flask-mongodb-local -p 127.0.0.1:27018:27017 -v flask-mongodb-local-data:/data/db mongo:7.0

# Run Flask locally (debug mode disabled by default)
$env:MONGODB_URI = "mongodb://localhost:27018/"
$env:DB_NAME = "flask_db"
$env:COLLECTION_NAME = "data"
.\venv\Scripts\python.exe app.py
```

## REST API Endpoints

| Method | Path | Behavior | Status Codes |
| --- | --- | --- | --- |
| `GET` | `/` | Plain-text welcome message with dynamic UTC time (`Welcome to the Flask app! The current time is: YYYY-MM-DD HH:MM:SS UTC`) | `200` |
| `POST` | `/data` | Inserts any valid JSON object into `flask_db.data` (no fixed schema). Returns `{"status": "Data inserted"}`. | `201`, `400`, `503` |
| `GET` | `/data` | Returns all documents from `flask_db.data` as a JSON array excluding `_id` (`[]` if empty). | `200`, `503` |
| `GET` | `/health` | Lightweight liveness probe (does not query MongoDB). | `200` |
| `GET` | `/ready` | Readiness probe executing `admin.command("ping")`. | `200`, `503` |

```powershell
$BASE = "http://127.0.0.1:5000"  # or your active Minikube tunnel URL
Invoke-RestMethod "$BASE/"
Invoke-RestMethod -Method Post -Uri "$BASE/data" -ContentType "application/json" -Body '{"sensor":"temp-1","value":24.5}'
Invoke-RestMethod "$BASE/data"
Invoke-RestMethod "$BASE/health"
Invoke-RestMethod "$BASE/ready"
```

## Docker Build & Docker Hub Instructions

```powershell
# Build versioned non-root image (python:3.10-slim, Gunicorn 2 workers, stdlib HEALTHCHECK)
docker build -t flask-mongodb-app:v1.0.0 .

# Optional: tag and push to Docker Hub (do NOT commit credentials)
docker login
docker tag flask-mongodb-app:v1.0.0 DOCKERHUB_USERNAME/flask-mongodb-app:v1.0.0
docker push DOCKERHUB_USERNAME/flask-mongodb-app:v1.0.0
```

For local Minikube without pushing to Docker Hub, use `minikube -p faralpha image load flask-mongodb-app:v1.0.0`.

## Minikube Setup & Kubernetes Deployment (Execution Order)

> **Reproducibility note:** The deployment order below was verified via documentation review and server-side dry-runs (`8/8` active manifests). It has **not** been tested by destroying and rebuilding a fresh cluster from a clean `git clone`.

```powershell
# 1. Start dedicated Minikube cluster & enable Metrics Server
minikube start -p faralpha --driver=docker --cpus=4 --memory=4096
minikube -p faralpha addons enable metrics-server

# 2. Load container images into Minikube
minikube -p faralpha image load flask-mongodb-app:v1.0.0
minikube -p faralpha image load mongo:7.0

# 3. Create namespace & generate MongoDB Secrets (CSPRNG via stdin; zero disk leak)
minikube -p faralpha kubectl -- --context faralpha apply -f k8s/namespace.yaml
.\scripts\create-mongo-secrets.ps1 -Profile faralpha -Context faralpha -Namespace faralpha

# 4. Deploy MongoDB init ConfigMap, Services, and StatefulSet
minikube -p faralpha kubectl -- --context faralpha apply -f k8s/mongo-init-configmap.yaml
minikube -p faralpha kubectl -- --context faralpha apply -f k8s/mongo-headless-service.yaml
minikube -p faralpha kubectl -- --context faralpha apply -f k8s/mongo-service.yaml
minikube -p faralpha kubectl -- --context faralpha apply -f k8s/mongo-statefulset.yaml
minikube -p faralpha kubectl -- --context faralpha -n faralpha rollout status statefulset/mongo --timeout=180s

# 5. Deploy Flask Deployment and NodePort Service
minikube -p faralpha kubectl -- --context faralpha apply -f k8s/app-deployment.yaml
minikube -p faralpha kubectl -- --context faralpha apply -f k8s/app-service.yaml
minikube -p faralpha kubectl -- --context faralpha -n faralpha rollout status deployment/flask-app --timeout=180s

# 6. Apply Horizontal Pod Autoscaler
minikube -p faralpha kubectl -- --context faralpha apply -f k8s/app-hpa.yaml

# 7. Expose Flask on Windows (keep terminal open for Docker driver tunnel)
minikube -p faralpha service flask-service -n faralpha --url
# Alternative:
# minikube -p faralpha kubectl -- --context faralpha -n faralpha port-forward service/flask-service 5002:5000
```

## Architecture & Configuration Details

- **Flask `Deployment` & `Service`:** 2 baseline replicas (`RollingUpdate`, `maxUnavailable: 0`, `maxSurge: 1`, `terminationGracePeriodSeconds: 40`), non-root `securityContext` (UID/GID `10001`, `allowPrivilegeEscalation: false`, `capabilities.drop: ["ALL"]`, `RuntimeDefault` seccomp), `automountServiceAccountToken: false`. `startupProbe`/`livenessProbe` hit `/health`; `readinessProbe` hits `/ready` (`timeoutSeconds: 8`). Exposed via `flask-service` (`NodePort 5000:30080/TCP`).
- **MongoDB `StatefulSet` & Authentication:** Runs `mongo:7.0` with `--auth --wiredTigerCacheSizeGB=0.25 --bind_ip_all`. Credentials are split across two Secrets generated by `scripts/create-mongo-secrets.ps1`:
  - `mongo-admin-secret` (root account for init/admin only)
  - `mongo-app-secret` (URL-encoded URI with least-privilege `readWrite` role on `flask_db` created by `k8s/mongo-init-configmap.yaml` on first empty-volume boot)
  - *Security note:* Kubernetes Secrets are base64-encoded by default and are not automatically encrypted at rest in every cluster.
- **Persistent Storage (`PV` / `PVC`):** `volumeClaimTemplates` (`mongo-data`, `1Gi`, `ReadWriteOnce`, `storageClassName: standard`) dynamically provisions `pvc/mongo-data-mongo-0` and binds a PV mounted at `/data/db`. *Limitation:* `k8s.io/minikube-hostpath` is single-node local storage, not distributed production storage.
- **Services & Internal DNS:**
  - `ClusterIP` (`mongo`): Internal-only virtual IP routing Flask traffic via `mongo.faralpha.svc.cluster.local:27017` (never exposed externally).
  - Headless Service (`mongo-headless`, `clusterIP: None`): Governing Service giving `mongo-0` stable DNS `mongo-0.mongo-headless.faralpha.svc.cluster.local`.
  - `NodePort` (`flask-service`, `30080`): Exposes the Flask API outside the cluster.
- **Resource Requests & Limits:** Both `flask-app` and `mongo` use exact assignment specifications:
  - Requests: `cpu: "200m"`, `memory: "250M"`
  - Limits: `cpu: "500m"`, `memory: "500M"`
- **Horizontal Pod Autoscaler (`k8s/app-hpa.yaml`):** `autoscaling/v2` targeting `Deployment/flask-app` (`minReplicas: 2`, `maxReplicas: 5`, `averageUtilization: 70`). Utilization is computed relative to the **`200m` CPU request** (`70%` = `140m` avg/pod):
  `desiredReplicas = ceil(currentReplicas * currentMetricValue / desiredMetricValue)`
  *(Caveat: re-applying `k8s/app-deployment.yaml` with `replicas: 2` while HPA is active can temporarily reset scaled replica counts.)*

## Testing and Verification

### Running Automated & Load Tests

```powershell
# Unit tests (11 mocked tests)
.\venv\Scripts\python.exe -m unittest tests/test_api.py -v

# Opt-in live integration tests (6 tests against running Flask + MongoDB)
$env:RUN_INTEGRATION_TESTS = "1"
$env:APP_BASE_URL = "http://127.0.0.1:55152"  # replace with active tunnel URL
.\venv\Scripts\python.exe -m unittest tests/test_integration.py -v

# Reusable bounded in-cluster load test (targets GET / on internal Service DNS)
.\scripts\run-load-test.ps1 -Concurrency 24 -DurationSeconds 180
```

### Original Recorded Load Test Results (`phase8-evidence.txt` & CSV)

> **Important:** The metrics below come exclusively from the **original Phase 8 load test** (`2026-12-29T13:53:45Z–13:56:46Z`, `GET /` only — **not** MongoDB write throughput). The screenshots below show a **separate later live verification run** demonstrating the `2 → 4 → 5 → 3 → 2` lifecycle. Measurements from the two runs are never combined.

| Metric | Recorded Result |
| --- | --- |
| Minimum Flask replicas | `2` |
| Maximum Flask replicas | `5` |
| CPU utilization target | `70%` (of `200m` request) |
| Concurrent load threads | `24` |
| Test duration | `180.09s` (~180 seconds) |
| Total HTTP requests | `79,663` |
| Successful requests | `79,663` (`100%`) |
| Failed requests | `0` |
| Throughput | `442.36` requests/sec |
| Average latency | `54.24 ms` |
| P95 latency | `95.5 ms` |
| Peak CPU utilization | `192%` (`384m` avg/pod) |
| Original run lifecycle | `2 → 4 → 5 → 2` (`~398s` cooldown) |
| Verification screenshot run lifecycle | `2 → 4 → 5 → 3 → 2` (peak `144%/70%` captured) |
| Final replicas after cooldown | `2` |

### Autoscaling & Persistence Screenshots

See [`screenshots/INDEX.md`](screenshots/INDEX.md) for full details on primary (`01`–`07`), supplementary (`08`–`10`), and plain-text/CSV evidence files.

#### 1. Initial HPA Baseline (2 Replicas)
![Initial HPA baseline with 2 replicas at 1% CPU](screenshots/01-hpa-baseline.jpg)

#### 2. Load Test Evidence & Scale-Up Trigger
![Original Phase 8 load test results alongside HPA scaling 2 to 4 at 115% CPU](screenshots/02-hpa-load-test-evidence.jpg)

#### 3. CPU Utilization Exceeding 70% Threshold (`1% → 115% → 144%`)
![HPA watch showing CPU reaching 144%/70% and scaling to 4 replicas](screenshots/03-hpa-scale-up.jpg)

#### 4. Five Healthy Flask Pods Running (`0` Restarts)
![Five Flask pods and mongo-0 all 1/1 Running with zero restarts](screenshots/04-five-flask-pods-running.jpg)

#### 5. Intermediate Scale-Down Step (`3` Replicas) & Final Return to `2`
![HPA scaling down automatically from 3 replicas to 2 replicas](screenshots/05-hpa-scale-down.jpg)

#### 6. HPA Rescaling Events (`2 → 4 → 5 → 3 → 2`)
![describe hpa flask-hpa showing SuccessfulRescale events and historical non-recurring Unauthorized warning](screenshots/06-hpa-rescale-events.png)

*(Note: The `Warning FailedGetScale Unauthorized` shown in the screenshot was a historical, non-recurring transient ServiceAccount token-expiration event inside Minikube's `kube-controller-manager` — verified in `kube-apiserver` logs and `phase9-evidence.txt`; all subsequent rescales succeeded automatically.)*

#### 7. MongoDB PV/PVC Binding & Resource Utilization
![Bound PV, bound PVC mongo-data-mongo-0 (1Gi), and kubectl top pods](screenshots/07-persistent-storage-and-resource-metrics.jpg)

*(Screenshot `07` shows bound storage; authenticated data persistence across `mongo-0` deletion/recreation and `replicas: 0 → 1` is documented in [`screenshots/phase6-evidence.txt`](screenshots/phase6-evidence.txt) and [`screenshots/phase7-evidence.txt`](screenshots/phase7-evidence.txt).)*

### Database Persistence, Auth & Self-Healing Summary

- **Auth & RBAC (`phase6-evidence.txt`):** Unauthenticated queries and wrong passwords rejected (`code=13` / `code=18`); app user restricted to `[{"role":"readWrite","db":"flask_db"}]`; admin operations rejected (`code=13`).
- **Persistence:** Deleting `mongo-0` changed pod UID while keeping PVC UID and PV unchanged; all 5 phase markers (`total_docs=15`) survived MongoDB recreation, `replicas: 0 → 1`, and probe-timeout updates.
- **Self-healing (`phase7-evidence.txt`):** Deleting 1 Flask pod during continuous probing yielded **`57/57` HTTP `200` responses (`0` failures)** while Kubernetes spawned its replacement.
- **Automated tests (final Phase 10 check):** **`11/11` unit tests** (`0.099s`) and **`6/6` integration tests** (`1.228s`) passed.

## Troubleshooting, Limitations & Security Decisions

- **MongoDB probe timeouts (resolved):** Under peak load, `mongo-0` experienced two transient `5s` `mongosh` timeouts caused by CFS CPU throttling (`4259/12621` = `33.7%` periods throttled under the `500m` cap, `0` OOM events). `timeoutSeconds` was raised from **`5` to `10`** while preserving exact `200m/250M` requests and `500m/500M` limits.
- **Historical `FailedGetScale: Unauthorized` warning:** `kube-apiserver` logs confirmed periodic `invalid bearer token, service account token has expired` errors across multiple internal `kube-controller-manager` controllers (`--use-service-account-credentials=true`). Not an RBAC defect; controllers self-recovered (~15s). No RBAC permissions were weakened.
- **No `development-history` screenshots committed:** Two obsolete early-setup screenshots showing legacy `k8s/secret.yaml` example credentials were excluded from the public repository.
- **Common commands:**
  ```powershell
  minikube -p faralpha kubectl -- --context faralpha get apiservice v1beta1.metrics.k8s.io
  minikube -p faralpha kubectl -- --context faralpha -n faralpha describe hpa flask-hpa
  minikube -p faralpha kubectl -- --context faralpha -n faralpha get events --sort-by='.lastTimestamp'
  ```

## Cleanup Instructions

> **Data-loss warning:** Deleting the PVC (`mongo-data-mongo-0`) or running `minikube delete -p faralpha` permanently destroys all data stored inside `flask_db.data`.

```powershell
# Stop cluster safely (preserves data)
minikube stop -p faralpha

# Remove Flask & HPA only (keeps MongoDB & PVC)
minikube -p faralpha kubectl -- --context faralpha delete -f k8s/app-hpa.yaml -f k8s/app-service.yaml -f k8s/app-deployment.yaml

# DESTRUCTIVE: Deletes entire Minikube cluster and persistent volumes
# minikube delete -p faralpha
```

## Compliance & References

- Requirement matrix: [`docs/assignment-compliance.md`](docs/assignment-compliance.md)
- Evidence index: [`screenshots/INDEX.md`](screenshots/INDEX.md)
- Raw autoscaling CSV: [`screenshots/phase8-scaling-metrics.csv`](screenshots/phase8-scaling-metrics.csv)
