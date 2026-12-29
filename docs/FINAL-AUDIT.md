# Final Audit & Submission Readiness Report

**Project:** `flask-mongodb-kubernetes`  
**Author:** Ashish Kumar Tiwari  
**Audit Date:** `2026-12-29` (Phase 10 Final Submission Audit)  
**GitHub Repository:** https://github.com/tiwariaashish24/flask-mongodb-kubernetes  
**Docker Hub Repository:** https://hub.docker.com/r/tiwariiashish24/flask-mongodb-app  

---

## 1. Published Docker Image Details

| Field | Value |
| --- | --- |
| Full image reference | `docker.io/tiwariiashish24/flask-mongodb-app:v1.0.0` |
| Verified digest | `sha256:7ee0715e42cb008acef55f30daf59eda08f19da0a4371ec8e4f3e1df42761c1c` |
| Docker Hub HTTP check | `HTTP 200` (`https://hub.docker.com/r/tiwariiashish24/flask-mongodb-app`) |
| Base image / runtime | `python:3.10-slim` (`Python 3.10.22`), Gunicorn `23.0.0` (2 workers) |
| Non-root user | `appuser` (UID/GID `10001`), `STOPSIGNAL SIGTERM`, stdlib `HEALTHCHECK` |
| Running pod digest match | **Confirmed** on both `flask-app-ffc7dd795-b2vfk` and `flask-app-ffc7dd795-bmwpv` |

---

## 2. Requirement-by-Requirement Compliance Checklist

| # | Requirement | Status | Evidence |
| --- | --- | --- | --- |
| 1 | `GET /` welcome message + dynamic timestamp | **PASS** | `app.py`; `200 text/plain`; unit + integration + live verified |
| 2 | `POST /data` inserts JSON object, returns `201` `{"status": "Data inserted"}` | **PASS** | `app.py`; invalid/non-object JSON rejected with `400` |
| 3 | `GET /data` returns JSON array excluding `_id` | **PASS** | Projection `{"_id": 0}`; `total_docs=22`, `no_ids=True` |
| 4 | MongoDB integration (`flask_db.data`, `MONGODB_URI`) | **PASS** | `pymongo.MongoClient`, `connect=False`, bounded timeouts |
| 5 | Assignment dependencies (`Flask==2.0.2`, `Werkzeug==2.0.3`, `pymongo`) | **PASS (Deviation)** | Exact Flask/Werkzeug pins; `pymongo==4.10.1` required for MongoDB `7.0` |
| 6 | Hardened `Dockerfile` & Docker Hub publication | **PASS** | Published & verified digest match on live pods |
| 7 | `Deployment` with ≥2 baseline replicas | **PASS** | `k8s/app-deployment.yaml`, `2/2 Ready` (`RollingUpdate` `0`/`1`) |
| 8 | MongoDB `StatefulSet` with authentication | **PASS** | `k8s/mongo-statefulset.yaml`, `--auth`, least-privilege `readWrite` app user |
| 9 | Internal-only MongoDB Service & K8s DNS | **PASS** | `mongo` (`ClusterIP:27017`) + `mongo-headless` (`None`); in-pod DNS verified |
| 10 | Accessible Flask Service (`NodePort`) | **PASS** | `flask-service` `NodePort 5000:30080/TCP` |
| 11 | Persistent storage (`PV` / `PVC`) | **PASS** | `pvc/mongo-data-mongo-0` (`1Gi`, `RWO`, `standard`) `Bound`; survival verified across recreation & `0 → 1` scaling |
| 12 | Resource requests: `cpu: 200m`, `memory: 250M` | **PASS** | Verified on both `flask-app` and `mongo` |
| 13 | Resource limits: `cpu: 500m`, `memory: 500M` | **PASS** | Verified on both `flask-app` and `mongo` |
| 14 | HPA `cpu` target `70%`, `minReplicas: 2`, `maxReplicas: 5` | **PASS** | `k8s/app-hpa.yaml` (`autoscaling/v2`) |
| 15 | Verified autoscaling results & screenshots | **PASS** | Run 1 (`phase8-evidence.txt`, CSV): `2→4→5→2`; Run 2 (`01`–`10`): `2→4→5→3→2` |
| 16 | Security hygiene (`.gitignore`, `.dockerignore`, no leaked creds) | **PASS** | Git history scanned (zero real creds); `k8s/secret.yaml` ignored |
| 17 | Complete evaluator-ready `README.md` | **PASS** | Actual GitHub & Docker Hub links, no placeholders, zero broken links |
| 18 | Final Git commit/push of Docker Hub manifest & audit docs | **PENDING** | Awaiting user approval (no commit/push executed automatically) |
| 19 | Submission email sent | **PENDING** | Draft prepared; not sent automatically |

