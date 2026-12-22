"""Monitor en vivo y resultados, solo desde esta Mac: http://localhost:8080. Lo arranca server.py."""
import json, os, re, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA = Path(os.environ.get("VF_DATA", ROOT))   # resultados, certificado y examen cargado
PORT = int(os.environ.get("VF_MONITOR_PORT", 8080))
HOSTS = (f"localhost:{PORT}", f"127.0.0.1:{PORT}")
LOCK = threading.Lock()
LIVE = {}      # el examen más reciente: datos, última foto, estímulos y órdenes
NEXT_ID = int(time.time() * 1000)
CONFIG_FILE = DATA / "config.json"
CONFIG = json.loads(CONFIG_FILE.read_text()) if CONFIG_FILE.exists() else {}   # examen cargado desde la Mac
HEADSET = {}   # última consulta del visor: versión que tiene cargada y cuándo
OPTIONS = {"eyes": ("R", "L", "R,L", "L,R"), "pattern": ("24-2", "30-2", "10-2"), "strategy": ("screen", "fast", "standard"), "size": ("III", "V"), "lang": ("es", "en")}
TOGGLES = ("practice", "fixLarge", "audio")

def clean(v):
    """Los datos llegan por la red local: saca de los textos lo que el tablero podría interpretar como HTML."""
    if isinstance(v, str): return re.sub(r"<(?=[A-Za-z/!?])", "‹", v).replace('"', "”")
    if isinstance(v, list): return [clean(x) for x in v]
    if isinstance(v, dict): return {k: clean(x) for k, x in v.items()}
    return v

def config_for_headset(version):
    with LOCK:
        HEADSET.update(v=version, at=time.time())
        return dict(CONFIG)

def set_config(d):
    c = {"v": int(time.time() * 1000), "person": " ".join(str(d["person"]).split())[:40]}
    if not c["person"]: raise ValueError
    for k, allowed in OPTIONS.items():
        if d[k] not in allowed: raise ValueError
        c[k] = d[k]
    for k in TOGGLES: c[k] = bool(d[k])
    with LOCK:
        CONFIG.clear(); CONFIG.update(c)
        CONFIG_FILE.write_text(json.dumps(c, ensure_ascii=False))
    return c

def update(head, d, path):
    """Con LOCK tomado: incorpora lo que mandó el visor y devuelve las órdenes sin confirmar."""
    if LIVE.get("session") != head["session"]:
        if head["session"] < LIVE.get("session", ""): return []  # aviso atrasado de un examen anterior
        rows = {}
        if path.exists():  # el servidor se reinició en medio del examen
            for line in path.read_text().splitlines():
                r = json.loads(line); rows[r["i"]] = r
        LIVE.clear(); LIVE.update(head, rows=rows, commands=[], snap=None)
    for r in d["rows"]: LIVE["rows"][r["i"]] = r
    for a in d.get("acks", []):
        for c in LIVE["commands"]:
            if c["id"] == a["id"]: c["result"] = str(a["result"])
    LIVE["snap"], LIVE["at"] = d.get("snap"), time.time()
    return [c for c in LIVE["commands"] if c["result"] is None]

class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    disable_nagle_algorithm = True

    def local(self):
        origin = self.headers.get("Origin")
        return self.headers.get("Host") in HOSTS and (not origin or origin in [f"http://{h}" for h in HOSTS])

    def do_GET(self):
        if not self.local(): return self.send_error(403)
        if self.path == "/":
            html = (ROOT / "app/index.html").read_text().replace('<script src="inicio.js"></script>', "").replace('<script src="sync.js"></script>', (ROOT / "monitor.html").read_text())
            return self.out(html, "text/html")
        if self.path in ("/exam.js", "/xr.js"):
            return self.out((ROOT / "app" / self.path[1:]).read_text(), "text/javascript")
        if self.path == "/live":
            with LOCK:
                d = dict(LIVE)
                if d:
                    d["rows"] = [LIVE["rows"][k] for k in sorted(LIVE["rows"])]
                    d["age"] = time.time() - d.pop("at")
                d["config"] = CONFIG
                d["headset"] = {"v": HEADSET["v"], "age": time.time() - HEADSET["at"]} if HEADSET else None
                text = json.dumps(clean(d))
            return self.out(text, "application/json")
        if self.path == "/history":
            recs = []
            for f in sorted((DATA / "resultados").glob("*.json")):
                try: recs.append(clean(json.loads(f.read_text())))
                except ValueError: pass  # archivo a medio escribir: entra en la próxima vuelta
            return self.out(json.dumps(recs), "application/json")
        self.send_error(404)

    def do_POST(self):
        global NEXT_ID
        if not self.local() or self.path not in ("/command", "/config"): return self.send_error(403)
        try:
            d = json.loads(self.rfile.read(min(int(self.headers.get("Content-Length", 0)), 4096)))
            if self.path == "/config": return self.out(json.dumps(set_config(d)), "application/json")
            cmd = {"kind": d["kind"], "result": None}
            if d["kind"] == "annul": cmd.update(stage=int(d["stage"]), trial=int(d["trial"]))
            elif d["kind"] not in ("pause", "resume"): raise ValueError
        except (ValueError, KeyError, TypeError): return self.send_error(400)
        with LOCK:
            if LIVE.get("session") != d.get("session"): return self.send_error(409)
            NEXT_ID += 1; cmd["id"] = NEXT_ID
            LIVE["commands"].append(cmd)
        self.out(json.dumps(cmd), "application/json")

    def out(self, text, kind):
        body = text.encode()
        self.send_response(200)
        self.send_header("Content-Type", kind + "; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *a): pass

def serve():
    # En Docker escucha en todo el contenedor; compose.yaml lo publica solo en 127.0.0.1 de la computadora.
    ThreadingHTTPServer((os.environ.get("VF_MONITOR_BIND", "127.0.0.1"), PORT), Handler).serve_forever()
