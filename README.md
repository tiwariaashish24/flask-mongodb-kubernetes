# flask-mongodb-kubernetes

Containerized Flask REST API with authenticated MongoDB 7.0, Kubernetes persistent storage, health/readiness probes, Horizontal Pod Autoscaling (HPA), and verified load-testing results for the **FarAlpha Technologies DevOps Intern Assignment**.

- **Author:** Ashish Kumar Tiwari
- **GitHub Repository:** https://github.com/tiwariaashish24/flask-mongodb-kubernetes
- **Docker Hub Repository:** https://hub.docker.com/r/tiwariiashish24/flask-mongodb-app
- **Published Image:** `docker.io/tiwariiashish24/flask-mongodb-app:v1.0.0`
- **Verified Digest:** `sha256:7ee0715e42cb008acef55f30daf59eda08f19da0a4371ec8e4f3e1df42761c1c`

## Project Overview & Objectives

- **REST API:** Python Flask service with schema-free JSON persistence, sanitized error handling, and dedicated liveness (`/health`) and readiness (`/ready`) endpoints.
- **Containerization:** Hardened `python:3.10-slim` image running Gunicorn (2 sync workers) as non-root UID/GID `10001` with graceful `SIGTERM` shutdown, published on Docker Hub.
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
| Docker | `29.2.1` | `docker.io/tiwariiashish24/flask-mongodb-app:v1.0.0` (`204MB`) |
| Kubernetes | Minikube `v1.39.0` (K8s `v1.37.0`) | Profile `faralpha`, `containerd 2.3.4` |
| `kubectl` | `v1.34.1` (host) / `v1.37.0` (Minikube) | Prefer `minikube -p faralpha kubectl --` |

> **Why PyMongo `4.10.1` instead of `3.12.0`?** The original assignment referenced `pymongo==3.12.0`, which officially supports only up to **MongoDB 5.0**. Because this deployment runs **MongoDB 7.0**, `pymongo==4.10.1` is required for official wire-protocol, authentication, and security compatibility. `Flask==2.0.2` and `Werkzeug==2.0.3` remain pinned to the exact assignment versions.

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
│   ├── FINAL-AUDIT.md                               # Final Phase 10 audit & readiness report
│   └── assignment-compliance.md                     # Requirement-by-requirement PASS matrix
├── k8s/
│   ├── namespace.yaml                               # Namespace: faralpha
│   ├── mongo-init-configmap.yaml                    # Env-driven readWrite user init script
│   ├── mongo-headless-service.yaml                  # Headless Service: mongo-headless
│   ├── mongo-service.yaml                           # ClusterIP Service: mongo
│   ├── mongo-statefulset.yaml                       # MongoDB 7.0 StatefulSet + 1Gi template
│   ├── app-deployment.yaml                          # Flask Deployment (2 replicas, Docker Hub image)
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

> **Windows PATH note:** If `minikube` is not recognized in a new PowerShell session, call `"C:\Program Files\Kubernetes\Minikube\minikube.exe"` directly or refresh `PATH`:
> ```powershell
> $env:Path += ";C:\Program Files\Kubernetes\Minikube"
> ```

## Local Development & Virtual Environment

```powershell
py -3.10 -m venv venv
.\venv\Scripts\Activate.ps1
.\venv\Scripts\python.exe -m pip install Flask==2.0.2 Werkzeug==2.0.3 pymongo==4.10.1
.\venv\Scripts\python.exe -m pip check

# Start isolated loopback-only MongoDB 7.0 (use host port 27018 if 27017 is occupied)
docker volume create flask-mongodb-local-data
docker run -d --name flask-mongodb-local -p 127.0.0.1:27018:27017 -v flask-mongodb-local-data:/data/db mongo:7.0

# Run Flask locally (debug mode disabled by default; Gunicorn is Linux-only)
$env:MONGODB_URI = "mongodb://localhost:27018/"
$env:DB_NAME = "flask_db"
$env:COLLECTION_NAME = "data"
.\venv\Scripts\python.exe app.py
```

**Why use a virtual environment?** Isolates project dependencies from global Python, guarantees reproducible pinned versions, avoids cross-project conflicts, and pairs cleanly with VS Code (`venv\Scripts\python.exe`).

## Docker Build, Tag, Push & Pull

