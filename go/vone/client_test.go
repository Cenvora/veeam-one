package vone_test

import (
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"net/http"
	"net/http/httptest"
	"strconv"
	"strings"
	"sync"
	"sync/atomic"
	"testing"

	"github.com/Cenvora/veeam-one/go/vone"
)

type mock struct {
	*httptest.Server
	logouts atomic.Int32
}

func newMock(t *testing.T) *mock {
	m := &mock{}
	jobs := make([]map[string]string, 5)
	for i := range jobs {
		jobs[i] = map[string]string{"id": fmt.Sprintf("j%d", i), "name": fmt.Sprintf("template %d", i)}
	}
	send := func(w http.ResponseWriter, status int, v any) {
		w.Header().Set("Content-Type", "application/json")
		w.WriteHeader(status)
		_ = json.NewEncoder(w).Encode(v)
	}
	mux := http.NewServeMux()
	mux.HandleFunc("POST /api/token", func(w http.ResponseWriter, r *http.Request) {
		send(w, 200, map[string]any{"access_token": "t1", "refresh_token": "r1", "expires_in": 3600})
	})
	mux.HandleFunc("POST /api/revoke", func(w http.ResponseWriter, r *http.Request) {
		m.logouts.Add(1)
		w.WriteHeader(200)
	})
	mux.HandleFunc("GET /api/{v}/alarms/templates", func(w http.ResponseWriter, r *http.Request) {
		offset, _ := strconv.Atoi(r.URL.Query().Get("Offset"))
		end := min(offset+2, len(jobs)) // server caps pages at 2
		send(w, 200, map[string]any{"items": jobs[offset:end], "totalCount": len(jobs)})
	})
	// 2.3 is served (401 before login); 2.4 is not (Veeam ONE answers 400).
	mux.HandleFunc("GET /api/v2.3/about", func(w http.ResponseWriter, r *http.Request) {
		send(w, 401, map[string]any{"title": "Unauthorized", "status": 401})
	})
	mux.HandleFunc("GET /api/v2.4/about", func(w http.ResponseWriter, r *http.Request) {
		send(w, 400, map[string]any{"title": "Bad Request", "status": 400})
	})
	mux.HandleFunc("GET /api/{v}/alarms/templates/{id}", func(w http.ResponseWriter, r *http.Request) {
		if r.PathValue("id") == "revoked" {
			send(w, 401, map[string]any{"title": "Unauthorized", "status": 401, "detail": "session revoked"})
			return
		}
		if r.Header.Get("Authorization") != "Bearer t1" {
			send(w, 400, map[string]any{"title": "Bad Request", "status": 400, "detail": "missing headers"})
			return
		}
		for _, j := range jobs {
			if j["id"] == r.PathValue("id") {
				send(w, 200, j)
				return
			}
		}
		send(w, 404, map[string]any{"title": "Not Found", "status": 404, "detail": "template " + r.PathValue("id") + " not found"})
	})
	mux.HandleFunc("POST /api/{v}/about/logs", func(w http.ResponseWriter, r *http.Request) {
		var body map[string]any
		_ = json.NewDecoder(r.Body).Decode(&body)
		body["id"] = "new"
		send(w, 200, body)
	})
	m.Server = httptest.NewServer(mux)
	t.Cleanup(m.Close)
	return m
}

func connect(t *testing.T, m *mock, version string) *vone.Client {
	t.Helper()
	c, err := vone.Connect(context.Background(), vone.Config{BaseURL: m.URL, Username: "svc", Password: "pw", APIVersion: version})
	if err != nil {
		t.Fatalf("connect: %v", err)
	}
	return c
}

func TestVersion(t *testing.T) {
	core, versions, err := vone.Version()
	if err != nil {
		t.Fatal(err)
	}
	if core == "" || versions[len(versions)-1] != vone.KnownVersions[len(vone.KnownVersions)-1] {
		t.Fatalf("core %q versions %v", core, versions)
	}
}

func TestCallInto(t *testing.T) {
	m := newMock(t)
	c := connect(t, m, "2.4")
	if c.APIVersion() != "2.4" {
		t.Fatalf("api version %q", c.APIVersion())
	}
	var job struct{ ID, Name string }
	if err := c.CallInto(context.Background(), vone.OpAlarms_GetAlarmTemplate, vone.Params{"alarmTemplateId": "j3"}, nil, &job); err != nil {
		t.Fatal(err)
	}
	if job.ID != "j3" || job.Name != "template 3" {
		t.Fatalf("job %+v", job)
	}
}

func TestCallAllFollowsPages(t *testing.T) {
	c := connect(t, newMock(t), "2.4")
	items, err := c.CallAll(context.Background(), vone.OpAlarms_GetAlarmTemplates, nil)
	if err != nil {
		t.Fatal(err)
	}
	if len(items) != 5 || !strings.Contains(string(items[4]), `"j4"`) {
		t.Fatalf("items %s", items)
	}
}

