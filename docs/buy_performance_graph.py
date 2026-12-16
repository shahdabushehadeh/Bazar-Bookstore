import csv
import matplotlib.pyplot as plt

with open("docs/buy_performance_results.csv", newline="") as f:
    rows = list(csv.DictReader(f))

requests = [int(r["request"]) for r in rows]
times = [float(r["response_time_ms"]) for r in rows]

plt.figure(figsize=(9, 5))
plt.bar(requests, times)
plt.axhline(sum(times)/len(times), linestyle="--",
            label=f"Average: {sum(times)/len(times):.2f} ms")

plt.xlabel("Purchase Request")
plt.ylabel("Response Time (ms)")
plt.title("Buy Performance Test")
plt.legend()
plt.tight_layout()
plt.savefig("docs/buy_performance.png", dpi=200)
plt.close()

print("Graph saved successfully.")
