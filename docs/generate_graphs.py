import csv
import statistics
import matplotlib.pyplot as plt

performance = {}

with open("docs/performance_results.csv", newline="") as f:
    for row in csv.DictReader(f):
        performance.setdefault(row["mode"], []).append(
            float(row["response_time_ms"])
        )

invalidation = {
    "Invalidate": [],
    "Complete": [],
    "Total": []
}

with open("docs/invalidation_results.csv", newline="") as f:
    for row in csv.DictReader(f):
        invalidation["Invalidate"].append(float(row["invalidate_ms"]))
        invalidation["Complete"].append(float(row["complete_ms"]))
        invalidation["Total"].append(float(row["total_ms"]))

# Graph 1
modes = ["MISS", "HIT", "BYPASS"]
averages = [statistics.mean(performance[m]) for m in modes]

plt.figure(figsize=(9, 5))
bars = plt.bar(modes, averages)
plt.title("Average Cache Response Time")
plt.xlabel("Cache Mode")
plt.ylabel("Response Time (ms)")
plt.grid(axis="y", alpha=0.3)

for bar, value in zip(bars, averages):
    plt.text(bar.get_x() + bar.get_width()/2,
             bar.get_height(), f"{value:.2f} ms",
             ha="center", va="bottom")

plt.tight_layout()
plt.savefig("docs/cache_average_comparison.png", dpi=300)
plt.close()

# Graph 2
plt.figure(figsize=(9, 5))
plt.boxplot([performance[m] for m in modes],
            labels=modes)
plt.title("Cache Response Time Distribution")
plt.xlabel("Cache Mode")
plt.ylabel("Response Time (ms)")
plt.grid(axis="y", alpha=0.3)
plt.tight_layout()
plt.savefig("docs/cache_response_distribution.png", dpi=300)
plt.close()

# Graph 3
names = list(invalidation.keys())
values = [statistics.mean(invalidation[n]) for n in names]

plt.figure(figsize=(9, 5))
bars = plt.bar(names, values)
plt.title("Average Cache Invalidation Overhead")
plt.xlabel("Operation")
plt.ylabel("Time (ms)")
plt.grid(axis="y", alpha=0.3)

for bar, value in zip(bars, values):
    plt.text(bar.get_x() + bar.get_width()/2,
             bar.get_height(), f"{value:.2f} ms",
             ha="center", va="bottom")

plt.tight_layout()
plt.savefig("docs/invalidation_overhead.png", dpi=300)
plt.close()

print("\n========== RESULTS ==========")

for mode in modes:
    print(mode, round(statistics.mean(performance[mode]), 2), "ms")

for name in names:
    print(name, round(statistics.mean(invalidation[name]), 2), "ms")

print("\n3 graphs created successfully!")
