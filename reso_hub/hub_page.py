"""Pagina Reso Hub: barra lateral + cartoes por subsistema."""
import ctypes
import os

from PySide6.QtWidgets import (QWidget, QHBoxLayout, QVBoxLayout, QListWidget,
                               QStackedWidget, QPushButton)

from . import actions, audio, gpu, network, resolume
from .widgets import HubCard, ReaderThread

_ARENA_PATHS = [
    r"C:\Program Files\Resolume Arena\Arena.exe",
    r"C:\Program Files\Resolume Arena 7\Arena.exe",
]


def _is_admin():
    try:
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception:
        return False


def _arena_path():
    for p in _ARENA_PATHS:
        if os.path.exists(p):
            return p
    return _ARENA_PATHS[0]


class HubPage(QWidget):
    """Agrega a blindagem existente e os cartoes de GPU/Rede/Audio/Resolume."""

    def __init__(self, blindagem_widget, parent=None):
        super().__init__(parent)
        self._threads = []

        root = QHBoxLayout(self)
        self.nav = QListWidget()
        self.nav.setFixedWidth(190)
        self.nav.addItems(["🛡 Blindagem", "🎮 GPU & Displays", "🌐 Rede", "🔊 Áudio", "🎛 Resolume"])
        self.stack = QStackedWidget()
        root.addWidget(self.nav)
        root.addWidget(self.stack, 1)

        # 0 — Blindagem (widget existente, intacto)
        self.stack.addWidget(blindagem_widget)

        # 1 — GPU & Displays
        self.card_gpu = HubCard("GPU & Displays")
        self.card_gpu.refresh_requested.connect(self.refresh_gpu)
        btn_pref = QPushButton("Forçar Arena na GPU dedicada")
        btn_pref.clicked.connect(self.on_set_arena_gpu)
        btn_max = QPushButton("GPU: Máximo Desempenho")
        btn_max.clicked.connect(self.on_gpu_max)
        self.card_gpu.set_actions([btn_pref, btn_max])
        self.stack.addWidget(self._wrap(self.card_gpu))

        # 2 — Rede
        self.card_net = HubCard("Rede")
        self.card_net.refresh_requested.connect(self.refresh_net)
        self.stack.addWidget(self._wrap(self.card_net))

        # 3 — Áudio
        self.card_audio = HubCard("Áudio")
        self.card_audio.refresh_requested.connect(self.refresh_audio)
        self.stack.addWidget(self._wrap(self.card_audio))

        # 4 — Resolume
        self.card_reso = HubCard("Resolume (OSC / REST)")
        self.card_reso.refresh_requested.connect(self.refresh_reso)
        btn_cache = QPushButton("Limpar cache do Resolume")
        btn_cache.clicked.connect(self.on_clear_cache)
        self.card_reso.set_actions([btn_cache])
        self.stack.addWidget(self._wrap(self.card_reso))

        self.nav.currentRowChanged.connect(self.stack.setCurrentIndex)
        self.nav.setCurrentRow(0)

        self.refresh_gpu()
        self.refresh_net()
        self.refresh_audio()
        self.refresh_reso()

    def _wrap(self, card):
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.addWidget(card)
        lay.addStretch(1)
        return w

    def _run(self, card, fn, on_result):
        card.show_busy()
        t = ReaderThread(fn)
        t.result_signal.connect(on_result)
        t.error_signal.connect(card.show_error)
        t.finished.connect(lambda tt=t: self._threads.remove(tt) if tt in self._threads else None)
        self._threads.append(t)
        t.start()

    # ---- GPU ----
    def refresh_gpu(self):
        self._run(self.card_gpu, lambda: (gpu.read_gpus(), gpu.read_displays()), self._show_gpu)

    def _show_gpu(self, data):
        gpus, displays = data
        rows = []
        if not gpus:
            rows.append(("NVIDIA", "não detetada (nvidia-smi ausente)"))
        for g in gpus:
            rows.append((g.name, f"driver {g.driver} · {g.temp_c}°C · {g.util_pct}% · {g.pstate}"))
        for d in displays:
            if d.active:
                extra = " · PRIMÁRIO" if d.primary else ""
                rows.append((d.device, f"{d.monitor} · {d.width}x{d.height}@{d.hz}Hz · {d.gpu}{extra}"))
        self.card_gpu.set_state(rows, "warn" if not gpus else "ok")

    def on_set_arena_gpu(self):
        res = actions.set_arena_gpu_preference(_arena_path())
        self.card_gpu.set_state([("Ação", res.message)], "ok" if res.ok else "error")

    def on_gpu_max(self):
        guard = actions.require_admin(_is_admin())
        if guard is not None:
            self.card_gpu.show_error(guard.message)
            return
        res = actions.apply_gpu_max_performance()
        self.card_gpu.set_state([("Ação", res.message)], "ok" if res.ok else "error")

    # ---- Rede ----
    def refresh_net(self):
        self._run(self.card_net, network.read_nics, self._show_net)

    def _show_net(self, nics):
        rows = []
        for n in nics:
            ip = n.ipv4 or "sem IP"
            rows.append((f"{n.name} ({n.status})", f"{ip} / {n.mask} · gw {n.gateway or '—'} · {n.speed}"))
        self.card_net.set_state(rows or [("Rede", "sem placas")], "ok" if nics else "warn")

    # ---- Áudio ----
    def refresh_audio(self):
        self._run(self.card_audio, audio.read_audio_devices, self._show_audio)

    def _show_audio(self, devs):
        rows = [(d.name, d.state + (" · DEFAULT" if d.is_default else "")) for d in devs]
        self.card_audio.set_state(rows or [("Áudio", "sem dispositivos presentes")],
                                  "ok" if devs else "warn")

    # ---- Resolume ----
    def refresh_reso(self):
        self._run(self.card_reso, self._read_reso, self._show_reso)

    def _read_reso(self):
        st = resolume.check_rest()
        return st, resolume.osc_ports()

    def _show_reso(self, data):
        st, ports = data
        rows = [
            ("REST", "online" if st.online else "offline"),
            ("Versão", st.version or "—"),
            ("Composição", st.composition or "—"),
            ("OSC in/out", f"{ports['input']} / {ports['output']}"),
        ]
        self.card_reso.set_state(rows, "ok" if st.online else "error")

    def on_clear_cache(self):
        res = resolume.clear_resolume_cache()
        self.card_reso.set_state([("Cache", res.message)], "ok" if res.ok else "warn")
