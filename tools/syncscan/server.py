"""Loopback simulator UI. Has no vehicle, Bluetooth or CAN access."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import threading
from urllib.parse import urlsplit

from .integrity import unique_object
from .model import Simulator
from .package import ROOT


def create_server(port, model=None):
    model = model or Simulator(ROOT / "var/simulator/state.json")
    lock = threading.RLock()

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *_args):
            pass

        def reply(self, code, raw, content_type="application/json"):
            if not isinstance(raw, bytes):
                raw = json.dumps(raw, allow_nan=False).encode()
            self.send_response(code)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(raw)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Content-Security-Policy", "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'")
            self.end_headers()
            self.wfile.write(raw)

        def valid_host(self):
            return self.headers.get("Host") == f"127.0.0.1:{self.server.server_port}"

        def do_GET(self):
            if not self.valid_host():
                return self.reply(403, {"error": "Loopback host required"})
            path = urlsplit(self.path).path
            if path == "/api/state":
                with lock:
                    return self.reply(200, model.state())
            if path == "/api/knowledge":
                with lock:
                    return self.reply(200, model.knowledge.report())
            if path == "/api/recording":
                with lock:
                    return self.reply(200, {"schema_version": 1, "kind": "sanitized-simulation-events", "profile_id": model.profile_id, "events": model.trace})
            if path == "/api/report":
                with lock:
                    return self.reply(200, {"kind": "simulation-report", "state": model.state()})
            if path == "/brand.svg":
                return self.reply(200, (ROOT / "assets/syncscan-truck.svg").read_bytes(), "image/svg+xml")
            assets = {"/": ("index.html", "text/html; charset=utf-8"), "/app.js": ("app.js", "text/javascript"), "/style.css": ("style.css", "text/css")}
            if path not in assets:
                return self.reply(404, {"error": "Not found"})
            name, mime = assets[path]
            self.reply(200, (ROOT / "simulator/web" / name).read_bytes(), mime)

        def do_POST(self):
            origin = f"http://127.0.0.1:{self.server.server_port}"
            if (not self.valid_host() or self.headers.get("Origin") != origin
                    or self.headers.get("X-SyncScan") != "simulator"
                    or self.headers.get("Content-Type") != "application/json"):
                return self.reply(403, {"error": "Same-origin simulator request required"})
            try:
                size = int(self.headers.get("Content-Length", "0"))
                if not 1 <= size <= 262144:
                    raise ValueError("Request size outside limit")
                body = json.loads(self.rfile.read(size), object_pairs_hook=unique_object,
                                  parse_constant=lambda _: (_ for _ in ()).throw(ValueError("Nonfinite JSON")))
                if not isinstance(body, dict):
                    raise ValueError("Expected JSON object")
                with lock:
                    if self.path == "/api/scenario" and set(body) == {"name"}:
                        result = model.set_scenario(body["name"])
                    elif self.path == "/api/profile" and set(body) == {"id"}:
                        result = model.set_profile(body["id"])
                    elif self.path == "/api/step" and set(body) == {"count"}:
                        result = model.step(body["count"])
                    elif self.path == "/api/backup" and not body:
                        result = model.backup()
                    elif self.path == "/api/prepare" and set(body) == {"changes"}:
                        result = model.prepare(body["changes"])
                    elif self.path == "/api/commit" and set(body) == {"token", "authorized"}:
                        result = model.commit(body["token"], body["authorized"])
                    elif self.path == "/api/reconcile" and not body:
                        result = model.reconcile()
                    elif self.path == "/api/recording/reset" and not body:
                        result = model.reset_recording()
                    elif self.path == "/api/layouts" and set(body) == {"layouts"}:
                        result = model.save_layouts(body["layouts"])
                    elif self.path == "/api/replay" and set(body) == {"recording"}:
                        result = model.replay(body["recording"])
                    elif self.path == "/api/service" and set(body) == {"id", "authorized"}:
                        result = model.simulate_service(body["id"], body["authorized"])
                    elif self.path == "/api/undo" and set(body)=={"id"}:
                        result=model.undo(body['id'])
                    elif self.path == "/api/assurance/scenario" and set(body)=={"name"}:
                        result=model.assurance.scenario(body['name'])
                    elif self.path == "/api/assurance/execute" and set(body)=={"operation"}:
                        result=model.assurance.execute(body['operation'])
                    elif self.path == "/api/audio/hardware" and set(body)=={"bands"}:
                        model.application.audio_hardware(body['bands']);result=model.state()
                    elif self.path == "/api/audio/preset/save" and set(body)=={"name"}:
                        result=model.save_audio_preset(body['name'])
                    elif self.path == "/api/audio/preset/apply" and set(body)=={"name"}:
                        result=model.apply_audio_preset(body['name'])
                    elif self.path == "/api/audio/apply" and set(body)=={"frequencies","gains","q","preamp"}:
                        model.application.audio_apply(body['frequencies'],body['gains'],body['q'],body['preamp']);result=model.state()
                    elif self.path == "/api/warning" and set(body)=={"id","active"}:
                        model.application.warning(body['id'],body['active']);result=model.state()
                    elif self.path == "/api/warning/dismiss" and set(body)=={"id"}:
                        model.application.dismiss_warning(body['id']);result=model.state()
                    elif self.path == "/api/menu" and set(body) == {"name"}:
                        menus = model.application.snapshot()["menus"]
                        if body["name"] not in menus: raise ValueError("Unknown application menu")
                        model.application.navigate(menus.index(body["name"]))
                        result = model.state()
                    else:
                        raise ValueError("Unknown action or unexpected fields")
                    self.reply(200, result)
            except (ValueError, TypeError, KeyError) as exc:
                self.reply(400, {"error": str(exc)})

    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    server.daemon_threads = True
    return server


def serve(port, open_browser=False):
    server = create_server(port)
    print(f"SyncScan application simulator: http://127.0.0.1:{server.server_port}", flush=True)
    print("Synthetic vehicle data only. Ctrl-C stops the foreground server.", flush=True)
    if open_browser:
        import webbrowser
        webbrowser.open(f"http://127.0.0.1:{server.server_port}")
    try:
        server.serve_forever()
    finally:
        server.server_close()
