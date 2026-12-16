"""Leitores de GPU (nvidia-smi) e de monitores (user32)."""
import ctypes
import os
import subprocess
from dataclasses import dataclass

from .ps import CREATE_NO_WINDOW, run_ps_json

_NA = {"[n/a]", "[not supported]", "n/a", ""}


@dataclass
class GpuInfo:
    name: str
    driver: str
    temp_c: "int | None"
    util_pct: "int | None"
    pstate: str


@dataclass
class DisplayInfo:
    device: str
    gpu: str
    active: bool
    primary: bool
    width: int
    height: int
    hz: int
    monitor: str


def _to_int(v):
    if v.strip().lower() in _NA:
        return None
    try:
        return int(v.strip())
    except ValueError:
        return None


def parse_nvidia_smi_csv(text):
    """Interpreta a saida de nvidia-smi --format=csv,noheader,nounits."""
    out = []
    for line in (text or "").splitlines():
        line = line.strip()
        if not line:
            continue
        parts = [p.strip() for p in line.split(",")]
        if len(parts) < 5:
            continue
        out.append(GpuInfo(parts[0], parts[1], _to_int(parts[2]), _to_int(parts[3]), parts[4]))
    return out


def find_nvidia_smi():
    sysroot = os.environ.get("SystemRoot", r"C:\Windows")
    pf = os.environ.get("ProgramFiles", r"C:\Program Files")
    pf64 = os.environ.get("ProgramW6432", pf)
    for c in (
        os.path.join(sysroot, "System32", "nvidia-smi.exe"),
        os.path.join(pf, "NVIDIA Corporation", "NVSMI", "nvidia-smi.exe"),
        os.path.join(pf64, "NVIDIA Corporation", "NVSMI", "nvidia-smi.exe"),
    ):
        if os.path.exists(c):
            return c
    return None


def read_gpus():
    smi = find_nvidia_smi()
    if not smi:
        return []
    try:
        result = subprocess.run(
            [smi, "--query-gpu=name,driver_version,temperature.gpu,utilization.gpu,pstate",
             "--format=csv,noheader,nounits"],
            capture_output=True, text=True, creationflags=CREATE_NO_WINDOW, timeout=15,
        )
    except (OSError, subprocess.TimeoutExpired):
        return []
    if result.returncode != 0:
        return []
    return parse_nvidia_smi_csv(result.stdout)


_INTEGRATED_HINTS = ("intel", "uhd graphics", "hd graphics", "iris", "microsoft basic",
                     "vega graphics", "radeon(tm) graphics", "amd radeon(tm) graphics",
                     "radeon graphics")
_DISCRETE_HINTS = ("rtx", "gtx", "quadro", "geforce", "radeon pro", "firepro",
                   "w6800", "w6600", "w7", "arc a", "radeon rx", " rx ")


def is_integrated(name):
    """Heuristica: True para GPU integrada (iGPU no CPU/motherboard)."""
    n = (name or "").lower()
    if any(h in n for h in _DISCRETE_HINTS):
        return False
    return any(h in n for h in _INTEGRATED_HINTS)


def pick_best_gpu(gpus):
    """Escolhe a GPU de maior capacidade (prefere dedicada, depois VRAM)."""
    if not gpus:
        return None
    discrete = [g for g in gpus if not g.get("integrated")]
    pool = discrete or gpus
    return max(pool, key=lambda g: g.get("vram_mb") or 0)


def recommend_driver(name):
    """Driver recomendado pela comunidade para a placa detetada."""
    n = (name or "").lower()
    if any(h in n for h in ("nvidia", "geforce", "rtx", "gtx", "quadro")):
        if "rtx a" in n or "quadro" in n or "a4000" in n or "a5000" in n or "a6000" in n:
            return "NVIDIA RTX Enterprise/Production Branch (ODE) — ramo mais estavel p/ workstation"
        return "NVIDIA Studio Driver — recomendado pela Team Resolume pela estabilidade"
    if any(h in n for h in ("radeon pro", "firepro", "w6800", "w6600", "w7")):
        return "AMD Software: PRO Edition (Radeon PRO for Enterprise) — maxima estabilidade"
    if "radeon" in n or " rx " in n:
        return "AMD Adrenalin (WHQL Recommended)"
    if "intel" in n:
        return "Driver Intel Graphics mais recente (para a GUI/integrada)"
    return "Driver mais recente do fabricante"


def display_adapter_status(displays):
    """Para cada display ativo: nome, adaptador e se esta na iGPU (regra de ouro)."""
    out = []
    for d in displays:
        if not getattr(d, "active", False):
            continue
        name = getattr(d, "monitor", "") or getattr(d, "device", "")
        adapter = getattr(d, "gpu", "") or ""
        out.append({"name": name, "adapter": adapter,
                    "on_integrated": is_integrated(adapter)})
    return out


