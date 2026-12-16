"""Resultado de acoes e ações de GPU."""
import subprocess
from dataclasses import dataclass

from .gpu import find_nvidia_smi
from .ps import CREATE_NO_WINDOW


@dataclass
class ActionResult:
    ok: bool
    message: str


def require_admin(is_admin):
    """None se elevado; senao ActionResult(False, 'Requer administrador')."""
    if is_admin:
        return None
    return ActionResult(False, "Requer administrador")


def set_arena_gpu_preference(arena_path):
    """Forca o Arena.exe para a GPU dedicada (alto desempenho)."""
    import winreg
    key_path = r"Software\Microsoft\DirectX\UserGpuPreferences"
    try:
        key = winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, key_path, 0, winreg.KEY_SET_VALUE)
        winreg.SetValueEx(key, arena_path, 0, winreg.REG_SZ, "GpuPreference=2;")
        winreg.CloseKey(key)
    except OSError as e:
        return ActionResult(False, f"Falha a definir preferencia de GPU: {e}")
    return ActionResult(True, f"Preferencia de GPU (alto desempenho) aplicada a {arena_path}")


_FSO_FLAG = "DISABLEDXMAXIMIZEDWINDOWEDMODE"
_LAYERS_KEY = r"Software\Microsoft\Windows NT\CurrentVersion\AppCompatFlags\Layers"


def fso_is_disabled(value):
    """True se a Full-Screen Optimization esta desligada para este .exe."""
    return _FSO_FLAG in (value or "").upper()


def read_fullscreen_opt(exe_paths):
    """True se TODOS os exes existentes tem a Full-Screen Opt desligada. None se nenhum existe."""
    import winreg
    checked = 0
    try:
        key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, _LAYERS_KEY, 0, winreg.KEY_READ)
    except OSError:
        return None if exe_paths else None
    try:
        for p in exe_paths:
            checked += 1
            try:
                val, _ = winreg.QueryValueEx(key, p)
            except OSError:
                return False
            if not fso_is_disabled(val):
                return False
    finally:
        winreg.CloseKey(key)
    return True if checked else None


def disable_fullscreen_opt(exe_paths):
    """Desliga a Full-Screen Optimization para cada .exe (resolveu crashes na comunidade)."""
    import winreg
    if not exe_paths:
        return ActionResult(False, "Nenhum executavel do Resolume encontrado.")
    try:
        key = winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, _LAYERS_KEY, 0, winreg.KEY_SET_VALUE)
        for p in exe_paths:
            winreg.SetValueEx(key, p, 0, winreg.REG_SZ, f"~ {_FSO_FLAG}")
        winreg.CloseKey(key)
    except OSError as e:
        return ActionResult(False, f"Falha: {e}")
    return ActionResult(True, f"Full-Screen Optimization desligada ({len(exe_paths)} exe).")


def read_hags():
    """True se o HAGS esta ligado (HwSchMode=2). None se desconhecido."""
    import winreg
    try:
        key = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,
                             r"SYSTEM\CurrentControlSet\Control\GraphicsDrivers", 0, winreg.KEY_READ)
        val, _ = winreg.QueryValueEx(key, "HwSchMode")
        winreg.CloseKey(key)
        return int(val) == 2
    except OSError:
        return None


def disable_hags():
    """Desliga o Hardware-Accelerated GPU Scheduling (HwSchMode=1). Requer reinicio."""
    import winreg
    try:
        key = winreg.CreateKeyEx(winreg.HKEY_LOCAL_MACHINE,
                                 r"SYSTEM\CurrentControlSet\Control\GraphicsDrivers",
                                 0, winreg.KEY_SET_VALUE)
        winreg.SetValueEx(key, "HwSchMode", 0, winreg.REG_DWORD, 1)
        winreg.CloseKey(key)
    except OSError as e:
        return ActionResult(False, f"Falha: {e}")
    return ActionResult(True, "HAGS desligado (reinicie para aplicar).")


def set_performance_theme():
    """Ajusta efeitos visuais p/ desempenho e tenta sair do tema de alto contraste."""
    import winreg
    msgs = []
    try:
        key = winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER,
                                 r"Software\Microsoft\Windows\CurrentVersion\Explorer\VisualEffects",
                                 0, winreg.KEY_SET_VALUE)
        winreg.SetValueEx(key, "VisualFXSetting", 0, winreg.REG_DWORD, 2)
        winreg.CloseKey(key)
        msgs.append("efeitos visuais = melhor desempenho")
    except OSError as e:
        return ActionResult(False, f"Falha: {e}")
    try:
        import ctypes
        HCF_OFF = 0x00000000
        hc = (ctypes.c_uint32 * 3)(ctypes.sizeof(ctypes.c_uint32) * 3, HCF_OFF, 0)
        ctypes.windll.user32.SystemParametersInfoW(0x0043, ctypes.sizeof(hc), ctypes.byref(hc), 0)
        msgs.append("alto contraste desligado")
    except Exception:
        pass
    return ActionResult(True, "Tema ajustado: " + ", ".join(msgs))


