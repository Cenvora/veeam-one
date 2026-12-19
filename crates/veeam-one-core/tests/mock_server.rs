//! Integration tests for `veeam_one_core` against a mocked Veeam ONE REST API.

use serde_json::{Map, Value, json};
use veeam_one_core::{Client, Config, Error};
use wiremock::matchers::{body_string_contains, header, method, path, query_param};
use wiremock::{Mock, MockServer, ResponseTemplate};

fn cfg(uri: &str, version: Option<&str>) -> Config {
    Config {
        base_url: uri.to_string(),
        username: "svc_account".to_string(),
        password: "s3cret".to_string(),
        token: None,
        api_version: version.map(str::to_string),
        verify_tls: false,
        ca_pem: None,
        timeout_secs: 30.0,
        follow_redirects: false,
        max_response_bytes: veeam_one_core::DEFAULT_MAX_RESPONSE_BYTES,
    }
}

fn params(pairs: &[(&str, Value)]) -> Map<String, Value> {
    pairs
        .iter()
        .map(|(name, value)| ((*name).to_string(), value.clone()))
        .collect()
}

fn token_body(access: &str, refresh: &str) -> Value {
    json!({
        "access_token": access,
        "refresh_token": refresh,
        "token_type": "bearer",
        "expires_in": 3600,
        "user": "LAB\\svc_account",
        "user_role": "Administrator"
    })
}

/// Every client starts with a token grant at `/api/token` (no version in the path).
async fn mount_token(server: &MockServer, token: &str) {
    Mock::given(method("POST"))
        .and(path("/api/token"))
        .respond_with(ResponseTemplate::new(200).set_body_json(token_body(token, "r1")))
        .expect(1..)
        .mount(server)
        .await;
}

async fn client(server: &MockServer, version: &str) -> Client {
    Client::connect(cfg(&server.uri(), Some(version)))
        .await
        .unwrap()
}

#[tokio::test]
async fn connect_detects_newest_version() {
    let server = MockServer::start().await;

    // 2.3 answers (401 without a token); Veeam ONE answers 400 for a version it lacks.
    for (probe, status) in [("/api/v2.3/about", 401u16), ("/api/v2.4/about", 400)] {
        Mock::given(method("GET"))
            .and(path(probe))
            .respond_with(ResponseTemplate::new(status))
            .expect(..=1)
            .mount(&server)
            .await;
    }
    mount_token(&server, "t1").await;

    let client = Client::connect(cfg(&server.uri(), None)).await.unwrap();
    assert_eq!(client.api_version().to_string(), "2.3");
}

#[tokio::test]
async fn login_posts_a_password_grant() {
    let server = MockServer::start().await;
    Mock::given(method("POST"))
        .and(path("/api/token"))
        .and(header("content-type", "application/x-www-form-urlencoded"))
        .and(body_string_contains("grant_type=password"))
        .and(body_string_contains("username=svc_account"))
        .and(body_string_contains("password=s3cret"))
        .respond_with(ResponseTemplate::new(200).set_body_json(token_body("t1", "r1")))
        .expect(1)
        .mount(&server)
        .await;
    client(&server, "2.4").await;
}

#[tokio::test]
async fn base_path_is_kept() {
    // A reverse proxy may publish the API under a sub-path.
    let server = MockServer::start().await;
    Mock::given(method("POST"))
        .and(path("/vone/api/token"))
        .respond_with(ResponseTemplate::new(200).set_body_json(token_body("t1", "r1")))
        .expect(1)
        .mount(&server)
        .await;
    Mock::given(method("GET"))
        .and(path("/vone/api/v2.4/about"))
        .respond_with(ResponseTemplate::new(200).set_body_json(json!({ "version": "13.2" })))
        .expect(1)
        .mount(&server)
        .await;

    let client = Client::connect(cfg(&format!("{}/vone", server.uri()), Some("2.4")))
        .await
        .unwrap();
    let about = client
        .call("About_GetAbout", &Map::new(), None)
        .await
        .unwrap();
    assert_eq!(about["version"], json!("13.2"));
}

