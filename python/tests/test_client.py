"""The Python wrapper against a stdlib mock of the Veeam ONE REST API."""

from __future__ import annotations

import importlib
import json
import threading
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, ClassVar
from urllib.parse import parse_qs, urlparse

import pytest
import veeam_one
from veeam_one import ApiError, ArgumentError, NotInVersionError, SessionError, VeeamClient, models

TASK = "00000000-0000-0000-0000-0000000000aa"
TEMPLATES = [{"alarmTemplateId": i, "name": f"alarm {i}"} for i in range(5)]
REVOKED = 999  # a template id the mock answers with 401 even after a fresh login
UNHEALTHY = {"title": "Service Unavailable", "status": 503, "detail": "database offline"}


def problem(status: int, title: str, detail: str) -> dict:
    return {"type": "about:blank", "title": title, "status": status, "detail": detail}


class Handler(BaseHTTPRequestHandler):
    log: ClassVar[list[tuple[str, str, dict, str]]] = []

    def log_message(self, format: str, *args: Any) -> None:  # noqa: A002  # keep pytest output quiet
        pass

    def _send(self, status: int, body: object | None = None) -> None:
        data = b"" if body is None else json.dumps(body).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_POST(self) -> None:
        length = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(length).decode()
        self.log.append(("POST", self.path, dict(self.headers), body))
        if self.path == "/api/token":
            self._send(200, {"access_token": "t1", "refresh_token": "r1", "expires_in": 3600})
        elif self.path == "/api/revoke":
            self._send(200)
        elif self.path == "/api/v2.4/about/logs":
            self._send(200, {"id": TASK, "state": "Running", "result": json.loads(body)})
        else:
            self._send(404, problem(404, "Not Found", "no route"))

    def do_GET(self) -> None:
        url = urlparse(self.path)
        q = {k: v[0] for k, v in parse_qs(url.query).items()}
        self.log.append(("GET", self.path, dict(self.headers), ""))
        if url.path == "/api/v2.3/about":
            self._send(401, problem(401, "Unauthorized", "no token"))  # served, but needs a token
        elif url.path == "/api/v2.4/about":
            if "authorization" in {k.lower() for k in self.headers}:
                self._send(503, UNHEALTHY)
            else:
                self._send(400, problem(400, "Bad Request", "unsupported API version"))  # not served
        elif url.path == "/api/v2.4/alarms/templates":
            offset, limit = int(q.get("Offset", 0)), min(int(q.get("Limit", 100)), 2)  # server caps pages at 2
            self._send(200, {"items": TEMPLATES[offset : offset + limit], "totalCount": len(TEMPLATES)})
        elif url.path == f"/api/v2.4/alarms/templates/{REVOKED}":
            self._send(401, problem(401, "Unauthorized", "session revoked"))
        elif url.path.startswith("/api/v2.4/alarms/templates/"):
            tid = url.path.rsplit("/", 1)[1]
            tpl = next((t for t in TEMPLATES if str(t["alarmTemplateId"]) == tid), None)
            if tpl:
                self._send(200, tpl)
            else:
                self._send(404, problem(404, "Not Found", f"template {tid} not found"))
        else:
            self._send(404, problem(404, "Not Found", "no route"))


@pytest.fixture
def server():
    Handler.log = []
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    yield f"http://127.0.0.1:{httpd.server_port}"
    httpd.shutdown()


async def connect(url: str, version: str = "2.4") -> VeeamClient:
    return await VeeamClient(url, version, username="svc", password="pw").connect()


def test_module_metadata():
    assert set(veeam_one.KNOWN_VERSIONS) >= {"2.3", "2.4"}
    assert "alarms_get_alarm_templates_all" in dir(VeeamClient("vone", username="u", password="p"))
    with pytest.raises(ValueError, match=r"9\.9"):
        VeeamClient("vone", "9.9", username="u", password="p")


