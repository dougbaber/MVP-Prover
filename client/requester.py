#!/usr/bin/env python3
"""
requester.py — SRE Prover MVP client.

Modes
-----
--mode baseline   (default) 50 requests, new TCP+TLS handshake per request
--mode optimized  50 requests, persistent connection via requests.Session()

Other flags
-----------
--output FILE   path to write JSON results
                (default: results/baseline.json or results/optimized.json)
--report        read both result files and print a Markdown comparison table
"""

import argparse
import http.client
import json
import os
import statistics
import time
import ssl

import requests
import urllib3

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

NUM_REQUESTS = 50
HOST = "localhost"
PORT = 8443
TARGET_URL = f"https://{HOST}:{PORT}/"


def make_request_no_pool() -> float:
    """Open a brand-new TCP+TLS connection for every request, then close it."""
    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE
    conn = http.client.HTTPSConnection(HOST, PORT, context=ctx, timeout=10)
    try:
        start = time.perf_counter()
        conn.request("GET", "/")
        resp = conn.getresponse()
        resp.read()
        return (time.perf_counter() - start) * 1000  # ms
    finally:
        conn.close()  # force TCP teardown — next iteration pays full handshake cost


def make_request_with_pool(session: requests.Session) -> float:
    """Reuse the persistent connection held by requests.Session."""
    start = time.perf_counter()
    session.get(TARGET_URL, verify=False)
    return (time.perf_counter() - start) * 1000  # ms


def run_benchmark(mode: str, output_path: str) -> None:
    latencies = []
    label = "no connection pooling" if mode == "baseline" else "requests.Session() pooling"
    print(f"Running {NUM_REQUESTS} requests ({label})...")
    total_start = time.perf_counter()

    session = requests.Session() if mode == "optimized" else None

    for i in range(NUM_REQUESTS):
        ms = make_request_no_pool() if mode == "baseline" else make_request_with_pool(session)
        latencies.append(ms)
        print(f"  [{i+1:>3}/{NUM_REQUESTS}] {ms:.1f} ms")

    total_ms = (time.perf_counter() - total_start) * 1000
    latencies.sort()

    def percentile(data, p):
        idx = int(len(data) * p / 100)
        return data[min(idx, len(data) - 1)]

    result = {
        "num_requests": NUM_REQUESTS,
        "total_ms": round(total_ms, 2),
        "p50_ms": round(percentile(latencies, 50), 2),
        "p90_ms": round(percentile(latencies, 90), 2),
        "p99_ms": round(percentile(latencies, 99), 2),
        "mean_ms": round(statistics.mean(latencies), 2),
        "min_ms": round(latencies[0], 2),
        "max_ms": round(latencies[-1], 2),
    }

    if session:
        session.close()

    os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)
    with open(output_path, "w") as f:
        json.dump(result, f, indent=2)

    print(f"\nResults saved to {output_path}")
    print(f"  p50={result['p50_ms']}ms  p90={result['p90_ms']}ms  p99={result['p99_ms']}ms  total={result['total_ms']}ms")


def print_report(baseline_path: str, optimized_path: str) -> None:
    with open(baseline_path) as f:
        b = json.load(f)
    with open(optimized_path) as f:
        o = json.load(f)

    def pct(before, after):
        if before == 0:
            return "n/a"
        return f"{((before - after) / before * 100):+.1f}%"

    header  = "| Metric            | Baseline    | Optimized   | Delta       |"
    divider = "|-------------------|-------------|-------------|-------------|"
    rows = [
        ("p50 latency (ms)",  b["p50_ms"],   o["p50_ms"]),
        ("p90 latency (ms)",  b["p90_ms"],   o["p90_ms"]),
        ("p99 latency (ms)",  b["p99_ms"],   o["p99_ms"]),
        ("Mean latency (ms)", b["mean_ms"],  o["mean_ms"]),
        ("Total time (ms)",   b["total_ms"], o["total_ms"]),
    ]

    print("\n## Benchmark Results\n")
    print(header)
    print(divider)
    for label, bv, ov in rows:
        print(f"| {label:<17} | {bv:>11} | {ov:>11} | {pct(bv, ov):>11} |")
    print()


def main():
    parser = argparse.ArgumentParser(description="SRE Prover MVP — HTTPS latency benchmark")
    parser.add_argument("--mode", choices=["baseline", "optimized"], default="baseline",
                        help="baseline=no pooling, optimized=requests.Session()")
    parser.add_argument("--output", default=None, help="Output JSON path (auto-set from mode if omitted)")
    parser.add_argument("--report", action="store_true", help="Print Markdown comparison table")
    args = parser.parse_args()

    if args.report:
        print_report("results/baseline.json", "results/optimized.json")
    else:
        output = args.output or f"results/{args.mode}.json"
        run_benchmark(args.mode, output)


if __name__ == "__main__":
    main()