#[tokio::test]
async fn call_prefixes_version_and_sends_bearer() {
    let server = MockServer::start().await;
    mount_token(&server, "t1").await;

    Mock::given(method("GET"))
        .and(path("/api/v2.4/alarms/templates/a%20b%2Fc"))
        .and(header("authorization", "Bearer t1"))
        .respond_with(
            ResponseTemplate::new(200).set_body_json(json!({ "id": "a b/c", "name": "CPU" })),
        )
        .expect(1)
        .mount(&server)
        .await;

    let client = client(&server, "2.4").await;
    let template = client
        .call(
            "Alarms_GetAlarmTemplate",
            &params(&[("alarmTemplateId", json!("a b/c"))]),
            None,
        )
        .await
        .unwrap();
    assert_eq!(template["id"], json!("a b/c"));
    assert_eq!(template["name"], json!("CPU"));
}

#[tokio::test]
async fn snake_case_names_work() {
    let server = MockServer::start().await;
    mount_token(&server, "t1").await;

    Mock::given(method("GET"))
        .and(path("/api/v2.4/alarms/templates"))
        .and(query_param("Filter", "name eq 'CPU'"))
        .respond_with(ResponseTemplate::new(200).set_body_json(json!({
            "items": [{ "id": "tpl-1" }], "totalCount": 1
        })))
        .expect(1)
        .mount(&server)
        .await;

    let client = client(&server, "2.4").await;
    let res = client
        .call(
            "alarms_get_alarm_templates",
            &params(&[("filter", json!("name eq 'CPU'"))]),
            None,
        )
        .await
        .unwrap();
    assert!(res.to_string().contains("tpl-1"), "unexpected body: {res}");
}

#[tokio::test]
async fn operations_follow_the_servers_version() {
    let server = MockServer::start().await;
    mount_token(&server, "t1").await;

    // Application backup repositories arrived in 2.4.
    let v23 = client(&server, "2.3").await;
    let err = v23
        .call(
            "ProtectedDataVbr_GetAllApplicationBackupRepositories",
            &Map::new(),
            None,
        )
        .await
        .unwrap_err();
    assert!(matches!(err, Error::NotInVersion { .. }), "got {err:?}");

    // File share backups left in 2.4.
    let v24 = client(&server, "2.4").await;
    let err = v24
        .call(
            "ProtectedDataVbr_GetAllProtectedFileShareBackups",
            &Map::new(),
            None,
        )
        .await
        .unwrap_err();
    assert!(matches!(err, Error::NotInVersion { .. }), "got {err:?}");

    // Neither call reached the server: only the two logins did.
    assert_eq!(server.received_requests().await.unwrap().len(), 2);
}

#[tokio::test]
async fn unknown_op_and_param() {
    let server = MockServer::start().await;
    mount_token(&server, "t1").await;
    let client = client(&server, "2.4").await;

    let err = client.call("Nope", &Map::new(), None).await.unwrap_err();
    assert!(matches!(err, Error::UnknownOperation(_)), "got {err:?}");

    let err = client
        .call(
            "Alarms_GetAlarmTemplates",
            &params(&[("bogus", json!(1))]),
            None,
        )
        .await
        .unwrap_err();
    assert!(matches!(err, Error::UnknownParam { .. }), "got {err:?}");
}

#[tokio::test]
async fn missing_path_argument() {
    let server = MockServer::start().await;
    mount_token(&server, "t1").await;
    let client = client(&server, "2.4").await;

    let err = client
        .call("Alarms_GetAlarmTemplate", &Map::new(), None)
        .await
        .unwrap_err();
    assert!(matches!(err, Error::MissingArgument { .. }), "got {err:?}");
}

