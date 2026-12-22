"""Sirve app/ por HTTPS en la red local, guarda los exámenes en resultados/ y abre el monitor
en http://localhost:8080 (solo desde esta computadora). Uso: python3 server.py [ip] [puerto]
Sin argumentos detecta la IP de la red local. El certificado se crea solo (requiere openssl)."""
import hashlib, json, os, re, socket, ssl, subprocess, sys, threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import visor

ROOT = Path(__file__).resolve().parent
DATA = visor.DATA
OUT = DATA / "resultados"
MAX = 20 * 1024 * 1024
LOCK = visor.LOCK
(OUT / "en_vivo").mkdir(parents=True, exist_ok=True)

class Handler(SimpleHTTPRequestHandler):
    timeout = 30
    protocol_version = "HTTP/1.1"  # una sola conexión TLS para todo el examen
    disable_nagle_algorithm = True

    def log_request(self, code="-", size="-"):
        if not self.path.startswith(("/live", "/config")) or code != 200: super().log_request(code, size)

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def do_GET(self):
        if self.path.startswith("/config?v="):
            v = self.path[len("/config?v="):]
            return self.reply(visor.config_for_headset(int(v) if v.isdigit() else 0))
        super().do_GET()

    def do_POST(self):
        origin = self.headers.get("Origin")
        if self.path not in ("/results", "/live") or (origin and origin != f"https://{self.headers.get('Host')}"):
            return self.send_error(404)
        try:
            n = int(self.headers.get("Content-Length", 0))
            if not 0 < n <= MAX: return self.send_error(413)
            records = json.loads(self.rfile.read(n))
            if self.path == "/live": return self.live(records)
            assert isinstance(records, list)
            for r in records:
                key = f"{r['startedAt']}|{r['eye']}|{r.get('person')}"
                stamp = re.sub(r"[^0-9T-]", "-", str(r["startedAt"]))[:19]
                eye = "R" if r["eye"] == "R" else "L"
                f = OUT / f"{stamp}_{eye}_{hashlib.sha256(key.encode()).hexdigest()[:8]}.json"
                if not f.exists():
                    f.write_text(json.dumps(r, ensure_ascii=False, indent=1))
                    print("NUEVO EXAMEN", f.name, flush=True)
        except (ValueError, KeyError, TypeError, AssertionError):
            return self.send_error(400)
        self.reply({"total": len(records)})

    def live(self, d):
        """Una línea por estímulo en resultados/en_vivo/. Si una fila se repite (reenvío o anulación), vale la última con ese "i"."""
        stamp = re.sub(r"[^0-9T-]", "-", str(d["session"]))[:23]
        head = {k: d.get(k) for k in ("session", "person", "pattern", "strategy")}
        lines = [json.dumps({**head, **r}, ensure_ascii=False) for r in d["rows"]]
        path = OUT / "en_vivo" / f"{stamp}.jsonl"
        with LOCK:
            commands = visor.update(head, d, path)
            if lines:
                with open(path, "a") as f: f.write("".join(x + "\n" for x in lines))
        self.reply({"ok": len(lines), "commands": commands})

    def reply(self, obj):
        body = json.dumps(obj).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

class Server(ThreadingHTTPServer):
    daemon_threads = True
    def finish_request(self, request, client):  # el handshake TLS ocurre en el hilo de cada cliente
        request.settimeout(30)
        try: tls = ctx.wrap_socket(request, server_side=True)
        except (ssl.SSLError, OSError): return
        try: self.RequestHandlerClass(tls, client, self)
        finally: tls.close()

def local_ip():
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:  # no envía nada: solo pregunta qué interfaz se usaría
        s.connect(("192.0.2.1", 9))
        return s.getsockname()[0]

def ensure_cert(ip):
    """Certificado propio para esta IP. Se rehace si cambió la IP o vence en menos de un día."""
    d = DATA / "certs"; cert, key = d / "cert.pem", d / "key.pem"
    if cert.exists() and key.exists():
        r = subprocess.run(["openssl", "x509", "-in", cert, "-noout", "-checkend", "86400", "-ext", "subjectAltName"], capture_output=True, text=True)
        if r.returncode == 0 and f"Address:{ip}" in r.stdout.split(): return
    d.mkdir(mode=0o700, exist_ok=True)
    subprocess.run(["openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-days", "365", "-subj", "/CN=campo-visual-local",
                    "-addext", f"subjectAltName=IP:{ip}", "-keyout", key, "-out", cert], check=True, capture_output=True)
    key.chmod(0o600)

ip = sys.argv[1] if len(sys.argv) > 1 else os.environ.get("VF_IP") or local_ip()
port = int(sys.argv[2] if len(sys.argv) > 2 else os.environ.get("VF_PORT", 8443))
ensure_cert(ip)
ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
ctx.load_cert_chain(DATA / "certs/cert.pem", DATA / "certs/key.pem")
print(f"Visor:   https://{ip}:{port}\nMonitor: http://localhost:{visor.PORT}", flush=True)
threading.Thread(target=visor.serve, daemon=True).start()
Server((os.environ.get("VF_BIND", ip), port), partial(Handler, directory=str(ROOT / "app"))).serve_forever()