def read_all_gpus():
    """Enumera todas as GPUs (dedicadas + integradas) com VRAM e driver (WMI)."""
    try:
        rows = run_ps_json("Get-CimInstance Win32_VideoController | "
                           "Select-Object Name, DriverVersion, AdapterRAM, AdapterCompatibility")
    except Exception:
        rows = []
    # VRAM real das NVIDIA (AdapterRAM do WMI satura em ~4 GB)
    nv_vram = {}
    smi = find_nvidia_smi()
    if smi:
        try:
            r = subprocess.run([smi, "--query-gpu=name,memory.total",
                                "--format=csv,noheader,nounits"],
                               capture_output=True, text=True,
                               creationflags=CREATE_NO_WINDOW, timeout=15)
            if r.returncode == 0:
                for line in r.stdout.splitlines():
                    parts = [p.strip() for p in line.split(",")]
                    if len(parts) >= 2 and parts[1].isdigit():
                        nv_vram[parts[0].lower()] = int(parts[1])
        except (OSError, subprocess.TimeoutExpired):
            pass
    out = []
    for r in rows:
        name = r.get("Name") or ""
        ram = r.get("AdapterRAM")
        vram = int(ram) // (1024 * 1024) if isinstance(ram, (int, float)) and ram and ram > 0 else None
        for k, v in nv_vram.items():
            if k in name.lower() or name.lower() in k:
                vram = v
                break
        out.append({"name": name, "driver": r.get("DriverVersion") or "", "vram_mb": vram,
                    "integrated": is_integrated(name), "vendor": r.get("AdapterCompatibility") or ""})
    return out


def read_gpu_usage_counters():
    """Utilizacao por GPU fisica via contadores do Windows (iGPU/AMD/NVIDIA). {phys: pct}."""
    script = ("$s=(Get-Counter '\\GPU Engine(*)\\Utilization Percentage' -ErrorAction SilentlyContinue)"
              ".CounterSamples; $s | Group-Object { ($_.InstanceName -split '_phys_')[1] -split '_' | "
              "Select-Object -First 1 } | ForEach-Object { [pscustomobject]@{ phys=$_.Name; "
              "util=[math]::Round((($_.Group | Measure-Object CookedValue -Maximum).Maximum),1) } }")
    try:
        rows = run_ps_json(script)
    except Exception:
        return {}
    out = {}
    for r in rows:
        try:
            out[int(r.get("phys"))] = float(r.get("util") or 0)
        except (TypeError, ValueError):
            continue
    return out


def pick_gpu_usage(usage):
    """Maior utilizacao entre as GPUs fisicas (a dedicada costuma ser a mais alta)."""
    return max(usage.values()) if usage else None


def vram_pct(used_mb, total_mb):
    """Percentagem de VRAM usada. None se faltar algum valor."""
    if not used_mb or not total_mb:
        return None
    return max(0.0, min(100.0, used_mb / total_mb * 100))


def read_adapter_memory():
    """Memoria de GPU dedicada em uso por GPU fisica (MB), via contadores do Windows."""
    script = ("$s=(Get-Counter '\\GPU Process Memory(*)\\Dedicated Usage' "
              "-ErrorAction SilentlyContinue).CounterSamples; "
              "$s | Group-Object { ($_.InstanceName -split '_phys_')[1] -split '_' | "
              "Select-Object -First 1 } | ForEach-Object { [pscustomobject]@{ phys=$_.Name; "
              "used=[math]::Round((($_.Group | Measure-Object CookedValue -Sum).Sum)/1048576,0) } }")
    try:
        rows = run_ps_json(script)
    except Exception:
        return {}
    if isinstance(rows, dict):
        rows = [rows]
    out = {}
    for r in rows or []:
        try:
            out[int(r.get("phys"))] = float(r.get("used") or 0)
        except (TypeError, ValueError):
            continue
    return out


def read_vram_total_mb():
    """VRAM total real (MB) do registo (qwMemorySize, maior adaptador). None se nao achar."""
    script = ("$g='{4d36e968-e325-11ce-bfc1-08002be10318}'; "
              "$v=Get-ChildItem \"HKLM:\\SYSTEM\\CurrentControlSet\\Control\\Class\\$g\" "
              "-ErrorAction SilentlyContinue | ForEach-Object { (Get-ItemProperty $_.PSPath "
              "-ErrorAction SilentlyContinue).'HardwareInformation.qwMemorySize' } | "
              "Where-Object { $_ -gt 0 }; [pscustomobject]@{ total=[int64](($v | "
              "Measure-Object -Maximum).Maximum) }")
    try:
        rows = run_ps_json(script)
    except Exception:
        rows = []
    if isinstance(rows, dict):
        rows = [rows]
    for r in rows or []:
        try:
            t = int(r.get("total") or 0) if isinstance(r, dict) else int(r)
            if t > 0:
                return t // 1048576
        except (TypeError, ValueError):
            continue
    return None