#[tokio::test]
async fn json_body_only_where_the_operation_takes_one() {
    let server = MockServer::start().await;
    mount_token(&server, "t1").await;
    Mock::given(method("POST"))
        .and(path("/api/v2.4/about/logs"))
        .and(header("content-type", "application/json"))
        .and(body_string_contains("\"includeVbr\":true"))
        .respond_with(ResponseTemplate::new(200).set_body_json(json!({ "taskId": "t-1" })))
        .expect(1)
        .mount(&server)
        .await;

    let client = client(&server, "2.4").await;
    let task = client
        .call(
            "About_StartVeeamOneLogsTask",
            &Map::new(),
            Some(&json!({ "includeVbr": true })),
        )
        .await
        .unwrap();
    assert_eq!(task["taskId"], json!("t-1"));

    let err = client
        .call("About_GetAbout", &Map::new(), Some(&json!({ "x": 1 })))
        .await
        .unwrap_err();
    assert!(matches!(err, Error::Config(_)), "got {err:?}");
}

#[tokio::test]
async fn problem_details_are_parsed() {
    let server = MockServer::start().await;
    mount_token(&server, "t1").await;

    Mock::given(method("GET"))
        .and(path("/api/v2.4/alarms/templates/missing"))
        .respond_with(ResponseTemplate::new(404).set_body_json(json!({
            "type": "https://tools.ietf.org/html/rfc7231#section-6.5.4",
            "title": "Not Found",
            "status": 404,
            "detail": "Alarm template was not found."
        })))
        .expect(1)
        .mount(&server)
        .await;

    let client = client(&server, "2.4").await;
    let err = client
        .call(
            "Alarms_GetAlarmTemplate",
            &params(&[("alarmTemplateId", json!("missing"))]),
            None,
        )
        .await
        .unwrap_err();
    match err {
        Error::Api {
            status,
            code,
            message,
            ..
        } => {
            assert_eq!(status, 404);
            assert_eq!(code, "Not Found");
            assert_eq!(message, "Alarm template was not found.");
        }
        other => panic!("expected Error::Api, got {other:?}"),
    }
}

#[tokio::test]
async fn call_all_pages_until_total_count() {
    let server = MockServer::start().await;
    mount_token(&server, "t1").await;

    for (offset, items) in [
        ("0", json!([{ "id": "p1" }, { "id": "p2" }])),
        ("2", json!([{ "id": "p3" }, { "id": "p4" }])),
        ("4", json!([{ "id": "p5" }])),
    ] {
        Mock::given(method("GET"))
            .and(path("/api/v2.4/alarms/templates"))
            .and(query_param("Offset", offset))
            .and(query_param("Limit", "2"))
            .respond_with(ResponseTemplate::new(200).set_body_json(json!({
                "items": items,
                "totalCount": 5
            })))
            .expect(1)
            .mount(&server)
            .await;
    }

    let client = client(&server, "2.4").await;
    let items = client
        .call_all("Alarms_GetAlarmTemplates", &params(&[("Limit", json!(2))]))
        .await
        .unwrap();
    let ids: Vec<_> = items.iter().map(|i| i["id"].as_str().unwrap()).collect();
    assert_eq!(ids, ["p1", "p2", "p3", "p4", "p5"]);
}

#[tokio::test]
async fn call_all_stops_when_total_count_is_reached_on_a_full_page() {
    let server = MockServer::start().await;
    mount_token(&server, "t1").await;

    // Exactly one full page: no second request may follow.
    Mock::given(method("GET"))
        .and(path("/api/v2.4/alarms/templates"))
        .and(query_param("Offset", "0"))
        .respond_with(ResponseTemplate::new(200).set_body_json(json!({
            "items": [{ "id": "p1" }, { "id": "p2" }],
            "totalCount": 2
        })))
        .expect(1)
        .mount(&server)
        .await;

    let client = client(&server, "2.4").await;
    let items = client
        .call_all(
            "alarms_get_alarm_templates",
            &params(&[("limit", json!(2))]),
        )
        .await
        .unwrap();
    assert_eq!(items.len(), 2);
}

