package vone_test

import (
	"context"
	"encoding/json"
	"errors"
	"net/http"
	"net/http/httptest"
	"strconv"
	"testing"
	"time"

	"github.com/Cenvora/veeam-one/go/vone"
	"github.com/Cenvora/veeam-one/go/vone/models"
)

func ptr[T any](v T) *T { return &v }

// typedMock serves alarm templates with numeric ids, as Veeam ONE does, plus the
// log-archive task and one triggered alarm whose JSON strays from the spec.
func typedMock(t *testing.T) string {
	t.Helper()
	send := func(w http.ResponseWriter, status int, body string) {
		w.Header().Set("Content-Type", "application/json")
		w.WriteHeader(status)
		_, _ = w.Write([]byte(body))
	}
	mux := http.NewServeMux()
	mux.HandleFunc("POST /api/token", func(w http.ResponseWriter, r *http.Request) {
		send(w, 200, `{"access_token":"t1","refresh_token":"r1","expires_in":3600}`)
	})
	mux.HandleFunc("GET /api/v2.4/alarms/templates", func(w http.ResponseWriter, r *http.Request) {
		offset, _ := strconv.Atoi(r.URL.Query().Get("Offset"))
		var items []map[string]any
		for i := offset; i < min(offset+2, 5); i++ { // server caps pages at 2
			items = append(items, map[string]any{"alarmTemplateId": i, "name": "alarm " + strconv.Itoa(i)})
		}
		out, _ := json.Marshal(map[string]any{"items": items, "totalCount": 5})
		send(w, 200, string(out))
	})
	mux.HandleFunc("GET /api/v2.4/alarms/templates/{id}", func(w http.ResponseWriter, r *http.Request) {
		id, _ := strconv.Atoi(r.PathValue("id"))
		if id >= 5 {
			send(w, 404, `{"title":"Not Found","status":404,"detail":"no such template"}`)
			return
		}
		send(w, 200, `{"alarmTemplateId":`+strconv.Itoa(id)+`,"name":"alarm `+strconv.Itoa(id)+`"}`)
	})
	mux.HandleFunc("POST /api/v2.4/about/logs", func(w http.ResponseWriter, r *http.Request) {
		var body map[string]any
		_ = json.NewDecoder(r.Body).Decode(&body)
		out, _ := json.Marshal(map[string]any{"id": "00000000-0000-0000-0000-0000000000aa", "state": "Running", "result": body})
		send(w, 200, string(out))
	})
	mux.HandleFunc("GET /api/v2.4/alarms/triggeredAlarms/{id}", func(w http.ResponseWriter, r *http.Request) {
		send(w, 200, `{"triggeredAlarmId":7,"name":42,"status":"FutureStatus","comment":"c","triggeredTime":"2026-01-02T03:04:05.123","extra":{"a":1}}`)
	})
	srv := httptest.NewServer(mux)
	t.Cleanup(srv.Close)
	return srv.URL
}

func typedConnect(t *testing.T, srv string, onMismatch func(op string, err error)) *vone.Client {
	t.Helper()
	c, err := vone.Connect(context.Background(), vone.Config{
		BaseURL: srv, Username: "svc", Password: "pw", APIVersion: "2.4", OnSpecMismatch: onMismatch,
	})
	if err != nil {
		t.Fatal(err)
	}
	return c
}

func TestTypedGet(t *testing.T) {
	c := typedConnect(t, typedMock(t), nil)
	tpl, err := c.Alarms_GetAlarmTemplate(context.Background(), 3)
	if err != nil {
		t.Fatal(err)
	}
	if tpl.AlarmTemplateID == nil || *tpl.AlarmTemplateID != 3 || tpl.Name == nil || *tpl.Name != "alarm 3" || tpl.Type != nil {
		t.Fatalf("template %+v", tpl)
	}
	var apiErr *vone.Error
	if _, err := c.Alarms_GetAlarmTemplate(context.Background(), 99); !errors.As(err, &apiErr) || apiErr.Status != 404 {
		t.Fatalf("want a 404 *vone.Error, got %v", err)
	}
}

func TestTypedAllAndPage(t *testing.T) {
	c := typedConnect(t, typedMock(t), nil)
	all, err := c.Alarms_GetAlarmTemplatesAll(context.Background(), &vone.Alarms_GetAlarmTemplatesParams{Offset: ptr(int64(3))})
	if err != nil {
		t.Fatal(err)
	}
	if len(all) != 5 || *all[0].AlarmTemplateID != 0 || *all[4].AlarmTemplateID != 4 {
		t.Fatalf("templates %+v", all)
	}
	page, err := c.Alarms_GetAlarmTemplates(context.Background(), &vone.Alarms_GetAlarmTemplatesParams{Offset: ptr(int64(2))})
	if err != nil {
		t.Fatal(err)
	}
	if len(page.Items) != 2 || *page.Items[0].AlarmTemplateID != 2 || page.TotalCount == nil || *page.TotalCount != 5 {
		t.Fatalf("page %+v", page)
	}
}

func TestTypedBody(t *testing.T) {
	c := typedConnect(t, typedMock(t), nil)
	from := time.Date(2026, 12, 1, 0, 0, 0, 0, time.UTC)
	task, err := c.About_StartVeeamOneLogsTask(context.Background(), &models.VeeamOneLogsRequest{FromDate: models.NewTime(from)})
	if err != nil {
		t.Fatal(err)
	}
	if *task.ID != "00000000-0000-0000-0000-0000000000aa" || *task.State != models.AsyncTaskStateRunning {
		t.Fatalf("task %+v", task)
	}
	var echoed models.VeeamOneLogsRequest
	if err := json.Unmarshal(task.Result, &echoed); err != nil || !echoed.FromDate.Equal(from) {
		t.Fatalf("result %s (%v)", task.Result, err)
	}
}

// A server that strays from the spec: a number where a string belongs, an enum
// value the spec does not list, a timestamp without a zone and an unknown field.
// Everything else must still decode.
func TestTypedToleratesSpecDrift(t *testing.T) {
	var mismatches []string
	c := typedConnect(t, typedMock(t), func(op string, err error) { mismatches = append(mismatches, op+": "+err.Error()) })
	a, err := c.Alarms_GetTriggeredAlarm(context.Background(), 7)
	if err != nil {
		t.Fatal(err)
	}
	if *a.TriggeredAlarmID != 7 || (a.Name != nil && *a.Name != "") || *a.Status != "FutureStatus" || *a.Comment != "c" {
		t.Fatalf("alarm %+v", a)
	}
	want := time.Date(2026, 1, 2, 3, 4, 5, 123e6, time.UTC)
	if !a.TriggeredTime.Equal(want) {
		t.Fatalf("time %v", a.TriggeredTime)
	}
	if len(mismatches) != 1 {
		t.Fatalf("mismatches %v", mismatches)
	}
}
