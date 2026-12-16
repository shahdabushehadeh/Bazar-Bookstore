import requests
import time
import csv
import statistics

URL = "http://localhost:5000/purchase/5"
SAMPLES = 10

results = []

for i in range(1, SAMPLES + 1):
    start = time.perf_counter()

    try:
        response = requests.post(URL, timeout=30)
        elapsed = (time.perf_counter() - start) * 1000

        data = response.json()

        results.append({
            "request": i,
            "status": response.status_code,
            "response_time_ms": round(elapsed, 3),
            "remaining_quantity": data.get("remaining_quantity", ""),
            "result": data.get("message", data.get("error", ""))
        })

        print(
            f"Request {i}: Status={response.status_code}, "
            f"Time={elapsed:.2f} ms, "
            f"Result={data.get('message', data.get('error'))}"
        )

    except Exception as e:
        print(f"Request {i} failed: {e}")

with open("docs/buy_performance_results.csv", "w", newline="") as f:
    writer = csv.DictWriter(
        f,
        fieldnames=[
            "request",
            "status",
            "response_time_ms",
            "remaining_quantity",
            "result"
        ]
    )
    writer.writeheader()
    writer.writerows(results)

successful = [
    r["response_time_ms"]
    for r in results
    if r["status"] == 200
]

print("\n========== BUY PERFORMANCE SUMMARY ==========")

if successful:
    print("Successful purchases:", len(successful))
    print("Average:", round(statistics.mean(successful), 3), "ms")
    print("Minimum:", round(min(successful), 3), "ms")
    print("Maximum:", round(max(successful), 3), "ms")
    print("Median:", round(statistics.median(successful), 3), "ms")

print("\nResults saved to docs/buy_performance_results.csv")
