# Benchmarks: veeam-one 0.3.1 (pure Python) vs 1.0 (Rust core)

Both SDKs run against the same local mock Veeam ONE server (`mock_vone.py`) with the API version pinned to 2.4, so the numbers measure what the SDK itself costs: startup, memory, CPU and per-call overhead. A real Veeam ONE server adds network and server time on top of both.

Each run is a fresh Python process. The workload logs in, then fetches one page of 200 triggered alarms (`GET /api/v2.4/alarms/triggeredAlarms?Offset=0&Limit=200`, about 90 KB of JSON; the kind of call the Home Assistant integration polls) 200 times in sequence and 200 more times across 20 concurrent tasks.

Results (2026-12-17; Windows 11, AMD Ryzen 7 7800X3D, Python 3.13, `_core` release wheel):

Median of 7 fresh-process runs each; old dependency closure = 11 distributions.

| Metric | veeam-one 0.3.1 | veeam-one 1.0 (Rust core) | Change |
|---|---:|---:|---:|
| Install size, package + deps (MB) | 9.5 | 3.7 | 2.6x smaller |
| Installed files | 1,818 | 13 | 139.8x smaller |
| Import time (ms) | 4 | 7 | 1.9x slower |
| Process start to first result (ms) | 1589 | 307 | 5.2x faster |
| RSS after import (MB) | 27.0 | 27.5 | 1.0x larger |
| RSS after first call (MB) | 58.0 | 29.7 | 1.9x smaller |
| RSS after 400 calls (MB) | 59.7 | 42.4 | 1.4x smaller |
| Peak memory (MB) | 62.7 | 49.3 | 1.3x smaller |
| Latency p50, 200 alarms (ms) | 3.09 | 2.07 | 1.5x faster |
| Latency p95 (ms) | 3.45 | 2.49 | 1.4x faster |
| Sequential calls/s | 323 | 482 | 1.5x faster |
| Concurrent calls/s (20 tasks) | 380 | 1183 | 3.1x faster |
| CPU per call (ms) | 2.50 | 1.64 | 1.5x faster |

- *Install size* counts the old SDK's whole dependency closure (httpx, attrs, dateutil and others) against the new package's single native module.
- *Import time* looks better for 0.3.1 only because it imports its generated API modules lazily, on `connect()` and the first `api()` call. *Process start to first result* includes that cost and is the fairer startup figure.
- *RSS after 400 calls* is the better guide to what a long-running integration holds.
- The new SDK returns plain `dict`/`list` values; 0.3.1 builds attrs model objects, which accounts for much of its CPU per call.

## Re-running

```sh
uv venv old && uv pip install -p old veeam-one==0.3.1 psutil
uv venv new && uv pip install -p new veeam-one psutil   # or a locally built wheel
python benchmarks/run.py old/Scripts/python.exe new/Scripts/python.exe "" \
    old/Lib/site-packages/veeam_one new/Lib/site-packages/veeam_one 7
```