def read_gpus_full():
    """Metricas para o cartao GPU: usage/mem/temp por GPU NVIDIA. [] se nao houver."""
    smi = find_nvidia_smi()
    if not smi:
        return []
    try:
        result = subprocess.run(
            [smi, "--query-gpu=name,utilization.gpu,utilization.memory,temperature.gpu",
             "--format=csv,noheader,nounits"],
            capture_output=True, text=True, creationflags=CREATE_NO_WINDOW, timeout=15)
    except (OSError, subprocess.TimeoutExpired):
        return []
    if result.returncode != 0:
        return []
    out = []
    for line in result.stdout.splitlines():
        line = line.strip()
        if not line:
            continue
        parts = [p.strip() for p in line.split(",")]
        if len(parts) < 4:
            continue
        out.append({"name": parts[0], "usage": _to_int(parts[1]),
                    "mem": _to_int(parts[2]), "temp": _to_int(parts[3])})
    return out


class _DISPLAY_DEVICEW(ctypes.Structure):
    _fields_ = [
        ("cb", ctypes.c_uint32),
        ("DeviceName", ctypes.c_wchar * 32),
        ("DeviceString", ctypes.c_wchar * 128),
        ("StateFlags", ctypes.c_uint32),
        ("DeviceID", ctypes.c_wchar * 128),
        ("DeviceKey", ctypes.c_wchar * 128),
    ]


class _DEVMODEW(ctypes.Structure):
    _fields_ = [
        ("dmDeviceName", ctypes.c_wchar * 32),
        ("dmSpecVersion", ctypes.c_ushort),
        ("dmDriverVersion", ctypes.c_ushort),
        ("dmSize", ctypes.c_ushort),
        ("dmDriverExtra", ctypes.c_ushort),
        ("dmFields", ctypes.c_uint32),
        ("dmPositionX", ctypes.c_int32),
        ("dmPositionY", ctypes.c_int32),
        ("dmDisplayOrientation", ctypes.c_uint32),
        ("dmDisplayFixedOutput", ctypes.c_uint32),
        ("dmColor", ctypes.c_short),
        ("dmDuplex", ctypes.c_short),
        ("dmYResolution", ctypes.c_short),
        ("dmTTOption", ctypes.c_short),
        ("dmCollate", ctypes.c_short),
        ("dmFormName", ctypes.c_wchar * 32),
        ("dmLogPixels", ctypes.c_ushort),
        ("dmBitsPerPel", ctypes.c_uint32),
        ("dmPelsWidth", ctypes.c_uint32),
        ("dmPelsHeight", ctypes.c_uint32),
        ("dmDisplayFlags", ctypes.c_uint32),
        ("dmDisplayFrequency", ctypes.c_uint32),
        ("dmICMMethod", ctypes.c_uint32),
        ("dmICMIntent", ctypes.c_uint32),
        ("dmMediaType", ctypes.c_uint32),
        ("dmDitherType", ctypes.c_uint32),
        ("dmReserved1", ctypes.c_uint32),
        ("dmReserved2", ctypes.c_uint32),
        ("dmPanningWidth", ctypes.c_uint32),
        ("dmPanningHeight", ctypes.c_uint32),
    ]


def read_displays():
    """Enumera adaptadores/monitores via user32 (so Windows)."""
    user32 = ctypes.windll.user32
    ENUM_CURRENT_SETTINGS = -1
    ATTACHED = 0x1
    PRIMARY = 0x4
    results = []
    i = 0
    while True:
        adapter = _DISPLAY_DEVICEW()
        adapter.cb = ctypes.sizeof(_DISPLAY_DEVICEW)
        if not user32.EnumDisplayDevicesW(None, i, ctypes.byref(adapter), 0):
            break
        i += 1
        active = bool(adapter.StateFlags & ATTACHED)
        primary = bool(adapter.StateFlags & PRIMARY)
        monitor_name = ""
        mon = _DISPLAY_DEVICEW()
        mon.cb = ctypes.sizeof(_DISPLAY_DEVICEW)
        if user32.EnumDisplayDevicesW(adapter.DeviceName, 0, ctypes.byref(mon), 0):
            monitor_name = mon.DeviceString
        w = h = hz = 0
        dm = _DEVMODEW()
        dm.dmSize = ctypes.sizeof(_DEVMODEW)
        if user32.EnumDisplaySettingsW(adapter.DeviceName, ENUM_CURRENT_SETTINGS, ctypes.byref(dm)):
            w, h, hz = dm.dmPelsWidth, dm.dmPelsHeight, dm.dmDisplayFrequency
        results.append(DisplayInfo(adapter.DeviceName, adapter.DeviceString,
                                   active, primary, w, h, hz, monitor_name))
    return results
