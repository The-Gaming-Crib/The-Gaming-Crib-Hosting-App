// The Gaming Crib Hosting desktop app: shows a small menu (game servers, web
// hosting, billing) and opens the choice in its own window using an installed
// Chromium-based browser.
package main

import (
	_ "embed"
	"fmt"
	gohtml "html"
	"net"
	"net/http"
	"os"
	"os/exec"
	"path/filepath"
	"runtime"
	"strings"
	"time"
)

//go:embed menu.html
var menuHTML string

//go:embed logo.png
var logoPNG []byte

var panels = map[string]string{
	"games":   "https://panel.thegamingcrib.net",
	"web":     "https://hestia.thegamingcrib.net",
	"billing": "https://host.thegamingcrib.net",
}

func candidates() []string {
	switch runtime.GOOS {
	case "windows":
		var out []string
		for _, app := range []string{`Microsoft\Edge\Application\msedge.exe`, `Google\Chrome\Application\chrome.exe`, `BraveSoftware\Brave-Browser\Application\brave.exe`} {
			for _, env := range []string{"ProgramFiles(x86)", "ProgramFiles", "LocalAppData"} {
				if root := os.Getenv(env); root != "" {
					out = append(out, filepath.Join(root, app))
				}
			}
		}
		return out
	case "darwin":
		var out []string
		home, _ := os.UserHomeDir()
		for _, name := range []string{"Google Chrome", "Microsoft Edge", "Brave Browser", "Chromium"} {
			for _, root := range []string{"/Applications", filepath.Join(home, "Applications")} {
				out = append(out, filepath.Join(root, name+".app", "Contents", "MacOS", name))
			}
		}
		return out
	default:
		return []string{"google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "microsoft-edge", "brave-browser"}
	}
}

func fallback(url string) *exec.Cmd {
	switch runtime.GOOS {
	case "windows":
		return exec.Command("rundll32", "url.dll,FileProtocolHandler", url)
	case "darwin":
		return exec.Command("open", url)
	default:
		return exec.Command("xdg-open", url)
	}
}

func open(url string) {
	for _, c := range candidates() {
		if path, err := exec.LookPath(c); err == nil {
			if exec.Command(path, "--app="+url).Start() == nil {
				return
			}
		}
	}
	if fallback(url).Start() != nil {
		os.Exit(1)
	}
}

func settingsFile() string {
	dir, err := os.UserConfigDir()
	if err != nil {
		return ""
	}
	return filepath.Join(dir, "TheGamingCribHosting", "panel.txt")
}

func nameFile() string {
	f := settingsFile()
	if f == "" {
		return ""
	}
	return filepath.Join(filepath.Dir(f), "name.txt")
}

const defaultName = "The Gaming Crib Hosting"

// appName is the chosen name, or the default when none was chosen.
func appName() string {
	if f := nameFile(); f != "" {
		if b, err := os.ReadFile(f); err == nil {
			if n := strings.TrimSpace(string(b)); n != "" {
				return n
			}
		}
	}
	return defaultName
}

func saveName(n string) {
	f := nameFile()
	if f == "" {
		return
	}
	n = strings.TrimSpace(n)
	if len(n) > 30 {
		n = n[:30]
	}
	os.MkdirAll(filepath.Dir(f), 0o755)
	os.WriteFile(f, []byte(n), 0o644)
}

func remembered() string {
	f := settingsFile()
	if f == "" {
		return ""
	}
	b, err := os.ReadFile(f)
	if err != nil {
		return ""
	}
	id := strings.TrimSpace(string(b))
	if _, ok := panels[id]; ok {
		return id
	}
	return ""
}

func remember(id string) {
	f := settingsFile()
	if f == "" {
		return
	}
	os.MkdirAll(filepath.Dir(f), 0o755)
	os.WriteFile(f, []byte(id), 0o644)
}

func menu() {
	ln, err := net.Listen("tcp", "127.0.0.1:0")
	if err != nil {
		open(panels["games"])
		return
	}
	last := time.Now()
	local := func(h http.HandlerFunc) http.HandlerFunc {
		return func(w http.ResponseWriter, r *http.Request) {
			if !strings.HasPrefix(r.Host, "127.0.0.1:") {
				http.Error(w, "forbidden", http.StatusForbidden)
				return
			}
			last = time.Now()
			h(w, r)
		}
	}
	page := func() string {
		out := menuHTML
		for id, u := range panels {
			out = strings.ReplaceAll(out, "{{"+id+"}}", u)
		}
		n := appName()
		raw := n
		if n == defaultName {
			raw = ""
		}
		out = strings.ReplaceAll(out, "{{name_raw}}", gohtml.EscapeString(raw))
		return strings.ReplaceAll(out, "{{name}}", gohtml.EscapeString(n))
	}
	mux := http.NewServeMux()
	mux.HandleFunc("/", local(func(w http.ResponseWriter, r *http.Request) {
		w.Header().Set("Content-Type", "text/html; charset=utf-8")
		fmt.Fprint(w, page())
	}))
	mux.HandleFunc("/logo.png", local(func(w http.ResponseWriter, r *http.Request) {
		w.Header().Set("Content-Type", "image/png")
		w.Write(logoPNG)
	}))
	mux.HandleFunc("/name", local(func(w http.ResponseWriter, r *http.Request) {
		saveName(r.URL.Query().Get("n"))
		w.WriteHeader(http.StatusNoContent)
	}))
	mux.HandleFunc("/remember", local(func(w http.ResponseWriter, r *http.Request) {
		if _, ok := panels[r.URL.Query().Get("p")]; ok {
			remember(r.URL.Query().Get("p"))
		}
		w.WriteHeader(http.StatusNoContent)
	}))
	go http.Serve(ln, mux)
	open("http://" + ln.Addr().String())
	// Stay up while the menu is in use, then exit once it has been idle.
	for time.Since(last) < 10*time.Minute {
		time.Sleep(5 * time.Second)
	}
}

func main() {
	showMenu := shiftHeld()
	choice := ""
	for _, a := range os.Args[1:] {
		switch {
		case a == "--menu":
			showMenu = true
		case strings.HasPrefix(a, "--panel="):
			choice = strings.TrimPrefix(a, "--panel=")
		}
	}
	if _, ok := panels[choice]; ok {
		open(panels[choice])
		return
	}
	if id := remembered(); id != "" && !showMenu {
		open(panels[id])
		return
	}
	menu()
}
