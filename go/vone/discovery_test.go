package vone_test

import (
	"context"
	"errors"
	"net/http"
	"net/http/httptest"
	"net/url"
	"strconv"
	"testing"
	"time"

	"github.com/Cenvora/veeam-one/go/vone"
)

func TestDetectAPIVersion(t *testing.T) {
	m := newMock(t)
	ctx := context.Background()
	v, err := vone.DetectAPIVersion(ctx, m.URL, vone.ProbeOptions{})
	if err != nil || v != "2.3" {
		t.Fatalf("got %q, %v", v, err)
	}
	v, err = vone.DetectAPIVersion(ctx, "http://127.0.0.1:9", vone.ProbeOptions{Timeout: 2 * time.Second})
	if err != nil || v != "" {
		t.Fatalf("closed port: got %q, %v", v, err)
	}
	var e *vone.Error
	if _, err := vone.DetectAPIVersion(ctx, "ftp://vone", vone.ProbeOptions{}); !errors.As(err, &e) || e.Kind != "argument" {
		t.Fatalf("ftp: %v", err)
	}
}

func TestDetectRESTAPI(t *testing.T) {
	mux := http.NewServeMux()
	mux.HandleFunc("GET /api/v2.4/about", func(w http.ResponseWriter, r *http.Request) {})
	srv := httptest.NewTLSServer(mux)
	t.Cleanup(srv.Close)
	u, _ := url.Parse(srv.URL)
	port, _ := strconv.Atoi(u.Port())

	ctx := context.Background()
	opts := vone.ProbeOptions{InsecureSkipVerify: true, Timeout: 2 * time.Second}
	ep, err := vone.DetectRESTAPI(ctx, u.Hostname(), []int{9, port}, opts)
	if err != nil || ep == nil || ep.Port != port || ep.APIVersion != "2.4" {
		t.Fatalf("got %+v, %v", ep, err)
	}
	ep, err = vone.DetectRESTAPI(ctx, "127.0.0.1", []int{9}, opts)
	if err != nil || ep != nil {
		t.Fatalf("closed port: got %+v, %v", ep, err)
	}
	var e *vone.Error
	if _, err := vone.DetectRESTAPI(ctx, "vone/x", nil, opts); !errors.As(err, &e) || e.Kind != "argument" {
		t.Fatalf("bad host: %v", err)
	}
}

func TestSecond401IsSessionError(t *testing.T) {
	m := newMock(t)
	c := connect(t, m, "2.4")
	var e *vone.Error
	_, err := c.Call(context.Background(), vone.OpAlarms_GetAlarmTemplate, vone.Params{"alarmTemplateId": "revoked"}, nil)
	if !errors.As(err, &e) || e.Kind != "session" || e.Status != 401 {
		t.Fatalf("got %v", err)
	}
}
