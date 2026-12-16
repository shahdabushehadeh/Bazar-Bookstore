import requests
import time
import csv
import uuid
import statistics

BASE = "http://localhost:5000"
BOOK_ID = 5
SAMPLES = 100

session = requests.Session()
results = []

for i in range(1, SAMPLES + 1):

    # Warm the cache
    r = session.get(f"{BASE}/info/{BOOK_ID}", timeout=15)
    r.raise_for_status()

    token = str(uuid.uuid4())
    payload = {"token": token}

    # Measure invalidation
    start = time.perf_counter()

    r = session.post(
        f"{BASE}/cache/invalidate/{BOOK_ID}",
        json=payload,
        timeout=15
    )

    invalidate_ms = (time.perf_counter() - start) * 1000
    r.raise_for_status()

    # Measure completion
    start = time.perf_counter()

    r = session.post(
        f"{BASE}/cache/complete/{BOOK_ID}",
        json=payload,
        timeout=15
    )

    complete_ms = (time.perf_counter() - start) * 1000
    r.raise_for_status()

    results.append({
        "iteration": i,
        "invalidate_ms": round(invalidate_ms, 4),
        "complete_ms": round(complete_ms, 4),
        "total_ms": round(invalidate_ms + complete_ms, 4)
    })

with open("docs/invalidation_results.csv", "w", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=[
        "iteration",
        "invalidate_ms",
        "complete_ms",
        "total_ms"
    ])
    writer.writeheader()
    writer.writerows(results)

print("\n========== INVALIDATION SUMMARY ==========")

for field in ["invalidate_ms", "complete_ms", "total_ms"]:
    values = [r[field] for r in results]

    print(
        field,
        "| Average:", round(statistics.mean(values), 3), "ms",
        "| Minimum:", round(min(values), 3), "ms",
        "| Maximum:", round(max(values), 3), "ms"
    )

print("\nSaved: docs/invalidation_results.csv")