#[tokio::test]
async fn call_all_without_total_count_stops_on_a_short_page() {
    let server = MockServer::start().await;
    mount_token(&server, "t1").await;

    for (offset, items) in [
        ("0", json!([{ "id": "p1" }, { "id": "p2" }])),
        ("2", json!([{ "id": "p3" }])),
    ] {
        Mock::given(method("GET"))
            .and(path("/api/v2.4/alarms/templates"))
            .and(query_param("Offset", offset))
            .respond_with(ResponseTemplate::new(200).set_body_json(json!({ "items": items })))
            .expect(1)
            .mount(&server)
            .await;
    }

    let client = client(&server, "2.4").await;
    let items = client
        .call_all("Alarms_GetAlarmTemplates", &params(&[("Limit", json!(2))]))
        .await
        .unwrap();
    assert_eq!(items.len(), 3);
}

#[tokio::test]
async fn retry_on_401_refreshes() {
    let server = MockServer::start().await;

    Mock::given(method("POST"))
        .and(path("/api/token"))
        .and(body_string_contains("grant_type=password"))
        .respond_with(ResponseTemplate::new(200).set_body_json(token_body("t1", "r1")))
        .expect(1)
        .mount(&server)
        .await;
    Mock::given(method("POST"))
        .and(path("/api/token"))
        .and(body_string_contains("grant_type=refresh_token"))
        .and(body_string_contains("refresh_token=r1"))
        .respond_with(ResponseTemplate::new(200).set_body_json(token_body("t2", "r2")))
        .expect(1)
        .mount(&server)
        .await;
    Mock::given(method("GET"))
        .and(path("/api/v2.4/alarms/templates/t-1"))
        .and(header("authorization", "Bearer t1"))
        .respond_with(ResponseTemplate::new(401))
        .up_to_n_times(1)
        .mount(&server)
        .await;
    Mock::given(method("GET"))
        .and(path("/api/v2.4/alarms/templates/t-1"))
        .and(header("authorization", "Bearer t2"))
        .respond_with(ResponseTemplate::new(200).set_body_json(json!({ "id": "t-1" })))
        .expect(1)
        .mount(&server)
        .await;

    let client = client(&server, "2.4").await;
    let template = client
        .call(
            "Alarms_GetAlarmTemplate",
            &params(&[("alarmTemplateId", json!("t-1"))]),
            None,
        )
        .await
        .unwrap();
    assert_eq!(template["id"], json!("t-1"));
}

#[tokio::test]
async fn second_401_is_session_error() {
    let server = MockServer::start().await;
    mount_token(&server, "t1").await;
    Mock::given(method("GET"))
        .and(path("/api/v2.4/alarms/templates/t-1"))
        .respond_with(ResponseTemplate::new(401).set_body_json(json!({
            "title": "Unauthorized", "status": 401, "detail": "session revoked"
        })))
        .expect(2)
        .mount(&server)
        .await;

    let client = client(&server, "2.4").await;
    let err = client
        .call(
            "Alarms_GetAlarmTemplate",
            &params(&[("alarmTemplateId", json!("t-1"))]),
            None,
        )
        .await
        .unwrap_err();
    assert!(
        matches!(&err, Error::Session { message } if message == "session revoked"),
        "got {err:?}"
    );
    assert_eq!(err.status(), Some(401));
}

#[tokio::test]
async fn bad_password_is_auth_error() {
    let server = MockServer::start().await;
    Mock::given(method("POST"))
        .and(path("/api/token"))
        .respond_with(ResponseTemplate::new(400).set_body_json(json!({
            "error": "invalid_grant",
            "error_description": "The user name or password is incorrect."
        })))
        .expect(1)
        .mount(&server)
        .await;

    let err = Client::connect(cfg(&server.uri(), Some("2.4")))
        .await
        .unwrap_err();
    assert!(
        matches!(err, Error::Auth { status: 400, .. }),
        "got {err:?}"
    );
}

#[tokio::test]
async fn server_error_at_login_is_not_auth_error() {
    let server = MockServer::start().await;
    Mock::given(method("POST"))
        .and(path("/api/token"))
        .respond_with(ResponseTemplate::new(503).set_body_json(json!({
            "title": "Service Unavailable", "status": 503
        })))
        .expect(1)
        .mount(&server)
        .await;

    let err = Client::connect(cfg(&server.uri(), Some("2.4")))
        .await
        .unwrap_err();
    assert!(matches!(err, Error::Api { status: 503, .. }), "got {err:?}");
}

