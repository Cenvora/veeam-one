# Benchmarks: veeam-one 0.3.1 (pure Python) vs 1.1 (Rust core)

Both SDKs run against the same local mock Veeam ONE server (`mock_vone.py`) with the API version pinned to 2.4, so the numbers measure what the SDK itself costs: startup, memory, CPU and per-call overhead. A real Veeam ONE server adds network and server time on top of both.

Each run is a fresh Python process. The workload logs in, then fetches one page of 200 triggered alarms (`GET /api/v2.4/alarms/triggeredAlarms?Offset=0&Limit=200`, about 90 KB of JSON; the kind of call the Home Assistant integration polls) 200 times in sequence and 200 more times across 20 concurrent tasks.

Results (2026-12-18; WSL2 Ubuntu on Windows 11, AMD Ryzen 7 7800X3D, Python 3.13, release wheel):

Median of 7 fresh-process runs each.

| Metric | veeam-one 0.3.1 | veeam-one 1.1 (Rust core) | Change |
|---|---:|---:|---:|
| Install size, package + deps (MB) | 9.4 | 11.3 | 1.2x larger |
| Installed files | 1,818 | 186 | 9.8x fewer |
| Distributions | 11 | 6 | |
| Import time (ms) | <1 | 47 | slower |
| Process start to first result (ms) | 281 | 133 | 2.1x faster |
| RSS after import (MB) | 19.9 | 32.8 | 1.6x larger |
| RSS after first call (MB) | 46.3 | 38.0 | 1.2x smaller |
| RSS after 400 calls (MB) | 48.3 | 46.6 | 1.0x smaller |
| Latency p50, 200 alarms (ms) | 2.00 | 1.14 | 1.8x faster |
| Latency p95 (ms) | 2.33 | 1.32 | 1.8x faster |
| Sequential calls/s | 496 | 864 | 1.7x faster |
| Concurrent calls/s (20 tasks) | 588 | 1618 | 2.8x faster |
| CPU per call (ms) | 1.70 | 0.90 | 1.9x faster |

- *Install size* counts each SDK's whole dependency closure: httpx, attrs, dateutil and others for 0.3.1; Pydantic (most of it `pydantic-core`) and its dependencies for 1.1.
- 0.3.1 imports almost nothing until `connect()` and the first `api()` call; 1.1 imports Pydantic up front. *Process start to first result* includes both costs and is the fairer startup figure.
- *RSS after 400 calls* is the better guide to what a long-running integration holds.
- Both SDKs return model objects: attrs classes in 0.3.1, Pydantic models (same names) built from the JSON the Rust core fetched in 1.1.

## Re-running

```sh
uv venv -p 3.13 old && uv pip install -p old veeam-one==0.3.1 psutil
uv venv -p 3.13 new && uv pip install -p new veeam-one psutil   # or a locally built wheel
python benchmarks/run.py old/bin/python new/bin/python "" \
    old/lib/python3.13/site-packages/veeam_one new/lib/python3.13/site-packages/veeam_one 7
```
