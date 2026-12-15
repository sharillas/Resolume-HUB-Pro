"""Pagina Resolume HUB Pro — layout estilo Pixera Hub."""
import ctypes
import os
import socket

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (QWidget, QHBoxLayout, QVBoxLayout, QGridLayout,
                               QLabel, QPushButton, QStackedWidget, QButtonGroup,
                               QFrame, QLineEdit, QTableWidget, QTableWidgetItem,
                               QHeaderView, QScrollArea)

from . import gpu, network, resolume, sysinfo
from .gauge import RingGauge, ACCENT
from .widgets import ReaderThread

_ARENA_PATHS = [
    r"C:\Program Files\Resolume Arena\Arena.exe",
    r"C:\Program Files\Resolume Arena 7\Arena.exe",
]
BG = "#0E0E0E"
CARD = "#1C1C1C"
MUTED = "#9A9A9A"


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


def _primary_ip():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "127.0.0.1"


def _style_table(t):
    t.verticalHeader().setVisible(False)
    t.setEditTriggers(QTableWidget.NoEditTriggers)
    t.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
    t.setStyleSheet(
        "QTableWidget{background:transparent;color:#DADADA;border:none;gridline-color:#2A2A2A;}"
        "QHeaderView::section{background:transparent;color:#9A9A9A;border:none;"
        "border-bottom:1px solid #2A2A2A;padding:6px;}")
    t.setMinimumHeight(160)


def _btn_css():
    return ("QPushButton{background:#242424;border:1px solid #3A3A3A;border-radius:6px;"
            "padding:8px 14px;color:#EDEDED;}QPushButton:hover{border-color:" + ACCENT + ";}")


class HubPage(QWidget):
    def __init__(self, blindagem_widget, parent=None):
        super().__init__(parent)
        self._threads = []
        self.setStyleSheet(f"QWidget{{background:{BG};color:#E6E6E6;}}")

        root = QHBoxLayout(self)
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

        self.stack.addWidget(self._build_dashboard())
        self.stack.addWidget(self._build_simple_card_page("displays"))
        self.stack.addWidget(self._build_simple_card_page("network"))
        self.stack.addWidget(self._build_simple_card_page("resolume"))
        self.stack.addWidget(blindagem_widget)

        self.tabs.buttons()[0].setChecked(True)
        self.stack.setCurrentIndex(0)

        self._timer = QTimer(self)
        self._timer.setInterval(2000)
        self._timer.timeout.connect(self._tick)
        self._timer.start()

        self.refresh_perf()
        self.refresh_net()
        self.refresh_displays()
        self.refresh_reso()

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

        lay.addStretch(1)
        ver = QLabel("Resolume HUB Pro  v1.5")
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
        for i, nm in enumerate(["Dashboard", "Displays", "Network", "Resolume", "Manage"]):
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

    def _on_tab(self, idx):
        self.stack.setCurrentIndex(idx)
        if idx == 0:
            self.refresh_perf(); self.refresh_net()
        elif idx == 1:
            self.refresh_displays()
        elif idx == 2:
            self.refresh_net()
        elif idx == 3:
            self.refresh_reso()

    def _tick(self):
        if self.stack.currentIndex() == 0:
            self.refresh_perf()

    def _build_dashboard(self):
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet("QScrollArea{border:none;background:transparent;}")
        host = QWidget()
        grid = QGridLayout(host)
        grid.setContentsMargins(20, 20, 20, 20)
        grid.setSpacing(16)

        cpu_card, cl, _, self.lbl_cpu_name = _card("CPU", "")
        gl = QHBoxLayout()
        self.g_cpu_usage = RingGauge("Usage")
        self.g_cpu_temp = RingGauge("Temperature")
        gl.addWidget(self.g_cpu_usage)
        gl.addWidget(self.g_cpu_temp)
        gl.addStretch(1)
        cl.addLayout(gl)
        grid.addWidget(cpu_card, 0, 0, 1, 2)

        ram_card, rl, _, self.lbl_ram_sub = _card("RAM", "")
        rgl = QHBoxLayout()
        self.g_ram = RingGauge("Usage")
        rgl.addWidget(self.g_ram)
        rgl.addStretch(1)
        rl.addLayout(rgl)
        grid.addWidget(ram_card, 1, 0)

        gpu_card, pl, _, self.lbl_gpu_name = _card("GPU", "")
        pgl = QHBoxLayout()
        self.g_gpu_usage = RingGauge("Usage")
        self.g_gpu_mem = RingGauge("Memory")
        self.g_gpu_temp = RingGauge("Temp")
        for g in (self.g_gpu_usage, self.g_gpu_mem, self.g_gpu_temp):
            pgl.addWidget(g)
        pgl.addStretch(1)
        pl.addLayout(pgl)
        grid.addWidget(gpu_card, 1, 1)

        net_card, nl, _, _ = _card("Network")
        self.net_table = QTableWidget(0, 5)
        self.net_table.setHorizontalHeaderLabels(["Name", "State", "Speed", "Address", "Subnetmask"])
        _style_table(self.net_table)
        nl.addWidget(self.net_table)
        grid.addWidget(net_card, 2, 0, 1, 2)

        grid.setColumnStretch(0, 1)
        grid.setColumnStretch(1, 1)
        scroll.setWidget(host)
        return scroll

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
            lay.addWidget(card)
        elif kind == "network":
            card, cl, _, _ = _card("Network interfaces")
            self.net_table2 = QTableWidget(0, 6)
            self.net_table2.setHorizontalHeaderLabels(["Name", "Status", "IP", "Mask", "Gateway", "Speed"])
            _style_table(self.net_table2)
            cl.addWidget(self.net_table2)
            lay.addWidget(card)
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
        lay.addStretch(1)
        scroll.setWidget(host)
        return scroll

    def _run(self, fn, on_result):
        t = ReaderThread(fn)
        t.result_signal.connect(on_result)
        t.finished.connect(lambda tt=t: self._threads.remove(tt) if tt in self._threads else None)
        self._threads.append(t)
        t.start()

    def refresh_perf(self):
        self._run(lambda: (sysinfo.read_cpu(), sysinfo.read_ram(),
                           gpu.read_gpus_full(), gpu.read_displays()), self._show_perf)

    def _show_perf(self, data):
        cpu, ram, gpus_full, displays = data
        self.lbl_cpu_name.setText(cpu.name)
        self.g_cpu_usage.set_value(cpu.usage_pct)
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
            self.g_gpu_usage.set_unknown("N/A")
            self.g_gpu_mem.set_unknown("—")
            self.g_gpu_temp.set_unknown("—")

    def refresh_net(self):
        self._run(network.read_nics, self._show_net)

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

    def refresh_reso(self):
        self._run(lambda: (resolume.check_rest(), resolume.osc_ports()), self._show_reso)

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

    def _put(self, table, r, c, text):
        table.setItem(r, c, QTableWidgetItem(str(text)))
