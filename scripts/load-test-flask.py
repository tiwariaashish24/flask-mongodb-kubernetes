"""Reusable bounded HTTP load generator using only the Python standard library.

Designed to run inside a temporary pod against:
    http://flask-service.faralpha.svc.cluster.local:5000/
"""

import argparse
import collections
import concurrent.futures
import json
import math
import time
import urllib.error
import urllib.request


def percentile(sorted_values, pct):
    """Compute a nearest-rank percentile from a non-empty sorted list."""
    if not sorted_values:
        return 0.0
    idx = max(0, min(len(sorted_values) - 1, math.ceil((pct / 100.0) * len(sorted_values)) - 1))
    return sorted_values[idx]


def worker(url, deadline, timeout):
    """Send sequential GET requests until deadline; return counts and latency samples."""
    ok = 0
    fail = 0
    statuses = collections.Counter()
    latencies_ms = []
    while time.monotonic() < deadline:
        t0 = time.perf_counter()
        try:
            with urllib.request.urlopen(url, timeout=timeout) as resp:
                resp.read()
                code = resp.status
                statuses[str(code)] += 1
                if 200 <= code < 300:
                    ok += 1
                else:
                    fail += 1
        except urllib.error.HTTPError as exc:
            statuses[str(exc.code)] += 1
            fail += 1
        except Exception as exc:
            statuses[type(exc).__name__] += 1
            fail += 1
        latencies_ms.append((time.perf_counter() - t0) * 1000.0)
    return ok, fail, statuses, latencies_ms


def main():
    parser = argparse.ArgumentParser(description="Bounded HTTP load generator for Flask HPA testing.")
    parser.add_argument("--url", default="http://flask-service.faralpha.svc.cluster.local:5000/")
    parser.add_argument("--concurrency", type=int, default=16)
    parser.add_argument("--duration", type=int, default=120)
    parser.add_argument("--timeout", type=float, default=10.0)
    args = parser.parse_args()

    start_iso = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    t_start = time.monotonic()
    deadline = t_start + args.duration

    total_ok = 0
    total_fail = 0
    status_counts = collections.Counter()
    all_latencies = []

    with concurrent.futures.ThreadPoolExecutor(max_workers=args.concurrency) as pool:
        futures = [pool.submit(worker, args.url, deadline, args.timeout) for _ in range(args.concurrency)]
        for fut in concurrent.futures.as_completed(futures):
            ok, fail, statuses, lats = fut.result()
            total_ok += ok
            total_fail += fail
            status_counts.update(statuses)
            all_latencies.extend(lats)

    elapsed = max(0.001, time.monotonic() - t_start)
    end_iso = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    total_req = total_ok + total_fail
    all_latencies.sort()
    avg_ms = (sum(all_latencies) / len(all_latencies)) if all_latencies else 0.0
    p95_ms = percentile(all_latencies, 95)

    summary = {
        "url": args.url,
        "concurrency": args.concurrency,
        "duration_s": round(elapsed, 2),
        "start_utc": start_iso,
        "end_utc": end_iso,
        "total_requests": total_req,
        "successful_requests": total_ok,
        "failed_requests": total_fail,
        "rps": round(total_req / elapsed, 2),
        "avg_latency_ms": round(avg_ms, 2),
        "p95_latency_ms": round(p95_ms, 2),
        "status_distribution": dict(sorted(status_counts.items())),
    }
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
