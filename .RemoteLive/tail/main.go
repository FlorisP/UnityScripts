// RemoteLive is its own private Tailscale device. No LAN listener or subnet routing.
package main

import (
	"context"
	"encoding/json"
	"fmt"
	"html"
	"io"
	"log"
	"maps"
	"net/http"
	"net/http/httputil"
	"net/url"
	"os"
	"path/filepath"
	"regexp"
	"slices"
	"strings"
	"time"

	"tailscale.com/tsnet"
)

func main() {
	dir := filepath.Join(os.Getenv("LOCALAPPDATA"), "PartyBobs", "BobLive")
	if err := os.MkdirAll(dir, 0700); err != nil {
		log.Fatal(err)
	}
	login := filepath.Join(dir, "login.txt")
	address := filepath.Join(dir, "address.txt")
	os.Remove(address)
	os.Remove(login)
	auth := regexp.MustCompile("https://login[.]tailscale[.]com/a/[a-zA-Z0-9_-]+")
	srv := &tsnet.Server{Dir: dir, Hostname: "remote-live", UserLogf: func(format string, args ...any) {
		if u := auth.FindString(fmt.Sprintf(format, args...)); u != "" {
			os.WriteFile(login, []byte(u), 0600)
		}
	}}
	defer srv.Close()
	state, err := srv.Up(context.Background())
	if err != nil {
		log.Fatal(err)
	}
	os.Remove(login)
	if state.Self == nil || state.Self.UserID == 0 || state.Self.IsTagged() {
		log.Fatal("A personal device identity is required")
	}
	log.Printf("RemoteLive MagicDNS name: %s", strings.SplitN(state.Self.DNSName, ".", 2)[0])
	owner := state.Self.UserID
	client, err := srv.LocalClient()
	if err != nil {
		log.Fatal(err)
	}
	handler := func(public string) http.HandlerFunc {
		return func(w http.ResponseWriter, r *http.Request) {
			if r.Method != "GET" || !strings.EqualFold(r.Host, strings.Split(public, "://")[1]) {
				http.Error(w, "Invalid request", 400)
				return
			}
			who, err := client.WhoIs(r.Context(), r.RemoteAddr)
			if err != nil || who.Node == nil || who.Node.User != owner || len(who.Node.Tags) > 0 {
				http.Error(w, "Only the owner's devices can play", 403)
				return
			}
			switch r.URL.Path {
			case "/route":
				w.Header().Set("Cache-Control", "no-store")
				w.Header().Set("Content-Type", "text/plain")
				status, err := client.Status(r.Context())
				if err != nil {
					http.Error(w, "Status unavailable", 503)
					return
				}
				route := "Tailscale"
				if peer := status.Peer[who.Node.Key]; peer != nil {
					switch {
					case peer.CurAddr != "":
						route = "Tailscale direct"
					case peer.PeerRelay != "":
						route = "Tailscale peer relay"
					case peer.Relay != "":
						route = "Tailscale DERP"
					}
				}
				log.Print(route)
				fmt.Fprint(w, route)
			default:
				serveGame(w, r, public, loadGames())

			}
		}
	}
	ln, err := srv.Listen("tcp", ":80")
	if err != nil {
		log.Fatal(err)
	}
	public := "http://" + state.TailscaleIPs[0].String()
	os.WriteFile(address, []byte(public), 0600)
	go func() {
		for {
			tls, err := srv.ListenTLS("tcp", ":443")
			if err != nil {
				time.Sleep(time.Minute)
				continue
			}
			domain := "https://" + strings.TrimSuffix(state.Self.DNSName, ".")
			os.WriteFile(address, []byte(domain), 0600)
			secure := &http.Server{Handler: handler(domain), ReadHeaderTimeout: 15 * time.Second}
			log.Print(secure.Serve(tls))
			return
		}
	}()
	server := &http.Server{Handler: handler(public), ReadHeaderTimeout: 15 * time.Second}
	log.Fatal(server.Serve(ln))
}

type game struct {
	Project string
	Port    int
	proxy   *httputil.ReverseProxy
}

func loadGames() map[string]game {
	file := os.Getenv("REMOTELIVE_CATALOG")
	if file == "" {
		file = filepath.Join(os.Getenv("LOCALAPPDATA"), "RemoteLive", "catalog.json")
	}
	data, err := os.ReadFile(file)
	var games map[string]game
	if err != nil || json.Unmarshal(data, &games) != nil {
		return nil
	}
	for id, g := range games {
		target, _ := url.Parse(fmt.Sprintf("http://127.0.0.1:%d", g.Port))
		g.proxy = &httputil.ReverseProxy{Rewrite: func(p *httputil.ProxyRequest) {
			p.SetURL(target)
			p.Out.URL.Path = "/live"
			p.Out.URL.RawPath = ""
			p.Out.Header.Set("Origin", target.String())
			p.Out.Header.Del("Cookie")
			p.Out.Header.Del("Authorization")
		}}
		games[id] = g
	}
	return games
}

