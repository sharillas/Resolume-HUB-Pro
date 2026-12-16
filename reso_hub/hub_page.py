"""Pagina Resolume HUB Pro — layout estilo Pixera Hub."""
import ctypes
import glob
import os
import socket
import subprocess
import sys
import webbrowser

from PySide6.QtCore import Qt, QTimer, QThread, Signal
from PySide6.QtWidgets import (QWidget, QHBoxLayout, QVBoxLayout, QLabel,
                               QPushButton, QStackedWidget, QButtonGroup, QFrame,
                               QLineEdit, QComboBox, QListWidget, QTableWidget,
                               QTableWidgetItem, QHeaderView, QScrollArea, QCheckBox,
                               QFileDialog, QMessageBox, QProgressDialog, QApplication)

from . import (actions, gpu, network, platform_info, resolume, sysinfo,
               readiness, reso_prefs, content_check, agent, updater, version)
from PySide6.QtGui import QColor
from .gauge import RingGauge, CoreBars, ACCENT
from .widgets import ReaderThread, ToggleSwitch

AJA_TOOLS_HINTS = ["AJA*.exe", "AJA*Installer*.exe"]
AJA_URL = "https://www.aja.com/support/kona"

BG = "#0E0E0E"
CARD = "#1C1C1C"
MUTED = "#9A9A9A"


def _is_admin():
    try:
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception:
        return False


def _find_arena_installs():
    found = []
    for base in (r"C:\Program Files", r"C:\Program Files (x86)"):
        for d in sorted(glob.glob(os.path.join(base, "Resolume Arena*"))):
            exe = os.path.join(d, "Arena.exe")
            if os.path.exists(exe):
                found.append((os.path.basename(d), exe))
    return found


def _primary_ip():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "127.0.0.1"


def _card(title, subtitle=""):
    frame = QFrame()
    frame.setStyleSheet(f"QFrame{{background:{CARD};border-radius:10px;}}")
    lay = QVBoxLayout(frame)
    lay.setContentsMargins(18, 16, 18, 16)
    head = QHBoxLayout()
    t = QLabel(title)
    t.setStyleSheet("color:#FFFFFF;font-size:14px;font-weight:bold;background:transparent;")
    head.addWidget(t)
    s = QLabel(subtitle)
    s.setStyleSheet(f"color:{MUTED};font-size:12px;background:transparent;")
    head.addWidget(s)
    head.addStretch(1)
    lay.addLayout(head)
    return frame, lay, t, s


def _style_table(t):
    t.verticalHeader().setVisible(False)
    t.setEditTriggers(QTableWidget.NoEditTriggers)
    t.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
    t.setStyleSheet(
        "QTableWidget{background:transparent;color:#DADADA;border:none;gridline-color:#2A2A2A;}"
        "QHeaderView::section{background:transparent;color:#9A9A9A;border:none;"
        "border-bottom:1px solid #2A2A2A;padding:6px;}")
    t.setMinimumHeight(160)


def _btn_css(primary=False):
    if primary:
        return ("QPushButton{background:#00C2CB;border:none;border-radius:6px;padding:10px 16px;"
                "color:#06343A;font-weight:bold;}QPushButton:hover{background:#22D3DB;}")
    return ("QPushButton{background:#242424;border:1px solid #3A3A3A;border-radius:6px;"
            "padding:8px 14px;color:#EDEDED;}QPushButton:hover{border-color:" + ACCENT + ";}")


class DownloadThread(QThread):
    done = Signal(str)
    fail = Signal(str)

    def __init__(self, url, dest):
        super().__init__()
        self._url = url
        self._dest = dest

    def run(self):
        try:
            updater.download(self._url, self._dest)
            self.done.emit(self._dest)
        except Exception as e:  # noqa: BLE001
            self.fail.emit(str(e))


