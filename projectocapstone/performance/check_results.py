import csv
import math
import os


def main():
    with open("results.jtl", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    if not rows:
        raise ValueError("No JMeter results")
    errors = sum(r["success"].lower() != "true" for r in rows)
    times = sorted(int(r["elapsed"]) for r in rows)
    p95 = times[math.ceil(0.95 * len(times)) - 1]
    limit = int(os.getenv("MAX_P95_MS", "5000"))
    print(f"Requests={len(rows)}, errors={errors}, p95_ms={p95}")
    if errors / len(rows) > 0.01 or p95 > limit:
        raise ValueError("Performance validation failed")


if __name__ == "__main__":
    main()
