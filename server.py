# -*- coding: utf-8 -*-
"""MONKz FF Tools - personal site. One owner key (AUTH_TOKEN), player-info lookup, live glory-bot terminal."""
import codecs, fcntl, hashlib, hmac, json, os, pty, shutil, signal, struct, subprocess
import re, termios, threading, time, urllib.request, urllib.error
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs

from monkz_term import hub, rss_mb, T0

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.environ.get("BOT_SRC", os.path.join(HERE, "bot"))
WEB = os.path.join(HERE, "web")
DATA = os.environ.get("DATA_DIR", "/data")
PORT = int(os.environ.get("PORT", "8080"))
TOKEN = os.environ.get("AUTH_TOKEN", "")
INFO_API = os.environ.get("INFO_API", "https://m1nxvip.onrender.com/")
COLS = 80
SESSION = hmac.new(TOKEN.encode(), b"monkz-session", hashlib.sha256).hexdigest() if TOKEN else ""
FAILS = {}  # ip -> [count, first_ts]

PUBLIC = {
    "/style.css": ("style.css", "text/css; charset=utf-8"),
    "/bg.jpg": ("bg.jpg", "image/jpeg"), "/logo.jpg": ("logo.jpg", "image/jpeg"),
    "/favicon.ico": ("favicon.ico", "image/x-icon"), "/favicon.png": ("favicon.png", "image/png"),
    "/icon-192.png": ("icon-192.png", "image/png"), "/icon-512.png": ("icon-512.png", "image/png"),
}
PAGES = {"/home": "home.html", "/info": "info.html", "/glory": "glory.html"}


def prepare_dir():
    try:
        os.makedirs(DATA, exist_ok=True)
        probe = os.path.join(DATA, ".w"); open(probe, "w").close(); os.remove(probe)
        run = os.path.join(DATA, "bot")
    except Exception:
        run = os.path.join(HERE, "run")
    os.makedirs(run, exist_ok=True)
    for name in os.listdir(SRC):
        s, d = os.path.join(SRC, name), os.path.join(run, name)
        if os.path.isdir(s):
            shutil.copytree(s, d, dirs_exist_ok=True)
        elif not (name.endswith(".json") and os.path.exists(d)):
            shutil.copy2(s, d)
    return run


RUN_DIR = None


class Bot:
    def __init__(self):
        self.lock = threading.Lock(); self.proc = None; self.master = None; self.started_at = 0.0

    def mem_mb(self):
        try:
            with open('/proc/%d/status' % self.proc.pid) as f:
                for ln in f:
                    if ln.startswith('VmRSS:'): return int(ln.split()[1]) // 1024
        except Exception: pass
        return 0

    def alive(self):
        return self.proc is not None and self.proc.poll() is None

    def _winsize(self, cols):
        if self.master is not None:
            try: fcntl.ioctl(self.master, termios.TIOCSWINSZ, struct.pack("HHHH", 50, cols, 0, 0))
            except Exception: pass

    def start(self):
        with self.lock:
            if self.alive(): return
            master, slave = pty.openpty(); self.master = master; self._winsize(COLS)
            env = dict(os.environ, TERM="xterm-256color", COLUMNS=str(COLS), PYTHONUNBUFFERED="1", PYTHONIOENCODING="utf-8")
            for k in ("PORT", "AUTH_TOKEN"): env.pop(k, None)
            self.proc = subprocess.Popen(["python", "-u", "main.py"], cwd=RUN_DIR, env=env,
                                         stdin=slave, stdout=slave, stderr=slave, close_fds=True, preexec_fn=os.setsid)
            os.close(slave); self.started_at = time.time()
            threading.Thread(target=self._pump, args=(master, self.proc), daemon=True).start()

    def _pump(self, master, proc):
        dec = codecs.getincrementaldecoder("utf-8")("replace")
        while True:
            try: data = os.read(master, 65536)
            except OSError: break
            if not data: break
            hub.write(dec.decode(data))
        proc.wait()
        hub.write("\r\n\x1b[93m[ bot stopped - press RESTART to run it again ]\x1b[0m\r\n")
        try: os.close(master)
        except OSError: pass

    def stop(self):
        with self.lock:
            if self.alive():
                try: os.killpg(self.proc.pid, signal.SIGTERM); self.proc.wait(timeout=4)
                except Exception:
                    try: os.killpg(self.proc.pid, signal.SIGKILL)
                    except Exception: pass

    def restart(self):
        self.stop(); time.sleep(0.4); hub.write("\x1b[2J\x1b[H"); self.start()

    def send(self, line):
        if self.alive():
            try: os.write(self.master, (line + "\n").encode("utf-8"))
            except OSError: pass


