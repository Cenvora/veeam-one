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

> **1.1.** This repository replaces [veeam-one-python](https://github.com/Cenvora/veeam-one-python) and the separate Go SDK. The PyPI package keeps the name `veeam-one`, and 1.1 keeps the 0.x models and imports. [DESIGN.md](DESIGN.md) explains the design and lists what changed from 0.x.

## Why one core

The HTTP client, login, token refresh, version negotiation and pagination are written once, in Rust. Each language wrapper is a thin layer over that core, so a new Veeam release means one change in one repository instead of one per language.

| | veeam-one 0.3 (Python) | veeam-one 1.1 |
| --- | --- | --- |
| Installed, with dependencies | 9.4 MB, 1,818 files | 11.3 MB, 186 files |
| API versions | one generated package per version | one operation table for all versions |
| Languages | Python | Python, Go, Rust |

| Language | Package | How it reaches the core |
| --- | --- | --- |
| Python ≥3.10 | `veeam-one` on PyPI (abi3 wheel) | PyO3 extension module |
| Go ≥1.25 | `github.com/Cenvora/veeam-one/go/vone` | C ABI library loaded with purego (no cgo) |
| Rust | `veeam-one-core` crate | native |

[benchmarks/](benchmarks/README.md) compares 0.3.1 and 1.1 on startup, memory, latency and CPU.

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
The client keeps the 0.x API: build it, then `connect()` (or let the first call connect).

```python
import asyncio
from veeam_one import VeeamClient


async def main():
    vone = VeeamClient(
        "https://vone.example.com:1239",
        verify_ssl=False,  # Veeam ONE ships a self-signed certificate
        username="administrator",
        password="SuperSecretPassword",
    )
    await vone.connect()
    print(vone.api_version)  # negotiated, e.g. "2.4"

    # use the client...

    await vone.close()


asyncio.run(main())
```

`VeeamClient` is also an async context manager that logs out on exit:

```python
async with VeeamClient(base_url, username=username, password=password) as vone:
    ...
```

If you leave `api_version` unset, the client picks the newest version that both the server and this library speak. Pass `api_version="2.3"` to pin one. `verify_ssl` takes `True`, `False`, a CA bundle path or an `ssl.SSLContext`, as in 0.x; `ca_pem="-----BEGIN CERTIFICATE-----..."` trusts a certificate given as text. Redirects are refused by default (`follow_redirects=True` allows them for a server you trust), and each response body is capped at 16 MiB (`max_response_bytes=0` lifts the cap). The Go client has the same two settings, `FollowRedirects` and `MaxResponseBytes`. Instead of a username and password you can pass an existing access token with `token=`; the client uses it as is and never refreshes it.

#### Timeouts
Every request times out after 30 seconds by default. Pass `timeout=` in seconds to change it.

#### Detect the API version and port

The REST API has no endpoint that reports its supported versions. `detect_api_version` probes `GET /api/vX.Y/about` for each version it knows: a server that serves a version answers with data or asks for a login (401 or 403); any other answer (Veeam ONE sends 400) means the version isn't served. It needs no credentials. It returns the newest version both sides speak, or `None` if none answered:

```python
from veeam_one import detect_api_version, detect_rest_api

api_version = await detect_api_version("https://vone.example.com:1239", verify_ssl=False)
```

If you don't know the port either, `detect_rest_api` finds both at once. Veeam ONE serves the REST API on 1239 by default; pass `ports=` if yours was changed:

```python
endpoint = await detect_rest_api("vone.example.com", verify_ssl=False)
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
Every operation is a method named after its operation ID in snake_case. Path parameters can be positional, and everything else is a keyword argument. Results are Pydantic models from `veeam_one.models`, with the same class, field and enum names as 0.x:

```python
from veeam_one import models

template = await vone.alarms_get_alarm_template(42)  # models.AlarmTemplateInfo
alarms = await vone.alarms_get_triggered_alarms_all()  # list[models.TriggeredAlarmInfo2]
for alarm in alarms:
    if alarm.status == models.AlarmStatus.ERROR:
        print(alarm.name, alarm.triggered_time)  # snake_case fields; datetimes and enums are parsed
```

Request bodies can be models or plain dicts. A parameter named after a Python keyword gets a trailing underscore (`filter_=`).

Models accept and keep fields the spec doesn't list (`alarm.additional_properties`, `alarm["newField"]`), and enums accept values the spec doesn't list yet, so a newer server doesn't break parsing. If the server sends a value that contradicts the spec (a string where the spec says a number, say), that value is dropped to `None` with a warning instead of failing the whole call. `to_dict()` and `from_dict()` convert to and from the server's camelCase JSON. To skip the models, `call_raw("alarms_get_alarm_template", {"alarmTemplateId": 42})` and `call_all_raw(...)` return plain JSON.

Code written for 0.x keeps working: `from veeam_one.v2_4.models import AlarmTemplateInfo`, `from veeam_one.v2_4.api.alarms import alarms_get_triggered_alarms` with `await vone.call(alarms_get_triggered_alarms.asyncio, ...)`, `vone.api("alarms")`, and `VeeamAuthenticationError` all resolve to the new classes. The one difference: a failed call raises (see Errors below) instead of returning an error model.

#### Pagination
List operations take `offset` and `limit` and return one page (`models.TriggeredAlarmInfo2Page` and the like, with `items` and `total_count`). Every paginated operation has an `_all` twin that follows the pages for you and returns the combined `items`:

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

// One typed method per operation, named after its operationId, returning structs from vone/models.
tmpl, err := c.Alarms_GetAlarmTemplate(ctx, 42) // *models.AlarmTemplateInfo
fmt.Println(*tmpl.Name)

// Optional query parameters go in a <Name>Params struct.
page, err := c.Alarms_GetTriggeredAlarms(ctx, &vone.Alarms_GetTriggeredAlarmsParams{Limit: vone.Ptr(int64(50))}) // *models.TriggeredAlarmInfo2Page

// <Name>All follows the pagination for you and returns every item.
alarms, err := c.Alarms_GetTriggeredAlarmsAll(ctx, nil) // []models.TriggeredAlarmInfo2

// Find the port and API version without credentials (nil ports means 1239).
endpoint, err := vone.DetectRESTAPI(ctx, "vone.example.com", nil, vone.ProbeOptions{InsecureSkipVerify: true})
```

Each method's doc comment names the HTTP route and the first API version that has it; calling it against an older server returns a `not_in_version` error.

Fields are pointers, so a field the server left out is `nil`. Date-time fields are `models.Time`, which embeds `time.Time`, reads timestamps with or without a zone, and keeps text it can't parse in `Raw`. When a server sends a value of the wrong type for a field, the call still succeeds: that field is left zero and `Config.OnSpecMismatch` is called, or a warning is logged with `log/slog` if it's nil. The untyped `Call`, `CallInto` and `CallAll` (`json.RawMessage`) take the same operations.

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
