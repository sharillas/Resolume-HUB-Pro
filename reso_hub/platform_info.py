"""Leitura de BIOS/motherboard, discos e deteccao de iGPU + checklist por servidor."""
import json
import os
import re

from .ps import run_ps_json


def fmt_size_gb(size_bytes):
    if not size_bytes:
        return "—"
    try:
        return f"{round(int(size_bytes) / (1024 ** 3))} GB"
    except (TypeError, ValueError):
        return "—"


def cpu_has_igpu(name):
    """Heuristica: o CPU traz GPU integrada? (indicacao para a regra de ouro)."""
    n = (name or "").lower()
    if "intel" in n:
        if re.search(r"i[3579]-\d{3,5}f", n):   # sufixo F = sem iGPU
            return False
        if "xeon" in n:                           # maioria dos Xeon sem iGPU
            return False
        if re.search(r"i[3579]-\d{3,5}", n) or "celeron" in n or "pentium" in n:
            return True
        return False
    if "ryzen" in n or "amd" in n:
        if "radeon" in n or re.search(r"\b\d{3,4}ge?\b", n):  # APU "with Radeon" ou sufixo G/GE
            return True
        return False
    return False


def read_high_contrast():
    """True se o tema de alto contraste esta ligado (limita o Resolume a 30 FPS)."""
    try:
        import ctypes

        class _HC(ctypes.Structure):
            _fields_ = [("cbSize", ctypes.c_uint32),
                        ("dwFlags", ctypes.c_uint32),
                        ("lpszDefaultScheme", ctypes.c_void_p)]
        hc = _HC()
        hc.cbSize = ctypes.sizeof(_HC)
        if not ctypes.windll.user32.SystemParametersInfoW(0x0042, hc.cbSize, ctypes.byref(hc), 0):
            return None
        return bool(hc.dwFlags & 0x00000001)  # HCF_HIGHCONTRASTON
    except Exception:
        return None


def read_bios():
    """BIOS + motherboard via WMI."""
    try:
        b = run_ps_json("Get-CimInstance Win32_BIOS | Select-Object Manufacturer, SMBIOSBIOSVersion, "
                        "@{N='ReleaseDate';E={ if($_.ReleaseDate){$_.ReleaseDate.ToString('yyyy-MM-dd')} }}")
    except Exception:
        b = []
    try:
        bb = run_ps_json("Get-CimInstance Win32_BaseBoard | Select-Object Manufacturer, Product")
    except Exception:
        bb = []
    bios = b[0] if b else {}
    board = bb[0] if bb else {}
    return {
        "vendor": bios.get("Manufacturer", "") or "",
        "version": bios.get("SMBIOSBIOSVersion", "") or "",
        "date": bios.get("ReleaseDate", "") or "",
        "board_vendor": board.get("Manufacturer", "") or "",
        "board_product": board.get("Product", "") or "",
    }


def read_drives():
    """Discos fisicos: nome, tipo (SSD/HDD), barramento (NVMe/SATA), tamanho."""
    try:
        rows = run_ps_json("Get-PhysicalDisk | Select-Object FriendlyName, MediaType, BusType, Size")
    except Exception:
        rows = []
    out = []
    for r in rows:
        out.append({
            "name": r.get("FriendlyName") or "",
            "type": str(r.get("MediaType") or "").strip(),
            "bus": str(r.get("BusType") or "").strip(),
            "size": fmt_size_gb(r.get("Size")),
        })
    return out


def _config_dir():
    base = os.environ.get("LOCALAPPDATA") or os.path.expanduser("~")
    d = os.path.join(base, "ResolumeHubPro")
    os.makedirs(d, exist_ok=True)
    return d


def load_checklist(host):
    path = os.path.join(_config_dir(), f"bios_{host}.json")
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def save_checklist(host, data):
    path = os.path.join(_config_dir(), f"bios_{host}.json")
    try:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f)
        return True
    except OSError:
        return False


def read_volumes():
    """Volumes fixos (letra, label, tamanho, livre)."""
    try:
        rows = run_ps_json("Get-CimInstance Win32_LogicalDisk -Filter 'DriveType=3' | "
                           "Select-Object DeviceID, VolumeName, Size, FreeSpace")
    except Exception:
        rows = []
    out = []
    for r in rows:
        out.append({
            "letter": r.get("DeviceID") or "",
            "label": r.get("VolumeName") or "",
            "size": fmt_size_gb(r.get("Size")),
            "free": fmt_size_gb(r.get("FreeSpace")),
        })
    return out


def benchmark_drive(root, size_mb=256):
    """Teste simples de velocidade sequencial (escrita com fsync + leitura).

    A leitura e influenciada pela cache do SO; a escrita e real (fsync).
    """
    import time
    path = os.path.join(root if root.endswith(os.sep) else root + os.sep,
                        f"_reso_speedtest_{os.getpid()}.tmp")
    buf = b"\0" * (1024 * 1024)
    try:
        t0 = time.perf_counter()
        with open(path, "wb", buffering=0) as f:
            for _ in range(size_mb):
                f.write(buf)
            f.flush()
            os.fsync(f.fileno())
        wt = time.perf_counter() - t0
        total = 0
        t1 = time.perf_counter()
        with open(path, "rb", buffering=0) as f:
            while True:
                chunk = f.read(1024 * 1024)
                if not chunk:
                    break
                total += len(chunk)
        rt = time.perf_counter() - t1
        return {
            "ok": True,
            "write_mbs": round(size_mb / wt, 1) if wt > 0 else 0,
            "read_mbs": round((total / 1024 / 1024) / rt, 1) if rt > 0 else 0,
            "msg": "",
        }
    except OSError as e:
        return {"ok": False, "write_mbs": 0, "read_mbs": 0, "msg": str(e)}
    finally:
        try:
            os.remove(path)
        except OSError:
            pass
