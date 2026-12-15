"""Verificacao REST/OSC do Resolume e limpeza de cache."""
import json
import os
import shutil
import urllib.error
import urllib.request
from dataclasses import dataclass

from .actions import ActionResult


@dataclass
class RestStatus:
    online: bool
    version: str
    composition: str
    message: str


def _name_of(value):
    if isinstance(value, dict):
        return value.get("value", "") or ""
    if isinstance(value, str):
        return value
    return ""


def parse_rest_composition(json_obj):
    """Extrai o nome da composicao do JSON de /api/v1/composition."""
    name = _name_of((json_obj or {}).get("name"))
    return RestStatus(online=True, version="", composition=name, message="online")


def check_rest(host="127.0.0.1", port=8080, timeout=2.0):
    """Faz ping ao REST do Resolume; offline em qualquer falha/timeout."""
    base = f"http://{host}:{port}/api/v1"
    try:
        with urllib.request.urlopen(f"{base}/composition", timeout=timeout) as resp:
            data = json.loads(resp.read().decode("utf-8", "replace"))
    except Exception:
        return RestStatus(False, "", "", "REST offline")
    st = parse_rest_composition(data)
    try:
        with urllib.request.urlopen(f"{base}/product", timeout=timeout) as resp:
            pdata = json.loads(resp.read().decode("utf-8", "replace"))
        st.version = (str(pdata.get("name", "")) + " " + _name_of(pdata.get("version"))).strip()
    except Exception:
        pass
    return st


def osc_ports():
    """Portas OSC do Resolume. Defaults de fabrica quando nao detetadas."""
    return {"input": 7000, "output": 7001}


def clear_resolume_cache():
    """Limpa ficheiros de cache/preview do Resolume Arena no perfil do utilizador."""
    base = os.path.expanduser(r"~\AppData\Local\Resolume Arena")
    if not os.path.exists(base):
        return ActionResult(False, "Pasta de cache do Resolume Arena nao encontrada.")
    removed = 0
    for root, _dirs, files in os.walk(base):
        for f in files:
            low = f.lower()
            if "cache" in low or "preview" in low or "thumb" in low:
                try:
                    os.remove(os.path.join(root, f))
                    removed += 1
                except OSError:
                    pass
    return ActionResult(True, f"Cache do Resolume limpo ({removed} ficheiros removidos).")