def test_0x_constructor_signature():
    # 0.x: (host, api_version, verify_ssl, username, password, token, timeout)
    client = VeeamClient("vone", "2.4", False, "u", "p", None, 12.0)
    assert client.api_version == "2.4"
    assert client.timeout == 12.0
    with pytest.raises(ValueError, match="either 'token' or both"):
        VeeamClient("vone", "2.4", username="u")
    assert veeam_one.VeeamAuthenticationError is veeam_one.AuthError
    from veeam_one.client import VeeamAuthenticationError

    assert issubclass(VeeamAuthenticationError, PermissionError)


async def test_token_skips_the_password_grant(server):
    vone = await VeeamClient(server, "2.4", token="given").connect()
    tpl = await vone.alarms_get_alarm_template(1)
    assert tpl.alarm_template_id == 1
    assert [e[1] for e in Handler.log] == ["/api/v2.4/alarms/templates/1"]
    assert Handler.log[0][2]["authorization"] == "Bearer given"


def test_supports_tracks_operation_and_parameter_versions():
    assert veeam_one.supports("2.4", "protected_data_vbr_get_all_application_backup_repositories")
    assert not veeam_one.supports("2.3", "ProtectedDataVbr_GetAllApplicationBackupRepositories")
    assert veeam_one.supports("2.3", "protected_data_vbr_get_all_protected_file_share_backups")
    assert not veeam_one.supports("2.4", "protected_data_vbr_get_all_protected_file_share_backups")
    assert veeam_one.supports("2.4", "alarms_get_alarm_templates", "limit")
    assert veeam_one.supports("2.4", "alarms_get_alarm_templates", "filter")
    assert not veeam_one.supports("2.4", "alarms_get_alarm_templates", "no_such_param")
    assert not veeam_one.supports("2.4", "no_such_operation")


def test_supports_tracks_which_operations_take_a_body():
    assert veeam_one.supports("2.4", "about_start_veeam_one_logs_task", "body")
    assert not veeam_one.supports("2.4", "alarms_get_alarm_templates", "body")


async def test_login_is_a_form_password_grant(server):
    await connect(server)
    method, path, headers, body = Handler.log[0]
    assert (method, path) == ("POST", "/api/token")
    assert headers["content-type"].startswith("application/x-www-form-urlencoded")
    assert parse_qs(body) == {"grant_type": ["password"], "username": ["svc"], "password": ["pw"]}


async def test_snake_case_methods_and_positional_path_param(server):
    vone = await connect(server)
    assert vone.api_version == "2.4"
    tpl = await vone.alarms_get_alarm_template(2)
    assert isinstance(tpl, models.AlarmTemplateInfo)
    assert (tpl.alarm_template_id, tpl.name) == (2, "alarm 2")
    assert tpl.to_dict() == {"alarmTemplateId": 2, "name": "alarm 2"}
    method, path, headers, _ = Handler.log[-1]
    assert (method, path) == ("GET", "/api/v2.4/alarms/templates/2")
    assert headers["authorization"] == "Bearer t1"


async def test_all_variant_follows_pagination(server):
    vone = await connect(server)
    templates = await vone.alarms_get_alarm_templates_all(filter_="name eq 'x'")
    assert all(isinstance(t, models.AlarmTemplateInfo) for t in templates)
    assert [t.to_dict() for t in templates] == TEMPLATES
    first = parse_qs(urlparse(Handler.log[1][1]).query)
    assert first["Filter"] == ["name eq 'x'"]
    assert len([e for e in Handler.log if e[1].startswith("/api/v2.4/alarms/templates?")]) == 3


async def test_body_keyword(server):
    vone = await connect(server)
    req = models.VeeamOneLogsRequest.from_dict({"fromDate": "2026-12-01T00:00:00Z"})
    task = await vone.about_start_veeam_one_logs_task(body=req)
    assert isinstance(task, models.AsyncTaskStatus)
    assert task.id == uuid.UUID(TASK)
    assert task.state is models.AsyncTaskState.RUNNING
    assert task.result == {"fromDate": "2026-12-01T00:00:00Z"}
    raw = await vone.call_raw("about_start_veeam_one_logs_task", body={"fromDate": "2026-12-02T00:00:00Z"})
    assert raw["result"] == {"fromDate": "2026-12-02T00:00:00Z"}
    assert Handler.log[-1][:2] == ("POST", "/api/v2.4/about/logs")