#[tokio::test]
async fn logout_revokes_the_token() {
    let server = MockServer::start().await;
    mount_token(&server, "t1").await;
    Mock::given(method("POST"))
        .and(path("/api/revoke"))
        .and(header("authorization", "Bearer t1"))
        .and(body_string_contains("token=t1"))
        .respond_with(ResponseTemplate::new(200))
        .expect(1)
        .mount(&server)
        .await;

    client(&server, "2.4").await.logout().await.unwrap();
}

#[tokio::test]
async fn logout_failure_is_reported() {
    let server = MockServer::start().await;
    mount_token(&server, "t1").await;
    Mock::given(method("POST"))
        .and(path("/api/revoke"))
        .respond_with(ResponseTemplate::new(500))
        .expect(1)
        .mount(&server)
        .await;

    let err = client(&server, "2.4").await.logout().await.unwrap_err();
    assert!(matches!(err, Error::Api { status: 500, .. }), "got {err:?}");
}

/// After a restart the server forgets refresh tokens; the client must log in again.
#[tokio::test]
async fn refused_refresh_falls_back_to_the_password() {
    let server = MockServer::start().await;
    Mock::given(method("POST"))
        .and(path("/api/token"))
        .and(body_string_contains("grant_type=password"))
        .respond_with(ResponseTemplate::new(200).set_body_json(token_body("t1", "r1")))
        .up_to_n_times(1)
        .mount(&server)
        .await;
    Mock::given(method("POST"))
        .and(path("/api/token"))
        .and(body_string_contains("grant_type=refresh_token"))
        .respond_with(ResponseTemplate::new(400).set_body_json(json!({
            "error": "invalid_grant", "error_description": "Refresh token is not valid"
        })))
        .expect(1)
        .mount(&server)
        .await;
    Mock::given(method("POST"))
        .and(path("/api/token"))
        .and(body_string_contains("grant_type=password"))
        .respond_with(ResponseTemplate::new(200).set_body_json(token_body("t2", "r2")))
        .expect(1)
        .mount(&server)
        .await;
    Mock::given(method("GET"))
        .and(path("/api/v2.4/about"))
        .and(header("authorization", "Bearer t1"))
        .respond_with(ResponseTemplate::new(401))
        .mount(&server)
        .await;
    Mock::given(method("GET"))
        .and(path("/api/v2.4/about"))
        .and(header("authorization", "Bearer t2"))
        .respond_with(ResponseTemplate::new(200).set_body_json(json!({ "version": "13.2" })))
        .expect(2)
        .mount(&server)
        .await;

    let client = client(&server, "2.4").await;
    for _ in 0..2 {
        let about = client
            .call("About_GetAbout", &Map::new(), None)
            .await
            .unwrap();
        assert_eq!(about["version"], json!("13.2"));
    }
}

/// A failed login must not be retried by every queued call: repeated failures can trip
/// the server's lockout policy.
#[tokio::test]
async fn failed_login_pauses_further_token_posts() {
    let server = MockServer::start().await;
    Mock::given(method("POST"))
        .and(path("/api/token"))
        .respond_with(ResponseTemplate::new(200).set_body_json(token_body("t1", "r1")))
        .up_to_n_times(1)
        .mount(&server)
        .await;
    Mock::given(method("POST"))
        .and(path("/api/token"))
        .respond_with(ResponseTemplate::new(503))
        .expect(2)
        .mount(&server)
        .await;
    Mock::given(method("GET"))
        .and(path("/api/v2.4/about"))
        .respond_with(ResponseTemplate::new(401))
        .mount(&server)
        .await;

    let client = client(&server, "2.4").await;
    for _ in 0..5 {
        let err = client
            .call("About_GetAbout", &Map::new(), None)
            .await
            .unwrap_err();
        assert!(!matches!(err, Error::Auth { .. }), "{err}");
    }
}
