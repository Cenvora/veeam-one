# Design

## Why one Rust core

The old SDKs were generated separately for each language and API version.

- `veeam-one` 0.3.1, installed with its dependencies, is 9.5 MB and 1,818 files. `veeam_spc` 0.5.0 is 79.4 MB.
- Every Veeam release meant regenerating, fixing and releasing each repo.

Here, auth, version negotiation, pagination, error mapping and the operation table live once in Rust. The wrappers only translate types.

| | Old Python package | 1.0 |
|---|---|---|
| Native code | none (all generated Python) | one extension module, 1.6 MB wheel |
| Installed files, with dependencies | 1,818 | 13 |
| Go side | none | one shared library and a thin purego wrapper |

## Layout

```
specs/                      veeam_one_rest_v<X.Y>.json, one per API version (2.3, 2.4)
codegen/gen.py              merges the specs and writes the three generated files (stdlib only)
crates/veeam-one-core        Rust client: Config, Client::{connect, call, call_all, logout}
  src/generated.rs          operation table (method, path, params, first/last API version, older paths)
crates/veeam-one-py          PyO3 module veeam_one._core (abi3-py310, async through pyo3-async-runtimes)
crates/veeam-one-ffi         cdylib "veeam_one": a C ABI that passes JSON envelopes, used by Go
python/veeam_one             VeeamClient (dynamic snake_case methods), _api.pyi and models.pyi (generated types)
go/vone                      Client over purego; operations.go (generated Op* constants)
```

## Key decisions

- **One merged operation table, not one client per version.** Each operation records the API versions that have it, and each query parameter records the version that added it. When a call names an operation or parameter the connected server doesn't support, it fails with `NotInVersion` before any request is sent.
- **Generic JSON calls instead of generated models.** A call is `call(operation, params, body)` and returns the server's JSON. This is what keeps the package small and a new Veeam ONE release to one spec file. Types come from generated stubs (Python: `_api.pyi` plus `models.pyi`, a `TypedDict` for every schema, merged across all spec versions) and constants (Go). The TypedDicts exist only for type checkers; `models.py` maps each name to `dict` or `str` at runtime, so importing them costs nothing.
- **Version negotiation.** If `api_version` isn't set, the client probes `GET /api/vX.Y/about` for each known version (2xx, 401 or 403 means the version is served; ONE answers 400 for one it doesn't serve) and picks the newest version that both sides know.
- **Paths that moved.** The table can keep an older path per version and send each call to the path the connected version uses. No operation moved between 2.3 and 2.4, so the list is empty today. Parameters that a later version dropped stay optional in the stubs.
- **Auth.** `POST /api/token` with a form body (password grant, then refresh grant). `logout` revokes the token with `POST /api/revoke`.
- **Errors.** Five categories, identical in all three languages:
  - `Api` (with status, and the problem's `errorCode` or `title`)
  - `Auth`
  - `NotInVersion`
  - `Unsupported`
  - `Transport`

  Argument errors come from the wrappers.
- **TLS.** rustls on the ring backend; a custom CA can be passed as PEM. `verify_tls=false` exists for lab servers.
- **Go without cgo.** purego loads the library at runtime, so `go build` needs no C toolchain and cross-compiles normally.

## Limits of the prototype

- Binary and multipart operations (file downloads and uploads) return `Unsupported`.
- A Go `context` is checked before a call but does not cancel a request already in flight.
- Go users need the native library, which each GitHub release attaches per platform. A `go:embed` of every platform's library (zero setup, a bigger module) is still an option for later.
- Token refresh is implemented but only exercised by the mock tests, not by a real Veeam ONE server yet.

## Migration (breaking: 1.0)

- Responses are dicts and lists, not attrs model objects. Code like `job.name` becomes `job["name"]`. The stubs type them as `TypedDict`s (`veeam_one.models`), so a type checker still knows every key; dates, UUIDs and enums stay strings.
- Errors are raised (`ApiError`, `AuthError`, ...) instead of being returned as an error model, and there is no `UNSET`: a missing optional key is simply absent.
- Method names follow the spec's operationId in snake_case. The old `await vc.call(vc.api("alarms").alarms_get_triggered_alarms, limit=50)` becomes `await vone.alarms_get_triggered_alarms(limit=50)`.
- `VeeamClient(host, api_version="2.3", ...)` plus `await vc.connect()` becomes `await VeeamClient.connect(base_url, username, password)`, which negotiates the version when none is given.
- The Home Assistant integrations must pin `veeam-one>=1.0,<2` and update their coordinator code in the same release.

## Repositories

The plan is to reuse the original names for the unified SDKs (`Cenvora/veeam-br` first, then `Cenvora/veeam-365` and `Cenvora/veeam-one`, with SPC and AZ built the same way). The existing language-specific repos keep their `-python` and `-go` names and are archived once 1.0 ships. The PyPI package keeps the name `veeam-one`.