async def test_api_error_carries_status_and_code(server):
    vone = await connect(server)
    with pytest.raises(ApiError) as exc:
        await vone.alarms_get_alarm_template(42)
    assert exc.value.status == 404
    assert exc.value.code == "Not Found"
    assert "42" in str(exc.value)
    assert exc.value.message == "template 42 not found"
    assert exc.value.body == problem(404, "Not Found", "template 42 not found")


async def test_api_error_keeps_json_body(server):
    vone = await connect(server)
    with pytest.raises(ApiError) as exc:
        await vone.about_get_about()
    assert exc.value.status == 503
    assert exc.value.body == UNHEALTHY


async def test_operation_newer_than_server_version(server):
    vone = await connect(server, "2.3")
    calls = len(Handler.log)
    with pytest.raises(NotInVersionError):
        await vone.protected_data_vbr_get_all_application_backup_repositories()
    assert len(Handler.log) == calls  # refused before any request


async def test_argument_errors(server):
    vone = await connect(server)
    with pytest.raises(ArgumentError):
        await vone.alarms_get_alarm_template()  # ty: ignore[missing-argument]
    with pytest.raises(ArgumentError):
        await vone.alarms_get_alarm_template(1, 2)  # ty: ignore[too-many-positional-arguments]
    with pytest.raises(AttributeError):
        vone.not_an_operation  # noqa: B018


async def test_context_manager_revokes_the_token(server):
    async with await connect(server) as vone:
        await vone.alarms_get_alarm_template(0)
    method, path, _, body = Handler.log[-1]
    assert (method, path) == ("POST", "/api/revoke")
    assert parse_qs(body)["token"] == ["r1"] or parse_qs(body)["token"] == ["t1"]


async def test_detect_api_version(server):
    assert await veeam_one.detect_api_version(server) == "2.3"
    # Nothing listening: None, not an error.
    assert await veeam_one.detect_api_version("http://127.0.0.1:9", timeout=2) is None
    with pytest.raises(ArgumentError):
        await veeam_one.detect_api_version("ftp://vone")


async def test_detect_rest_api_none_and_endpoint_shape():
    assert await veeam_one.detect_rest_api("127.0.0.1", ports=[9], timeout=2) is None
    ep = veeam_one.RestApiEndpoint(1239, "2.4")
    assert ep.base_url_suffix == ":1239" and ep.port == 1239
    assert veeam_one.DEFAULT_PORTS == (1239,)
    with pytest.raises(ArgumentError):
        await veeam_one.detect_rest_api("vone/x")


async def test_connect_detects_version(server):
    async with VeeamClient(server, username="svc", password="pw", timeout=5.5) as vone:
        await vone.connect()
        assert vone.api_version == "2.3"


async def test_second_401_is_session_error(server):
    vone = await connect(server)
    with pytest.raises(SessionError) as exc:
        await vone.alarms_get_alarm_template(REVOKED)
    assert isinstance(exc.value, PermissionError)
    assert exc.value.status == 401
    assert issubclass(veeam_one.AuthError, PermissionError)


def test_supports_keeps_newest_operations_on_newer_servers():
    # Matches the core: a server newer than the newest spec keeps what that spec had.
    assert veeam_one.supports("2.5", "alarms_get_triggered_alarms", "limit")
    assert not veeam_one.supports("2.5", "protected_data_vbr_get_all_protected_file_share_backups")


def test_supports_compares_versions_numerically_and_rejects_junk():
    assert veeam_one.supports("v2.4", "about_get_about")
    assert not veeam_one.supports("latest", "about_get_about")


def test_0x_import_paths():
    # Served by a meta-path finder, so type checkers cannot see them: import by name.
    v = "veeam_one.v2_4"
    templates = importlib.import_module(f"{v}.api.alarms").alarms_get_alarm_templates
    assert importlib.import_module(f"{v}.models").AlarmTemplateInfo is models.AlarmTemplateInfo
    assert importlib.import_module(f"{v}.models.alarm_template_info").AlarmTemplateInfo is models.AlarmTemplateInfo
    assert issubclass(importlib.import_module(f"{v}.errors").UnexpectedStatus, veeam_one.ApiError)
    assert callable(templates.asyncio)
