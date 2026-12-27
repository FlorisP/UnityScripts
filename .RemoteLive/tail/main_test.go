package main

import (
	"net/http"
	"net/http/httptest"
	"os"
	"os/exec"
	"strings"
	"testing"
)

func TestRoutes(t *testing.T) {
	t.Chdir("..")
	games := loadGames()
	routes := map[string]int{"/": 200, "/missing": 404, "/live": 403, "/party/other": 404}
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
