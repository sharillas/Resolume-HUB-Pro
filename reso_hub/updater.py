"""Verificador de atualizacoes via GitHub Releases.

Vai buscar a ultima release do repo, compara com a versao instalada e, se houver
nova, descarrega o .exe e abre-o (o atual fecha-se para reabrir na nova versao).
"""
import json
import urllib.request

from .version import REPO, __version__

API_LATEST = f"https://api.github.com/repos/{REPO}/releases/latest"
_UA = {"User-Agent": "Resolume-HUB-Pro", "Accept": "application/vnd.github+json"}


def parse_version(tag):
    t = (tag or "").strip().lstrip("vV")
    parts = []
    for p in t.split("."):
        digits = "".join(ch for ch in p if ch.isdigit())
        if digits == "" and not parts:
            continue
        parts.append(int(digits) if digits else 0)
    return tuple(parts) if parts else (0,)


def _norm(v):
    v = list(v)
    while len(v) < 3:
        v.append(0)
    return tuple(v[:3])


def is_newer(latest_tag, current):
    return _norm(parse_version(latest_tag)) > _norm(parse_version(current))


def pick_exe_asset(assets):
    for a in assets or []:
        name = a.get("name", "")
        if name.lower().endswith(".exe"):
            return name, a.get("browser_download_url")
    return None, None


def fetch_latest(timeout=8):
    """Devolve {tag, exe_name, exe_url, notes} ou None se falhar."""
    try:
        req = urllib.request.Request(API_LATEST, headers=_UA)
        with urllib.request.urlopen(req, timeout=timeout) as r:
            data = json.loads(r.read().decode("utf-8", "replace"))
    except Exception:
        return None
    name, url = pick_exe_asset(data.get("assets", []))
    return {"tag": data.get("tag_name") or "", "exe_name": name,
            "exe_url": url, "notes": data.get("body") or ""}


def check(current=None):
    """None se nao ha nova; senao o dict da release."""
    cur = current or __version__
    info = fetch_latest()
    if info and info.get("tag") and info.get("exe_url") and is_newer(info["tag"], cur):
        return info
    return None


def download(url, dest, timeout=60):
    """Descarrega o ficheiro para dest. Devolve dest."""
    req = urllib.request.Request(url, headers={"User-Agent": "Resolume-HUB-Pro"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        with open(dest, "wb") as f:
            while True:
                chunk = r.read(65536)
                if not chunk:
                    break
                f.write(chunk)
    return dest
