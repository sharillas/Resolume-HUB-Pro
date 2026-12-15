"""Leitura de dispositivos de audio via pycaw."""
from dataclasses import dataclass

from .actions import ActionResult


@dataclass
class AudioDevice:
    name: str
    is_default: bool
    state: str


def read_audio_devices():
    """Lista dispositivos de audio presentes. [] se o pycaw nao estiver disponivel.

    Ignora dispositivos 'NotPresent' (fantasmas de hardware ja desligado) para
    o painel mostrar so o que esta mesmo ligado.
    """
    import warnings
    try:
        from pycaw.pycaw import AudioUtilities
    except Exception:
        return []
    default_id = None
    try:
        default_id = AudioUtilities.GetSpeakers().GetId()
    except Exception:
        pass
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        try:
            devices = AudioUtilities.GetAllDevices()
        except Exception:
            return []
    out = []
    for d in devices:
        try:
            state = getattr(d, "state", None)
            state_name = getattr(state, "name", str(state))
            if state_name == "NotPresent":
                continue
            dev_id = getattr(d, "id", None)
            is_def = default_id is not None and dev_id == default_id
            out.append(AudioDevice(str(d.FriendlyName), bool(is_def), state_name))
        except Exception:
            continue
    return out


def set_default_device(name):
    """Mudar o dispositivo default precisa de API nao documentada do Windows."""
    return ActionResult(False, "Edicao de dispositivo de audio nao suportada neste sistema")
