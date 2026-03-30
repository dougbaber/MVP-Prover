1. Project Structure
Create a dedicated workspace. This structure separates the "System Under Test" from the "Orchestration" logic.

Plaintext
/sre-prover-mvp
├── .windsurf/               # Windsurf-specific rules and context
├── services/
│   └── mock_server.go       # High-latency SSL server
├── client/
│   └── requester.py        # The code to be optimized
├── scripts/
│   ├── setup_network.sh     # TC (Traffic Control) latency injection
│   └── run_benchmark.sh     # Orchestrates the "Before/After"
└── results/                 # JSON/Markdown performance deltas

2. Component Implementation Plan
Step A: The "Slow" SSL Server (Go)
We use Go for the server because of its transparent handling of TLS and low overhead, allowing us to isolate the "handshake tax."

Mission: Create a listener on port 8443 that requires TLS 1.3.

Design Decision: The server should have a tiny 1ms processing delay to ensure the majority of the 300ms we see is network/handshake overhead.

Step B: The Latency Injector (tc)
This is the "Environment Truth" script.

Command: sudo tc qdisc add dev lo root netem delay 40ms

Logic: This adds 40ms to the loopback interface. Since a standard TLS 1.3 handshake requires 1–2 round trips, this will artificially but realistically inflate the "Baseline" latency.

Step C: The "Prover" Orchestrator (Bash/Python)
This script is what the Windsurf Agent will execute to "prove" its work.

Run scripts/setup_network.sh.

Execute client/requester.py (Baseline: 50 requests, no pooling).

Store results in results/baseline.json.

Wait for the Agent to patch client/requester.py.

Execute client/requester.py (Optimized: 50 requests, with requests.Session()).

Generate a Markdown table comparing p99 latency and total execution time.