The production image is already published on [Docker Hub](https://hub.docker.com/r/tiwariiashish24/flask-mongodb-app).

```powershell
# Pull the published image directly (recommended for evaluators)
docker pull docker.io/tiwariiashish24/flask-mongodb-app:v1.0.0

# Build, tag, and push from source (maintainers)
docker build -t flask-mongodb-app:v1.0.0 .
docker login
docker tag flask-mongodb-app:v1.0.0 docker.io/tiwariiashish24/flask-mongodb-app:v1.0.0
docker push docker.io/tiwariiashish24/flask-mongodb-app:v1.0.0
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

## Minikube Setup & Kubernetes Deployment (Execution Order)

`k8s/app-deployment.yaml` pulls directly from `docker.io/tiwariiashish24/flask-mongodb-app:v1.0.0` (`imagePullPolicy: IfNotPresent`), so evaluators do not need access to a local build environment.

> **Reproducibility note:** The sequence below was verified via documentation review, server-side dry-runs (`8/8` active manifests), and a live rolling update to the published Docker Hub image. It has **not** been tested by destroying and rebuilding a fresh cluster from a clean `git clone`.

```powershell
# 1. Clone repository
git clone https://github.com/tiwariaashish24/flask-mongodb-kubernetes.git
cd flask-mongodb-kubernetes

# 2. Start dedicated Minikube cluster & enable Metrics Server
minikube start -p faralpha --driver=docker --cpus=4 --memory=4096
minikube -p faralpha addons enable metrics-server

# 3. Create namespace & generate MongoDB Secrets (CSPRNG via stdin; zero disk leak)
minikube -p faralpha kubectl -- --context faralpha apply -f k8s/namespace.yaml
.\scripts\create-mongo-secrets.ps1 -Profile faralpha -Context faralpha -Namespace faralpha

# 4. Deploy MongoDB init ConfigMap, Services, and StatefulSet
minikube -p faralpha kubectl -- --context faralpha apply -f k8s/mongo-init-configmap.yaml
minikube -p faralpha kubectl -- --context faralpha apply -f k8s/mongo-headless-service.yaml
minikube -p faralpha kubectl -- --context faralpha apply -f k8s/mongo-service.yaml
minikube -p faralpha kubectl -- --context faralpha apply -f k8s/mongo-statefulset.yaml
minikube -p faralpha kubectl -- --context faralpha -n faralpha rollout status statefulset/mongo --timeout=180s

# 5. Deploy Flask Deployment (pulls from Docker Hub) and NodePort Service
minikube -p faralpha kubectl -- --context faralpha apply -f k8s/app-deployment.yaml
minikube -p faralpha kubectl -- --context faralpha apply -f k8s/app-service.yaml
minikube -p faralpha kubectl -- --context faralpha -n faralpha rollout status deployment/flask-app --timeout=180s

# 6. Apply Horizontal Pod Autoscaler
minikube -p faralpha kubectl -- --context faralpha apply -f k8s/app-hpa.yaml

# 7. Access Flask on Windows (keep terminal open for Docker driver tunnel)
minikube -p faralpha service flask-service -n faralpha --url
# Alternative:
# minikube -p faralpha kubectl -- --context faralpha -n faralpha port-forward service/flask-service 5002:5000
```

*(Offline alternative: `minikube -p faralpha image load docker.io/tiwariiashish24/flask-mongodb-app:v1.0.0`.)*

## Architecture & Configuration Details

- **Flask `Deployment` & `Service`:** 2 baseline replicas (`RollingUpdate`, `maxUnavailable: 0`, `maxSurge: 1`, `terminationGracePeriodSeconds: 40`), published image `docker.io/tiwariiashish24/flask-mongodb-app:v1.0.0`, non-root `securityContext` (UID/GID `10001`, `allowPrivilegeEscalation: false`, `capabilities.drop: ["ALL"]`, `RuntimeDefault` seccomp), `automountServiceAccountToken: false`. `startupProbe`/`livenessProbe` hit `/health`; `readinessProbe` hits `/ready` (`timeoutSeconds: 8`). Exposed via `flask-service` (`NodePort 5000:30080/TCP`).
- **MongoDB `StatefulSet` & Authentication:** Runs `mongo:7.0` with `--auth --wiredTigerCacheSizeGB=0.25 --bind_ip_all`. Credentials live in two Secrets created by `scripts/create-mongo-secrets.ps1`:
  - `mongo-admin-secret`: root account for initialization/admin tasks only.
  - `mongo-app-secret`: URL-encoded URI with least-privilege `readWrite` role on `flask_db` created by `k8s/mongo-init-configmap.yaml` on first empty-volume boot.
  - *Security note:* Kubernetes Secrets are base64-encoded by default and are not automatically encrypted at rest in every cluster.
- **Persistent Storage (`PV` / `PVC`):** `volumeClaimTemplates` (`mongo-data`, `1Gi`, `ReadWriteOnce`, `storageClassName: standard`) dynamically provisions `pvc/mongo-data-mongo-0` and binds a PV mounted at `/data/db`. *Limitation:* `k8s.io/minikube-hostpath` is single-node local storage, not distributed production storage.
- **Services & Internal DNS:**
  - `ClusterIP` (`mongo`): Internal-only Service routing Flask via `mongo.faralpha.svc.cluster.local:27017` (never exposed externally).
  - Headless Service (`mongo-headless`, `clusterIP: None`): Gives `mongo-0` stable DNS `mongo-0.mongo-headless.faralpha.svc.cluster.local`.
  - `NodePort` (`flask-service`, `30080`): Exposes the Flask API outside the cluster.
- **Resource Requests & Limits:** Both `flask-app` and `mongo` preserve exact assignment specs:
  - Requests: `cpu: "200m"`, `memory: "250M"`
  - Limits: `cpu: "500m"`, `memory: "500M"`
- **Horizontal Pod Autoscaler (`k8s/app-hpa.yaml`):** `autoscaling/v2` targeting `Deployment/flask-app` (`minReplicas: 2`, `maxReplicas: 5`, `averageUtilization: 70`). CPU % is computed against the **`200m` request** (not the `500m` limit), so `70%` = **`140m` avg/pod**:
  `desiredReplicas = ceil(currentReplicas * currentMetricValue / desiredMetricValue)`
  *(Caveat: re-applying `k8s/app-deployment.yaml` with `replicas: 2` while HPA is active can temporarily reset scaled replica counts.)*

## Testing and Verification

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

> **Run separation note:** Metrics below come exclusively from the **original Phase 8 load test** (`2026-12-29T13:53:45Z–13:56:46Z`, `GET /` only — **not** MongoDB write throughput). Screenshots `01`–`10` below capture a **separate later verification run** demonstrating **`2 → 4 → 5 → 3 → 2`**. Measurements from separate runs are never combined.

| Metric | Recorded Result |
| --- | --- |
| Minimum / Maximum Flask replicas | `2` / `5` |
| CPU utilization target | `70%` (of `200m` request) |
| Concurrent load threads / Duration | `24` / `180.09s` (~180s) |
| Total / Successful / Failed requests | `79,663` / `79,663` / `0` (**`100%`**) |
| Throughput | `442.36` requests/sec |
| Average / P95 latency | `54.24 ms` / `95.5 ms` |
| Peak CPU utilization | `192%` (`384m` avg/pod) |
| Original run lifecycle | `2 → 4 → 5 → 2` (`~398s` cooldown) |
| Verification screenshot run lifecycle | `2 → 4 → 5 → 3 → 2` (peak `144%/70%` captured) |
| Final replicas after cooldown | `2` |

### Autoscaling & Persistence Screenshots

See [`screenshots/INDEX.md`](screenshots/INDEX.md) for the complete inventory (primary `01`–`07`, supplementary `08`–`10`, TXT/CSV logs).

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

*(Note: `Warning FailedGetScale Unauthorized` in screenshot `06` was a historical, non-recurring transient ServiceAccount token-expiration event inside Minikube's `kube-controller-manager`; all later rescales succeeded automatically.)*

#### 7. MongoDB PV/PVC Binding & Resource Utilization
![Bound PV, bound PVC mongo-data-mongo-0 (1Gi), and kubectl top pods](screenshots/07-persistent-storage-and-resource-metrics.jpg)

*(Screenshot `07` shows bound storage; authenticated data persistence across `mongo-0` deletion/recreation and `replicas: 0 → 1` is recorded in [`screenshots/phase6-evidence.txt`](screenshots/phase6-evidence.txt) and [`screenshots/phase7-evidence.txt`](screenshots/phase7-evidence.txt).)*

### Final Verification Summary (Published Image Rollout)

- **Running pods:** Both `flask-app` pods verified running `docker.io/tiwariiashish24/flask-mongodb-app@sha256:7ee0715e42cb008acef55f30daf59eda08f19da0a4371ec8e4f3e1df42761c1c`.
- **Auth, DNS & persistence:** `mongo` / `mongo.faralpha.svc.cluster.local` → `10.100.74.165`, `mongo-0.mongo-headless.faralpha.svc.cluster.local` → `10.244.0.18`; `PYMONGO_PING: {'ok': 1.0}`; all 6 phase markers intact (`total_docs=22`, `no_ids=True`).
- **Automated tests:** **`11/11` unit tests** (`0.067s`) and **`6/6` integration tests** (`0.955s`) passed.

## Troubleshooting, Limitations & Design Decisions

- **MongoDB probe timeouts:** Under `500m` CPU throttling (`33.7%` CFS periods throttled, `0` OOM events), Node.js-based `mongosh` probes occasionally timed out at `5s`. Raising `timeoutSeconds` to `10` reduced timeouts sharply, though one transient `10s` liveness timeout was still observed over a 63-minute window (`0` restarts). Production fix: raise CPU limits or replace `mongosh` exec probes with a lightweight TCP/driver check.
- **Historical `FailedGetScale: Unauthorized` warning:** Traced via `kube-apiserver` logs to periodic `invalid bearer token, service account token has expired` errors across multiple internal `kube-controller-manager` controllers (`--use-service-account-credentials=true`). Self-recovers (~15s); no RBAC weakened; zero active `FailedGetScale` events remain in `faralpha`.
- **Security & alternatives:** Non-root UID `10001`, dropped Linux capabilities, `RuntimeDefault` seccomp, internal-only DB Services, sanitized logs/errors, and `StatefulSet` instead of `Deployment` for MongoDB stability. Legacy Git-ignored `k8s/secret.yaml` and two obsolete credential-showing screenshots are excluded from Git.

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

## Audit & Evidence References

- Final audit report: [`docs/FINAL-AUDIT.md`](docs/FINAL-AUDIT.md)
- Compliance matrix: [`docs/assignment-compliance.md`](docs/assignment-compliance.md)
- Screenshot & log index: [`screenshots/INDEX.md`](screenshots/INDEX.md)
- Raw autoscaling CSV: [`screenshots/phase8-scaling-metrics.csv`](screenshots/phase8-scaling-metrics.csv)