var cardPattern = regexp.MustCompile(`(?s)<a href="/([a-z0-9-]+)">.*?</a>`)

// Called only after the Tailscale owner, Host and method checks.
func serveGame(w http.ResponseWriter, r *http.Request, public string, games map[string]game) {
	w.Header().Set("Cache-Control", "no-store")
	w.Header().Set("Content-Security-Policy", "frame-ancestors 'none'; base-uri 'none'")
	w.Header().Set("Referrer-Policy", "no-referrer")
	path := strings.TrimSuffix(r.URL.Path, "/")
	if path == "" {
		page, err := os.ReadFile("home.html")
		if err != nil {
			http.Error(w, "Menu unavailable", 503)
			return
		}
		menu := cardPattern.ReplaceAllStringFunc(string(page), func(card string) string {
			id := cardPattern.FindStringSubmatch(card)[1]
			if _, ok := games[id]; ok {
				return card
			}
			return ""
		})
		var extra strings.Builder
		for _, id := range slices.Sorted(maps.Keys(games)) {
			if strings.Contains(menu, `href="/`+id+`"`) {
				continue
			}
			fmt.Fprintf(&extra, `<a href="/%s"><svg viewBox="0 0 360 152" aria-hidden="true"><rect width="360" height="152" fill="#384ab9"/><use href="#sparkles"/><path d="M159 41v70l58-35Z" fill="#70f6cc"/></svg><h2>%s<span class="state" aria-live="polite">Controleren...</span></h2></a>`, html.EscapeString(id), html.EscapeString(games[id].Project))
		}
		w.Header().Set("Content-Type", "text/html; charset=utf-8")
		fmt.Fprint(w, strings.Replace(menu, "</nav>", extra.String()+"</nav>", 1))
		return
	}
	if path == "/status" {
		states := make(map[string]string)
		recent := make(map[string]int64)
		for id, g := range games {
			path := filepath.Join("..", "..", g.Project, "Library", "BobLive", "state.txt")
			states[id], recent[id] = sessionStatus(path)
		}
		w.Header().Set("Content-Type", "application/json")
		if r.URL.Query().Get("recent") == "1" {
			json.NewEncoder(w).Encode(map[string]any{"states": states, "recent": recent})
		} else {
			json.NewEncoder(w).Encode(states)
		}
		return
	}
	if path == "/live" {
		path = "/party/live"
	}
	id, action, _ := strings.Cut(strings.TrimPrefix(path, "/"), "/")
	g, ok := games[id]
	if !ok {
		http.NotFound(w, r)
		return
	}
	if action == "live" {
		if r.Header.Get("Origin") != public || !strings.EqualFold(r.Header.Get("Upgrade"), "websocket") {
			http.Error(w, "Forbidden", 403)
			return
		}
		g.proxy.ServeHTTP(w, r)
		return
	}
	if action != "" {
		http.NotFound(w, r)
		return
	}
	page, err := os.ReadFile("player.html")
	link, e := os.ReadFile(filepath.Join("..", "..", g.Project, "Library", "BobLive", "phone-link.txt"))
	_, key, ok := strings.Cut(string(link), "#")
	if err != nil || e != nil || !ok || !regexp.MustCompile("^[A-Za-z0-9_-]{43}$").MatchString(key) {
		w.Header().Set("Content-Type", "text/html; charset=utf-8")
		w.WriteHeader(503)
		fmt.Fprint(w, `<meta name="viewport" content="width=device-width"><p>Game niet beschikbaar. <a href="/">Terug naar RemoteLive</a></p>`)
		return
	}
	w.Header().Set("Content-Type", "text/html; charset=utf-8")
	fmt.Fprint(w, strings.NewReplacer("location.hash.slice(1)", fmt.Sprintf("%q", key), "location.search.includes('auto')", "true", "'/live'", "'/"+id+"/live'", "Party Bobs", html.EscapeString(g.Project)).Replace(string(page)))
}

// Read the state and timestamp from the same file, even during an atomic state change.
func sessionStatus(path string) (string, int64) {
	f, err := os.Open(path)
	if err != nil {
		return "offline", 0
	}
	defer f.Close()
	data, err := io.ReadAll(f)
	if err != nil {
		return "offline", 0
	}
	state := string(data)
	switch state {
	case "playing", "ready":
		if info, err := f.Stat(); err == nil {
			return state, info.ModTime().UnixMilli()
		}
	case "cold", "starting", "waiting", "stopping", "failed":
	default:
		return "offline", 0
	}
	return state, 0
}