def create_ndi_loopback():
    """Cria o adaptador Microsoft KM-TEST Loopback (NDI local estavel)."""
    import shutil
    devcon = shutil.which("devcon")
    if devcon:
        try:
            r = subprocess.run([devcon, "install",
                                r"%WINDIR%\inf\netloop.inf", "*msloop"],
                               capture_output=True, text=True,
                               creationflags=CREATE_NO_WINDOW, timeout=60)
            if r.returncode == 0:
                return ActionResult(True, "Loopback NDI criado (Microsoft KM-TEST).")
            return ActionResult(False, (r.stderr or "falha").strip())
        except (OSError, subprocess.TimeoutExpired) as e:
            return ActionResult(False, f"Falha: {e}")
    return ActionResult(False, "Instala manual: Gestor de Dispositivos > Acao > Adicionar hardware "
                               "antigo > Adaptadores de rede > Microsoft > Microsoft KM-TEST Loopback "
                               "Adapter. (devcon ausente para automatizar.)")


def read_power_scheme():
    """Nome do plano de energia ativo (ex. 'Ultimate Performance'). '' se falhar."""
    import re
    try:
        r = subprocess.run(["powercfg", "/getactivescheme"], capture_output=True, text=True,
                           creationflags=CREATE_NO_WINDOW, timeout=10)
    except (OSError, subprocess.TimeoutExpired):
        return ""
    m = re.search(r"\(([^)]+)\)", r.stdout or "")
    return m.group(1) if m else (r.stdout or "").strip()


def read_cpu_min_ac():
    """Percentagem minima do CPU no plano ativo (AC). None se desconhecido."""
    import re
    try:
        r = subprocess.run(["powercfg", "/q", "SCHEME_CURRENT", "SUB_PROCESSOR", "PROCTHROTTLEMIN"],
                           capture_output=True, text=True, creationflags=CREATE_NO_WINDOW, timeout=10)
    except (OSError, subprocess.TimeoutExpired):
        return None
    m = re.search(r"Current AC Power Setting Index:\s*0x([0-9a-fA-F]+)", r.stdout or "")
    if not m:
        return None
    try:
        return int(m.group(1), 16)
    except ValueError:
        return None


def apply_power_plan():
    """Ativa Ultimate Performance e fixa o CPU minimo a 100% (AC e DC)."""
    u = "e9a42b02-d5df-448d-aa00-03f14749eb61"
    cmd = (f"$u='{u}';"
           f"if(-not ((powercfg -list) -match $u)){{powercfg -duplicatescheme $u | Out-Null}};"
           f"powercfg -setactive $u;"
           f"powercfg -setacvalueindex $u SUB_PROCESSOR PROCTHROTTLEMIN 100;"
           f"powercfg -setdcvalueindex $u SUB_PROCESSOR PROCTHROTTLEMIN 100;"
           f"powercfg -setactive $u")
    try:
        r = subprocess.run(["powershell", "-NoProfile", "-Command", cmd], capture_output=True,
                           text=True, creationflags=CREATE_NO_WINDOW, timeout=30)
    except (OSError, subprocess.TimeoutExpired) as e:
        return ActionResult(False, f"Falha: {e}")
    if r.returncode != 0:
        return ActionResult(False, (r.stderr or "falha").strip())
    return ActionResult(True, "Plano Ultimate Performance ativo, CPU minimo 100%.")


def apply_gpu_max_performance():
    """Ativa o modo persistente da NVIDIA (nvidia-smi -pm 1)."""
    smi = find_nvidia_smi()
    if not smi:
        return ActionResult(False, "NVIDIA nao detetada (nvidia-smi ausente).")
    try:
        r = subprocess.run([smi, "-pm", "1"], capture_output=True, text=True,
                           creationflags=CREATE_NO_WINDOW, timeout=15)
    except (OSError, subprocess.TimeoutExpired) as e:
        return ActionResult(False, f"Falha: {e}")
    if r.returncode != 0:
        return ActionResult(False, (r.stderr or r.stdout or "falha").strip())
    return ActionResult(True, "Modo persistente da GPU ativado.")