class HubPage(QWidget):
    def __init__(self, manage_widget, parent=None):
        super().__init__(parent)
        self._threads = []
        self._arena = _find_arena_installs()
        self.setStyleSheet(f"QWidget{{background:{BG};color:#E6E6E6;}}")

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)
        content = QWidget()
        root = QHBoxLayout(content)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)
        root.addWidget(self._build_sidebar())

        right = QVBoxLayout()
        right.setContentsMargins(0, 0, 0, 0)
        right.setSpacing(0)
        right.addWidget(self._build_tabbar())
        self.stack = QStackedWidget()
        right.addWidget(self.stack, 1)
        rightw = QWidget()
        rightw.setLayout(right)
        root.addWidget(rightw, 1)
        outer.addWidget(content, 1)
        outer.addWidget(self._build_footer())

        self._content_problem = None
        self._all_gpus = []
        self._vram_total = None
        self._show_mode = False
        self.stack.addWidget(self._build_dashboard())
        self.stack.addWidget(self._build_readiness())
        self.stack.addWidget(self._build_simple_card_page("displays"))
        self.stack.addWidget(self._build_simple_card_page("network"))
        self.stack.addWidget(self._build_simple_card_page("resolume"))
        self.stack.addWidget(self._build_content())
        self.stack.addWidget(self._build_platform())
        self.stack.addWidget(self._build_remote())
        self.stack.addWidget(manage_widget)

        self.tabs.buttons()[0].setChecked(True)
        self.stack.setCurrentIndex(0)

        self._timer = QTimer(self)
        self._timer.setInterval(2000)
        self._timer.timeout.connect(self._tick)
        self._timer.start()

        self.refresh_gpu_static()
        self.refresh_perf()
        self.refresh_net()
        self.refresh_displays()
        self.refresh_reso()
        self.refresh_drives()
        self.refresh_platform()
        self.refresh_readiness()
        QTimer.singleShot(1500, lambda: self._start_update_check(silent=True))

    def _build_footer(self):
        bar = QFrame()
        bar.setFixedHeight(30)
        bar.setStyleSheet("QFrame{background:#0A0A0A;border-top:1px solid #1C1C1C;}")
        lay = QHBoxLayout(bar)
        lay.setContentsMargins(16, 0, 16, 0)
        cr = QLabel(f"Copyright - All Right Reserved @ N.G.T - 2026   v{version.__version__}")
        cr.setStyleSheet("color:#6A6A6A;font-size:11px;background:transparent;")
        lay.addWidget(cr)
        lay.addStretch(1)
        self.update_lbl = QLabel("")
        self.update_lbl.setStyleSheet("color:#E0A93B;font-size:11px;background:transparent;")
        lay.addWidget(self.update_lbl)
        btn = QPushButton("Verificar atualizações")
        btn.setCursor(Qt.PointingHandCursor)
        btn.setStyleSheet("QPushButton{background:transparent;border:none;color:#00C2CB;font-size:11px;}"
                          "QPushButton:hover{color:#22D3DB;}")
        btn.clicked.connect(lambda: self._start_update_check(silent=False))
        lay.addWidget(btn)
        return bar

    def _start_update_check(self, silent=True):
        self._update_silent = silent
        if not silent:
            self.update_lbl.setText("A verificar…")
        self._run(updater.check, self._on_update_info)

    def _on_update_info(self, info):
        if not info:
            if not getattr(self, "_update_silent", True):
                self.update_lbl.setText("Estás na versão mais recente.")
            return
        self.update_lbl.setText(f"Nova versão {info['tag']} disponível")
        r = QMessageBox.question(
            self, "Atualização disponível",
            f"Está disponível a {info['tag']} (tens a v{version.__version__}).\n\nDescarregar e atualizar agora?")
        if r == QMessageBox.Yes:
            self._do_update(info)

    def _do_update(self, info):
        if not getattr(sys, "frozen", False):
            QMessageBox.information(self, "Atualizar",
                                    "A correr a partir do código; atualização automática só no .exe.\n"
                                    f"Descarrega a {info['tag']} em:\nhttps://github.com/{version.REPO}/releases")
            return
        base = os.path.dirname(sys.executable)
        dest = os.path.join(base, info["exe_name"])
        self._upd_dlg = QProgressDialog("A descarregar a atualização…", None, 0, 0, self)
        self._upd_dlg.setWindowTitle("Atualizar")
        self._upd_dlg.setWindowModality(Qt.WindowModal)
        self._upd_dlg.setCancelButton(None)
        self._upd_dlg.show()
        self._dl_thread = DownloadThread(info["exe_url"], dest)
        self._dl_thread.done.connect(self._update_downloaded)
        self._dl_thread.fail.connect(self._update_failed)
        self._dl_thread.start()

    def _update_downloaded(self, path):
        self._upd_dlg.close()
        try:
            subprocess.Popen([path], cwd=os.path.dirname(path), close_fds=True)
        except OSError as e:
            QMessageBox.warning(self, "Atualizar", f"Descarregado mas falhou a abrir:\n{e}\n{path}")
            return
        QApplication.quit()

    def _update_failed(self, msg):
        self._upd_dlg.close()
        self.update_lbl.setText("Falha na atualização")
        QMessageBox.warning(self, "Atualizar", f"Falha a descarregar:\n{msg}")

    def _build_sidebar(self):
        bar = QFrame()
        bar.setFixedWidth(250)
        bar.setStyleSheet("QFrame{background:#141414;}")
        lay = QVBoxLayout(bar)
        lay.setContentsMargins(16, 16, 16, 16)
        lay.setSpacing(12)

        name = socket.gethostname().upper()
        header = QHBoxLayout()
        icon = QLabel("\U0001F5A5")
        icon.setStyleSheet("font-size:18px;background:transparent;")
        header.addWidget(icon)
        htxt = QVBoxLayout()
        hn = QLabel(name)
        hn.setStyleSheet("color:#FFFFFF;font-weight:bold;font-size:13px;background:transparent;")
        badge = QLabel("Local")
        badge.setStyleSheet("color:#CFCFCF;background:#2A2A2A;border-radius:4px;"
                            "padding:1px 6px;font-size:10px;")
        htxt.addWidget(hn)
        htxt.addWidget(badge, 0, Qt.AlignLeft)
        header.addLayout(htxt)
        header.addStretch(1)
        lay.addLayout(header)

        search = QLineEdit()
        search.setPlaceholderText("Search...")
        search.setStyleSheet("QLineEdit{background:#1E1E1E;border:1px solid #2C2C2C;"
                             "border-radius:6px;padding:6px 10px;color:#CFCFCF;}")
        lay.addWidget(search)

        srv = QFrame()
        srv.setStyleSheet("QFrame{background:#1E1E1E;border:1px solid #333;border-radius:6px;}")
        sl = QVBoxLayout(srv)
        sl.setContentsMargins(12, 10, 12, 10)
        s1 = QLabel(name)
        s1.setStyleSheet(f"color:{ACCENT};font-weight:bold;font-size:12px;background:transparent;")
        s2 = QLabel(_primary_ip())
        s2.setStyleSheet(f"color:{MUTED};font-size:11px;background:transparent;")
        sl.addWidget(s1)
        sl.addWidget(s2)
        lay.addWidget(srv)

        allsrv = QLabel("All Servers  \u2304")
        allsrv.setStyleSheet(f"color:{MUTED};font-size:12px;background:transparent;")
        lay.addWidget(allsrv)

        self.show_toggle = ToggleSwitch("Modo Show (polling lento)")
        self.show_toggle.stateChanged.connect(self._toggle_show_mode)
        lay.addWidget(self.show_toggle)
        self.show_badge = QLabel("")
        self.show_badge.setStyleSheet("color:#E0A93B;font-size:11px;font-weight:bold;background:transparent;")
        lay.addWidget(self.show_badge)

        lay.addStretch(1)
        ver = QLabel(f"Resolume HUB Pro  v{version.__version__}")
        ver.setStyleSheet("color:#5A5A5A;font-size:11px;background:transparent;")
        lay.addWidget(ver)
        return bar

    def _build_tabbar(self):
        bar = QFrame()
        bar.setFixedHeight(56)
        bar.setStyleSheet("QFrame{background:#0A0A0A;}")
        lay = QHBoxLayout(bar)
        lay.setContentsMargins(24, 0, 24, 0)
        lay.setSpacing(28)
        self.tabs = QButtonGroup(self)
        self.tabs.setExclusive(True)
        for i, nm in enumerate(["Dashboard", "Check Server", "Displays", "Network",
                                "Resolume", "Conteúdos", "Plataforma", "Remote", "Manage"]):
            b = QPushButton(nm)
            b.setCheckable(True)
            b.setCursor(Qt.PointingHandCursor)
            b.setStyleSheet(
                "QPushButton{background:transparent;border:none;color:#B8B8B8;"
                "font-size:16px;font-weight:bold;padding:4px 2px;}"
                "QPushButton:hover{color:#FFFFFF;}"
                f"QPushButton:checked{{color:{ACCENT};}}")
            self.tabs.addButton(b, i)
            lay.addWidget(b)
        lay.addStretch(1)
        self.tabs.idClicked.connect(self._on_tab)
        return bar

    def _toggle_show_mode(self):
        self._show_mode = self.show_toggle.isChecked()
        self._timer.setInterval(10000 if self._show_mode else 2000)
        self.show_badge.setText("● MODO SHOW — polling 10s" if self._show_mode else "")

    def _on_tab(self, idx):
        self.stack.setCurrentIndex(idx)
        if idx == 0:
            self.refresh_gpu_static(); self.refresh_perf(); self.refresh_net(); self.refresh_drives()
        elif idx == 1:
            self.refresh_readiness()
        elif idx == 2:
            self.refresh_displays()
        elif idx == 3:
            self.refresh_net()
        elif idx == 4:
            self.refresh_reso()
        elif idx == 6:
            self.refresh_platform()

    def _tick(self):
        if self.stack.currentIndex() == 0:
            self.refresh_perf()

    def _build_dashboard(self):
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet("QScrollArea{border:none;background:transparent;}")
        host = QWidget()
        outer = QVBoxLayout(host)
        outer.setContentsMargins(20, 20, 20, 20)
        outer.setSpacing(16)

        # Linha 1: CPU (largo) + tile Start Resolume
        row1 = QHBoxLayout()
        row1.setSpacing(16)
        cpu_card, cl, _, self.lbl_cpu_name = _card("CPU", "")
        gl = QHBoxLayout()
        self.g_cpu_usage = RingGauge("Usage")
        self.g_cpu_temp = RingGauge("Temperature")
        self.cpu_cores = CoreBars()
        cores_box = QVBoxLayout()
        cores_box.addWidget(self.cpu_cores, 1)
        cores_lbl = QLabel("Core Usage")
        cores_lbl.setStyleSheet(f"color:{MUTED};font-size:11px;background:transparent;")
        cores_lbl.setAlignment(Qt.AlignHCenter)
        cores_box.addWidget(cores_lbl)
        gl.addWidget(self.g_cpu_usage)
        gl.addWidget(self.g_cpu_temp)
        gl.addLayout(cores_box, 1)
        cl.addLayout(gl)
        row1.addWidget(cpu_card, 2)
        row1.addWidget(self._build_resolume_tile(), 1)
        outer.addLayout(row1)

        # Linha 2: RAM (estreito) + GPU (largo)
        row2 = QHBoxLayout()
        row2.setSpacing(16)
        ram_card, rl, _, self.lbl_ram_sub = _card("RAM", "")
        rgl = QHBoxLayout()
        self.g_ram = RingGauge("Usage")
        rgl.addWidget(self.g_ram)
        rgl.addStretch(1)
        rl.addLayout(rgl)
        row2.addWidget(ram_card, 1)

        gpu_card, pl, _, self.lbl_gpu_name = _card("GPU", "")
        pgl = QHBoxLayout()
        self.g_gpu_usage = RingGauge("Usage")
        self.g_gpu_mem = RingGauge("Memory")
        self.g_gpu_temp = RingGauge("Temp")
        for g in (self.g_gpu_usage, self.g_gpu_mem, self.g_gpu_temp):
            pgl.addWidget(g)
        pgl.addStretch(1)
        pl.addLayout(pgl)
        self.gpu_list_lbl = QLabel("")
        self.gpu_list_lbl.setTextFormat(Qt.RichText)
        self.gpu_list_lbl.setStyleSheet("color:#CFCFCF;font-size:11px;background:transparent;")
        pl.addWidget(self.gpu_list_lbl)
        self.gpu_rec_lbl = QLabel("")
        self.gpu_rec_lbl.setWordWrap(True)
        self.gpu_rec_lbl.setStyleSheet(f"color:{ACCENT};font-size:11px;background:transparent;")
        pl.addWidget(self.gpu_rec_lbl)
        gbtn = QPushButton("Dedicar GPU de maior capacidade ao Resolume")
        gbtn.setStyleSheet(_btn_css())
        gbtn.clicked.connect(self.on_dedicate_gpu)
        pl.addWidget(gbtn)
        self.gpu_rule_lbl = QLabel("Regra de ouro: monitor de controlo na GPU integrada, saídas na dedicada "
                                   "(parte de cablagem). O botão força o Resolume a renderizar na dedicada.")
        self.gpu_rule_lbl.setWordWrap(True)
        self.gpu_rule_lbl.setStyleSheet("color:#7A7A7A;font-size:10px;background:transparent;")
        pl.addWidget(self.gpu_rule_lbl)
        row2.addWidget(gpu_card, 2)
        outer.addLayout(row2)

        # Linha 3: Network
        net_card, nl, _, _ = _card("Network")
        self.net_table = QTableWidget(0, 5)
        self.net_table.setHorizontalHeaderLabels(["Name", "State", "Speed", "Address", "Subnetmask"])
        _style_table(self.net_table)
        nl.addWidget(self.net_table)
        outer.addWidget(net_card)

        drives_card, dl, _, _ = _card("Drives")
        self.drives_table = QTableWidget(0, 4)
        self.drives_table.setHorizontalHeaderLabels(["Disco", "Tipo", "Barramento", "Tamanho"])
        _style_table(self.drives_table)
        dl.addWidget(self.drives_table)
        test_row = QHBoxLayout()
        self.vol_combo = QComboBox()
        self.vol_combo.setStyleSheet("QComboBox{background:#1E1E1E;border:1px solid #333;"
                                     "border-radius:6px;padding:6px 10px;color:#FFFFFF;}")
        test_btn = QPushButton("Testar velocidade")
        test_btn.setStyleSheet(_btn_css())
        test_btn.clicked.connect(self.on_disk_test)
        test_row.addWidget(self.vol_combo, 1)
        test_row.addWidget(test_btn)
        dl.addLayout(test_row)
        self.disk_result = QLabel("Escreve/lê 256 MB para medir a velocidade sequencial do disco.")
        self.disk_result.setStyleSheet(f"color:{MUTED};font-size:11px;background:transparent;")
        dl.addWidget(self.disk_result)
        outer.addWidget(drives_card)
        outer.addStretch(1)

        scroll.setWidget(host)
        return scroll

    def _build_resolume_tile(self):
        card, lay, title, _ = _card("RESOLUME", "")

        tile = QFrame()
        tile.setStyleSheet("QFrame{background:#161616;border:1px solid #2E2E2E;border-radius:8px;}")
        tl = QHBoxLayout(tile)
        tl.setContentsMargins(14, 14, 14, 14)
        mark = QLabel("\u25B6")
        mark.setStyleSheet(f"color:{ACCENT};font-size:26px;background:transparent;")
        tl.addWidget(mark)
        txt = QVBoxLayout()
        t1 = QLabel(self._arena[0][0] if self._arena else "Resolume não encontrado")
        t1.setStyleSheet("color:#FFFFFF;font-weight:bold;font-size:13px;background:transparent;")
        t2 = QLabel("Versão instalada" if self._arena else "instala o Resolume Arena")
        t2.setStyleSheet(f"color:{MUTED};font-size:11px;background:transparent;")
        txt.addWidget(t1)
        txt.addWidget(t2)
        tl.addLayout(txt)
        tl.addStretch(1)
        lay.addWidget(tile)

        btn = QPushButton("Start Resolume")
        btn.setStyleSheet(_btn_css(primary=True))
        btn.setEnabled(bool(self._arena))
        btn.clicked.connect(self.on_start_resolume)
        lay.addWidget(btn)

        row = QHBoxLayout()
        self._btn_alley = QPushButton("Start Alley")
        self._btn_alley.setStyleSheet(_btn_css())
        self._btn_alley.setEnabled(bool(self._sibling_exe("Alley.exe")))
        self._btn_alley.clicked.connect(lambda: self._start_exe(self._sibling_exe("Alley.exe")))
        self._btn_wire = QPushButton("Start Wire")
        self._btn_wire.setStyleSheet(_btn_css())
        self._btn_wire.setEnabled(bool(self._sibling_exe("Wire.exe")))
        self._btn_wire.clicked.connect(lambda: self._start_exe(self._sibling_exe("Wire.exe")))
        row.addWidget(self._btn_alley)
        row.addWidget(self._btn_wire)
        lay.addLayout(row)
        lay.addStretch(1)
        return card

    def _sibling_exe(self, name):
        if not self._arena:
            return None
        p = os.path.join(os.path.dirname(self._arena[0][1]), name)
        return p if os.path.exists(p) else None

    def _start_exe(self, path):
        if path:
            try:
                subprocess.Popen([path], cwd=os.path.dirname(path))
            except OSError:
                pass

    def on_start_resolume(self):
        if self._arena:
            self._start_exe(self._arena[0][1])

    def _build_simple_card_page(self, kind):
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet("QScrollArea{border:none;background:transparent;}")
        host = QWidget()
        lay = QVBoxLayout(host)
        lay.setContentsMargins(20, 20, 20, 20)
        if kind == "displays":
            card, cl, _, _ = _card("Displays")
            self.disp_table = QTableWidget(0, 5)
            self.disp_table.setHorizontalHeaderLabels(["Display", "Monitor", "Resolution", "GPU", "Primary"])
            _style_table(self.disp_table)
            cl.addWidget(self.disp_table)
            self.disp_note = QLabel("Regra de ouro: todas as saídas do Resolume na GPU dedicada, "
                                    "nunca na iGPU (a vermelho em baixo).")
            self.disp_note.setWordWrap(True)
            self.disp_note.setStyleSheet(f"color:{MUTED};font-size:11px;background:transparent;")
            cl.addWidget(self.disp_note)
            lay.addWidget(card)
        elif kind == "network":
            card, cl, _, _ = _card("Network interfaces")
            self.net_table2 = QTableWidget(0, 6)
            self.net_table2.setHorizontalHeaderLabels(["Name", "Status", "IP", "Mask", "Gateway", "Speed"])
            _style_table(self.net_table2)
            cl.addWidget(self.net_table2)
            lay.addWidget(card)
            out_card, ol, _, _ = _card("ArtNet / NDI / Saídas")
            self.net_art_lbl = QLabel("—")
            self.net_art_lbl.setWordWrap(True)
            self.net_art_lbl.setTextFormat(Qt.RichText)
            self.net_art_lbl.setStyleSheet("color:#DADADA;font-size:12px;background:transparent;")
            ol.addWidget(self.net_art_lbl)
            self.net_cap_lbl = QLabel("Placas de captura/saída: —")
            self.net_cap_lbl.setWordWrap(True)
            self.net_cap_lbl.setStyleSheet(f"color:{MUTED};font-size:12px;background:transparent;")
            ol.addWidget(self.net_cap_lbl)
            lb = QPushButton("Criar loopback NDI")
            lb.setStyleSheet(_btn_css())
            lb.clicked.connect(self.on_ndi_loopback)
            ol.addWidget(lb, 0, Qt.AlignLeft)
            lay.addWidget(out_card)
        elif kind == "resolume":
            card, cl, _, _ = _card("Resolume (OSC / REST)")
            self.reso_table = QTableWidget(0, 2)
            self.reso_table.setHorizontalHeaderLabels(["Campo", "Valor"])
            _style_table(self.reso_table)
            cl.addWidget(self.reso_table)
            row = QHBoxLayout()
            btn = QPushButton("Limpar cache do Resolume")
            btn.setStyleSheet(_btn_css())
            btn.clicked.connect(self.on_clear_cache)
            btn2 = QPushButton("Verificar")
            btn2.setStyleSheet(_btn_css())
            btn2.clicked.connect(self.refresh_reso)
            row.addWidget(btn)
            row.addWidget(btn2)
            row.addStretch(1)
            cl.addLayout(row)
            lay.addWidget(card)
            pref_card, pl, _, _ = _card("Preferências do Resolume")
            self.reso_pref_lbl = QLabel("—")
            self.reso_pref_lbl.setTextFormat(Qt.RichText)
            self.reso_pref_lbl.setWordWrap(True)
            self.reso_pref_lbl.setStyleSheet("color:#DADADA;font-size:12px;background:transparent;")
            pl.addWidget(self.reso_pref_lbl)
            pb = QPushButton("Ler preferences.xml")
            pb.setStyleSheet(_btn_css())
            pb.clicked.connect(self.refresh_prefs)
            pl.addWidget(pb, 0, Qt.AlignLeft)
            lay.addWidget(pref_card)
        lay.addStretch(1)
        scroll.setWidget(host)
        return scroll

    def _run(self, fn, on_result):
        t = ReaderThread(fn)
        t.result_signal.connect(on_result)
        t.finished.connect(lambda tt=t: self._threads.remove(tt) if tt in self._threads else None)
        self._threads.append(t)
        t.start()

    def refresh_gpu_static(self):
        self._run(lambda: (gpu.read_all_gpus(), gpu.read_vram_total_mb()), self._set_gpu_static)

    def _set_gpu_static(self, data):
        self._all_gpus, self._vram_total = data

    def refresh_perf(self):
        if self._show_mode:
            self._run(lambda: (sysinfo.read_cpu(), sysinfo.read_ram()), self._show_perf_light)
            return
        self._run(lambda: (sysinfo.read_cpu(), sysinfo.read_ram(), gpu.read_gpus_full(),
                           gpu.read_displays(), gpu.read_gpu_usage_counters(),
                           gpu.read_adapter_memory()),
                  self._show_perf)

    def _show_perf_light(self, data):
        cpu, ram = data
        self.lbl_cpu_name.setText(cpu.name)
        self.g_cpu_usage.set_value(cpu.usage_pct)
        self.cpu_cores.set_values(cpu.cores)
        self.g_ram.set_value(ram.usage_pct, f"{int(ram.usage_pct)}%")

    def _show_perf(self, data):
        cpu, ram, gpus_full, displays, usage, adapter_mem = data
        all_gpus = self._all_gpus
        vram_total = self._vram_total
        self._populate_gpu_info(all_gpus, displays, cpu.name, usage)
        self.lbl_cpu_name.setText(cpu.name)
        self.g_cpu_usage.set_value(cpu.usage_pct)
        self.cpu_cores.set_values(cpu.cores)
        if cpu.temp_c is None:
            self.g_cpu_temp.set_unknown("—")
        else:
            self.g_cpu_temp.set_value(min(cpu.temp_c, 100), f"{int(cpu.temp_c)}°C")
        self.lbl_ram_sub.setText(f"{ram.total_gib} GiB")
        self.g_ram.set_value(ram.usage_pct, f"{int(ram.usage_pct)}%")
        gpu_name = gpus_full[0]["name"] if gpus_full else (displays[0].gpu if displays else "—")
        self.lbl_gpu_name.setText(gpu_name)
        if gpus_full:
            g = gpus_full[0]
            self.g_gpu_usage.set_value(g["usage"] or 0, f"{int(g['usage'] or 0)}%")
            self.g_gpu_mem.set_value(g["mem"] or 0, f"{int(g['mem'] or 0)}%")
            self.g_gpu_temp.set_value(min(g["temp"] or 0, 100), f"{int(g['temp'] or 0)}°C")
        else:
            u = gpu.pick_gpu_usage(usage)
            if u is None:
                self.g_gpu_usage.set_unknown("N/A")
            else:
                self.g_gpu_usage.set_value(u, f"{int(u)}%")
            used_mb = max(adapter_mem.values()) if adapter_mem else None
            pct = gpu.vram_pct(used_mb, vram_total)
            if pct is not None:
                self.g_gpu_mem.set_value(pct, f"{pct:.0f}%")
            elif used_mb:
                self.g_gpu_mem.set_unknown(f"{used_mb / 1024:.1f} GB")
            else:
                self.g_gpu_mem.set_unknown("—")
            self.g_gpu_temp.set_unknown("—")

    def _populate_gpu_info(self, all_gpus, displays, cpu_name="", usage=None):
        usage = usage or {}
        best = gpu.pick_best_gpu(all_gpus)
        self._best_gpu = best
        golden = ("Regra de ouro: monitor de controlo na iGPU, saídas na dedicada (cablagem). "
                  "O botão força o Resolume a renderizar na dedicada.")
        has_integrated = any(g.get("integrated") for g in all_gpus)
        if not has_integrated and platform_info.cpu_has_igpu(cpu_name):
            self.gpu_rule_lbl.setStyleSheet("color:#E0A93B;font-size:10px;background:transparent;")
            self.gpu_rule_lbl.setText("iGPU do CPU existe mas está INATIVA — ativa 'Integrated Graphics / "
                                      "iGPU Multi-Monitor' no BIOS (e Primary Display = PCIe) para usar a "
                                      "integrada na GUI. " + golden)
        else:
            self.gpu_rule_lbl.setStyleSheet("color:#7A7A7A;font-size:10px;background:transparent;")
            self.gpu_rule_lbl.setText(golden)
        inuse = ""
        for d in displays:
            if d.primary:
                inuse = d.gpu
                break
        lines = []
        for i, g in enumerate(all_gpus):
            tags = []
            u = usage.get(i)
            if u is not None:
                tags.append(f"uso {int(u)}%")
            if best and g["name"] == best["name"]:
                tags.append("<b style='color:#00C2CB'>RECOMENDADA</b>")
            if inuse and (g["name"].lower() in inuse.lower() or inuse.lower() in g["name"].lower()):
                tags.append("<b style='color:#3FB950'>EM USO</b>")
            if g.get("integrated"):
                tags.append("integrada")
            suffix = ("&nbsp; " + " · ".join(tags)) if tags else ""
            lines.append(f"{g['name']}{suffix}")
        self.gpu_list_lbl.setText("<br>".join(lines) if lines else "—")
        if best:
            self.gpu_rec_lbl.setText("Driver recomendado: " + gpu.recommend_driver(best["name"]))

    def on_dedicate_gpu(self):
        guard = actions.require_admin(_is_admin())
        if guard is not None:
            self.gpu_rule_lbl.setText(guard.message + " — abre o Hub como administrador.")
            return
        if not self._arena:
            self.gpu_rule_lbl.setText("Resolume não encontrado nesta máquina para aplicar a regra.")
            return
        res = actions.set_arena_gpu_preference(self._arena[0][1])
        self.gpu_rule_lbl.setText(res.message + "  (GUI na integrada = ligar o monitor de controlo a essa saída.)")

    def refresh_net(self):
        self._run(network.read_nics, self._show_net)
        if hasattr(self, "net_cap_lbl"):
            self._run(network.read_capture_devices, self._show_capture)

    def _show_net(self, nics):
        self.net_table.setRowCount(len(nics))
        for r, n in enumerate(nics):
            self._put(self.net_table, r, 0, n.name)
            st = QTableWidgetItem(str(n.status))
            st.setForeground(Qt.green if str(n.status).lower() in ("up", "ativo") else Qt.red)
            self.net_table.setItem(r, 1, st)
            self._put(self.net_table, r, 2, n.speed)
            self._put(self.net_table, r, 3, n.ipv4 or "-")
            self._put(self.net_table, r, 4, n.mask or "-")
        if hasattr(self, "net_table2"):
            self.net_table2.setRowCount(len(nics))
            for r, n in enumerate(nics):
                for c, v in enumerate([n.name, n.status, n.ipv4 or "-", n.mask or "-",
                                       n.gateway or "-", n.speed]):
                    self._put(self.net_table2, r, c, v)
        if hasattr(self, "net_art_lbl"):
            cnt = network.active_nic_count(nics)
            art = network.guess_artnet_nic(nics)
            parts = [f"NIC do ArtNet (2.x/10.x): <b>{art or 'não detetada'}</b>",
                     f"NICs ativas: {cnt}"]
            if cnt > 1:
                parts.append("<span style='color:#E0A93B'>Mais do que uma NIC ativa — em ArtNet "
                             "broadcast podem entrar em conflito. Isola a rede de luz.</span>")
            self.net_art_lbl.setText("<br>".join(parts))

    def refresh_displays(self):
        self._run(gpu.read_displays, self._show_displays)

    def _show_displays(self, displays):
        if not hasattr(self, "disp_table"):
            return
        rows = [d for d in displays if d.active]
        self.disp_table.setRowCount(len(rows))
        for r, d in enumerate(rows):
            for c, v in enumerate([d.device, d.monitor, f"{d.width}x{d.height}@{d.hz}Hz",
                                   d.gpu, "Sim" if d.primary else ""]):
                self._put(self.disp_table, r, c, v)
            if gpu.is_integrated(d.gpu):
                self.disp_table.item(r, 3).setForeground(QColor("#E24B4A"))

    def refresh_reso(self):
        self._run(lambda: (resolume.check_rest(), resolume.osc_ports()), self._show_reso)
        self.refresh_prefs()

    def _show_reso(self, data):
        if not hasattr(self, "reso_table"):
            return
        st, ports = data
        rows = [("REST", "online" if st.online else "offline"),
                ("Versão", st.version or "—"),
                ("Composição", st.composition or "—"),
                ("OSC in/out", f"{ports['input']} / {ports['output']}")]
        self.reso_table.setRowCount(len(rows))
        for r, (k, v) in enumerate(rows):
            self._put(self.reso_table, r, 0, k)
            self._put(self.reso_table, r, 1, v)

    def on_clear_cache(self):
        res = resolume.clear_resolume_cache()
        if hasattr(self, "reso_table"):
            self.reso_table.setRowCount(1)
            self._put(self.reso_table, 0, 0, "Cache")
            self._put(self.reso_table, 0, 1, res.message)

    def refresh_drives(self):
        self._run(lambda: (platform_info.read_drives(), platform_info.read_volumes()), self._show_drives)

    def _show_drives(self, data):
        drives, volumes = data
        self.drives_table.setRowCount(len(drives))
        for r, d in enumerate(drives):
            for c, v in enumerate([d["name"], d["type"] or "—", d["bus"] or "—", d["size"]]):
                self._put(self.drives_table, r, c, v)
        if self.vol_combo.count() == 0 and volumes:
            for vol in volumes:
                self.vol_combo.addItem(f"{vol['letter']} {vol['label']} ({vol['free']} livres)", vol["letter"])

    def on_disk_test(self):
        if self.vol_combo.count() == 0:
            return
        letter = self.vol_combo.currentData()
        self.disk_result.setStyleSheet(f"color:{MUTED};font-size:11px;background:transparent;")
        self.disk_result.setText(f"A testar {letter}\\ … (256 MB, aguarda alguns segundos)")
        self._run(lambda l=letter: (l, platform_info.benchmark_drive(l + "\\", 256)), self._show_disk_test)

    def _show_disk_test(self, data):
        letter, res = data
        if res["ok"]:
            self.disk_result.setStyleSheet(f"color:{ACCENT};font-size:11px;background:transparent;")
            self.disk_result.setText(f"{letter}  escrita {res['write_mbs']} MB/s · leitura {res['read_mbs']} "
                                     "MB/s (leitura influenciada pela cache do SO)")
        else:
            self.disk_result.setStyleSheet("color:#E24B4A;font-size:11px;background:transparent;")
            self.disk_result.setText(f"{letter}  falhou: {res['msg']}")

    def _build_platform(self):
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet("QScrollArea{border:none;background:transparent;}")
        host = QWidget()
        lay = QVBoxLayout(host)
        lay.setContentsMargins(20, 20, 20, 20)
        lay.setSpacing(16)

        bios_card, bl, _, _ = _card("BIOS & Motherboard")
        self.bios_lbl = QLabel("—")
        self.bios_lbl.setTextFormat(Qt.RichText)
        self.bios_lbl.setStyleSheet("color:#DADADA;font-size:12px;background:transparent;")
        bl.addWidget(self.bios_lbl)
        lay.addWidget(bios_card)

        igpu_card, il, _, _ = _card("GPU integrada (regra de ouro)")
        self.igpu_lbl = QLabel("—")
        self.igpu_lbl.setTextFormat(Qt.RichText)
        self.igpu_lbl.setWordWrap(True)
        self.igpu_lbl.setStyleSheet("color:#DADADA;font-size:12px;background:transparent;")
        il.addWidget(self.igpu_lbl)
        lay.addWidget(igpu_card)

        chk_card, cl, _, _ = _card("Checklist de BIOS (este servidor)")
        self._bios_items = [
            "Integrated Graphics / iGPU Multi-Monitor = Enabled",
            "Primary / Init Display = PCIe (placa dedicada)",
            "C-States desativados",
            "SpeedStep / EIST desativado",
            "Perfil de energia = Performance",
            "BIOS atualizado",
        ]
        self._bios_checks = {}
        saved = platform_info.load_checklist(socket.gethostname())
        for item in self._bios_items:
            cb = ToggleSwitch(item)
            cb.setChecked(bool(saved.get(item)))
            cb.stateChanged.connect(self._save_bios_checklist)
            cl.addWidget(cb)
            self._bios_checks[item] = cb
        lay.addWidget(chk_card)

        lay.addStretch(1)
        scroll.setWidget(host)
        return scroll

    def _save_bios_checklist(self):
        data = {k: cb.isChecked() for k, cb in self._bios_checks.items()}
        platform_info.save_checklist(socket.gethostname(), data)

    def refresh_platform(self):
        self._run(lambda: (platform_info.read_bios(), gpu.read_all_gpus(), sysinfo.read_cpu()),
                  self._show_platform)

    def _show_platform(self, data):
        bios, all_gpus, cpu = data
        self.bios_lbl.setText(
            f"BIOS: {bios['vendor']}  {bios['version']}  ({bios['date'] or '—'})<br>"
            f"Motherboard: {bios['board_vendor']}  {bios['board_product']}")
        has_integrated = any(g.get("integrated") for g in all_gpus)
        capable = platform_info.cpu_has_igpu(cpu.name)
        txt = (f"CPU: {cpu.name}<br>iGPU no CPU: {'Sim' if capable else 'Não'} &nbsp;·&nbsp; "
               f"iGPU ativa: {'Sim' if has_integrated else 'Não'}")
        if capable and not has_integrated:
            txt += ("<br><span style='color:#E0A93B'>Para a regra de ouro: ativa Integrated Graphics / "
                    "iGPU Multi-Monitor = Enabled e Primary Display = PCIe no BIOS, e liga o monitor de "
                    "controlo a uma saída da motherboard.</span>")
        self.igpu_lbl.setText(txt)

    # ---------- Frente A/D: Pronto p/ Show ----------
    def _resolume_exes(self):
        paths = []
        if self._arena:
            paths.append(self._arena[0][1])
        for n in ("Alley.exe", "Wire.exe"):
            p = self._sibling_exe(n)
            if p:
                paths.append(p)
        return paths

    def _build_readiness(self):
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet("QScrollArea{border:none;background:transparent;}")
        host = QWidget()
        lay = QVBoxLayout(host)
        lay.setContentsMargins(20, 20, 20, 20)
        lay.setSpacing(16)

        self.ready_summary = QLabel("A verificar…")
        self.ready_summary.setStyleSheet("color:#FFFFFF;font-size:18px;font-weight:bold;background:transparent;")
        lay.addWidget(self.ready_summary)

        auto_card, al, _, _ = _card("Verificações automáticas")
        self.ready_table = QTableWidget(0, 3)
        self.ready_table.setHorizontalHeaderLabels(["Verificação", "Estado", "Detalhe"])
        _style_table(self.ready_table)
        al.addWidget(self.ready_table)
        row = QHBoxLayout()
        b1 = QPushButton("Re-verificar")
        b1.setStyleSheet(_btn_css())
        b1.clicked.connect(self.refresh_readiness)
        b2 = QPushButton("Aplicar correções automáticas")
        b2.setStyleSheet(_btn_css(primary=True))
        b2.clicked.connect(self.on_apply_fixes)
        row.addWidget(b1)
        row.addWidget(b2)
        row.addStretch(1)
        al.addLayout(row)
        self.ready_fix_lbl = QLabel("")
        self.ready_fix_lbl.setWordWrap(True)
        self.ready_fix_lbl.setStyleSheet(f"color:{MUTED};font-size:11px;background:transparent;")
        al.addWidget(self.ready_fix_lbl)
        lay.addWidget(auto_card)

        man_card, ml, _, _ = _card("Itens manuais (checklist)")
        self._ready_manual_items = [
            "Emuladores EDID em cada saída",
            "Genlock SDI cablado (se canvas único)",
            "OS/utilizador dedicado de show",
            "fps da composição fixado (ex. 60)",
        ]
        self._ready_manual = {}
        saved = platform_info.load_checklist("ready_" + socket.gethostname())
        for it in self._ready_manual_items:
            cb = ToggleSwitch(it)
            cb.setChecked(bool(saved.get(it)))
            cb.stateChanged.connect(self._save_ready_manual)
            ml.addWidget(cb)
            self._ready_manual[it] = cb
        lay.addWidget(man_card)
        lay.addStretch(1)
        scroll.setWidget(host)
        return scroll

    def _save_ready_manual(self):
        data = {k: cb.isChecked() for k, cb in self._ready_manual.items()}
        platform_info.save_checklist("ready_" + socket.gethostname(), data)

    def refresh_readiness(self):
        self._run(self._gather_readiness, self._show_readiness)

    def _gather_readiness(self):
        exes = self._resolume_exes()
        displays = gpu.read_displays()
        nics = network.read_nics()
        return {
            "scheme": actions.read_power_scheme(),
            "cpu_min": actions.read_cpu_min_ac(),
            "hags": actions.read_hags(),
            "fso": actions.read_fullscreen_opt(exes),
            "hc": platform_info.read_high_contrast(),
            "disp": gpu.display_adapter_status(displays),
            "nic": network.active_nic_count(nics),
            "content": self._content_problem,
        }

    _READY_COLORS = {readiness.OK: "#3FB950", readiness.WARN: "#E0A93B",
                     readiness.FAIL: "#E24B4A", readiness.NA: "#7A7A7A",
                     readiness.MANUAL: "#7A7A7A"}

    def _show_readiness(self, d):
        checks = [
            readiness.check_power_plan(d["scheme"]),
            readiness.check_cpu_min(d["cpu_min"]),
            readiness.check_hags(d["hags"]),
            readiness.check_fullscreen_opt(d["fso"]),
            readiness.check_high_contrast(d["hc"]),
            readiness.check_gpu_drives_outputs(d["disp"]),
            readiness.check_single_artnet_nic(d["nic"]),
            readiness.check_content_dxv(d["content"]),
        ]
        self._ready_checks = checks
        overall = readiness.summarize(checks)
        labels = {readiness.OK: "PRONTO", readiness.WARN: "ATENÇÃO", readiness.FAIL: "NÃO PRONTO"}
        self.ready_summary.setStyleSheet(
            f"color:{self._READY_COLORS[overall]};font-size:18px;font-weight:bold;background:transparent;")
        self.ready_summary.setText("Estado: " + labels.get(overall, "—"))
        dot = {readiness.OK: "● OK", readiness.WARN: "● aviso", readiness.FAIL: "● falha",
               readiness.NA: "○ n/d", readiness.MANUAL: "○ manual"}
        self.ready_table.setRowCount(len(checks))
        for r, c in enumerate(checks):
            self._put(self.ready_table, r, 0, c.label)
            it = QTableWidgetItem(dot.get(c.status, c.status))
            it.setForeground(QColor(self._READY_COLORS.get(c.status, "#CCCCCC")))
            self.ready_table.setItem(r, 1, it)
            self._put(self.ready_table, r, 2, c.detail)

    def on_apply_fixes(self):
        guard = actions.require_admin(_is_admin())
        checks = getattr(self, "_ready_checks", [])
        fixes = {c.fix for c in checks if c.status in (readiness.WARN, readiness.FAIL) and c.fix}
        if not fixes:
            self.ready_fix_lbl.setText("Nada a corrigir automaticamente.")
            return
        msgs = []
        if "apply_power" in fixes:
            msgs.append("Energia: requer administrador" if guard else actions.apply_power_plan().message)
        if "disable_hags" in fixes:
            msgs.append("HAGS: requer administrador" if guard else actions.disable_hags().message)
        if "disable_fso" in fixes:
            msgs.append(actions.disable_fullscreen_opt(self._resolume_exes()).message)
        if "fix_theme" in fixes:
            msgs.append(actions.set_performance_theme().message)
        self.ready_fix_lbl.setText(" · ".join(m for m in msgs if m))
        self.refresh_readiness()

    # ---------- Frente D: Conteúdos ----------
    def _mini_lbl(self, t):
        l = QLabel(t)
        l.setStyleSheet(f"color:{MUTED};font-size:12px;background:transparent;")
        return l

    def _build_content(self):
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet("QScrollArea{border:none;background:transparent;}")
        host = QWidget()
        lay = QVBoxLayout(host)
        lay.setContentsMargins(20, 20, 20, 20)
        lay.setSpacing(16)
        card, cl, _, _ = _card("Verificador de conteúdos (DXV / resolução / áudio)")
        top = QHBoxLayout()
        self.content_dir = QLineEdit()
        self.content_dir.setPlaceholderText("Pasta de media…")
        self.content_dir.setStyleSheet("QLineEdit{background:#1E1E1E;border:1px solid #2C2C2C;"
                                       "border-radius:6px;padding:6px 10px;color:#CFCFCF;}")
        pick = QPushButton("Escolher…")
        pick.setStyleSheet(_btn_css())
        pick.clicked.connect(self.on_pick_folder)
        top.addWidget(self.content_dir, 1)
        top.addWidget(pick)
        cl.addLayout(top)
        res = QHBoxLayout()
        res.addWidget(self._mini_lbl("Composição:"))
        self.content_w = QLineEdit("1920")
        self.content_h = QLineEdit("1080")
        for e in (self.content_w, self.content_h):
            e.setFixedWidth(70)
            e.setStyleSheet("QLineEdit{background:#1E1E1E;border:1px solid #2C2C2C;border-radius:6px;"
                            "padding:4px 8px;color:#CFCFCF;}")
        res.addWidget(self.content_w)
        res.addWidget(self._mini_lbl("x"))
        res.addWidget(self.content_h)
        scan = QPushButton("Analisar")
        scan.setStyleSheet(_btn_css(primary=True))
        scan.clicked.connect(self.on_scan_content)
        alley = QPushButton("Abrir no Alley")
        alley.setStyleSheet(_btn_css())
        alley.clicked.connect(lambda: self._start_exe(self._sibling_exe("Alley.exe")))
        res.addSpacing(16)
        res.addWidget(scan)
        res.addWidget(alley)
        res.addStretch(1)
        cl.addLayout(res)
        self.content_table = QTableWidget(0, 4)
        self.content_table.setHorizontalHeaderLabels(["Ficheiro", "Codec", "Resolução", "Problemas"])
        _style_table(self.content_table)
        cl.addWidget(self.content_table)
        self.content_note = QLabel("DXV só o Resolume codifica — aqui sinalizamos; converte no Alley. "
                                   "Precisa do ffprobe (FFmpeg) no PATH.")
        self.content_note.setWordWrap(True)
        self.content_note.setStyleSheet(f"color:{MUTED};font-size:11px;background:transparent;")
        cl.addWidget(self.content_note)
        lay.addWidget(card)
        lay.addStretch(1)
        scroll.setWidget(host)
        return scroll

    def on_pick_folder(self):
        d = QFileDialog.getExistingDirectory(self, "Pasta de media")
        if d:
            self.content_dir.setText(d)

    def on_scan_content(self):
        folder = self.content_dir.text().strip()
        if not folder:
            self.content_note.setText("Escolhe primeiro a pasta de media.")
            return
        try:
            w = int(self.content_w.text())
            h = int(self.content_h.text())
        except ValueError:
            w = h = None
        if not content_check.find_ffprobe():
            self.content_note.setText("ffprobe não está no PATH. Instala o FFmpeg para analisar os ficheiros.")
            return
        self.content_note.setText("A analisar…")
        self._run(lambda: content_check.scan_folder(folder, w, h), self._show_content)

    def _show_content(self, reports):
        self.content_table.setRowCount(len(reports))
        nondxv = content_check.count_problem(reports)
        self._content_problem = nondxv
        for r, rep in enumerate(reports):
            info = rep.get("info") or {}
            codec = info.get("codec_tag") or info.get("codec") or "—"
            resv = f"{info.get('width')}x{info.get('height')}" if info.get("width") else "—"
            probs = "; ".join(desc for _, desc in rep.get("issues", [])) or "OK"
            self._put(self.content_table, r, 0, rep.get("file", ""))
            self._put(self.content_table, r, 1, codec)
            self._put(self.content_table, r, 2, resv)
            it = QTableWidgetItem(probs)
            it.setForeground(QColor("#3FB950") if probs == "OK" else QColor("#E0A93B"))
            self.content_table.setItem(r, 3, it)
        self.content_note.setText(f"{len(reports)} ficheiro(s), {nondxv} com problemas. "
                                  "Converte os marcados no Alley para DXV3.")

    # ---------- Frente B: prefs do Resolume ----------
    def refresh_prefs(self):
        if not hasattr(self, "reso_pref_lbl"):
            return
        self._run(reso_prefs.read_prefs, self._show_prefs)

    def _show_prefs(self, data):
        prefs, path = data
        if not path:
            self.reso_pref_lbl.setText("preferences.xml não encontrado (%APPDATA%\\Resolume Arena).")
            return
        dma = prefs.get("dma_textures")
        dma_s = {True: "ON", False: "OFF", None: "?"}[dma]
        parts = [f"DMA Textures: <b>{dma_s}</b>",
                 f"OSC: {'on' if prefs.get('osc_enabled') else 'off'} · "
                 f"in {prefs.get('osc_in') or '—'} / out {prefs.get('osc_out') or '—'}",
                 f"fps da composição: {prefs.get('comp_fps') or '—'}"]
        rec = reso_prefs.dma_recommendation(dma)
        if rec:
            parts.append(f"<span style='color:#E0A93B'>{rec}</span>")
        self.reso_pref_lbl.setText("<br>".join(parts))

    # ---------- Frente C: saídas de rede ----------
    def _show_capture(self, caps):
        if not hasattr(self, "net_cap_lbl"):
            return
        if caps:
            self.net_cap_lbl.setText(
                "Placas de captura/saída: " + ", ".join(f"{c['name']} ({c['vendor']})" for c in caps) +
                ". AJA tem sync/genlock; a BMD não — usa genlock se o canvas é único.")
        else:
            self.net_cap_lbl.setText("Placas de captura/saída: nenhuma Decklink/AJA detetada.")

    def on_ndi_loopback(self):
        res = actions.create_ndi_loopback()
        self.net_cap_lbl.setText(res.message)

    # ---------- Remote: agente + vista remota ----------
    def _build_remote(self):
        self._agent = agent.StatsAgent()
        self._remote_timer = QTimer(self)
        self._remote_timer.setInterval(3000)
        self._remote_timer.timeout.connect(self._poll_remote)
        _in = ("QLineEdit{background:#1E1E1E;border:1px solid #2C2C2C;border-radius:6px;"
               "padding:6px 10px;color:#CFCFCF;}")
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet("QScrollArea{border:none;background:transparent;}")
        host = QWidget()
        lay = QVBoxLayout(host)
        lay.setContentsMargins(20, 20, 20, 20)
        lay.setSpacing(16)

        a_card, al, _, _ = _card("Agente de stats (servir esta máquina)")
        self.agent_lbl = QLabel("Expõe CPU/RAM/GPU em /stats para monitorizar de outra máquina ou de um "
                                "browser, sem GUI pesada neste servidor. Usar só em rede de show isolada "
                                "(sem autenticação).")
        self.agent_lbl.setWordWrap(True)
        self.agent_lbl.setStyleSheet(f"color:{MUTED};font-size:12px;background:transparent;")
        al.addWidget(self.agent_lbl)
        arow = QHBoxLayout()
        plbl = QLabel("Porta:")
        plbl.setStyleSheet(f"color:{MUTED};font-size:12px;background:transparent;")
        arow.addWidget(plbl)
        self.agent_port = QLineEdit(str(agent.DEFAULT_PORT))
        self.agent_port.setFixedWidth(80)
        self.agent_port.setStyleSheet(_in)
        arow.addWidget(self.agent_port)
        self.agent_toggle = ToggleSwitch("Servir stats")
        self.agent_toggle.stateChanged.connect(self.on_toggle_agent)
        arow.addWidget(self.agent_toggle)
        arow.addStretch(1)
        al.addLayout(arow)
        self.agent_status = QLabel("")
        self.agent_status.setStyleSheet("color:#3FB950;font-size:12px;background:transparent;")
        al.addWidget(self.agent_status)
        lay.addWidget(a_card)

        r_card, rl, _, _ = _card("Ver servidor remoto")
        rrow = QHBoxLayout()
        self.remote_host = QLineEdit()
        self.remote_host.setPlaceholderText("IP do servidor (ex. 10.10.100.10)")
        self.remote_host.setStyleSheet(_in)
        self.remote_port = QLineEdit(str(agent.DEFAULT_PORT))
        self.remote_port.setFixedWidth(80)
        self.remote_port.setStyleSheet(_in)
        self.remote_btn = QPushButton("Ligar")
        self.remote_btn.setStyleSheet(_btn_css(primary=True))
        self.remote_btn.clicked.connect(self.on_remote_connect)
        rrow.addWidget(self.remote_host, 1)
        rrow.addWidget(self.remote_port)
        rrow.addWidget(self.remote_btn)
        rl.addLayout(rrow)
        self.remote_out = QLabel("—")
        self.remote_out.setTextFormat(Qt.RichText)
        self.remote_out.setWordWrap(True)
        self.remote_out.setStyleSheet("color:#DADADA;font-size:13px;background:transparent;")
        rl.addWidget(self.remote_out)
        lay.addWidget(r_card)
        lay.addStretch(1)
        scroll.setWidget(host)
        return scroll

    def on_toggle_agent(self):
        if self.agent_toggle.isChecked():
            try:
                p = int(self.agent_port.text())
            except ValueError:
                p = agent.DEFAULT_PORT
            self._agent.port = p
            ok = self._agent.start()
            if ok:
                self.agent_status.setStyleSheet("color:#3FB950;font-size:12px;background:transparent;")
                self.agent_status.setText(f"● A servir em http://0.0.0.0:{p}/stats")
            else:
                self.agent_status.setStyleSheet("color:#E24B4A;font-size:12px;background:transparent;")
                self.agent_status.setText("Falha a abrir a porta (já em uso?).")
                self.agent_toggle.setChecked(False)
        else:
            self._agent.stop()
            self.agent_status.setStyleSheet(f"color:{MUTED};font-size:12px;background:transparent;")
            self.agent_status.setText("Parado.")

    def on_remote_connect(self):
        if not self.remote_host.text().strip():
            self.remote_out.setText("Indica o IP do servidor.")
            return
        if self.remote_btn.text() == "Ligar":
            self.remote_btn.setText("Desligar")
            self._poll_remote()
            self._remote_timer.start()
        else:
            self.remote_btn.setText("Ligar")
            self._remote_timer.stop()

    def _poll_remote(self):
        host = self.remote_host.text().strip()
        try:
            port = int(self.remote_port.text())
        except ValueError:
            port = agent.DEFAULT_PORT
        self._run(lambda: agent.fetch_stats(host, port), self._show_remote)

    def _show_remote(self, d):
        if not d:
            self.remote_out.setText("<span style='color:#E24B4A'>Sem resposta do servidor.</span>")
            return
        cpu = d.get("cpu", {})
        ram = d.get("ram", {})
        g = d.get("gpu", {})

        def pct(v):
            return "—" if v is None else f"{int(v)}%"

        txt = f"<b>{d.get('host', '?')}</b><br>CPU {pct(cpu.get('usage'))}"
        if cpu.get("temp") is not None:
            txt += f" · {int(cpu['temp'])}°C"
        txt += f"<br>RAM {pct(ram.get('usage'))} de {ram.get('total_gib', '?')} GiB"
        txt += f"<br>GPU {g.get('name', '')} — uso {pct(g.get('usage'))}"
        if g.get("mem") is not None:
            txt += f" · mem {pct(g.get('mem'))}"
        if g.get("temp") is not None:
            txt += f" · {int(g['temp'])}°C"
        self.remote_out.setText(txt)

    def _put(self, table, r, c, text):
        table.setItem(r, c, QTableWidgetItem(str(text)))
