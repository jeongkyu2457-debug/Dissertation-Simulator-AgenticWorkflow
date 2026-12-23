"""Bass Tab Studio desktop host: serves the page on 127.0.0.1 and runs bass separation."""
import json
import os
import subprocess
import sys
import threading
import time
import urllib.request
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

APP_ID = "bass-tab-studio"
PORT = 47821
MAX_BYTES = 44100 * 4 * 60 * 15  # 15 minutes of 16-bit stereo
IDLE_SECONDS = 240  # hidden tabs only ping about once a minute
DATA = os.path.join(os.environ.get("LOCALAPPDATA") or os.path.expanduser("~"), "BassTabStudio")

lock = threading.Lock()
job = {"id": 0, "state": "idle", "progress": 0.0, "result": None, "error": ""}
separator = None
last_seen = time.monotonic()
quitting = threading.Event()


def log(message):
    try:
        os.makedirs(DATA, exist_ok=True)
        path = os.path.join(DATA, "log.txt")
        mode = "w" if os.path.exists(path) and os.path.getsize(path) > 1_000_000 else "a"
        with open(path, mode, encoding="utf-8") as f:
            f.write(f"{time.strftime('%Y-%m-%d %H:%M:%S')} {message}\n")
    except OSError:
        pass


def work(job_id, pcm):
    global separator
    import numpy as np
    from separator import Cancelled, Separator

    def stopped():
        return job["id"] != job_id

    def update(**values):
        with lock:
            if not stopped():
                job.update(values)

    try:
        if separator is None:
            separator = Separator(os.path.join(HERE, "models"))
        mix = np.frombuffer(pcm, "<i2").reshape(-1, 2).T.astype(np.float32) / 32768
        stem = separator.run(mix, lambda p: update(progress=p), stopped)
        update(state="done", progress=1.0, result=(np.clip(stem, -1, 1).T * 32767).astype("<i2").tobytes())
    except Cancelled:
        pass
    except Exception as e:  # reported to the page and the log
        log(f"separation failed: {e!r}")
        update(state="error", error="memory" if isinstance(e, MemoryError) else type(e).__name__)


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    timeout = 60

    def log_message(self, *args):
        pass

    def send(self, status, body=b"", kind="application/json"):
        if isinstance(body, dict):
            body = json.dumps(body).encode()
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def refuse(self, status):
        self.close_connection = True
        self.send(status)

    def allowed(self):
        """Only this page may talk to the server, not other sites open in the browser."""
        host = f"127.0.0.1:{self.server.server_port}"
        return self.headers.get("Host") == host and self.headers.get("Origin", f"http://{host}") == f"http://{host}"

    def do_GET(self):
        global last_seen
        if not self.allowed():
            return self.refuse(403)
        last_seen = time.monotonic()
        if self.path in ("/", "/index.html"):
            with open(os.path.join(HERE, "index.html"), "rb") as f:
                return self.send(200, f.read(), "text/html; charset=utf-8")
        if self.path == "/api/ping":
            return self.send(200, {"app": APP_ID, "separation": True})
        if self.path == "/api/job":
            with lock:
                return self.send(200, {k: job[k] for k in ("id", "state", "progress", "error")})
        if self.path == "/api/result":
            with lock:
                data, job["result"] = job["result"], None
            return self.send(200, data, "application/octet-stream") if data else self.send(404)
        self.send(404)

    def do_POST(self):
        if not self.allowed():
            return self.refuse(403)
        try:
            size = int(self.headers.get("Content-Length", ""))
        except ValueError:
            return self.refuse(411)
        if self.path == "/api/cancel" and size == 0:
            with lock:
                job.update(id=job["id"] + 1, state="idle", result=None)
            return self.send(200, {})
        if self.path == "/api/quit" and size == 0:
            self.send(200, {})
            return quitting.set()
        if self.path != "/api/separate":
            return self.refuse(404)
        if size > MAX_BYTES:
            return self.refuse(413)
        if size <= 0 or size % 4:
            return self.refuse(400)
        pcm = self.rfile.read(size)
        if len(pcm) != size:
            return self.refuse(400)
        with lock:
            job.update(id=job["id"] + 1, state="running", progress=0.0, result=None, error="")
            job_id = job["id"]
        threading.Thread(target=work, args=(job_id, pcm), daemon=True).start()
        self.send(200, {"id": job_id})


class Server(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = os.name != "nt"  # on Windows this would let two copies share the port


def call(port, path, data=None):
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    with opener.open(urllib.request.Request(f"http://127.0.0.1:{port}{path}", data=data), timeout=2) as r:
        return json.load(r)


def running_copy(port):
    try:
        return call(port, "/api/ping").get("app") == APP_ID
    except Exception:
        return False


def quit_running():
    """Used by the installer and uninstaller so that no program file is in use."""
    for port in range(PORT, PORT + 10):
        if running_copy(port):
            call(port, "/api/quit", b"")
            time.sleep(1.5)


def open_window(port):
    url = f"http://127.0.0.1:{port}/"
    if "--no-window" in sys.argv:
        return
    for base in ("ProgramFiles(x86)", "ProgramFiles", "LOCALAPPDATA"):
        edge = os.path.join(os.environ.get(base, ""), "Microsoft", "Edge", "Application", "msedge.exe")
        if os.path.isabs(edge) and os.path.exists(edge):
            subprocess.Popen([edge, f"--app={url}", "--window-size=1240,960"])
            return
    webbrowser.open(url)


def main():
    if "--quit" in sys.argv:
        return quit_running()
    server = None
    for port in range(PORT, PORT + 10):
        try:
            server = Server(("127.0.0.1", port), Handler)
            break
        except OSError:
            if running_copy(port):
                return open_window(port)
    if server is None:
        return log("no free port")
    log(f"started on port {server.server_port}")
    threading.Thread(target=server.serve_forever, daemon=True).start()
    open_window(server.server_port)
    while job["state"] == "running" or time.monotonic() - last_seen < IDLE_SECONDS:
        if quitting.wait(2):
            break


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        log(f"fatal: {e!r}")
        raise
