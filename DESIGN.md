# Design

## Why one Rust core

The old SDKs were generated separately for each language and API version.

- `veeam-one` 0.3.1, installed with its dependencies, is 9.5 MB and 1,818 files. `veeam_spc` 0.5.0 is 79.4 MB.
- Every Veeam release meant regenerating, fixing and releasing each repo.

Here, auth, version negotiation, pagination, error mapping and the operation table live once in Rust. The wrappers only translate types.

| | Old Python package | 1.1 |
|---|---|---|
| Native code | none (all generated Python) | one extension module, 1.7 MB wheel (28 files) |
| Installed files, with dependencies | 1,818 | 186 (Pydantic included) |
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
- **Generic calls, generated models.** The core makes every call as `call(operation, params, body)` and returns the server's JSON, so a new Veeam ONE release is still one spec file. The wrappers parse that JSON into generated types: Pydantic v2 models in Python (`veeam_one.models`, with the 0.x class, field and enum names, merged across all spec versions) and structs in Go (`go/vone/models`). Both are lenient: unknown fields are kept, unknown enum values are accepted, and a value that contradicts the spec is dropped with a warning instead of failing the call. `call_raw` and `call_all_raw` return the JSON unparsed.
- **Version negotiation.** If `api_version` isn't set, the client probes `GET /api/vX.Y/about` for each known version (2xx, 401 or 403 means the version is served; ONE answers 400 for one it doesn't serve) and picks the newest version that both sides know.
- **Paths that moved.** The table can keep an older path per version and send each call to the path the connected version uses. No operation moved between 2.3 and 2.4, so the list is empty today. Parameters that a later version dropped stay optional in the stubs.
- **Auth.** `POST /api/token` with a form body (password grant, then refresh grant). `logout` revokes the token with `POST /api/revoke`. A caller can also pass an existing access token, which is used as is and never refreshed.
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

## Migration from 0.x (1.1)

1.1 keeps the 0.x API wherever it can, so most 0.x code runs unchanged:

- Results are models again: `alarm.status`, `models.AlarmTemplateInfo`, `AlarmStatus.RESOLVED`. Fields are snake_case, and dates and enums are parsed as in 0.x.
- The 0.x import paths still work: `veeam_one.v2_4.models`, `veeam_one.v2_4.api.alarms` (call `alarms_get_alarm_templates.asyncio` through `vone.call(...)`), `veeam_one.v2_4.errors.UnexpectedStatus` (now `ApiError`), and `veeam_one.v2_4.types.UNSET`, which is now `None`.
- `VeeamClient(host, api_version, verify_ssl, username=..., password=..., token=..., timeout=...)` and `await client.connect()` work as before. Leaving `api_version` unset now negotiates the newest version both sides speak.
- Errors are raised (`ApiError`, `AuthError`, ...) instead of being returned as an error model. `VeeamAuthenticationError` is an alias for `AuthError`.
- Every operation is also a method in snake_case (`await vone.alarms_get_triggered_alarms(limit=50)`), which is the recommended style for new code.

The language-specific repos keep their `-python` and `-go` names and are archived. The PyPI package keeps the name `veeam-one`.
