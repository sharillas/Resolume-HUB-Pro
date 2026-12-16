"""Helper para correr PowerShell e obter JSON estruturado.

Usa uma sessao de PowerShell PERSISTENTE (um processo reutilizado) para evitar
o arranque de um powershell.exe a cada leitura — o maior custo de performance.
Se a sessao falhar, recorre ao modo antigo (um processo por chamada).
"""
import atexit
import json
import queue
import subprocess
import threading
import time

CREATE_NO_WINDOW = 0x08000000
_SENTINEL = "__RHP_PS_END__"


def parse_ps_json(text):
    """Converte a saida de 'ConvertTo-Json' numa lista de dicts.

    Vazio -> []; objeto unico -> [obj]; lista -> lista; invalido -> ValueError.
    """
    s = (text or "").strip()
    if not s:
        return []
    data = json.loads(s)  # json.JSONDecodeError e subclasse de ValueError
    if isinstance(data, list):
        return data
    return [data]


def ps_quote(s):
    """Envolve em plicas e escapa plicas internas (dialeto PowerShell)."""
    return "'" + str(s).replace("'", "''") + "'"


class _PSSession:
    """Processo PowerShell reutilizado, com leitura por thread + sentinela."""

    def __init__(self):
        self._proc = None
        self._q = None
        self._lock = threading.Lock()

    def _start(self):
        try:
            self._proc = subprocess.Popen(
                ["powershell", "-NoProfile", "-NoLogo", "-NonInteractive", "-Command", "-"],
                stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                text=True, encoding="utf-8", errors="replace",
                creationflags=CREATE_NO_WINDOW, bufsize=1)
        except OSError:
            self._proc = None
            return False
        try:
            self._proc.stdin.write("$ErrorActionPreference='SilentlyContinue'\n")
            self._proc.stdin.flush()
        except (OSError, ValueError):
            self._kill()
            return False
        self._q = queue.Queue()
        t = threading.Thread(target=self._reader, args=(self._proc.stdout, self._q), daemon=True)
        t.start()
        return True

    @staticmethod
    def _reader(stdout, q):
        try:
            for line in stdout:
                q.put(line.rstrip("\r\n"))
        except Exception:
            pass
        q.put(None)

    def _kill(self):
        try:
            if self._proc:
                self._proc.kill()
        except Exception:
            pass
        self._proc = None
        self._q = None

    def run(self, full_script, timeout):
        with self._lock:
            if not (self._proc and self._proc.poll() is None):
                if not self._start():
                    raise RuntimeError("powershell indisponivel")
            try:
                self._proc.stdin.write(full_script + "\n")
                self._proc.stdin.write(f"Write-Output '{_SENTINEL}'\n")
                self._proc.stdin.flush()
            except (OSError, ValueError):
                self._kill()
                raise RuntimeError("falha a escrever no powershell")
            lines = []
            deadline = time.time() + timeout
            while True:
                remaining = deadline - time.time()
                if remaining <= 0:
                    self._kill()
                    raise RuntimeError("timeout do powershell")
                try:
                    line = self._q.get(timeout=remaining)
                except queue.Empty:
                    self._kill()
                    raise RuntimeError("timeout do powershell")
                if line is None:
                    self._kill()
                    raise RuntimeError("powershell terminou")
                if line == _SENTINEL:
                    break
                lines.append(line)
            return "\n".join(lines)

    def shutdown(self):
        with self._lock:
            try:
                if self._proc and self._proc.stdin:
                    self._proc.stdin.close()
            except Exception:
                pass
            self._kill()


_session = _PSSession()
atexit.register(_session.shutdown)


def _run_once(full, timeout):
    """Modo antigo: um processo por chamada (fallback)."""
    result = subprocess.run(
        ["powershell", "-NoProfile", "-Command", full],
        capture_output=True, text=True, shell=False,
        creationflags=CREATE_NO_WINDOW, timeout=timeout,
    )
    if result.returncode != 0:
        raise RuntimeError((result.stderr or "").strip())
    return result.stdout


def run_ps_json(script, timeout=30.0):
    """Corre o script escondido, acrescenta ConvertTo-Json e devolve a lista."""
    full = script + " | ConvertTo-Json -Depth 4 -Compress"
    try:
        out = _session.run(full, timeout)
    except Exception:
        out = _run_once(full, timeout)
    return parse_ps_json(out)


def shutdown_ps():
    _session.shutdown()