bot = Bot()


ANSI = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")


def clean_tail(n_lines=16):
    end, data, _ = hub.read_from(max(0, hub.end - 8000))
    text = ANSI.sub("", data).replace("\r\n", "\n")
    lines = []
    for ln in text.split("\n"):
        ln = ln.split("\r")[-1].rstrip()
        if ln.strip():
            lines.append(ln[:140])
    return lines[-n_lines:]


def wait_for(marker, pos, timeout=90):
    t0 = time.time()
    while time.time() - t0 < timeout:
        _, data, _ = hub.read_from(pos)
        if marker in ANSI.sub("", data):
            return True
        time.sleep(0.25)
    return False


WIZ = threading.Lock()


def run_wizard(mode, region, guild):
    """Answer the bot's own start menu with the chosen buttons."""
    if not WIZ.acquire(blocking=False):
        return
    try:
        _wizard(mode, region, guild)
    finally:
        WIZ.release()


def _wizard(mode, region, guild):
    bot.restart()
    pos = hub.end
    if not wait_for("Select option", pos): return
    pos = hub.end
    bot.send({"4": "1", "8": "2", "existing": "3"}[mode])
    if mode == "existing": return
    if not wait_for("Choose Server", pos): return
    pos = hub.end
    bot.send("1" if region == "BD" else "2")
    if not wait_for("(0 to skip)", pos): return
    bot.send(guild or "0")


INFO_CACHE = {}


def fetch_info(uid):
    hit = INFO_CACHE.get(uid)
    if hit and time.time() - hit[0] < 60:
        return 200, hit[1]
    code, data = _fetch_info(uid)
    if code == 200:
        if len(INFO_CACHE) > 200: INFO_CACHE.clear()
        INFO_CACHE[uid] = (time.time(), data)
    return code, data


def _fetch_info(uid):
    req = urllib.request.Request(INFO_API + "?uid=" + uid, headers={"User-Agent": "Mozilla/5.0 MONKz"})
    try:
        with urllib.request.urlopen(req, timeout=40) as r:
            j = json.loads(r.read().decode("utf-8", "replace"))
    except urllib.error.HTTPError as e:
        return 502, {"error": "Info API error %s" % e.code}
    except Exception:
        return 504, {"error": "Info API not reachable, try again"}
    if not isinstance(j, dict) or j.get("status") != "success":
        return 404, {"error": "Player not found"}
    keep = ("status", "uid", "nickname", "level", "exp", "likes", "bio", "br_rank", "cs_rank",
            "detected_region", "account_created", "last_login", "guild", "pet")
    return 200, {k: j.get(k) for k in keep}


