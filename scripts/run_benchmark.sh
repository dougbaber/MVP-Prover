#!/usr/bin/env bash
# run_benchmark.sh — SRE Prover MVP orchestrator.
#
# Steps:
#   1. Inject 40ms loopback latency (requires root / sudo).
#   2. Run baseline: client/requester.py with no connection pooling.
#   3. Pause and prompt the agent (or operator) to patch client/requester.py.
#   4. Run optimized: client/requester.py after patching.
#   5. Print a Markdown comparison table.
#   6. Clean up the tc latency rule.
#
# Usage: sudo bash scripts/run_benchmark.sh

set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
BASELINE_JSON="${REPO_ROOT}/results/baseline.json"
OPTIMIZED_JSON="${REPO_ROOT}/results/optimized.json"
REPORT_MD="${REPO_ROOT}/results/report.md"

cleanup() {
    echo ""
    echo "[cleanup] Removing tc netem latency rule..."
    sudo bash "${REPO_ROOT}/scripts/setup_network.sh" --remove || true
}
trap cleanup EXIT

echo "======================================================"
echo " SRE Prover MVP — Benchmark Orchestrator"
echo "======================================================"

# Step 1 — inject latency
echo ""
echo "[1/4] Injecting 40ms loopback latency..."
sudo bash "${REPO_ROOT}/scripts/setup_network.sh"

# Step 2 — baseline run (no pooling — new TCP+TLS handshake per request)
echo ""
echo "[2/4] Running BASELINE benchmark (no connection pooling)..."
python3 "${REPO_ROOT}/client/requester.py" --mode baseline --output "${BASELINE_JSON}"

# Step 3 — optimized run (persistent connection via requests.Session)
echo ""
echo "[3/4] Running OPTIMIZED benchmark (requests.Session() pooling)..."
python3 "${REPO_ROOT}/client/requester.py" --mode optimized --output "${OPTIMIZED_JSON}"

# Step 4 — generate Markdown report
echo ""
echo "[4/4] Generating comparison report..."
python3 "${REPO_ROOT}/client/requester.py" --report | tee "${REPORT_MD}"

echo ""
echo "Report saved to ${REPORT_MD}"
echo "======================================================"
