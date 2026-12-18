<h1 align="center">
<br>
<img src="https://raw.githubusercontent.com/Cenvora/veeam-one/main/media/Veeam_logo_2024_RGB_main_20.png"
     alt="Veeam Logo"
     height="100">
<br>
<br>
Veeam ONE API Client
</h1>

<h4 align="center">
One Rust core with Python and Go wrappers for the Veeam ONE REST API
</h4>

<!-- Summary -->
This project is an independent, open source client for the Veeam ONE <a href="https://helpcenter.veeam.com/docs/one/rest/reference/vone-rest.html">REST API</a>. It is not affiliated with, endorsed by, or sponsored by Veeam Software.
<!-- Summary -->

> **1.0.** This repository replaces [veeam-one-python](https://github.com/Cenvora/veeam-one-python) and the separate Go SDK. The PyPI package keeps the name `veeam-one`; pin `veeam-one<1` to stay on the 0.x code. [DESIGN.md](DESIGN.md) explains why, and what changes in 1.0.

## Why one core

The HTTP client, login, token refresh, version negotiation and pagination are written once, in Rust. Each language wrapper is a thin layer over that core, so a new Veeam release means one change in one repository instead of one per language.

| | veeam-one 0.3 (Python) | veeam-one 1.0 |
| --- | --- | --- |
| Installed, with dependencies | 9.5 MB, 1,818 files | 3.7 MB, 13 files |
| API versions | one generated package per version | one operation table for all versions |
| Languages | Python | Python, Go, Rust |

| Language | Package | How it reaches the core |
| --- | --- | --- |
| Python ≥3.10 | `veeam-one` on PyPI (abi3 wheel) | PyO3 extension module |
| Go ≥1.25 | `github.com/Cenvora/veeam-one/go/vone` | C ABI library loaded with purego (no cgo) |
| Rust | `veeam-one-core` crate | native |

[benchmarks/](benchmarks/README.md) compares 0.3.1 and 1.0 on startup, memory, latency and CPU.

## Supported Versions

<table>
  <tr><th>Veeam ONE Version</th><th>API Version</th><th>Supported</th></tr>
  <tr><td>13.2</td><td>2.4</td><td>&#9989;</td></tr>
  <tr><td>13.1</td><td>2.3</td><td>&#9989;</td></tr>
  <tr><td>&lt; 13.1</td><td>&lt; 2.3</td><td>&#10060;</td></tr>
</table>

All 298 operations across these versions are available in every language. Each operation and query parameter records which API versions have it. If the connected server's version can't serve a call, the client refuses it with a clear error instead of sending it and getting an error back.

## How to support new API versions

No local tooling is needed:

1. Download the new version's OpenAPI JSON from the Veeam ONE server's Swagger UI.
2. On GitHub, open the `specs/` folder and choose **Add file → Upload files**. Upload the spec as `veeam_one_rest_vX.Y.json` (for example `veeam_one_rest_v2.5.json`), then pick **Create a new branch and start a pull request**.
3. The *Regenerate* workflow runs the code generator and commits the regenerated Rust, Python and Go files to your pull request. CI then builds and tests all three languages.
4. Add the release to the table above, merge, and publish a GitHub release. The release workflow builds the wheels and native libraries and publishes them to PyPI.

To do it locally instead, put the spec in `specs/`, run `python codegen/gen.py` (standard library only), and commit the result.

## Install

### From PyPI
```sh
pip install veeam-one
```

### Go
```sh
go get github.com/Cenvora/veeam-one/go@latest
```
Download the native library for your platform from the [releases page](https://github.com/Cenvora/veeam-one/releases). The Go package looks for it in `$VEEAM_ONE_LIB`, then next to the executable, then on the system library path. The file is `veeam_one.dll`, `libveeam_one.so` or `libveeam_one.dylib`, depending on the platform.

### From Source
```sh
git clone https://github.com/Cenvora/veeam-one.git
cd veeam-one
pip install maturin
maturin develop            # builds the Rust core and installs the Python package
```

## Usage

### Python

#### Create a client and connect
```python
import asyncio
from veeam_one import VeeamClient


async def main():
    vone = await VeeamClient.connect(
        "https://vone.example.com:1239",
        "administrator",
        "SuperSecretPassword",
        verify_tls=False,  # Veeam ONE ships a self-signed certificate
    )
    print(vone.api_version)  # negotiated, e.g. "2.4"

    # use the client...

    await vone.logout()


asyncio.run(main())
```

`VeeamClient` is also an async context manager that logs out on exit:

```python
async with await VeeamClient.connect(base_url, username, password) as vone:
    ...
```

If you leave `api_version` unset, the client picks the newest version that both the server and this library speak. Pass `api_version="2.3"` to pin one. Instead of `verify_tls=False`, you can trust the server's own certificate with `ca_pem="-----BEGIN CERTIFICATE-----..."`.

#### Timeouts
Every request times out after 30 seconds by default. Pass `timeout=` in seconds to change it.

#### Detect the API version and port

The REST API has no endpoint that reports its supported versions. `detect_api_version` probes `GET /api/vX.Y/about` for each version it knows: a server that serves a version answers with data or asks for a login (401 or 403); any other answer (Veeam ONE sends 400) means the version isn't served. It needs no credentials. It returns the newest version both sides speak, or `None` if none answered:

```python
from veeam_one import detect_api_version, detect_rest_api

api_version = await detect_api_version("https://vone.example.com:1239", verify_tls=False)
```

If you don't know the port either, `detect_rest_api` finds both at once. Veeam ONE serves the REST API on 1239 by default; pass `ports=` if yours was changed:

```python
endpoint = await detect_rest_api("vone.example.com", verify_tls=False)
if endpoint:
    print(endpoint.port, endpoint.api_version)  # e.g. 1239 2.4
    base_url = f"https://vone.example.com{endpoint.base_url_suffix}"
```

Detect once and store the result rather than detecting on every start. Otherwise a server upgrade would move you onto a newer API version without warning.

To check before calling whether a version has an operation, or one of its parameters, use `supports`. It reads the specs compiled into the SDK and makes no request:

```python
from veeam_one import supports

supports("2.3", "protected_data_vbr_get_all_application_backup_repositories")  # False: arrived in 2.4
supports("2.4", "alarms_get_triggered_alarms", "limit")  # True
```

#### Call an API endpoint
Every operation is a method named after its operation ID in snake_case. Path parameters can be positional, and everything else is a keyword argument. Results are plain JSON (`dict` or `list`), exactly as the server sends them.

```python
about = await vone.about_get_about()
template = await vone.alarms_get_alarm_template(42)
page = await vone.alarms_get_triggered_alarms(limit=100, sort="...")
```

Generated stubs type every method, argument and result. Responses and request bodies are `TypedDict`s from `veeam_one.models`, and enums are string `Literal`s. A type checker such as [ty](https://github.com/astral-sh/ty) or pyright then catches a misspelt key, a wrong enum value or a bad body before the call is made. At runtime they are still plain dicts, so the typing costs nothing:

```python
from veeam_one import models

alarms: list[models.TriggeredAlarmInfo2] = await vone.alarms_get_triggered_alarms_all()
status: models.AlarmStatus = alarms[0]["status"]  # "Error", "Warning", ...
```

Keys keep the server's camelCase (`alarm["triggeredTime"]`), and dates, UUIDs and enums stay strings, exactly as they arrive. A parameter named after a Python keyword gets a trailing underscore (`filter_=`). You can also call any operation by name: `await vone.call("Alarms_GetTriggeredAlarms", {"Limit": 50})`.

#### Pagination
List operations take `offset` and `limit` and return one page (`{"items", "totalCount"}`). Every paginated operation has an `_all` twin that follows the pages for you and returns the combined `items`:

```python
page = await vone.alarms_get_triggered_alarms(limit=50, offset=0)
alarms = await vone.alarms_get_triggered_alarms_all()
```

#### Errors
The client handles authentication for you:

- An expired token is refreshed once, even when several calls need it at the same time.
- If the server refuses the refresh, the client falls back to the password login.
- A call that hits a revoked session is retried once after a fresh login.

| Exception | Meaning | What to do |
| --- | --- | --- |
| `veeam_one.AuthError` | The server refused the username or password. | Ask for new credentials. |
| `veeam_one.SessionError` | The server rejected the session even after a fresh login. | Retry later; it isn't a credentials problem. |
| `veeam_one.ApiError` | The server returned an error. `.status` holds the HTTP status, `.code` the problem's `errorCode` or `title`, `.message` its `detail`, and `.body` the parsed JSON body, if any. | Depends on the call. |
| `veeam_one.NotInVersionError` | The operation or parameter needs a different API version than the server has. | Upgrade Veeam ONE or skip the feature. |
| `veeam_one.TransportError` | The server couldn't be reached, or the request timed out. | Treat as transient. |

All of them subclass `veeam_one.VeeamError`. `AuthError` and `SessionError` also subclass `PermissionError`, so code that catches `PermissionError` keeps working.

### Go

```go
c, err := vone.Connect(ctx, vone.Config{
    BaseURL:            "https://vone.example.com:1239",
    Username:           "administrator",
    Password:           "SuperSecretPassword",
    InsecureSkipVerify: true, // Veeam ONE ships a self-signed certificate
})
if err != nil {
    return err
}
defer c.Logout(ctx)

var tmpl struct{ AlarmTemplateID int; Name string }
err = c.CallInto(ctx, vone.OpAlarms_GetAlarmTemplate, vone.Params{"alarmTemplateId": 42}, nil, &tmpl)

alarms, err := c.CallAll(ctx, vone.OpAlarms_GetTriggeredAlarms, nil)

// Find the port and API version without credentials (nil ports means 1239).
endpoint, err := vone.DetectRESTAPI(ctx, "vone.example.com", nil, vone.ProbeOptions{InsecureSkipVerify: true})
```

Errors are `*vone.Error` values. Each has a `Kind`: `api`, `auth`, `session`, `not_in_version`, `unsupported`, `transport` or `argument`. API errors also carry `Status` and `Code`.

## Development

```sh
cargo test --workspace                       # Rust core, with a mock Veeam ONE server
cargo build --release -p veeam-one-ffi
maturin develop && pytest python/tests       # Python
ruff format --check . && ruff check . && ty check   # Python lint and types
cd go && VEEAM_ONE_LIB=../target/release/libveeam_one.so go test ./...   # Go
```

## Contributing
1. Fork the repository
2. Create a feature branch
3. Make your changes, with tests
4. Submit a pull request

## 🤝 Core Contributors
This project is made possible thanks to the efforts of:

- [Jonah May](https://github.com/JonahMMay)
- [Maurice Kevenaar](https://github.com/mkevenaar)

We’re grateful for their continued support and contributions.

## License

Apache-2.0
