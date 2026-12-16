
import requests
import time
import statistics
import csv

BASE = "http://localhost:5000"
CATALOG = "http://localhost:5001"
BOOK_ID = 5
SAMPLES = 20

session = requests.Session()
results = []

for i in range(1, SAMPLES + 1):

    # Fill the cache
    session.get(f"{BASE}/info/{BOOK_ID}").raise_for_status()

    # Get current book information
    book = session.get(
        f"{CATALOG}/info/{BOOK_ID}"
    ).json()

    # Update the book to trigger cache invalidation
    response = session.put(
        f"{CATALOG}/update/{BOOK_ID}",
        json={
            "price": book["price"],
            "quantity": book["quantity"]
        },
        timeout=15
    )
    response.raise_for_status()

    # Measure the next request after invalidation
    start = time.perf_counter()

    response = session.get(
        f"{BASE}/info/{BOOK_ID}",
        timeout=15
    )

    elapsed = (time.perf_counter() - start) * 1000

    results.append({
        "iteration": i,
        "cache_status": response.headers.get("X-Cache", "UNKNOWN"),
        "response_time_ms": round(elapsed, 3),
        "http_status": response.status_code
    })

    print(
        f"Test {i}: "
        f"Cache={results[-1]['cache_status']}, "
        f"Time={elapsed:.3f} ms"
    )

with open(
    "docs/post_invalidation_results.csv",
    "w",
    newline=""
) as f:
    writer = csv.DictWriter(
        f,
        fieldnames=[
            "iteration",
            "cache_status",
            "response_time_ms",
            "http_status"
        ]
    )
    writer.writeheader()
    writer.writerows(results)

times = [r["response_time_ms"] for r in results]

print("\n========== POST INVALIDATION SUMMARY ==========")
print("Requests:", len(results))
print("Average:", round(statistics.mean(times), 3), "ms")
print("Minimum:", round(min(times), 3), "ms")
print("Maximum:", round(max(times), 3), "ms")
print("Cache statuses:", set(r["cache_status"] for r in results))
print("Saved: docs/post_invalidation_results.csv")
