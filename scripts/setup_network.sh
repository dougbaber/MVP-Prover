#!/usr/bin/env bash
# setup_network.sh — inject 40ms latency on the loopback interface via tc netem.
# Must be run as root (or via sudo).
#
# Usage:
#   sudo bash scripts/setup_network.sh          # add latency
#   sudo bash scripts/setup_network.sh --remove  # remove latency

set -euo pipefail

IFACE="lo"
DELAY="40ms"

remove_latency() {
    echo "[tc] Removing netem qdisc from ${IFACE}..."
    tc qdisc del dev "${IFACE}" root 2>/dev/null || echo "[tc] No qdisc found — nothing to remove."
}

add_latency() {
    # Remove any existing root qdisc first to avoid RTNETLINK errors
    tc qdisc del dev "${IFACE}" root 2>/dev/null || true
    echo "[tc] Adding ${DELAY} netem delay to ${IFACE}..."
    tc qdisc add dev "${IFACE}" root netem delay "${DELAY}"
    echo "[tc] Done. Verify with: tc qdisc show dev ${IFACE}"
}

if [[ "${1:-}" == "--remove" ]]; then
    remove_latency
else
    add_latency
fi