**Failed requirements:** `0`

---

## 3. Actual Test & Benchmark Results

- **Unit tests (`tests/test_api.py`):** **`11/11` passed** (`0.067s`)
- **Integration tests (`tests/test_integration.py` vs. `http://127.0.0.1:55152`):** **`6/6` passed** (`0.955s`)
- **Live API check (after Docker Hub rollout):** `GET / 200`, `/health 200`, `/ready 200`, `POST /data 201` (`phase10-dockerhub-001`), invalid JSON `400`, `GET /data 200` (`total_docs=22`, all 6 phase markers intact, `no_ids=True`)
- **In-pod DNS & authenticated PyMongo:** `mongo` / `mongo.faralpha.svc.cluster.local` → `10.100.74.165`, `mongo-0.mongo-headless.faralpha.svc.cluster.local` → `10.244.0.18`, `PYMONGO_PING: {'ok': 1.0}`
- **Original Phase 8 load test (`GET /` only, 24 threads, `180.09s`):** `79,663 / 79,663` (`100%`), `0` failed, **`442.36` RPS**, avg **`54.24 ms`**, p95 **`95.5 ms`**, peak CPU **`192%`** (`384m` avg/pod), lifecycle **`2 → 4 → 5 → 2`** (`~398s` cooldown)
- **Later live screenshot verification run:** lifecycle **`2 → 4 → 5 → 3 → 2`** (peak `144%/70%` captured)

---

## 4. Screenshot & Evidence Inventory

- **Primary screenshots (`01`–`07`):** `01-hpa-baseline.jpg`, `02-hpa-load-test-evidence.jpg`, `03-hpa-scale-up.jpg`, `04-five-flask-pods-running.jpg`, `05-hpa-scale-down.jpg`, `06-hpa-rescale-events.png`, `07-persistent-storage-and-resource-metrics.jpg`
- **Supplementary screenshots (`08`–`10`):** `08-five-pods-watch.jpg`, `09-hpa-five-replicas-after-load.jpg`, `10-hpa-three-replicas.jpg`
- **Plain-text & CSV logs:** `phase5-evidence.txt`, `phase6-evidence.txt`, `phase7-evidence.txt`, `phase8-evidence.txt`, `phase8-scaling-metrics.csv` (39 rows), `phase9-evidence.txt`, `INDEX.md`
- **Docker Hub GUI screenshot:** None provided by user (repository verified via HTTP `200` and live pod digest match instead; never fabricated).
- **Excluded screenshots:** Two obsolete setup screenshots showing legacy `k8s/secret.yaml` example credentials and one near-duplicate final screenshot were excluded.

---

## 5. Known Limitations, Remaining Issues & Recommended Fixes

| Issue / Limitation | Severity | Status / Recommended Fix |
| --- | --- | --- |
| `mongo-0` `mongosh` liveness probe timed out once after `10s` over a 63-minute window (`0` restarts) | Low | Caused by `mongosh` Node.js startup under `500m` CPU CFS throttling (`oom=0`). For production, raise CPU limits or replace `mongosh` exec probes with a lightweight TCP/driver health check. |
| Transient `FailedGetScale: Unauthorized` warning seen historically in Minikube `v1.37.0` | Low | Traced to `kube-apiserver` short-lived ServiceAccount token rotation across internal `kube-controller-manager` controllers (`--use-service-account-credentials=true`). Zero active `FailedGetScale` events remain in `faralpha`. |
| Single-node `minikube-hostpath` storage | Expected (local) | Suitable for local assignment; use replicated cloud/CSI storage (e.g., EBS gp3, PD-SSD, Ceph) in production. |
| Reproducibility not tested on a destroyed fresh cluster | Low | Verified via docs review, `8/8` server-side dry-runs, and live rolling update to Docker Hub image. |
| `k8s/app-deployment.yaml` sets `replicas: 2` | Informational | Re-applying while HPA is scaled >2 temporarily resets replicas until the next HPA sync. |
| Benchmark scope | Informational | Load test exercised `GET /` (stateless CPU load), not MongoDB write throughput. |
| Legacy local `k8s/secret.yaml` on disk | Low | Git-ignored and Docker-ignored; safe to delete manually when no longer needed. |

---

## 6. Final Submission Readiness Status

**READY FOR SUBMISSION** (pending user approval to commit and push `k8s/app-deployment.yaml`, `README.md`, `screenshots/INDEX.md`, and `docs/FINAL-AUDIT.md` to `origin/main`, then send the submission email).
