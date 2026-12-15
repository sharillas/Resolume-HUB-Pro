"""Leitura de CPU e RAM (psutil) para o Dashboard."""
from dataclasses import dataclass, field


@dataclass
class CpuInfo:
    name: str
    usage_pct: float
    temp_c: "float | None"
    cores: list = field(default_factory=list)


@dataclass
class RamInfo:
    total_gib: float
    used_gib: float
    usage_pct: float


def pct_used(used, total):
    try:
        if not total:
            return 0.0
        return round(float(used) / float(total) * 100.0, 1)
    except (TypeError, ValueError, ZeroDivisionError):
        return 0.0


def _cpu_name():
    try:
        import winreg
        key = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,
                             r"HARDWARE\DESCRIPTION\System\CentralProcessor\0")
        val, _ = winreg.QueryValueEx(key, "ProcessorNameString")
        winreg.CloseKey(key)
        return val.strip()
    except Exception:
        import platform
        return platform.processor() or "CPU"


def _cpu_temp():
    try:
        import subprocess
        from .ps import CREATE_NO_WINDOW
        r = subprocess.run(
            ["powershell", "-NoProfile", "-Command",
             "(Get-CimInstance -Namespace root/wmi -ClassName MSAcpi_ThermalZoneTemperature "
             "-ErrorAction SilentlyContinue | Select-Object -First 1).CurrentTemperature"],
            capture_output=True, text=True, creationflags=CREATE_NO_WINDOW, timeout=8)
        raw = (r.stdout or "").strip()
        if raw.isdigit():
            return round(int(raw) / 10.0 - 273.15, 1)
    except Exception:
        pass
    return None


def read_cpu():
    import psutil
    cores = psutil.cpu_percent(interval=0.3, percpu=True)
    usage = round(sum(cores) / len(cores), 1) if cores else 0.0
    return CpuInfo(_cpu_name(), usage, _cpu_temp(), cores)


def read_ram():
    import psutil
    vm = psutil.virtual_memory()
    total = vm.total / (1024 ** 3)
    used = vm.used / (1024 ** 3)
    return RamInfo(round(total, 1), round(used, 1), round(vm.percent, 1))
