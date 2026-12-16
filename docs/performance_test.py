import requests
import time
import csv
import statistics

BASE = "http://localhost:5000"
BOOK_ID = 5
SAMPLES = 100

session = requests.Session()
results = []

def measure(mode, url, expected_header=None):
    for i in range(SAMPLES):
        start = time.perf_counter()
        response = session.get(url, timeout=15)
        elapsed = (time.perf_counter() - start) * 1000

        response.raise_for_status()

        cache_status = response.headers.get("X-Cache", "NONE")

        results.append({
            "mode": mode,
            "request": i + 1,
            "response_time_ms": round(elapsed, 4),
            "cache_status": cache_status,
            "http_status": response.status_code
        })

        if expected_header and cache_status != expected_header:
            print("Unexpected cache status:", cache_status)

    print(mode, "completed")

# 1. Cold Cache MISS: clear cache before each request
for i in range(SAMPLES):
    session.post(f"{BASE}/cache/clear", timeout=15)

    start = time.perf_counter()
    response = session.get(f"{BASE}/info/{BOOK_ID}", timeout=15)
    elapsed = (time.perf_counter() - start) * 1000

    response.raise_for_status()

    results.append({
        "mode": "MISS",
        "request": i + 1,
        "response_time_ms": round(elapsed, 4),
        "cache_status": response.headers.get("X-Cache", "NONE"),
        "http_status": response.status_code
    })

print("MISS completed")

# 2. Warm cache and measure HIT
session.post(f"{BASE}/cache/clear", timeout=15)
session.get(f"{BASE}/info/{BOOK_ID}", timeout=15)

measure("HIT", f"{BASE}/info/{BOOK_ID}", "HIT")

# 3. Measure requests without cache
measure("BYPASS", f"{BASE}/info/{BOOK_ID}?cache=0", "BYPASS")

# Save raw results
with open("docs/performance_results.csv", "w", newline="") as file:
    writer = csv.DictWriter(file, fieldnames=[
        "mode", "request", "response_time_ms",
        "cache_status", "http_status"
    ])
    writer.writeheader()
    writer.writerows(results)

# Print summary
print("\n========== PERFORMANCE SUMMARY ==========")

for mode in ["MISS", "HIT", "BYPASS"]:
    values = [
        x["response_time_ms"]
        for x in results if x["mode"] == mode
    ]

    print(f"\n{mode}")
    print("Requests:", len(values))
    print("Average:", round(statistics.mean(values), 3), "ms")
    print("Minimum:", round(min(values), 3), "ms")
    print("Maximum:", round(max(values), 3), "ms")
    print("Median:", round(statistics.median(values), 3), "ms")

print("\nResults saved to docs/performance_results.csv")