class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass

    def _send(self, code, ctype, body, extra=()):
        self.send_response(code)
        self.send_header("Content-Type", ctype); self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store" if "html" in ctype or "json" in ctype else "public, max-age=300")
        for k, v in extra: self.send_header(k, v)
        self.end_headers(); self.wfile.write(body)

    def _redirect(self, to):
        self.send_response(302); self.send_header("Location", to); self.send_header("Content-Length", "0"); self.end_headers()

    def _file(self, d, name, ctype):
        with open(os.path.join(d, name), "rb") as f: self._send(200, ctype, f.read())

    def _authed(self):
        for part in (self.headers.get("Cookie") or "").split(";"):
            k, _, v = part.strip().partition("=")
            if k == "ms" and SESSION and hmac.compare_digest(v, SESSION): return True
        return False

    def do_GET(self):
        u = urlparse(self.path); q = parse_qs(u.query); p = u.path
        if p in PUBLIC: return self._file(WEB, *PUBLIC[p])
        if p in ("/font.ttf", "/font-bold.ttf"): return self._file(os.path.join(SRC, "ui"), p[1:], "font/ttf")
        if p == "/health": return self._send(200, "text/plain", b"ok")
        if p == "/manifest.webmanifest":
            return self._send(200, "application/manifest+json", json.dumps({
                "name": "MONKz GLORY", "short_name": "MONKz", "start_url": "/home", "display": "standalone",
                "background_color": "#070718", "theme_color": "#070718",
                "icons": [{"src": "/icon-192.png", "sizes": "192x192", "type": "image/png"},
                          {"src": "/icon-512.png", "sizes": "384x384", "type": "image/png"}]}).encode())
        if p == "/":
            return self._redirect("/home") if self._authed() else self._file(WEB, "login.html", "text/html; charset=utf-8")
        if not self._authed():
            return self._redirect("/") if p in PAGES or p == "/terminal" else self._send(403, "text/plain", b"")
        if p in PAGES: return self._file(WEB, PAGES[p], "text/html; charset=utf-8")
        if p == "/terminal":
            bot.start()
            return self._file(os.path.join(SRC, "ui"), "terminal.html", "text/html; charset=utf-8")
        if p == "/api/glory/status":
            return self._send(200, "application/json", json.dumps(
                {"alive": bot.alive(), "up": int(time.time() - bot.started_at) if bot.alive() else 0,
                 "mem": bot.mem_mb() if bot.alive() else 0, "busy": WIZ.locked(), "log": clean_tail()}).encode())
        if p == "/api/info":
            uid = (q.get("uid", [""])[0]).strip()
            if not re.fullmatch(r"[0-9]{5,12}", uid):
                return self._send(400, "application/json", b'{"error":"Invalid UID"}')
            code, data = fetch_info(uid)
            return self._send(code, "application/json", json.dumps(data).encode())
        if p == "/out":
            try: pos = int(q.get("pos", ["0"])[0])
            except ValueError: pos = 0
            end, data, reset = hub.read_from(pos)
            return self._send(200, "application/json", json.dumps(
                {"pos": end, "data": data, "reset": reset, "up": int(time.time() - T0), "mem": rss_mb()}).encode())
        self._send(404, "text/plain", b"not found")

    def do_POST(self):
        global COLS
        u = urlparse(self.path); p = u.path
        n = int(self.headers.get("Content-Length", "0") or 0)
        try: data = json.loads(self.rfile.read(min(n, 65536)).decode("utf-8") or "{}")
        except Exception: data = {}
        if p == "/login":
            ip = (self.headers.get("X-Forwarded-For") or self.client_address[0]).split(",")[-1].strip()
            now = time.time()
            for k in [k for k, v in FAILS.items() if now - v[1] > 60]: FAILS.pop(k, None)
            c, t0 = FAILS.get(ip, [0, time.time()])
            if time.time() - t0 > 60: c, t0 = 0, time.time()
            if c >= 8: return self._send(429, "application/json", b"{}")
            key = str(data.get("key", ""))
            if TOKEN and hmac.compare_digest(key.encode(), TOKEN.encode()):
                FAILS.pop(ip, None)
                sec = "; Secure" if self.headers.get("X-Forwarded-Proto") == "https" else ""
                return self._send(200, "application/json", b"{}", [("Set-Cookie",
                    "ms=%s; Path=/; Max-Age=2592000; HttpOnly; SameSite=Lax%s" % (SESSION, sec))])
            FAILS[ip] = [c + 1, t0]
            return self._send(401, "application/json", b"{}")
        if p == "/logout":
            return self._send(200, "application/json", b"{}", [("Set-Cookie", "ms=; Path=/; Max-Age=0")])
        if not self._authed(): return self._send(403, "text/plain", b"")
        if p == "/in":
            line = str(data.get("line", ""))
            bot.send(line) if bot.alive() else bot.restart()
        elif p == "/size":
            try: COLS = max(20, min(200, int(data.get("cols", 80)))); bot._winsize(COLS)
            except Exception: pass
        elif p == "/api/glory/start":
            mode, region = str(data.get("mode", "")), str(data.get("region", ""))
            guild = str(data.get("guild", "")).strip()
            if mode not in ("4", "8", "existing") or region not in ("BD", "IND") or (guild and not re.fullmatch(r"[0-9]{1,12}", guild)):
                return self._send(400, "application/json", b'{"error":"Invalid options"}')
            threading.Thread(target=run_wizard, args=(mode, region, guild), daemon=True).start()
        elif p == "/ctl":
            a = data.get("a")
            if a == "restart": threading.Thread(target=bot.restart, daemon=True).start()
            elif a == "stop": threading.Thread(target=bot.stop, daemon=True).start()
        self._send(200, "application/json", b"{}")


def main():
    global RUN_DIR
    if not TOKEN or len(TOKEN) < 8:
        raise SystemExit("Set a variable AUTH_TOKEN (min 8 characters) in Railway -> Variables.")
    RUN_DIR = prepare_dir()
    srv = ThreadingHTTPServer(("0.0.0.0", PORT), H); srv.daemon_threads = True
    print("site on", PORT, "data dir", RUN_DIR, flush=True)
    srv.serve_forever()


if __name__ == "__main__":
    main()
