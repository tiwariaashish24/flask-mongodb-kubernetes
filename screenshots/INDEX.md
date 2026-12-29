# Screenshot & Evidence Index

All screenshots below are genuine, unedited terminal captures from the `faralpha` Minikube cluster.

> **Important distinction between two test runs:**
> - **Original Phase 8 Recorded Load Test** (`13:53:45Z–13:56:46Z`, logged in `phase8-evidence.txt` and `phase8-scaling-metrics.csv`): `79,663` requests, `0` failed, `442.36` RPS, avg `54.24 ms`, p95 `95.5 ms`, peak CPU `192%`, observed lifecycle **`2 → 4 → 5 → 2`**.
> - **Later Live Screenshot Verification Run** (HPA age `88m–100m`, captured in screenshots `01`–`10`): observed lifecycle **`2 → 4 → 5 → 3 → 2`** (peaking at `144%/70%` in screenshot `03`). Measurements from these two runs are kept strictly separate.

## Primary Screenshots (`01`–`07`)

| File | Description |
| --- | --- |
| [01-hpa-baseline.jpg](01-hpa-baseline.jpg) | Initial HPA baseline: `flask-hpa` at `cpu: 1%/70%`, `MINPODS=2`, `MAXPODS=5`, `REPLICAS=2`. |
| [02-hpa-load-test-evidence.jpg](02-hpa-load-test-evidence.jpg) | `phase8-evidence.txt` (original `79,663`-request load test) alongside `get hpa flask-hpa -w` showing CPU rising to `115%/70%` and scaling `2 → 4` during the verification run. |
| [03-hpa-scale-up.jpg](03-hpa-scale-up.jpg) | Cropped `get hpa flask-hpa -w` output capturing CPU rising from `1% → 115% → 144%/70%` and scaling `2 → 4`. |
| [04-five-flask-pods-running.jpg](04-five-flask-pods-running.jpg) | Five healthy `flask-app` pods (`2t9g2`, `c6lhm`, `cxtrl`, `wg9h7`, `ws766`) plus `mongo-0`, all `1/1 Running` with `0` restarts. |
| [05-hpa-scale-down.jpg](05-hpa-scale-down.jpg) | `get hpa flask-hpa -w` capturing automatic scale-down **`3 → 2`** (`cpu: 1%/70%`), followed by final `get hpa` and `get pods` (`2` Flask pods + `mongo-0`). |
| [06-hpa-rescale-events.png](06-hpa-rescale-events.png) | `describe hpa flask-hpa` events showing `SuccessfulRescale` (`New size: 4` ×2, `New size: 5` ×2, `New size: 2`) and the historical non-recurring `Warning FailedGetScale Unauthorized` (traced to `kube-apiserver` ServiceAccount token rotation; later scaling succeeded). |
| [07-persistent-storage-and-resource-metrics.jpg](07-persistent-storage-and-resource-metrics.jpg) | Bound PV (`pvc-5c91a02d-0900-4239-857b-ee2b0ec235f9`), bound PVC (`mongo-data-mongo-0`, `1Gi`, `RWO`, `standard`), and `kubectl top pods` (5 Flask pods at `3m / 68–69Mi`, `mongo-0` at `149m / 129Mi`). *Shows bound storage; pod-recreation data persistence is verified separately in `phase6-evidence.txt`.* |

## Supplementary Screenshots (`08`–`10`)

| File | Description |
| --- | --- |
| [08-five-pods-watch.jpg](08-five-pods-watch.jpg) | `get pods -w` watch output showing all 5 Flask replicas + `mongo-0` `1/1 Running`, `0` restarts. |
| [09-hpa-five-replicas-after-load.jpg](09-hpa-five-replicas-after-load.jpg) | `get hpa` (`REPLICAS=5`, `cpu: 1%/70%`) and `get pods` immediately after the verification load stopped (held by `300s` stabilization window). |
| [10-hpa-three-replicas.jpg](10-hpa-three-replicas.jpg) | Intermediate automatic scale-down step showing `REPLICAS=3` (`cpu: 1%/70%`). |

## Plain-Text & CSV Evidence Files

| File | Description |
| --- | --- |
| [phase5-evidence.txt](phase5-evidence.txt) | Minikube `faralpha` cluster, Metrics Server, CoreDNS, default StorageClass, namespace, and loaded image. |
| [phase6-evidence.txt](phase6-evidence.txt) | MongoDB `StatefulSet`, auth/RBAC tests, DNS/PyMongo connectivity, pod-recreation persistence, and resource metrics. |
| [phase7-evidence.txt](phase7-evidence.txt) | Flask 2-replica `Deployment`, `NodePort 30080`, shared DB cross-replica test, self-healing (`57/57` probes OK), and DB outage/recovery. |
| [phase8-evidence.txt](phase8-evidence.txt) | Original Phase 8 load test (`79,663` requests, `442.36` RPS), peak scale-up, controller events, cooldown, and 17 passing tests. |
| [phase8-scaling-metrics.csv](phase8-scaling-metrics.csv) | 39-row timestamped baseline, load, peak, and cooldown metrics CSV from the original Phase 8 run. |
| [phase9-evidence.txt](phase9-evidence.txt) | `mongo-0` cgroup throttling analysis (`timeoutSeconds: 10`), `FailedGetScale: Unauthorized` root-cause trace, `8/8` dry-runs, security scan, and final tests. |

> **Docker Hub publication note:** `docker.io/tiwariiashish24/flask-mongodb-app:v1.0.0` (`sha256:7ee0715e42cb008acef55f30daf59eda08f19da0a4371ec8e4f3e1df42761c1c`) is published and verified live on both running `flask-app` pods. No Docker Hub GUI screenshot was provided, so none is fabricated or referenced.

## Excluded Images (Not Copied to Submission Repository)

- Two obsolete early-setup screenshots (`development-history` originals) were **excluded** because they displayed an older `/items` implementation and legacy `k8s/secret.yaml` example credentials in the terminal.
- One near-duplicate final `get hpa` / `get pods` screenshot (taken 1 minute before `05-hpa-scale-down.jpg`) was omitted to keep the submission set concise. Originals were not deleted.
