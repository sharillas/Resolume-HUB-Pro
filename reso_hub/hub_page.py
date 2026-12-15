"""Pagina Resolume HUB Pro — layout estilo Pixera Hub."""
import ctypes
import glob
import os
import socket
import subprocess
import sys
import webbrowser

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (QWidget, QHBoxLayout, QVBoxLayout, QLabel,
                               QPushButton, QStackedWidget, QButtonGroup, QFrame,
                               QLineEdit, QComboBox, QListWidget, QTableWidget,
                               QTableWidgetItem, QHeaderView, QScrollArea, QCheckBox)

from . import actions, gpu, network, platform_info, resolume, sysinfo
from .gauge import RingGauge, CoreBars, ACCENT
from .widgets import ReaderThread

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


class HubPage(QWidget):
    def __init__(self, blindagem_widget, manage_scroll, manage_sections, parent=None):
        super().__init__(parent)
        self._threads = []
        self._arena = _find_arena_installs()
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
        self.stack.addWidget(self._build_platform())
        self.stack.addWidget(self._build_manage(blindagem_widget, manage_scroll, manage_sections))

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
        self.refresh_drives()
        self.refresh_platform()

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
        for i, nm in enumerate(["Dashboard", "Displays", "Network", "Resolume", "Plataforma", "Manage"]):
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
            self.refresh_perf(); self.refresh_net(); self.refresh_drives()
        elif idx == 1:
            self.refresh_displays()
        elif idx == 2:
            self.refresh_net()
        elif idx == 3:
            self.refresh_reso()
        elif idx == 4:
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

    def _build_manage(self, blindagem_widget, scroll, sections):
        page = QWidget()
        lay = QHBoxLayout(page)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)
        menu = QListWidget()
        menu.setFixedWidth(230)
        menu.setStyleSheet(
            "QListWidget{background:#141414;border:none;color:#C7C7C7;font-size:13px;outline:0;}"
            "QListWidget::item{padding:12px 18px;}"
            "QListWidget::item:selected{background:#1E1E1E;color:" + ACCENT + ";"
            "border-left:3px solid " + ACCENT + ";}")
        for name, _grp in sections:
            menu.addItem(name)

        def jump(row):
            if 0 <= row < len(sections):
                scroll.ensureWidgetVisible(sections[row][1], 0, 40)

        menu.currentRowChanged.connect(jump)
        lay.addWidget(menu)
        lay.addWidget(blindagem_widget, 1)
        menu.setCurrentRow(0)
        return page

    def _run(self, fn, on_result):
        t = ReaderThread(fn)
        t.result_signal.connect(on_result)
        t.finished.connect(lambda tt=t: self._threads.remove(tt) if tt in self._threads else None)
        self._threads.append(t)
        t.start()

    def refresh_perf(self):
        self._run(lambda: (sysinfo.read_cpu(), sysinfo.read_ram(), gpu.read_gpus_full(),
                           gpu.read_displays(), gpu.read_all_gpus(), gpu.read_gpu_usage_counters()),
                  self._show_perf)

    def _show_perf(self, data):
        cpu, ram, gpus_full, displays, all_gpus, usage = data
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
            u = usage.get(0)
            if u is None:
                self.g_gpu_usage.set_unknown("N/A")
            else:
                self.g_gpu_usage.set_value(u, f"{int(u)}%")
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
            cb = QCheckBox(item)
            cb.setChecked(bool(saved.get(item)))
            cb.stateChanged.connect(self._save_bios_checklist)
            cl.addWidget(cb)
            self._bios_checks[item] = cb
        lay.addWidget(chk_card)

        aja_card, al, _, _ = _card("Software AJA (opcional)")
        self.aja_lbl = QLabel("Para placas AJA (Kona/Io). Coloca o instalador em tools/ ao lado do Hub, "
                              "ou usa o botão para abrir a página oficial da AJA.")
        self.aja_lbl.setWordWrap(True)
        self.aja_lbl.setStyleSheet(f"color:{MUTED};font-size:11px;background:transparent;")
        al.addWidget(self.aja_lbl)
        ajb = QPushButton("Instalar software AJA")
        ajb.setStyleSheet(_btn_css())
        ajb.clicked.connect(self.on_aja)
        al.addWidget(ajb, 0, Qt.AlignLeft)
        lay.addWidget(aja_card)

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

    def _find_aja(self):
        dirs = [os.path.join(os.path.dirname(sys.executable), "tools")]
        if not getattr(sys, "frozen", False):
            dirs.append(os.path.join(os.path.dirname(os.path.abspath(sys.argv[0])), "tools"))
        for d in dirs:
            for pat in AJA_TOOLS_HINTS:
                hits = glob.glob(os.path.join(d, pat))
                if hits:
                    return hits[0]
        return None

    def on_aja(self):
        exe = self._find_aja()
        if exe:
            try:
                subprocess.Popen([exe], cwd=os.path.dirname(exe))
                self.aja_lbl.setText("A iniciar o instalador AJA: " + os.path.basename(exe))
                return
            except OSError:
                pass
        webbrowser.open(AJA_URL)
        self.aja_lbl.setText("Instalador AJA não encontrado em tools/. Abri a página oficial da AJA para download.")

    def _put(self, table, r, c, text):
        table.setItem(r, c, QTableWidgetItem(str(text)))
