"""Leitores de GPU (nvidia-smi) e de monitores (user32)."""
import ctypes
import os
import subprocess
from dataclasses import dataclass

from .ps import CREATE_NO_WINDOW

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
