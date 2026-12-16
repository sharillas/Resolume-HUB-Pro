"""Agente de stats por HTTP + vista remota (monitorizar de outra maquina).

O servidor expoe GET /stats com JSON (CPU/RAM/GPU). Pensado para uma rede de
show isolada — nao tem autenticacao. Permite ver os stats de um servidor a
partir de outra maquina (ou browser), sem GUI pesada no proprio servidor.
"""
import json
import socket
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from . import sysinfo, gpu

DEFAULT_PORT = 8787


def build_stats_url(host, port):
    return f"http://{str(host).strip()}:{int(port)}/stats"


def parse_stats(text):
    try:
        d = json.loads(text)
        return d if isinstance(d, dict) else None
    except (ValueError, TypeError):
        return None


def fmt_stats(d):
    """Uma linha legivel com os stats (para log/caption)."""
    if not d:
        return "—"
    cpu = d.get("cpu", {})
    ram = d.get("ram", {})
    g = d.get("gpu", {})
    return (f"{d.get('host', '?')}  CPU {cpu.get('usage', '—')}%  "
            f"RAM {ram.get('usage', '—')}%  "
            f"GPU {g.get('name', '')} {g.get('usage', '—')}%")


def gather_stats():
    cpu = sysinfo.read_cpu()
    ram = sysinfo.read_ram()
    gfull = gpu.read_gpus_full()
    g = gfull[0] if gfull else {}
    usage = gpu.read_gpu_usage_counters()
    return {
        "host": socket.gethostname(),
        "cpu": {"usage": round(cpu.usage_pct), "temp": cpu.temp_c},
        "ram": {"usage": round(ram.usage_pct), "total_gib": ram.total_gib},
        "gpu": {
            "name": g.get("name", ""),
            "usage": g.get("usage") if g else gpu.pick_gpu_usage(usage),
            "mem": g.get("mem"),
            "temp": g.get("temp"),
        },
    }


class _Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path.rstrip("/") == "/stats":
            try:
                body = json.dumps(gather_stats()).encode("utf-8")
            except Exception:
                body = b"{}"
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        else:
            self.send_response(404)
            self.end_headers()

    def log_message(self, *args):
        pass


class StatsAgent:
    def __init__(self, port=DEFAULT_PORT):
        self.port = int(port)
        self._srv = None
        self._thread = None

    def start(self):
        if self._srv:
            return True
        try:
            self._srv = ThreadingHTTPServer(("0.0.0.0", self.port), _Handler)
        except OSError:
            self._srv = None
            return False
        self._thread = threading.Thread(target=self._srv.serve_forever, daemon=True)
        self._thread.start()
        return True

    def stop(self):
        if self._srv:
            try:
                self._srv.shutdown()
                self._srv.server_close()
            except Exception:
                pass
            self._srv = None

    def running(self):
        return self._srv is not None


def fetch_stats(host, port, timeout=3.0):
    """Le os stats de um servidor remoto. None se falhar."""
    import urllib.request
    try:
        with urllib.request.urlopen(build_stats_url(host, port), timeout=timeout) as r:
            return parse_stats(r.read().decode("utf-8", "replace"))
    except Exception:
        return None
