# FarAlpha Technologies DevOps Assignment — Compliance Audit

**Author:** Ashish Kumar Tiwari  
**Project:** `flask-mongodb-kubernetes`  
**Last Audited:** `2026-12-29` (Phase 10 Final Submission Preparation)

## Requirement-by-Requirement Compliance Matrix

| # | Requirement | Implementation Location | Supporting Evidence | Status |
| --- | --- | --- | --- | --- |
| 1 | `GET /` returns welcome message + dynamic current time | `app.py` (`index`) | `tests/test_api.py`, `tests/test_integration.py` (11/11 + 6/6 PASS) | **PASS** |
| 2 | `POST /data` inserts JSON object, returns HTTP `201` `{"status": "Data inserted"}` | `app.py` (`insert_data`) | Rejects invalid/non-object JSON with `400`; `phase9-evidence.txt` | **PASS** |
| 3 | `GET /data` returns JSON array excluding `_id` | `app.py` (`get_data`) | Projection `{"_id": 0}`; `total_docs=15`, `no_ids=True` | **PASS** |
| 4 | MongoDB integration (`flask_db.data`, `MONGODB_URI`) | `app.py`, `.env.example` | `phase6-evidence.txt`, `phase7-evidence.txt`, live `POST`/`GET` | **PASS** |
| 5 | Dependency compatibility (`Flask==2.0.2`, `Werkzeug==2.0.3`, `pymongo`) | `requirements.txt` | Exact pins for Flask/Werkzeug; intentional `pymongo==4.10.1` for MongoDB 7.0 (see below) | **PASS** |
| 6 | `Dockerfile` and image build instructions | `Dockerfile`, `README.md` | `python:3.10-slim`, non-root UID `10001`, Gunicorn 2 workers; `flask-mongodb-app:v1.0.0` (`204MB`) | **PASS** |
| 7 | Docker Hub tag/push instructions | `README.md` | Commands documented with placeholder `DOCKERHUB_USERNAME` (not pushed yet pending approval) | **PASS** |
| 8 | At least two Flask replicas (`Deployment`) | `k8s/app-deployment.yaml` | `deployment.apps/flask-app` `2/2 Ready` (`RollingUpdate` `0`/`1`) | **PASS** |
| 9 | MongoDB `StatefulSet` with authentication | `k8s/mongo-statefulset.yaml`, `k8s/mongo-init-configmap.yaml`, `scripts/create-mongo-secrets.ps1` | `--auth`, least-privilege `readWrite` app user, `timeoutSeconds: 10`; `phase6-evidence.txt` | **PASS** |
| 10 | Internal-only MongoDB Service & K8s DNS | `k8s/mongo-service.yaml`, `k8s/mongo-headless-service.yaml` | `ClusterIP` (`mongo:27017`) + headless (`mongo-headless`); DNS explained in `README.md` | **PASS** |
| 11 | Accessible Flask Service (`NodePort`) | `k8s/app-service.yaml` | `flask-service` `NodePort 5000:30080/TCP`; active Windows tunnel verified | **PASS** |
| 12 | Persistent database storage (`PV` / `PVC`) | `k8s/mongo-statefulset.yaml` (`volumeClaimTemplates`) | `pvc/mongo-data-mongo-0` (`1Gi`, `RWO`, `standard`) `Bound`; `screenshots/07-persistent-storage-and-resource-metrics.jpg`, `phase6-evidence.txt` | **PASS** |
| 13 | CPU requests: `200m` | `k8s/app-deployment.yaml`, `k8s/mongo-statefulset.yaml` | Verified live on both `flask-app` and `mongo-0` | **PASS** |
| 14 | CPU limits: `500m` | `k8s/app-deployment.yaml`, `k8s/mongo-statefulset.yaml` | Verified live on both `flask-app` and `mongo-0` | **PASS** |
| 15 | Memory requests: `250M` | `k8s/app-deployment.yaml`, `k8s/mongo-statefulset.yaml` | Exact decimal `250M` preserved on both workloads | **PASS** |
| 16 | Memory limits: `500M` | `k8s/app-deployment.yaml`, `k8s/mongo-statefulset.yaml` | Exact decimal `500M` preserved on both workloads | **PASS** |
| 17 | HPA CPU threshold: `70%` | `k8s/app-hpa.yaml` | `averageUtilization: 70` (of `200m` request = `140m`/pod); `screenshots/01-hpa-baseline.jpg` | **PASS** |
| 18 | HPA minimum replicas: `2` | `k8s/app-hpa.yaml` | `minReplicas: 2`; `screenshots/05-hpa-scale-down.jpg` | **PASS** |
| 19 | HPA maximum replicas: `5` | `k8s/app-hpa.yaml` | `maxReplicas: 5`; `screenshots/04-five-flask-pods-running.jpg` | **PASS** |
| 20 | Genuine autoscaling results & screenshots | `screenshots/`, `README.md` | Original run (`phase8-evidence.txt`, CSV: `79,663` req, `192%` CPU, `2→4→5→2`) + screenshot run (`01`–`10`: `2→4→5→3→2`) | **PASS** |
| 21 | Security hygiene (no leaked secrets/venvs) | `.gitignore`, `.dockerignore`, `k8s/secret.example.yaml` | Git history scan: zero real credentials; obsolete credential screenshots excluded | **PASS** |

## Intentional Deviation: PyMongo `4.10.1` vs. `3.12.0`

The original assignment referenced `pymongo==3.12.0`. Official MongoDB driver compatibility stops at **MongoDB Server 5.0** for PyMongo `3.12.x`. Because this deployment uses **MongoDB 7.0** (`mongo:7.0`), `pymongo==4.10.1` is required for official wire-protocol, authentication, and security support. `Flask==2.0.2` and `Werkzeug==2.0.3` remain pinned to the exact assignment versions.

## Reproducibility Statement

The documented deployment sequence was verified through documentation review and server-side dry-run validation (`8/8` active manifests passed). It has **not** been tested by destroying the existing cluster and rebuilding from a fresh `git clone`.
