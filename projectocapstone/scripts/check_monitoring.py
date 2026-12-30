import argparse

import httpx


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--url", required=True)
    p.add_argument("--prometheus-url", default="")
    args = p.parse_args()
    r = httpx.get(args.url.rstrip("/") + "/metrics", timeout=30)
    r.raise_for_status()
    for metric in ["restorations_total", "restoration_seconds_bucket"]:
        if metric not in r.text:
            raise ValueError(f"Missing metric: {metric}")
    print("Metrics endpoint OK")
    if args.prometheus_url:
        r = httpx.get(
            args.prometheus_url.rstrip("/") + "/api/v1/query",
            params={"query": 'up{job="capstone-restoration"}'},
            timeout=30,
        )
        r.raise_for_status()
        values = r.json()["data"]["result"]
        if not values or not all(v["value"][1] == "1" for v in values):
            raise ValueError("Prometheus target down")
        print("Prometheus scrape OK")
    else:
        print("Prometheus collection must be checked on its local host")


if __name__ == "__main__":
    main()