func TestBody(t *testing.T) {
	c := connect(t, newMock(t), "2.4")
	raw, err := c.Call(context.Background(), vone.OpAbout_StartVeeamOneLogsTask, nil, map[string]string{"name": "nightly"})
	if err != nil {
		t.Fatal(err)
	}
	if !strings.Contains(string(raw), `"id":"new"`) {
		t.Fatalf("got %s", raw)
	}
}

func TestErrors(t *testing.T) {
	c := connect(t, newMock(t), "2.3")
	ctx := context.Background()
	var e *vone.Error

	_, err := c.Call(ctx, vone.OpAlarms_GetAlarmTemplate, vone.Params{"alarmTemplateId": "nope"}, nil)
	if !errors.As(err, &e) || e.Kind != "api" || e.Status != 404 || e.Code != "Not Found" {
		t.Fatalf("api error: %#v", err)
	}
	_, err = c.Call(ctx, vone.OpProtectedDataVbr_GetAllApplicationBackupRepositories, nil, nil)
	if !errors.As(err, &e) || e.Kind != "not_in_version" {
		t.Fatalf("not in version: %#v", err)
	}
	_, err = c.Call(ctx, vone.OpAlarms_GetAlarmTemplate, nil, nil)
	if !errors.As(err, &e) || e.Kind != "argument" {
		t.Fatalf("missing arg: %#v", err)
	}
}

func TestConcurrentAndLogout(t *testing.T) {
	m := newMock(t)
	c := connect(t, m, "2.4")
	var wg sync.WaitGroup
	for i := range 50 {
		wg.Go(func() {
			if _, err := c.Call(context.Background(), vone.OpAlarms_GetAlarmTemplate, vone.Params{"alarmTemplateId": fmt.Sprintf("j%d", i%5)}, nil); err != nil {
				t.Error(err)
			}
		})
	}
	wg.Wait()
	if err := c.Logout(context.Background()); err != nil {
		t.Fatal(err)
	}
	if m.logouts.Load() != 1 {
		t.Fatal("logout not sent")
	}
	var e *vone.Error
	if _, err := c.Call(context.Background(), vone.OpAlarms_GetAlarmTemplate, vone.Params{"alarmTemplateId": "j0"}, nil); !errors.As(err, &e) || e.Kind != "argument" {
		t.Fatalf("call after logout: %v", err)
	}
}

func TestSupports(t *testing.T) {
	for _, c := range []struct {
		version, op, param string
		want               bool
	}{
		{"2.5", "alarms_get_triggered_alarms", "limit", true},
		{"2.5", "protected_data_vbr_get_all_protected_file_share_backups", "", false},
		{"x", "alarms_get_triggered_alarms", "", false},
	} {
		got, err := vone.Supports(c.version, c.op, c.param)
		if err != nil || got != c.want {
			t.Errorf("Supports(%q, %q, %q) = %v, %v; want %v", c.version, c.op, c.param, got, err, c.want)
		}
	}
}

func tokenOK(w http.ResponseWriter) {
	w.Header().Set("Content-Type", "application/json")
	_, _ = w.Write([]byte(`{"access_token":"t1","refresh_token":"r1","expires_in":3600}`))
}

func TestRedirectsRefusedByDefault(t *testing.T) {
	var hits atomic.Int32
	target := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		hits.Add(1)
		_, _ = w.Write([]byte(`{}`))
	}))
	defer target.Close()
	front := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		if r.URL.Path == "/api/token" {
			tokenOK(w)
			return
		}
		http.Redirect(w, r, target.URL+"/internal", http.StatusFound)
	}))
	defer front.Close()
	c, err := vone.Connect(context.Background(), vone.Config{BaseURL: front.URL, Username: "svc", Password: "pw", APIVersion: "2.4"})
	if err != nil {
		t.Fatalf("connect: %v", err)
	}
	_, err = c.Call(context.Background(), "About_GetAbout", nil, nil)
	var e *vone.Error
	if !errors.As(err, &e) || e.Status != http.StatusFound {
		t.Fatalf("want the 302 reported as an error, got %#v", err)
	}
	if hits.Load() != 0 {
		t.Fatalf("redirect target was requested %d times", hits.Load())
	}
}

func TestMaxResponseBytes(t *testing.T) {
	srv := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		if r.URL.Path == "/api/token" {
			tokenOK(w)
			return
		}
		_, _ = w.Write([]byte(`{"pad":"` + strings.Repeat("x", 4096) + `"}`))
	}))
	defer srv.Close()
	call := func(max int64) error {
		c, err := vone.Connect(context.Background(), vone.Config{BaseURL: srv.URL, Username: "svc", Password: "pw", APIVersion: "2.4", MaxResponseBytes: max})
		if err != nil {
			t.Fatal(err)
		}
		_, err = c.Call(context.Background(), "About_GetAbout", nil, nil)
		return err
	}
	var e *vone.Error
	if err := call(1024); !errors.As(err, &e) || e.Kind != "transport" || !strings.Contains(e.Message, "limit") {
		t.Fatalf("over the cap: %#v", err)
	}
	if err := call(0); err != nil {
		t.Fatalf("default cap should allow 4 KiB: %v", err)
	}
	if err := call(-1); err != nil {
		t.Fatalf("negative means unlimited: %v", err)
	}
}
