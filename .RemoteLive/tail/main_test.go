package main

import (
	"net/http"
	"net/http/httptest"
	"os"
	"os/exec"
	"path/filepath"
	"strings"
	"testing"
	"time"
)

func TestRoutes(t *testing.T) {
	t.Chdir("..")
	games := loadGames()
	routes := map[string]int{"/": 200, "/missing": 404, "/live": 404, "/party/other": 404}
	if _, ok := games["party"]; ok {
		routes["/live"] = 403
	}
	for id := range games {
		routes["/"+id] = 200
		routes["/"+id+"/live"] = 403
	}
	for path, want := range routes {
		w := httptest.NewRecorder()
		serveGame(w, httptest.NewRequest("GET", path, nil), "http://localhost", games)
		if w.Code != want {
			t.Errorf("%s returned %d", path, w.Code)
		}
		if path == "/" {
			for id := range games {
				if !strings.Contains(w.Body.String(), `href="/`+id+`"`) {
					t.Errorf("missing game %s", id)
				}
			}
		}
	}
}

// Local browser smoke test. No Tailscale service or listener unless explicitly requested.
func TestMobile(t *testing.T) {
	if os.Getenv("REMOTELIVE_SMOKE") != "1" {
		t.Skip()
	}
	t.Chdir("..")
	games := loadGames()
	var ts *httptest.Server
	ts = httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		if "http://"+r.Host != ts.URL {
			http.Error(w, "bad host", 403)
			return
		}
		if r.URL.Path == "/route" {
			http.Error(w, "local test", 404)
			return
		}
		serveGame(w, r, ts.URL, games)
	}))
	defer ts.Close()
	cmd := exec.Command(os.Getenv("REMOTELIVE_TEST_PYTHON"), "smoke.py", ts.URL)
	cmd.Stdout = os.Stdout
	cmd.Stderr = os.Stderr
	if err := cmd.Run(); err != nil {
		t.Fatal(err)
	}
}

func TestNewGame(t *testing.T) {
	t.Chdir("..")
	games := map[string]game{"crashpets": {Project: "Crash Pets"}}
	games["new-game"] = game{Project: "A & B"}
	w := httptest.NewRecorder()
	serveGame(w, httptest.NewRequest("GET", "/", nil), "http://localhost", games)
	body := w.Body.String()
	if strings.Count(body, `href="/new-game"`) != 1 || !strings.Contains(body, "A &amp; B") {
		t.Fatal("missing or unsafe card")
	}
	if strings.Contains(body, `href="/party"`) {
		t.Fatal("unregistered card")
	}
	if strings.Count(body, `href="/crashpets"`) != 1 {
		t.Fatal("duplicate card")
	}
}

func TestSessionRecency(t *testing.T) {
	path := filepath.Join(t.TempDir(), "state.txt")
	if state, stamp := sessionStatus(path); state != "offline" || stamp != 0 {
		t.Fatal(state, stamp)
	}
	for _, state := range []string{"playing", "ready", "starting", "cold", "waiting", "stopping", "failed"} {
		if err := os.WriteFile(path, []byte(state), 0600); err != nil {
			t.Fatal(err)
		}
		when := time.Unix(1700000000, 0)
		if err := os.Chtimes(path, when, when); err != nil {
			t.Fatal(err)
		}
		want := int64(0)
		if state == "playing" || state == "ready" {
			want = when.UnixMilli()
		}
		if got, stamp := sessionStatus(path); got != state || stamp != want {
			t.Fatal(got, stamp)
		}
	}
}
