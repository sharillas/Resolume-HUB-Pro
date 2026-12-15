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
