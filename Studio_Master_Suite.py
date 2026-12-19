import sys
import os
import traceback

def handle_exception(exc_type, exc_value, exc_traceback):
    error_msg = "".join(traceback.format_exception(exc_type, exc_value, exc_traceback))
    try:
        with open("crash_log.txt", "w", encoding="utf-8") as f:
            f.write(error_msg)
    except:
        pass
    print(error_msg)

sys.excepthook = handle_exception

import subprocess
import shutil
import webbrowser
import winreg
import ctypes
from PySide6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, 
                             QHBoxLayout, QCheckBox, QPushButton, QLabel, 
                             QGroupBox, QTextEdit, QMessageBox, QScrollArea, 
                             QStackedWidget, QComboBox, QProgressBar, QListWidget,
                             QTableWidget, QTableWidgetItem, QFileDialog, QHeaderView, QLineEdit)
from PySide6.QtCore import Qt, QThread, Signal
from PySide6.QtGui import QFont, QIcon


def _resource(rel):
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, rel)

def reg_write(root_hive, subkey, value_name, value, reg_type):
    key = winreg.CreateKeyEx(root_hive, subkey, 0, winreg.KEY_SET_VALUE)
    winreg.SetValueEx(key, value_name, 0, reg_type, value)
    winreg.CloseKey(key)

def reg_read(root_hive, subkey, value_name):
    try:
        key = winreg.OpenKey(root_hive, subkey, 0, winreg.KEY_READ)
        val, _ = winreg.QueryValueEx(key, value_name)
        winreg.CloseKey(key)
        return val
    except OSError:
        return None

def reg_key_exists(root_hive, subkey):
    try:
        key = winreg.OpenKey(root_hive, subkey, 0, winreg.KEY_READ)
        winreg.CloseKey(key)
        return True
    except OSError:
        return False

def is_admin():
    try:
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception:
        return False

class WorkerThread(QThread):
    log_signal = Signal(str, int)
    finished_signal = Signal()

    def __init__(self, tasks):
        super().__init__()
        self.tasks = tasks

    def run(self):
        startupinfo = None
        creationflags = 0
        if os.name == 'nt':
            startupinfo = subprocess.STARTUPINFO()
            startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
            startupinfo.wShowWindow = subprocess.SW_HIDE
            creationflags = 0x08000000  # CREATE_NO_WINDOW

        total = len(self.tasks)
        for index, (name, cmd_func) in enumerate(self.tasks):
            progress_val = int(((index + 1) / total) * 100)
            self.log_signal.emit(f"⏳ Executando: {name}...", progress_val)
            try:
                if callable(cmd_func):
                    cmd_func(lambda msg: self.log_signal.emit(msg, progress_val))
                else:
                    result = subprocess.run(
                        ["powershell", "-Command", cmd_func], 
                        capture_output=True, 
                        text=True, 
                        shell=False,
                        startupinfo=startupinfo,
                        creationflags=creationflags
                    )
                    if result.returncode == 0:
                        self.log_signal.emit(f"✅ {name}: Sucesso!", progress_val)
                    else:
                        err_out = result.stderr.strip()
                        if "Access is denied" in err_out or "Acesso negado" in err_out:
                            self.log_signal.emit(f"⚠️ {name}: Proteção Tamper do Windows ativa (Requer desativação manual na UI se necessário).", progress_val)
                        else:
                            self.log_signal.emit(f"❌ {name}: Aviso -> {err_out}", progress_val)
            except OSError as e:
                if getattr(e, 'winerror', None) == 5:
                    self.log_signal.emit(f"⚠️ {name}: Bloqueado pelo Windows (Access Denied). Execute como Administrador / verifique Proteção Tamper do Defender.", progress_val)
                else:
                    self.log_signal.emit(f"❌ Erro ao executar {name}: {str(e)}", progress_val)
            except Exception as e:
                self.log_signal.emit(f"❌ Erro ao executar {name}: {str(e)}", progress_val)
        
        self.log_signal.emit("✨ Processo Concluído com Sucesso!", 100)
        self.finished_signal.emit()

class MasterStudioOptimizer(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Resolume HUB Pro")
        try:
            self.setWindowIcon(QIcon(_resource(os.path.join("assets", "reso_hub.png"))))
        except Exception:
            pass
        self.resize(850, 700)
        
        self.setStyleSheet("""
            QMainWindow, QWidget {
                background-color: #191B1F;
                color: #E1E4E8;
                font-family: 'Segoe UI', -apple-system, sans-serif;
                font-size: 13px;
            }
            QScrollArea {
                border: none;
                background-color: #191B1F;
            }
            #scrollContent {
                background-color: #191B1F;
            }
            QScrollBar:vertical {
                border: none;
                background-color: #15171A;
                width: 8px;
                border-radius: 4px;
                margin: 0px;
            }
            QScrollBar::handle:vertical {
                background-color: #343A46;
                min-height: 30px;
                border-radius: 4px;
            }
            QScrollBar::handle:vertical:hover {
                background-color: #4C9BE8;
            }
            QScrollBar::sub-line:vertical, QScrollBar::add-line:vertical {
                height: 0px;
                background: none;
            }
            QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {
                background: none;
            }
            QGroupBox {
                background-color: #212429;
                border: 1px solid #2D3139;
                border-radius: 8px;
                margin-top: 18px;
                padding-top: 14px;
                padding-bottom: 12px;
                padding-left: 14px;
                padding-right: 14px;
                font-weight: 600;
                color: #E1E4E8;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                subcontrol-position: top left;
                left: 12px;
                top: 0px;
                padding: 2px 8px;
                background-color: #212429;
                border: 1px solid #2D3139;
                border-radius: 4px;
                color: #4C9BE8;
                font-size: 12px;
                font-weight: bold;
                letter-spacing: 0.5px;
            }
            QCheckBox {
                spacing: 0px;
                color: #C2C7D0;
                background-color: transparent;
            }
            QCheckBox::indicator {
                width: 0px;
                height: 0px;
            }
            QPushButton {
                background-color: #2F343D;
                color: #E1E4E8;
                font-weight: 600;
                font-size: 13px;
                border-radius: 6px;
                padding: 10px 16px;
                border: 1px solid #3F444E;
            }
            QPushButton:hover {
                background-color: #3F444E;
                color: #FFFFFF;
                border-color: #4C9BE8;
            }
            QPushButton:pressed {
                background-color: #242830;
            }
            QPushButton#btnAction {
                background-color: #2563EB;
                color: #FFFFFF;
                font-size: 14px;
                font-weight: bold;
                border: none;
                padding: 14px;
            }
            QPushButton#btnAction:hover {
                background-color: #1D4ED8;
            }
            QPushButton#btnBack {
                background-color: #374151;
                color: #FFFFFF;
                border: none;
            }
            QPushButton#btnBack:hover {
                background-color: #4B5563;
            }
            QComboBox {
                background-color: #212429;
                border: 1px solid #3F444E;
                border-radius: 6px;
                padding: 8px 12px;
                color: #FFFFFF;
                font-weight: bold;
            }
            QComboBox QAbstractItemView {
                background-color: #212429;
                color: #FFFFFF;
                selection-background-color: #2563EB;
                border: 1px solid #3F444E;
            }
            QProgressBar {
                background-color: #131518;
                border: 1px solid #2D3139;
                border-radius: 6px;
                text-align: center;
                color: #FFFFFF;
                font-weight: bold;
                height: 22px;
            }
            QProgressBar::chunk {
                background-color: #2563EB;
                border-radius: 5px;
            }
            QTextEdit {
                background-color: #131518;
                border: 1px solid #2D3139;
                border-radius: 6px;
                font-family: 'Consolas', monospace;
                font-size: 12px;
                color: #8B949E;
                padding: 10px;
            }
        """)

        self.stacked_widget = QStackedWidget()
        self.setCentralWidget(self.stacked_widget)

        self.init_home_page()
        self.init_optimizer_page()
        from reso_hub.hub_page import HubPage
        from reso_hub import gpu as _gpu
        self.hub_page = HubPage(self.optimizer_page)
        self.stacked_widget.addWidget(self.hub_page)
        self.gpu_mode = "nvidia" if _gpu.find_nvidia_smi() else "amd"
        self.resize(1180, 820)
        self.stacked_widget.setCurrentIndex(1)

    def init_home_page(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setAlignment(Qt.AlignCenter)
        layout.setSpacing(20)

        title = QLabel("RESOLUME HUB PRO")
        title.setFont(QFont("Segoe UI", 22, QFont.Bold))
        title.setStyleSheet("color: #FFFFFF; letter-spacing: 1px; background: transparent;")
        title.setAlignment(Qt.AlignCenter)

        subtitle = QLabel("Selecione o perfil de hardware para o Windows 11 Pro for Workstations:")
        subtitle.setStyleSheet("color: #8B949E; font-size: 14px; background: transparent;")
        subtitle.setAlignment(Qt.AlignCenter)

        self.gpu_combo = QComboBox()
        self.gpu_combo.addItems([
            "NVIDIA RTX A4000 / Quadro / Studio Enterprise",
            "AMD Radeon Pro W6800 / Workstation Enterprise",
            "NVIDIA GeForce GTX 1060 (Notebook / Portátil)"
        ])
        self.gpu_combo.setFixedWidth(450)
        self.gpu_combo.setFixedHeight(40)

        btn_start = QPushButton("ABRIR RESO HUB")
        btn_start.setObjectName("btnAction")
        btn_start.setFixedWidth(450)
        btn_start.setFixedHeight(45)
        btn_start.clicked.connect(self.go_to_optimizer)

        layout.addWidget(title)
        layout.addWidget(subtitle)
        layout.addWidget(self.gpu_combo, 0, Qt.AlignCenter)
        layout.addWidget(btn_start, 0, Qt.AlignCenter)

        self.stacked_widget.addWidget(page)

    def _mbtn(self):
        return ("QPushButton{background:#242424;border:1px solid #3A3A3A;border-radius:6px;"
                "padding:8px 14px;color:#EDEDED;}QPushButton:hover{border-color:#00C2CB;}")

    def _mk_toggle(self, text, checked=True):
        from reso_hub.widgets import ToggleSwitch
        t = ToggleSwitch(text)
        t.setChecked(checked)
        return t

    def _mk_panel(self, title, items):
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet("QScrollArea{border:none;background:transparent;}")
        inner = QWidget()
        l = QVBoxLayout(inner)
        l.setContentsMargins(26, 22, 26, 22)
        l.setSpacing(12)
        h = QLabel(title)
        h.setStyleSheet("color:#FFFFFF;font-size:16px;font-weight:bold;background:transparent;")
        l.addWidget(h)
        for it in items:
            if isinstance(it, str):
                lb = QLabel(it)
                lb.setWordWrap(True)
                lb.setStyleSheet("color:#9A9A9A;font-size:12px;background:transparent;")
                l.addWidget(lb)
            else:
                l.addWidget(it)
        l.addStretch(1)
        scroll.setWidget(inner)
        return scroll

    def init_optimizer_page(self):
        ACC = "#00C2CB"
        page = QWidget()
        page.setStyleSheet("QWidget{background:#0E0E0E;color:#E6E6E6;}")
        root = QHBoxLayout(page)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        self.manage_menu = QListWidget()
        self.manage_menu.setFixedWidth(240)
        self.manage_menu.setStyleSheet(
            "QListWidget{background:#141414;border:none;color:#C7C7C7;font-size:13px;outline:0;}"
            "QListWidget::item{padding:12px 18px;}"
            "QListWidget::item:selected{background:#1E1E1E;color:" + ACC + ";border-left:3px solid " + ACC + ";}")
        root.addWidget(self.manage_menu)

        rightw = QWidget()
        right = QVBoxLayout(rightw)
        right.setContentsMargins(0, 0, 0, 0)
        right.setSpacing(0)
        self.manage_stack = QStackedWidget()
        right.addWidget(self.manage_stack, 1)
        root.addWidget(rightw, 1)

        self.chk_power = self._mk_toggle("Plano de Energia 'Desempenho Máximo' (Ultimate Performance)")
        self.chk_mpo = self._mk_toggle("Desativar MPO (Multiplane Overlay — elimina stuttering de vídeo)")
        self.chk_priority = self._mk_toggle("Ajustar Win32PrioritySeparation (prioridade de threads)")
        self.chk_pagefile = self._mk_toggle("Pagefile fixo em 16GB no C:\\")
        self.chk_bsod = self._mk_toggle("Desativar reinício automático em BSOD")
        p1 = self._mk_panel("Sistema & Kernel", [self.chk_power, self.chk_mpo, self.chk_priority,
                                                 self.chk_pagefile, self.chk_bsod])

        self.chk_clean_cache = self._mk_toggle("Limpeza profunda (Resolume Cache + Temp Windows + DirectX Shaders)")
        p2 = self._mk_panel("Limpeza de Cache", [self.chk_clean_cache])

        self.chk_eee = self._mk_toggle("Desativar Energy Efficient Ethernet (previne jitter DMX/rede)")
        p3 = self._mk_panel("Rede & Protocolos (ArtNet / sACN / NDI)", [self.chk_eee])

        self.chk_uwp = self._mk_toggle("Remover apps UWP nativos (Xbox, Cortana, Maps, Skype, Zune…)")
        self.chk_onedrive = self._mk_toggle("Encerrar e desativar Microsoft OneDrive")
        self.chk_update_block = self._mk_toggle("Bloquear o serviço Windows Update (wuauserv)")
        self.chk_defender = self._mk_toggle("Políticas de desativação do Windows Defender")
        p4 = self._mk_panel("Debloat & Defender", [self.chk_uwp, self.chk_onedrive,
                                                   self.chk_update_block, self.chk_defender])

        self.chk_gpu_power = self._mk_toggle("Forçar máximo desempenho energético na GPU dedicada")
        self.chk_hags = self._mk_toggle("Desativar HAGS (Hardware-Accelerated GPU Scheduling)")
        self.chk_gamebar = self._mk_toggle("Corrigir Game Bar / GameDVR ao abrir o Resolume Arena")
        p5 = self._mk_panel("GPU & Render", [self.chk_gpu_power, self.chk_hags, self.chk_gamebar])

        self.btn_drv_backup = QPushButton("💾 Backup de Drivers")
        self.btn_drv_backup.setStyleSheet(self._mbtn())
        self.btn_drv_backup.clicked.connect(self.run_driver_backup)
        self.btn_drv_restore = QPushButton("🔧 Restaurar Drivers")
        self.btn_drv_restore.setStyleSheet(self._mbtn())
        self.btn_drv_restore.clicked.connect(self.run_driver_restore)
        drv_row = QWidget()
        drl = QHBoxLayout(drv_row)
        drl.setContentsMargins(0, 0, 0, 0)
        drl.addWidget(self.btn_drv_backup)
        drl.addWidget(self.btn_drv_restore)
        drl.addStretch(1)
        p6 = self._mk_panel("Drivers (backup & clonagem)",
                            ["Exporta todos os drivers (DISM) para C:\\Drivers_Backup. Copia a pasta para um "
                             "PC idêntico e clica em Restaurar.", drv_row])

        self.chk_tamper = self._mk_toggle("Desativar Proteção Tamper (ver instruções no log se bloqueada)")
        self.chk_kill_defender = self._mk_toggle("Matar Windows Defender (serviços, RT e políticas)")
        self.chk_smartscreen = self._mk_toggle("Desativar SmartScreen (Explorer, Edge e Apps)")
        self.chk_sac = self._mk_toggle("Desativar Smart App Control (requer reinício)")
        self.chk_sechealth = self._mk_toggle("Remover Windows Security e silenciar Security Center")
        self.chk_vbs = self._mk_toggle("Desativar Core Isolation / VBS / Memory Integrity (requer reinício)")
        self.chk_sounds = self._mk_toggle("Silenciar sons do sistema (esquema 'Sem Sons')")
        self.chk_firewall = self._mk_toggle("Desativar Windows Firewall (só redes de show isoladas)", False)
        self.chk_uac = self._mk_toggle("UAC: elevar sem prompt (administração silenciosa)", False)
        p7 = self._mk_panel("Segurança & Silêncio",
                            [self.chk_tamper, self.chk_kill_defender, self.chk_smartscreen, self.chk_sac,
                             self.chk_sechealth, self.chk_vbs, self.chk_sounds, self.chk_firewall, self.chk_uac])

        self.chk_pwplan_rt = self._mk_toggle("Power Plan tempo real (CPU min 100%, boost agressivo, PCIe/USB)")
        self.chk_throttling = self._mk_toggle("Desativar Power Throttling do Windows")
        self.chk_multimedia = self._mk_toggle("Perfil Multimédia (SystemResponsiveness=10, NetworkThrottling máx)")
        self.chk_netdpc = self._mk_toggle("Otimizar placas de rede (Interrupt Moderation OFF, WoL OFF)")
        self.chk_wifi_off = self._mk_toggle("Desativar Wi-Fi/Bluetooth (reduz DPC — usa cabo)", False)
        self.chk_dptf = self._mk_toggle("Desativar Intel DPTF (termal) — elimina ISR do esif_lf.sys")
        self.chk_atk = self._mk_toggle("Desativar serviços ASUS (ATK/Hotkeys) — reduz ACPI/WDF")
        self.chk_latency_notes = self._mk_toggle("Mostrar recomendações BIOS/drivers para latência baixa")
        p8 = self._mk_panel("Latência DPC/ISR",
                            [self.chk_pwplan_rt, self.chk_throttling, self.chk_multimedia, self.chk_netdpc,
                             self.chk_wifi_off, self.chk_dptf, self.chk_atk, self.chk_latency_notes])

        p9 = self._build_edid_panel()
        p10 = self._build_autostart_panel()

        for name, pw in [("Sistema & Kernel", p1), ("Limpeza de Cache", p2), ("Rede & Protocolos", p3),
                         ("Debloat & Defender", p4), ("GPU & Render", p5), ("Drivers", p6),
                         ("Segurança & Silêncio", p7), ("Latência DPC/ISR", p8),
                         ("EDID & Sync", p9), ("Arranque", p10)]:
            self.manage_menu.addItem(name)
            self.manage_stack.addWidget(pw)
        self.manage_menu.currentRowChanged.connect(self.manage_stack.setCurrentIndex)
        self.manage_menu.setCurrentRow(0)

        self.manage_menu.currentRowChanged.connect(self._on_manage_section)
        self._section_order = ["Sistema & Kernel", "Limpeza de Cache", "Rede & Protocolos",
                               "Debloat & Defender", "GPU & Render", "Drivers",
                               "Segurança & Silêncio", "Latência DPC/ISR", "EDID & Sync", "Arranque"]
        self._section_checks = {
            0: ["chk_power", "chk_mpo", "chk_priority", "chk_pagefile", "chk_bsod"],
            1: ["chk_clean_cache"],
            2: ["chk_eee"],
            3: ["chk_uwp", "chk_onedrive", "chk_update_block", "chk_defender"],
            4: ["chk_gpu_power", "chk_hags", "chk_gamebar"],
            5: [],
            6: ["chk_tamper", "chk_kill_defender", "chk_smartscreen", "chk_sac",
                "chk_sechealth", "chk_vbs", "chk_sounds", "chk_firewall", "chk_uac"],
            7: ["chk_pwplan_rt", "chk_throttling", "chk_multimedia", "chk_netdpc",
                "chk_wifi_off", "chk_dptf", "chk_atk", "chk_latency_notes"],
        }
        self._all_check_names = [n for lst in self._section_checks.values() for n in lst]

        footer = QWidget()
        footer.setStyleSheet("QWidget{background:#121212;}")
        fl = QVBoxLayout(footer)
        fl.setContentsMargins(20, 10, 20, 14)
        fl.setSpacing(8)
        self.progress_bar = QProgressBar()
        self.progress_bar.setValue(0)
        self.progress_bar.setStyleSheet(
            "QProgressBar{background:#131518;border:1px solid #2D3139;border-radius:6px;text-align:center;"
            "color:#FFFFFF;height:20px;}QProgressBar::chunk{background:" + ACC + ";border-radius:5px;}")
        fl.addWidget(self.progress_bar)
        self.log_box = QTextEdit()
        self.log_box.setReadOnly(True)
        self.log_box.setFixedHeight(88)
        self.log_box.setStyleSheet("QTextEdit{background:#131518;border:1px solid #2D3139;border-radius:6px;"
                                   "color:#8B949E;font-family:Consolas;font-size:12px;padding:8px;}")
        fl.addWidget(self.log_box)
        act = QHBoxLayout()
        act.addStretch(1)
        self.btn_run = QPushButton("EXECUTAR SECÇÃO")
        self.btn_run.setStyleSheet("QPushButton{background:" + ACC + ";color:#06343A;font-weight:bold;border:none;"
                                   "border-radius:6px;padding:12px 20px;}QPushButton:hover{background:#22D3DB;}"
                                   "QPushButton:disabled{background:#2A2A2A;color:#777777;}")
        self.btn_run.clicked.connect(self.run_optimizations)
        act.addWidget(self.btn_run)
        fl.addLayout(act)
        right.addWidget(footer)
        self.manage_menu.currentRowChanged.connect(self._update_run_button)
        self._update_run_button(self.manage_menu.currentRow())

        self.optimizer_page = page

    def _update_run_button(self, row):
        checks = getattr(self, "_section_checks", {}).get(row, [])
        order = getattr(self, "_section_order", [])
        if not checks:
            self.btn_run.setEnabled(False)
            self.btn_run.setText("USA OS BOTÕES ACIMA")
        else:
            self.btn_run.setEnabled(True)
            label = order[row] if 0 <= row < len(order) else "SECÇÃO"
            self.btn_run.setText("EXECUTAR: " + label.upper().replace("&", "&&"))

    def _build_edid_panel(self):
        from PySide6.QtWidgets import QAbstractItemView
        page = QWidget()
        page.setStyleSheet("QWidget{background:#0E0E0E;color:#E6E6E6;}")
        lay = QVBoxLayout(page)
        lay.setContentsMargins(26, 22, 26, 22)
        lay.setSpacing(12)
        h = QLabel("EDID & Sincronização")
        h.setStyleSheet("color:#FFFFFF;font-size:16px;font-weight:bold;background:transparent;")
        lay.addWidget(h)
        sub = QLabel("Exporta, força (override) ou descarrega EDIDs das saídas ligadas. Forçar só tem "
                     "efeito após reconectar o monitor ou reiniciar. O framelock/sync real fica no "
                     "painel NVIDIA/AMD.")
        sub.setWordWrap(True)
        sub.setStyleSheet("color:#9A9A9A;font-size:12px;background:transparent;")
        lay.addWidget(sub)

        self.edid_table = QTableWidget(0, 4)
        self.edid_table.setHorizontalHeaderLabels(["Monitor", "Fabricante", "Resolução pref.", "Estado"])
        self.edid_table.setStyleSheet(
            "QTableWidget{background:#131518;border:1px solid #2D3139;border-radius:6px;gridline-color:#23262B;}"
            "QHeaderView::section{background:#15181C;color:#9FB0C3;border:none;padding:6px;}"
            "QTableWidget::item{padding:4px;color:#DADADA;}")
        self.edid_table.horizontalHeader().setStretchLastSection(True)
        self.edid_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.edid_table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.edid_table.verticalHeader().setVisible(False)
        lay.addWidget(self.edid_table, 1)

        row = QHBoxLayout()
        buttons = [
            ("Exportar EDIDs → pasta", self.on_export_edids),
            ("Fixar EDID atual (Burn)", self.on_burn_edid),
            ("Forçar EDID de ficheiro…", self.on_load_edid),
            ("Descarregar TODOS os overrides", self.on_unload_edids),
            ("Reset aos displays", self.on_reset_displays),
            ("Atualizar", self.refresh_edid),
        ]
        for text, fn in buttons:
            b = QPushButton(text)
            b.setStyleSheet(self._mbtn())
            b.clicked.connect(fn)
            row.addWidget(b)
        row.addStretch(1)
        lay.addLayout(row)
        self.edid_note = QLabel("")
        self.edid_note.setWordWrap(True)
        self.edid_note.setStyleSheet("color:#9A9A9A;font-size:11px;background:transparent;")
        lay.addWidget(self.edid_note)
        self._edid_rows = []

        # --- Sincronismo (estado; genlock real requer placa de sync + NVAPI/ADL) ---
        sync_head = QLabel("Sincronismo (sync / genlock)")
        sync_head.setStyleSheet("color:#FFFFFF;font-size:14px;font-weight:bold;background:transparent;")
        lay.addWidget(sync_head)
        self.sync_lbl = QLabel("Placa de sync: a verificar…")
        self.sync_lbl.setTextFormat(Qt.RichText)
        self.sync_lbl.setWordWrap(True)
        self.sync_lbl.setStyleSheet("color:#DADADA;font-size:12px;background:transparent;")
        lay.addWidget(self.sync_lbl)
        srow = QHBoxLayout()
        srow.addWidget(self._mini("Modo:"))
        self.sync_mode = QComboBox()
        self.sync_mode.addItems(["Disabled", "Local", "Framelock", "Genlock"])
        self.sync_mode.setStyleSheet("QComboBox{background:#1E1E1E;border:1px solid #2C2C2C;"
                                     "border-radius:6px;padding:4px 10px;color:#CFCFCF;}")
        srow.addWidget(self.sync_mode)
        self.sync_restore = self._mk_toggle("Restore on service start", False)
        srow.addWidget(self.sync_restore)
        bsync = QPushButton("Aplicar / abrir painel")
        bsync.setStyleSheet(self._mbtn())
        bsync.clicked.connect(self.on_apply_sync)
        srow.addWidget(bsync)
        srow.addStretch(1)
        lay.addLayout(srow)
        self.sync_note = QLabel("O genlock/framelock real precisa de placa de sync (NVIDIA Quadro Sync / "
                                "AMD S400) e NVAPI/ADL. Por agora mostra o estado e abre o painel do "
                                "fabricante; a escolha fica guardada como intenção.")
        self.sync_note.setWordWrap(True)
        self.sync_note.setStyleSheet("color:#7A7A7A;font-size:11px;background:transparent;")
        lay.addWidget(self.sync_note)

        # --- Gerador de Golden EDID (CVT-RB) ---
        self._golden_edid = None
        gen_head = QLabel("Gerador de Golden EDID (CVT-RB)")
        gen_head.setStyleSheet("color:#FFFFFF;font-size:14px;font-weight:bold;background:transparent;")
        lay.addWidget(gen_head)
        _inp = ("QLineEdit{background:#1E1E1E;border:1px solid #2C2C2C;border-radius:6px;"
                "padding:4px 8px;color:#DADADA;}")
        self.ge_h = QLineEdit("2304"); self.ge_v = QLineEdit("1152"); self.ge_r = QLineEdit("50")
        self.ge_name = QLineEdit("NGT-LED"); self.ge_mfg = QLineEdit("NGT")
        grow = QHBoxLayout()
        for lbl, w, wid in [("H:", self.ge_h, 64), ("V:", self.ge_v, 64), ("Hz:", self.ge_r, 48),
                            ("Nome:", self.ge_name, 120), ("ID:", self.ge_mfg, 56)]:
            grow.addWidget(self._mini(lbl))
            w.setFixedWidth(wid); w.setStyleSheet(_inp); grow.addWidget(w)
        self.ge_cta = self._mk_toggle("Extensão CTA-861", True)
        grow.addWidget(self.ge_cta)
        grow.addStretch(1)
        lay.addLayout(grow)
        grow2 = QHBoxLayout()
        bgen = QPushButton("Gerar + guardar .bin"); bgen.setStyleSheet(self._mbtn())
        bgen.clicked.connect(self.on_generate_edid)
        bapply = QPushButton("Aplicar Golden a TODAS as saídas"); bapply.setStyleSheet(self._mbtn())
        bapply.clicked.connect(self.on_apply_golden)
        grow2.addWidget(bgen); grow2.addWidget(bapply); grow2.addStretch(1)
        lay.addLayout(grow2)
        self.ge_note = QLabel("")
        self.ge_note.setWordWrap(True)
        self.ge_note.setStyleSheet("color:#9A9A9A;font-size:11px;background:transparent;")
        lay.addWidget(self.ge_note)

        info = QLabel(
            "<b>Como funciona a sincronização de saídas</b><br>"
            "<b>1 &middot; Dentro da MESMA GPU (dá por software):</b> para várias saídas baterem certo "
            "têm de usar <b>exatamente o mesmo timing de vídeo</b> (mesma resolução, refresh e pixel "
            "clock). O <b>mesmo EDID</b> é a forma fiável de garantir esse timing igual — sobretudo com "
            "processadores de LED, que mandam EDIDs diferentes entre portas. Para ficar numa superfície "
            "única e coerente, ativa o <b>NVIDIA Mosaic</b> (placas Pro/RTX PRO) ou o <b>AMD Eyefinity</b>. "
            "Ex.: numa RTX PRO com 3 saídas → mesmo EDID + mesmo timing + Mosaic = as 3 coerentes, sem "
            "placa de sync.<br>"
            "<b>2 &middot; Entre GPUs ou servidores (só hardware):</b> framelock por daisy-chain exige "
            "<b>Quadro Sync</b> (NVIDIA) ou <b>AMD S400</b>. O painel controla, a placa faz o trabalho.<br>"
            "<b>3 &middot; Travado a referência externa / genlock (só hardware):</b> house sync / tri-level "
            "pela entrada BNC da sync card. Nenhum software trava o pixel clock a um sinal externo.<br>"
            "<i>Nota:</i> o \u201cG-Sync\u201d de gaming (refresh variável) n&atilde;o tem a ver com isto \u2014 "
            "o que interessa aqui &eacute; o framelock/genlock profissional.")
        info.setTextFormat(Qt.RichText)
        info.setWordWrap(True)
        info.setStyleSheet(
            "QLabel{color:#C4CEDA;font-size:11px;background:#121922;border:1px solid #243244;"
            "border-radius:6px;padding:10px 12px;}")
        lay.addWidget(info)
        return page

    def _mini(self, t):
        l = QLabel(t)
        l.setStyleSheet("color:#9A9A9A;font-size:12px;background:transparent;")
        return l

    def refresh_edid(self):
        from reso_hub import edid
        try:
            rows = edid.read_display_edids(connected_only=True)
        except Exception as e:
            self.edid_note.setText(f"Falha a ler EDIDs: {e}")
            return
        self._edid_rows = rows
        self.edid_table.setRowCount(len(rows))
        for r, d in enumerate(rows):
            estado = "EDID forçado" if d.get("override") else "Monitor ligado"
            vals = [d.get("monitor", ""), d.get("manufacturer", "?"),
                    f"{d.get('width', '?')}x{d.get('height', '?')}", estado]
            for c, v in enumerate(vals):
                self.edid_table.setItem(r, c, QTableWidgetItem(str(v)))
        self.edid_note.setText(f"{len(rows)} saída(s) ligada(s). Exportar/Burn é seguro; forçar/descarregar/"
                               "reset precisa de administrador e de reinício para aplicar.")
        try:
            syncs = edid.read_sync_devices()
        except Exception:
            syncs = []
        if syncs:
            self.sync_lbl.setText("Placa de sync: <b>" +
                                  ", ".join(s["kind"] for s in syncs) + "</b> detetada.")
        else:
            self.sync_lbl.setText("Placa de sync: <b>não detetada</b> (sem Quadro Sync / AMD S400). "
                                  "Genlock indisponível nesta máquina.")

    def on_export_edids(self):
        from reso_hub import edid
        if not self._edid_rows:
            self.refresh_edid()
        folder = QFileDialog.getExistingDirectory(self, "Pasta para exportar os EDIDs")
        if not folder:
            return
        n = 0
        for d in self._edid_rows:
            name = f"{d.get('manufacturer', 'EDID')}_{d.get('monitor', '')}.bin"
            ok, _ = edid.export_edid(d["edid_hex"], os.path.join(folder, name))
            if ok:
                n += 1
        self.edid_note.setText(f"Exportados {n} EDID(s) para {folder}")

    def on_unload_edids(self):
        from reso_hub import edid
        if not is_admin():
            self.edid_note.setText("Requer administrador. Abre o Hub como administrador.")
            return
        reply = QMessageBox.question(self, "Descarregar overrides",
                                     "Remove TODOS os overrides de EDID (volta ao EDID nativo dos "
                                     "monitores). Continuar?")
        if reply != QMessageBox.Yes:
            return
        removed, _ = edid.unload_all_overrides()
        self.edid_note.setText(f"{removed} override(s) removido(s). Reconecta o monitor ou reinicia "
                               "para aplicar.")
        self.refresh_edid()

    def on_load_edid(self):
        from reso_hub import edid
        if not is_admin():
            self.edid_note.setText("Requer administrador. Abre o Hub como administrador.")
            return
        row = self.edid_table.currentRow()
        if row < 0 or row >= len(self._edid_rows):
            self.edid_note.setText("Seleciona primeiro a saída na tabela.")
            return
        path, _ = QFileDialog.getOpenFileName(self, "Ficheiro EDID", "",
                                              "EDID (*.bin *.dat *.edid);;Todos (*.*)")
        if not path:
            return
        reply = QMessageBox.warning(self, "Forçar EDID",
                                    "Forçar um EDID errado pode deixar a saída sem imagem. Em caso de "
                                    "problema usa 'Descarregar TODOS os overrides'. Continuar?",
                                    QMessageBox.Yes | QMessageBox.No)
        if reply != QMessageBox.Yes:
            return
        try:
            with open(path, "rb") as f:
                data = f.read()
        except OSError as e:
            self.edid_note.setText(f"Falha a ler o ficheiro: {e}")
            return
        ok, msg = edid.load_override(self._edid_rows[row]["params_key"], data)
        self.edid_note.setText(msg)
        self.refresh_edid()

    def on_open_gpu_panel(self):
        for exe in ("nvcplui.exe", "RadeonSoftware.exe", "cnext.exe"):
            p = shutil.which(exe)
            if p:
                try:
                    subprocess.Popen([p])
                    self.edid_note.setText("A abrir " + exe)
                    return
                except OSError:
                    pass
        try:
            subprocess.Popen(["control", "desk.cpl"])
            self.edid_note.setText("Painel NVIDIA/AMD não encontrado — abri as definições de ecrã do Windows.")
        except OSError:
            self.edid_note.setText("Abre o painel NVIDIA/AMD pelo menu de contexto do ambiente de trabalho.")

    def on_burn_edid(self):
        from reso_hub import edid
        if not is_admin():
            self.edid_note.setText("Requer administrador. Abre o Hub como administrador.")
            return
        row = self.edid_table.currentRow()
        if row < 0 or row >= len(self._edid_rows):
            self.edid_note.setText("Seleciona primeiro a saída na tabela.")
            return
        d = self._edid_rows[row]
        ok, msg = edid.load_override(d["params_key"], edid.from_hex(d["edid_hex"]))
        self.edid_note.setText(("Burn (EDID atual fixado): " + msg) if ok else ("Falha: " + msg))
        self.refresh_edid()

    def on_reset_displays(self):
        from reso_hub import edid
        if not is_admin():
            self.edid_note.setText("Requer administrador. Abre o Hub como administrador.")
            return
        reply = QMessageBox.question(self, "Reset aos displays",
                                     "Limpa o layout de displays no registo do Windows. O Windows "
                                     "reconstrói os monitores no próximo reinício. Usar quando há ecrãs "
                                     "em falta ou presos. Continuar?")
        if reply != QMessageBox.Yes:
            return
        ok, msg = edid.reset_display_config()
        self.edid_note.setText(msg if ok else ("Falha: " + msg))

    def on_generate_edid(self):
        from reso_hub import edid, edid_gen
        try:
            h = int(self.ge_h.text()); v = int(self.ge_v.text()); r = int(self.ge_r.text())
        except ValueError:
            self.ge_note.setText("H, V e Hz têm de ser números inteiros."); return
        try:
            data = edid_gen.build_edid(h, v, r, name=(self.ge_name.text().strip() or "LED"),
                                       mfg=(self.ge_mfg.text().strip() or "NGT"),
                                       with_cta=self.ge_cta.isChecked())
        except ValueError as e:
            self.ge_note.setText(f"Erro: {e}"); return
        info = edid.parse_edid(data)
        if info.get("width") != h or info.get("height") != v:
            self.ge_note.setText("Validação falhou (round-trip). Não apliquei nada."); return
        self._golden_edid = data
        t = edid_gen.cvt_rb_v1(h, v, r)
        path, _ = QFileDialog.getSaveFileName(self, "Guardar Golden EDID",
                                              f"golden_{h}x{v}_{r}.bin", "EDID (*.bin)")
        if path:
            try:
                with open(path, "wb") as f:
                    f.write(data)
                saved = f" Guardado em {path}."
            except OSError as e:
                saved = f" (falha a guardar ficheiro: {e})"
        else:
            saved = " (não guardado em ficheiro; fica em memória para aplicar)."
        mhz = t["pixel_clock_hz"] / 1_000_000
        self.ge_note.setText(
            f"EDID {h}x{v}@{r} gerado e validado. Pixel clock {mhz:.2f} MHz, Htotal {t['h_total']}, "
            f"Vtotal {t['v_total']}, Hfront {t['h_front']}/Hsync {t['h_sync']}, Vfront {t['v_front']}/"
            f"Vsync {t['v_sync']}, blanking H {t['h_blank']} / V {t['v_blank']}. O .bin carrega-se na "
            f"GPU (override). O Barco Encore3 e o NovaLCT NÃO importam .bin — replica este mesmo timing "
            f"nos settings deles (no Encore3, ao editar o destino/EDID no Event Master Toolset)." + saved)

    def on_apply_golden(self):
        from reso_hub import edid
        if self._golden_edid is None:
            self.ge_note.setText("Gera primeiro o EDID."); return
        if not is_admin():
            self.ge_note.setText("Requer administrador. Abre o Hub como administrador."); return
        if not self._edid_rows:
            self.refresh_edid()
        reply = QMessageBox.warning(
            self, "Aplicar Golden EDID",
            f"Vai forçar o EDID gerado em {len(self._edid_rows)} saída(s). Um EDID errado pode deixar "
            "saídas sem imagem; usa 'Descarregar TODOS os overrides' para reverter. Só pega após "
            "reconectar/reiniciar. Continuar?", QMessageBox.Yes | QMessageBox.No)
        if reply != QMessageBox.Yes:
            return
        n = 0
        for d in self._edid_rows:
            ok, _ = edid.load_override(d["params_key"], self._golden_edid)
            if ok:
                n += 1
        self.ge_note.setText(f"Golden EDID aplicado a {n}/{len(self._edid_rows)} saída(s). Reconecta "
                             "ou reinicia para aplicar.")
        self.refresh_edid()

    def on_apply_sync(self):
        import socket
        from reso_hub import platform_info
        mode = self.sync_mode.currentText()
        restore = self.sync_restore.isChecked()
        try:
            platform_info.save_checklist("sync_" + socket.gethostname(),
                                         {"mode": mode, "restore": restore})
        except Exception:
            pass
        self.on_open_gpu_panel()
        self.sync_note.setText(f"Intenção guardada: modo {mode}, restore={'on' if restore else 'off'}. "
                               "Abri o painel do fabricante para aplicar o sync — sem placa de sync o "
                               "genlock não fica ativo.")

    def _on_manage_section(self, i):
        if i == 8:
            self.refresh_edid()
        elif i == 9:
            self.refresh_autostart()

    def _build_autostart_panel(self):
        from PySide6.QtWidgets import QAbstractItemView
        page = QWidget()
        page.setStyleSheet("QWidget{background:#0E0E0E;color:#E6E6E6;}")
        lay = QVBoxLayout(page)
        lay.setContentsMargins(26, 22, 26, 22)
        lay.setSpacing(12)
        h = QLabel("Arranque (auto-lançar no login)")
        h.setStyleSheet("color:#FFFFFF;font-size:16px;font-weight:bold;background:transparent;")
        lay.addWidget(h)
        sub = QLabel("Cria tarefas de arranque (Agendador do Windows) para lançar o Resolume e afins no "
                     "login, com atraso opcional (deixa os drivers assentar) e como administrador.")
        sub.setWordWrap(True)
        sub.setStyleSheet("color:#9A9A9A;font-size:12px;background:transparent;")
        lay.addWidget(sub)
        self.auto_table = QTableWidget(0, 4)
        self.auto_table.setHorizontalHeaderLabels(["Nome", "Estado", "Próximo", "Tarefa"])
        self.auto_table.setStyleSheet(
            "QTableWidget{background:#131518;border:1px solid #2D3139;border-radius:6px;gridline-color:#23262B;}"
            "QHeaderView::section{background:#15181C;color:#9FB0C3;border:none;padding:6px;}"
            "QTableWidget::item{padding:4px;color:#DADADA;}")
        self.auto_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.auto_table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.auto_table.verticalHeader().setVisible(False)
        lay.addWidget(self.auto_table, 1)

        form = QHBoxLayout()
        self.auto_name = QLineEdit()
        self.auto_name.setPlaceholderText("Nome")
        self.auto_name.setFixedWidth(130)
        self.auto_cmd = QLineEdit()
        self.auto_cmd.setPlaceholderText("Caminho do executável")
        self.auto_args = QLineEdit()
        self.auto_args.setPlaceholderText("Argumentos")
        self.auto_delay = QLineEdit("30")
        self.auto_delay.setFixedWidth(56)
        for e in (self.auto_name, self.auto_cmd, self.auto_args, self.auto_delay):
            e.setStyleSheet("QLineEdit{background:#1E1E1E;border:1px solid #2C2C2C;border-radius:6px;"
                            "padding:6px 10px;color:#CFCFCF;}")
        browse = QPushButton("…")
        browse.setFixedWidth(34)
        browse.setStyleSheet(self._mbtn())
        browse.clicked.connect(self._pick_autostart_exe)
        self.auto_admin = self._mk_toggle("Admin", True)
        form.addWidget(self.auto_name)
        form.addWidget(self.auto_cmd, 1)
        form.addWidget(browse)
        form.addWidget(self.auto_args, 1)
        form.addWidget(self._mini("Delay s:"))
        form.addWidget(self.auto_delay)
        form.addWidget(self.auto_admin)
        lay.addLayout(form)

        row = QHBoxLayout()
        for text, fn in [("Adicionar", self.on_autostart_add),
                         ("Remover selecionada", self.on_autostart_remove),
                         ("Correr agora", self.on_autostart_run),
                         ("Ativar/Desativar", self.on_autostart_toggle),
                         ("Atualizar", self.refresh_autostart)]:
            b = QPushButton(text)
            b.setStyleSheet(self._mbtn())
            b.clicked.connect(fn)
            row.addWidget(b)
        row.addStretch(1)
        lay.addLayout(row)
        self.auto_note = QLabel("")
        self.auto_note.setWordWrap(True)
        self.auto_note.setStyleSheet("color:#9A9A9A;font-size:11px;background:transparent;")
        lay.addWidget(self.auto_note)
        self._auto_rows = []
        return page

    def _pick_autostart_exe(self):
        path, _ = QFileDialog.getOpenFileName(self, "Executável", "", "Programas (*.exe);;Todos (*.*)")
        if path:
            self.auto_cmd.setText(path)
            if not self.auto_name.text():
                self.auto_name.setText(os.path.splitext(os.path.basename(path))[0])

    def refresh_autostart(self):
        from reso_hub import autostart
        self._auto_rows = autostart.list_tasks()
        self.auto_table.setRowCount(len(self._auto_rows))
        for r, t in enumerate(self._auto_rows):
            for c, v in enumerate([t["name"], t.get("status", ""), t.get("next_run", ""), t["full_tn"]]):
                self.auto_table.setItem(r, c, QTableWidgetItem(str(v)))
        self.auto_note.setText(f"{len(self._auto_rows)} entrada(s) de arranque geridas pelo Hub.")

    def _auto_selected(self):
        r = self.auto_table.currentRow()
        return self._auto_rows[r] if 0 <= r < len(self._auto_rows) else None

    def on_autostart_add(self):
        from reso_hub import autostart
        if not is_admin():
            self.auto_note.setText("Requer administrador. Abre o Hub como administrador.")
            return
        name = "".join(ch for ch in self.auto_name.text().strip() if ch.isalnum() or ch in "_-")
        cmd = self.auto_cmd.text().strip()
        if not name or not cmd:
            self.auto_note.setText("Preenche nome e caminho do executável.")
            return
        try:
            delay = int(self.auto_delay.text())
        except ValueError:
            delay = 0
        ok, msg = autostart.create_task(name, cmd, self.auto_args.text().strip(), delay,
                                        self.auto_admin.isChecked())
        self.auto_note.setText(("Adicionada: " + name) if ok else ("Falha: " + msg))
        self.refresh_autostart()

    def on_autostart_remove(self):
        from reso_hub import autostart
        t = self._auto_selected()
        if not t:
            self.auto_note.setText("Seleciona uma entrada na tabela.")
            return
        if not is_admin():
            self.auto_note.setText("Requer administrador.")
            return
        ok, msg = autostart.delete_task(t["full_tn"])
        self.auto_note.setText(("Removida: " + t["name"]) if ok else ("Falha: " + msg))
        self.refresh_autostart()

    def on_autostart_run(self):
        from reso_hub import autostart
        t = self._auto_selected()
        if not t:
            self.auto_note.setText("Seleciona uma entrada na tabela.")
            return
        ok, msg = autostart.run_task(t["full_tn"])
        self.auto_note.setText(("A correr: " + t["name"]) if ok else ("Falha: " + msg))

    def on_autostart_toggle(self):
        from reso_hub import autostart
        t = self._auto_selected()
        if not t:
            self.auto_note.setText("Seleciona uma entrada na tabela.")
            return
        if not is_admin():
            self.auto_note.setText("Requer administrador.")
            return
        enable = str(t.get("status", "")).lower() in ("disabled", "desativado")
        ok, msg = autostart.set_enabled(t["full_tn"], enable)
        self.auto_note.setText(msg if ok else ("Falha: " + msg))
        self.refresh_autostart()

    def go_to_optimizer(self):
        self.resize(1180, 820)
        self.stacked_widget.setCurrentIndex(1)

    def go_back_home(self):
        self.stacked_widget.setCurrentIndex(1)

    def log(self, message, progress_val):
        self.log_box.append(message)
        self.progress_bar.setValue(progress_val)

    def generate_field_guide(self):
        guide_content = (
            "======================================================================\n"
            "GUIA DE CAMPO & CHECKLIST - WINDOWS 11 PRO FOR WORKSTATIONS\n"
            "Otimização para Servidores & Portáteis Resolume Arena / Pixera\n"
            "======================================================================\n\n"
            "1. SISTEMA OPERACIONAL\n"
            "- Windows 11 Pro for Workstations ativado com suporte a ReFS.\n"
            "- Desativação de atualizações automáticas em período de show.\n\n"
            "2. HARDWARE & GPU (GTX 1060 Notebook / Workstation)\n"
            "- Configurar Painel NVIDIA para Desempenho Máximo.\n"
            "- Garantir que o Resolume corre na placa dedicada e não na gráfica integrada.\n\n"
            "3. FERRAMENTA DE BLINDAGEM\n"
            "- Executar o Studio_Server_Master_Suite.exe como Administrador.\n"
            "- Aplicar Pagefile fixo de 16GB, MPO desativado e Power Plan Ultimate Performance.\n\n"
            "======================================================================\n"
        )
        try:
            file_path = os.path.join(os.getcwd(), "README_Guia_Campo.txt")
            with open(file_path, "w", encoding="utf-8") as f:
                f.write(guide_content)
            self.log(f"📄 Guia gerado em: {file_path}", self.progress_bar.value())
            QMessageBox.information(self, "Sucesso", f"O arquivo 'README_Guia_Campo.txt' foi criado:\n{file_path}")
        except Exception as e:
            QMessageBox.critical(self, "Erro", f"Erro ao criar guia: {str(e)}")

    def _apply_reg_batch(self, log_cb, entries, ok_msg, reboot_note=None):
        failures = 0
        for hive, subkey, vname, value, rtype in entries:
            try:
                reg_write(hive, subkey, vname, value, rtype)
            except OSError as e:
                failures += 1
                if failures <= 3:
                    log_cb(f"   ⚠️ {subkey}\\{vname}: {e}")
        if failures == 0:
            log_cb(f"✅ {ok_msg}")
            if reboot_note:
                log_cb(f"🔁 {reboot_note}")
        else:
            log_cb(f"⚠️ {ok_msg}: {failures} item(ns) bloqueado(s) (Proteção Tamper ativa?).")

    def task_defender_core(self, log_cb):
        tool_dir = os.path.dirname(sys.executable) if getattr(sys, 'frozen', False) else os.path.dirname(os.path.abspath(__file__))
        tool_exe = sys.executable if getattr(sys, 'frozen', False) else ''
        hklm = winreg.HKEY_LOCAL_MACHINE
        entries = [
            (hklm, r'SOFTWARE\Policies\Microsoft\Windows Defender', 'DisableAntiSpyware', 1, winreg.REG_DWORD),
            (hklm, r'SOFTWARE\Policies\Microsoft\Windows Defender\Real-Time Protection', 'DisableRealtimeMonitoring', 1, winreg.REG_DWORD),
            (hklm, r'SOFTWARE\Policies\Microsoft\Windows Defender\Real-Time Protection', 'DisableBehaviorMonitoring', 1, winreg.REG_DWORD),
            (hklm, r'SOFTWARE\Policies\Microsoft\Windows Defender\Real-Time Protection', 'DisableOnAccessProtection', 1, winreg.REG_DWORD),
            (hklm, r'SOFTWARE\Policies\Microsoft\Windows Defender\Real-Time Protection', 'DisableScanOnRealtimeEnable', 1, winreg.REG_DWORD),
            (hklm, r'SOFTWARE\Policies\Microsoft\Windows Defender\Real-Time Protection', 'DisableIOAVProtection', 1, winreg.REG_DWORD),
            (hklm, r'SOFTWARE\Policies\Microsoft\Windows Defender\Real-Time Protection', 'DisableScriptScanning', 1, winreg.REG_DWORD),
            (hklm, r'SOFTWARE\Policies\Microsoft\Windows Defender\Spynet', 'SpyNetReporting', 0, winreg.REG_DWORD),
            (hklm, r'SOFTWARE\Policies\Microsoft\Windows Defender\Spynet', 'SubmitSamplesConsent', 0, winreg.REG_DWORD),
            (hklm, r'SOFTWARE\Microsoft\Windows Defender\Exclusions\Paths', tool_dir, 0, winreg.REG_DWORD),
            (hklm, r'SOFTWARE\Microsoft\Windows Defender\Exclusions\Paths', r'C:\Program Files\Resolume Arena', 0, winreg.REG_DWORD),
            (hklm, r'SOFTWARE\Microsoft\Windows Defender\Exclusions\Paths', r'C:\Program Files\Resolume Arena 7', 0, winreg.REG_DWORD),
            (hklm, r'SOFTWARE\Microsoft\Windows Defender\Exclusions\Processes', 'Arena.exe', 0, winreg.REG_DWORD),
        ]
        if tool_exe:
            entries.append((hklm, r'SOFTWARE\Microsoft\Windows Defender\Exclusions\Paths', tool_exe, 0, winreg.REG_DWORD))
        self._apply_reg_batch(log_cb, entries, "Defender: políticas e exclusões aplicadas (tool e Resolume).")

    def task_tamper(self, log_cb):
        if not is_admin():
            log_cb("⚠️ O tool NÃO está elevado (sem privilégios de administrador).")
            log_cb("   ➜ Feche e abra com o botão direito → 'Executar como administrador'.")
            return
        v = 1
        err = None
        try:
            reg_write(winreg.HKEY_LOCAL_MACHINE, r'SOFTWARE\Microsoft\Windows Defender\Features', 'TamperProtection', 0, winreg.REG_DWORD)
            v = reg_read(winreg.HKEY_LOCAL_MACHINE, r'SOFTWARE\Microsoft\Windows Defender\Features', 'TamperProtection')
        except OSError as e:
            err = e
        if v == 0:
            log_cb("✅ Proteção Tamper desativada com sucesso!")
            log_cb("   ➜ Reinicie o PC e execute a blindagem novamente para aplicar exclusões e serviços.")
        else:
            log_cb("⚠️ Proteção Tamper AINDA ATIVA (o Windows não permite desativar por software).")
            if err:
                log_cb(f"   Detalhe: {err}")
            log_cb("   ➜ Modo normal: Windows Security → Proteção contra vírus e ameaças → Gerenciar configurações → Proteção contra adulteração → DESATIVADO (30 segundos).")
            log_cb("   ➜ Safe Mode: abra o CMD como administrador e execute:")
            log_cb('       reg add "HKLM\\SOFTWARE\\Microsoft\\Windows Defender\\Features" /v TamperProtection /t REG_DWORD /d 0 /f')
            log_cb("   ➜ Depois de desativar, clique em EXECUTAR novamente (tudo é repetível).")
            log_cb("   ℹ️ As políticas de desativação (seções 4/7) já foram aplicadas e funcionam mesmo com a Tamper ativa.")

    def task_kill_defender(self, log_cb):
        hklm = winreg.HKEY_LOCAL_MACHINE
        entries = []
        for svc in ['WinDefend', 'WdNisSvc', 'Sense', 'webthreatdefsvc', 'wscsvc', 'SecurityHealthService', 'SgrmBroker']:
            if reg_key_exists(hklm, rf'SYSTEM\CurrentControlSet\Services\{svc}'):
                entries.append((hklm, rf'SYSTEM\CurrentControlSet\Services\{svc}', 'Start', 4, winreg.REG_DWORD))
        self._apply_reg_batch(log_cb, entries, "Serviços do Defender configurados para NÃO iniciar (Start=4).", reboot_note="Reinicie o PC para o Defender não iniciar.")
        start = reg_read(hklm, r'SYSTEM\CurrentControlSet\Services\WinDefend', 'Start')
        if start == 4:
            log_cb("✅ WinDefend confirmado: Start=4.")
        else:
            log_cb("⚠️ Não foi possível alterar o serviço WinDefend (Tamper). As políticas de desativação continuam aplicadas.")

    def task_smartscreen(self, log_cb):
        hklm = winreg.HKEY_LOCAL_MACHINE
        hkcu = winreg.HKEY_CURRENT_USER
        entries = [
            (hklm, r'SOFTWARE\Policies\Microsoft\Windows\System', 'EnableSmartScreen', 0, winreg.REG_DWORD),
            (hklm, r'SOFTWARE\Microsoft\Windows\CurrentVersion\Explorer', 'SmartScreenEnabled', 'Off', winreg.REG_SZ),
            (hkcu, r'SOFTWARE\Microsoft\Windows\CurrentVersion\Explorer', 'SmartScreenEnabled', 'Off', winreg.REG_SZ),
            (hkcu, r'SOFTWARE\Microsoft\Windows\CurrentVersion\AppHost', 'EnableWebContentEvaluation', 0, winreg.REG_DWORD),
            (hklm, r'SOFTWARE\Policies\Microsoft\MicrosoftEdge\PhishingFilter', 'EnabledV9', 0, winreg.REG_DWORD),
            (hklm, r'SOFTWARE\Policies\Microsoft\Edge', 'SmartScreenEnabled', 0, winreg.REG_DWORD),
            (hklm, r'SOFTWARE\Policies\Microsoft\Edge', 'SmartScreenPuaEnabled', 0, winreg.REG_DWORD),
        ]
        self._apply_reg_batch(log_cb, entries, "SmartScreen desativado (Explorer, Edge e Apps).")

    def task_sac(self, log_cb):
        entries = [
            (winreg.HKEY_LOCAL_MACHINE, r'SYSTEM\CurrentControlSet\Control\CI\Policy', 'VerifiedAndReputablePolicyState', 0, winreg.REG_DWORD),
        ]
        self._apply_reg_batch(log_cb, entries, "Smart App Control desativado.", reboot_note="Aplica após reinício.")

    def task_vbs(self, log_cb):
        hklm = winreg.HKEY_LOCAL_MACHINE
        entries = [
            (hklm, r'SYSTEM\CurrentControlSet\Control\DeviceGuard', 'EnableVirtualizationBasedSecurity', 0, winreg.REG_DWORD),
            (hklm, r'SYSTEM\CurrentControlSet\Control\DeviceGuard\Scenarios\HypervisorEnforcedCodeIntegrity', 'Enabled', 0, winreg.REG_DWORD),
        ]
        self._apply_reg_batch(log_cb, entries, "Core Isolation / VBS desativado.", reboot_note="Aplica após reinício.")

    def task_sounds(self, log_cb):
        try:
            reg_write(winreg.HKEY_CURRENT_USER, r'AppEvents\Schemes', '', '.None', winreg.REG_SZ)
            log_cb("✅ Sons do sistema silenciados (esquema 'Sem Sons').")
        except OSError as e:
            log_cb(f"⚠️ Sons do sistema: {e}")

    def task_firewall(self, log_cb):
        hklm = winreg.HKEY_LOCAL_MACHINE
        base = r'SYSTEM\CurrentControlSet\Services\SharedAccess\Parameters\FirewallPolicy'
        entries = [
            (hklm, base + r'\StandardProfile', 'EnableFirewall', 0, winreg.REG_DWORD),
            (hklm, base + r'\DomainProfile', 'EnableFirewall', 0, winreg.REG_DWORD),
            (hklm, base + r'\PublicProfile', 'EnableFirewall', 0, winreg.REG_DWORD),
        ]
        self._apply_reg_batch(log_cb, entries, "Windows Firewall desativado (todos os perfis).", reboot_note="Aplica após reinício.")

    def task_uac(self, log_cb):
        entries = [
            (winreg.HKEY_LOCAL_MACHINE, r'SOFTWARE\Microsoft\Windows\CurrentVersion\Policies\System', 'ConsentPromptBehaviorAdmin', 0, winreg.REG_DWORD),
            (winreg.HKEY_LOCAL_MACHINE, r'SOFTWARE\Microsoft\Windows\CurrentVersion\Policies\System', 'PromptOnSecureDesktop', 0, winreg.REG_DWORD),
        ]
        self._apply_reg_batch(log_cb, entries, "UAC configurado para elevação silenciosa.")

    def task_throttling(self, log_cb):
        entries = [
            (winreg.HKEY_LOCAL_MACHINE, r'SYSTEM\CurrentControlSet\Control\Power\PowerThrottling', 'PowerThrottlingOff', 1, winreg.REG_DWORD),
        ]
        self._apply_reg_batch(log_cb, entries, "Power Throttling do Windows desativado.")

    def task_multimedia(self, log_cb):
        entries = [
            (winreg.HKEY_LOCAL_MACHINE, r'SOFTWARE\Microsoft\Windows NT\CurrentVersion\Multimedia\SystemProfile', 'SystemResponsiveness', 10, winreg.REG_DWORD),
            (winreg.HKEY_LOCAL_MACHINE, r'SOFTWARE\Microsoft\Windows NT\CurrentVersion\Multimedia\SystemProfile', 'NetworkThrottlingIndex', 0xFFFFFFFF, winreg.REG_DWORD),
        ]
        self._apply_reg_batch(log_cb, entries, "Perfil Multimédia aplicado.")

    def task_latency_notes(self, log_cb):
        log_cb("ℹ️ Recomendações para DPC/ISR baixos (Resolume em tempo real):")
        log_cb("   • rspLLL64.sys = driver de licença do próprio LatencyMon (Resplendence) — IGNORE: só aparece com o LatencyMon aberto.")
        log_cb("   • ntoskrnl.exe alto = C-States/EIST do BIOS: DESATIVE os C-States no BIOS (fix nº 1 neste portátil).")
        log_cb("   • Wdf01000.sys alto = driver de dispositivo (ATK/DPTF/USB): as tarefas desta seção já os desativam.")
        log_cb("   • BIOS: desative C-States, SpeedStep/EIST e Enhanced C-States; perfil Performance; ATUALIZE o BIOS (ASUS GL702VM).")
        log_cb("   • Use driver NVIDIA Studio + chipset/ME da ASUS atualizados.")
        log_cb("   • Com cabo de rede, desative o Wi-Fi (checkbox da seção 8).")
        log_cb("   • No LatencyMon, veja o separador 'Drivers': o módulo com maior DPC/ISR é o culpado — atualize ou desative esse driver.")

    def run_single_action(self, name, cmd):
        startupinfo = None
        creationflags = 0
        if os.name == 'nt':
            startupinfo = subprocess.STARTUPINFO()
            startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
            startupinfo.wShowWindow = subprocess.SW_HIDE
            creationflags = 0x08000000

        def action(log_cb):
            try:
                result = subprocess.run(
                    ["powershell", "-Command", cmd],
                    capture_output=True, text=True, shell=False,
                    startupinfo=startupinfo, creationflags=creationflags,
                    timeout=1800
                )
                out_lines = [l.strip() for l in (result.stdout or "").splitlines() if l.strip()]
                if result.returncode == 0:
                    log_cb(f"✅ {name}: Sucesso!")
                    for line in out_lines[:40]:
                        log_cb(f"   {line}")
                else:
                    err_out = (result.stderr or "").strip()
                    log_cb(f"❌ {name}: {err_out if err_out else 'Falha desconhecida'}")
            except subprocess.TimeoutExpired:
                log_cb(f"⚠️ {name}: Tempo limite excedido.")
            except OSError as e:
                log_cb(f"⚠️ {name}: Bloqueado pelo Windows ({str(e)}). Verifique elevação/Proteção Tamper.")

        self.btn_run.setEnabled(False)
        self.btn_drv_backup.setEnabled(False)
        self.btn_drv_restore.setEnabled(False)
        self.progress_bar.setValue(0)
        self.thread = WorkerThread([(name, action)])
        self.thread.log_signal.connect(self.log)
        self.thread.finished_signal.connect(self.on_finished_single)
        self.thread.start()

    def run_driver_backup(self):
        dest = r"C:\Drivers_Backup"
        cmd = f"""
        $ErrorActionPreference = 'SilentlyContinue'
        New-Item -Path '{dest}' -ItemType Directory -Force | Out-Null
        dism /online /export-driver /destination:'{dest}'
        exit $LASTEXITCODE
        """
        self.log(f"💾 Iniciando backup de drivers em {dest}...", 0)
        self.run_single_action("Backup de Drivers (DISM)", cmd)

    def run_driver_restore(self):
        src = r"C:\Drivers_Backup"
        cmd = f"""
        $ErrorActionPreference = 'SilentlyContinue'
        if (-not (Test-Path '{src}')) {{ Write-Error 'Pasta C:\\Drivers_Backup nao encontrada. Faca o backup primeiro.'; exit 1 }}
        $total = 0; $ok = 0
        Get-ChildItem -Path '{src}' -Recurse -Filter *.inf | ForEach-Object {{
            $total++
            pnputil /add-driver $_.FullName /install *> $null
            if ($LASTEXITCODE -eq 0) {{ $ok++ }}
        }}
        Write-Output "DRIVERS_OK:$ok de $total drivers instalados."
        exit 0
        """
        self.log(f"🔧 Restaurando drivers a partir de {src}...", 0)
        self.run_single_action("Restaurar Drivers (pnputil)", cmd)

    def on_finished_single(self):
        self.btn_run.setEnabled(True)
        self.btn_drv_backup.setEnabled(True)
        self.btn_drv_restore.setEnabled(True)

    def create_desktop_shortcut(self):
        try:
            desktop_path = os.path.join(os.path.expanduser("~"), "Desktop")
            shortcut_path = os.path.join(desktop_path, "Studio Server Optimizer.lnk")
            target_path = sys.executable if getattr(sys, 'frozen', False) else os.path.abspath(__file__)
            
            ps_shortcut_cmd = f"""
            $WshShell = New-Object -ComObject WScript.Shell
            $Shortcut = $WshShell.CreateShortcut('{shortcut_path}')
            $Shortcut.TargetPath = '{target_path}'
            $Shortcut.WorkingDirectory = '{os.path.dirname(target_path)}'
            $Shortcut.Description = 'Resolume & Pixera Studio Control Suite'
            $Shortcut.Save()
            """
            subprocess.run(["powershell", "-Command", ps_shortcut_cmd], capture_output=True, shell=True)
            self.log("🖥️ Atalho criado com sucesso na Área de Trabalho!", 100)
        except Exception as e:
            self.log(f"⚠️ Erro ao criar atalho: {str(e)}", 100)

    def run_optimizations(self):
        tasks = []
        allowed = set(self._section_checks.get(self.manage_menu.currentRow(), []))
        _saved = {}
        for _n in self._all_check_names:
            _cb = getattr(self, _n)
            _saved[_n] = _cb.isChecked()
            if _n not in allowed:
                _cb.setChecked(False)
        if self.chk_tamper.isChecked():
            tasks.append(("Desativar Proteção Tamper", self.task_tamper))
        if self.chk_power.isChecked():
            power_cmd = """
            $ErrorActionPreference = 'SilentlyContinue'
            $up = 'e9a42b02-d5df-448d-aa00-03f14749eb61'
            $hp = '8c5e7fda-e8bf-4a96-9a85-a6e23a8c635c'
            $guid = $up
            if (-not ((powercfg -list) -match [regex]::Escape($up))) {
                $out = powercfg -duplicatescheme $up
                $m = [regex]::Match(($out -join ' '), '([0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12})')
                if ($m.Success) { $guid = $m.Groups[1].Value }
            }
            powercfg -setactive $guid
            if ($LASTEXITCODE -ne 0) { powercfg -setactive $hp }
            if ($LASTEXITCODE -ne 0) { Write-Error 'Nao foi possivel ativar o plano de energia'; exit 1 }
            exit 0
            """
            tasks.append(("Plano de Energia Ultimate Performance", power_cmd))
        if self.chk_mpo.isChecked():
            tasks.append(("Desativar MPO", "Set-ItemProperty -Path 'HKLM:\\SOFTWARE\\Microsoft\\Windows\\DWM' -Name 'OverlayTestMode' -Value 5 -Type DWord"))
        if self.chk_priority.isChecked():
            tasks.append(("Prioridade de Threads Workstation", "Set-ItemProperty -Path 'HKLM:\\SYSTEM\\CurrentControlSet\\Control\\PriorityControl' -Name 'Win32PrioritySeparation' -Value 38 -Type DWord"))
        if self.chk_bsod.isChecked():
            tasks.append(("Desativar Auto-Reboot em BSOD", "Set-ItemProperty -Path 'HKLM:\\SYSTEM\\CurrentControlSet\\Control\\CrashControl' -Name 'AutoReboot' -Value 0 -Type DWord"))
        if self.chk_pagefile.isChecked():
            pf_cmd = """
            Set-CimInstance -Query "Select * from Win32_ComputerSystem" -Property @{AutomaticManagedPagefile=$False}
            Set-CimInstance -Query "Select * from Win32_PageFileSetting Where Name like 'C:%'" -Property @{InitialSize = 16384; MaximumSize = 16384}
            """
            tasks.append(("Fixar Pagefile (16GB)", pf_cmd))

        if self.chk_clean_cache.isChecked():
            def clean_caches_action(log_cb):
                temp_dirs = [r"C:\Windows\Temp", os.path.expanduser(r"~\AppData\Local\Temp")]
                for d in temp_dirs:
                    if os.path.exists(d):
                        for item in os.listdir(d):
                            item_path = os.path.join(d, item)
                            try:
                                if os.path.isdir(item_path):
                                    shutil.rmtree(item_path, ignore_errors=True)
                                else:
                                    os.remove(item_path)
                            except:
                                pass
                log_cb("🧹 Pastas Temp limpas.")
                
                resolume_cache = os.path.expanduser(r"~\AppData\Local\Resolume Arena")
                if os.path.exists(resolume_cache):
                    for root, dirs, files in os.walk(resolume_cache):
                        for file in files:
                            if "cache" in file.lower() or "preview" in file.lower():
                                try:
                                    os.remove(os.path.join(root, file))
                                except:
                                    pass
                log_cb("🧹 Cache do Resolume limpo.")
            tasks.append(("Limpeza Profunda de Cache", clean_caches_action))

        if self.chk_eee.isChecked():
            eee_cmd = """
            $ErrorActionPreference = 'SilentlyContinue'
            Get-NetAdapter -Physical | ForEach-Object {
                $props = Get-NetAdapterAdvancedProperty -Name $_.Name
                foreach ($p in $props) {
                    if ($p.DisplayName -like '*Energy Efficient*' -or $p.DisplayName -like '*EEE*') {
                        Set-NetAdapterAdvancedProperty -Name $_.Name -DisplayName $p.DisplayName -RegistryValue 0
                    }
                }
            }
            exit 0
            """
            tasks.append(("Desativar EEE na Rede", eee_cmd))

        if self.chk_uwp.isChecked():
            uwp_cmd = "$apps = @('Microsoft.XboxApp','Microsoft.XboxGamingOverlay','Microsoft.BingWeather','Microsoft.SkypeApp','Microsoft.GetHelp','Microsoft.People','Microsoft.YourPhone','Microsoft.ZuneVideo','Microsoft.ZuneMusic','Microsoft.549981C3F5F10'); foreach ($app in $apps) { Get-AppxPackage -AllUsers *$app* | Remove-AppxPackage -ErrorAction SilentlyContinue }"
            tasks.append(("Remover Apps Bloatware UWP", uwp_cmd))

        if self.chk_onedrive.isChecked():
            od_cmd = "taskkill /f /im OneDrive.exe -ErrorAction SilentlyContinue; Set-ItemProperty -Path 'HKCU:\\Software\\Microsoft\\Windows\\CurrentVersion\\Run' -Name 'OneDrive' -Value '' -ErrorAction SilentlyContinue"
            tasks.append(("Desativar OneDrive", od_cmd))

        if self.chk_update_block.isChecked():
            tasks.append(("Bloquear Windows Update", "Stop-Service -Name wuauserv -Force -ErrorAction SilentlyContinue; Set-Service -Name wuauserv -StartupType Disabled -ErrorAction SilentlyContinue"))

        if self.chk_defender.isChecked():
            tasks.append(("Configurar Defesas, Exclusões e Telemetria", self.task_defender_core))

        if self.chk_gpu_power.isChecked():
            if self.gpu_mode == "nvidia" or self.gpu_mode == "gtx1060_laptop":
                nv_cmd = """
                $ErrorActionPreference = 'SilentlyContinue'
                $found = $null
                foreach ($c in @("$env:SystemRoot\\System32\\nvidia-smi.exe", "$env:ProgramFiles\\NVIDIA Corporation\\NVSMI\\nvidia-smi.exe", "$env:ProgramW6432\\NVIDIA Corporation\\NVSMI\\nvidia-smi.exe")) {
                    if (Test-Path $c) { $found = $c; break }
                }
                if (-not $found) {
                    Write-Output 'NVIDIA_SMI_AUSENTE: driver NVIDIA nao detectado. Instale o driver GeForce/Studio primeiro.'
                    exit 0
                }
                $pm = (& $found -pm 1 2>&1 | Out-String).Trim()
                $boost = (& $found --auto-boost-default=0 2>&1 | Out-String).Trim()
                Write-Output "NVIDIA_PM: $pm"
                Write-Output "NVIDIA_BOOST: $boost"
                exit 0
                """
                tasks.append(("Energia GPU NVIDIA (Max Performance)", nv_cmd))
            else:
                amd_cmd = "Set-ItemProperty -Path 'HKLM:\\SYSTEM\\CurrentControlSet\\Control\\Class\\{4d36e968-e325-11ce-bfc1-08002be10318}\\0000' -Name 'KMD_EnablePowerPlay' -Value 0 -ErrorAction SilentlyContinue"
                tasks.append(("Otimizar Perfil Radeon Pro (AMD)", amd_cmd))

        if self.chk_hags.isChecked():
            tasks.append(("Desativar HAGS (GPU Scheduling)", "Set-ItemProperty -Path 'HKLM:\\SYSTEM\\CurrentControlSet\\Control\\GraphicsDrivers' -Name 'HwSchMode' -Value 1 -Type DWord"))

        if self.chk_gamebar.isChecked():
            gamebar_cmd = """
            $ErrorActionPreference = 'SilentlyContinue'
            taskkill /f /im GameBar.exe
            taskkill /f /im GameBarPresenceWriter.exe
            taskkill /f /im GameBarFTServer.exe
            New-Item -Path 'HKCU:\\System\\GameConfigStore' -Force | Out-Null
            Set-ItemProperty -Path 'HKCU:\\System\\GameConfigStore' -Name 'GameDVR_Enabled' -Value 0 -Type DWord
            Set-ItemProperty -Path 'HKCU:\\System\\GameConfigStore' -Name 'GameDVR_FSEBehaviorMode' -Value 2 -Type DWord
            Set-ItemProperty -Path 'HKCU:\\System\\GameConfigStore' -Name 'GameDVR_HonorUserFSEBehaviorMode' -Value 1 -Type DWord
            Set-ItemProperty -Path 'HKCU:\\System\\GameConfigStore' -Name 'GameDVR_DXGIHonorFSEWindowsCompatible' -Value 1 -Type DWord
            New-Item -Path 'HKCU:\\SOFTWARE\\Microsoft\\Windows\\CurrentVersion\\GameDVR' -Force | Out-Null
            Set-ItemProperty -Path 'HKCU:\\SOFTWARE\\Microsoft\\Windows\\CurrentVersion\\GameDVR' -Name 'AppCaptureEnabled' -Value 0 -Type DWord
            Set-ItemProperty -Path 'HKCU:\\SOFTWARE\\Microsoft\\Windows\\CurrentVersion\\GameDVR' -Name 'HistoricalCaptureEnabled' -Value 0 -Type DWord
            New-Item -Path 'HKCU:\\SOFTWARE\\Microsoft\\GameBar' -Force | Out-Null
            Set-ItemProperty -Path 'HKCU:\\SOFTWARE\\Microsoft\\GameBar' -Name 'AutoGameModeEnabled' -Value 0 -Type DWord
            Set-ItemProperty -Path 'HKCU:\\SOFTWARE\\Microsoft\\GameBar' -Name 'AllowAutoGameMode' -Value 0 -Type DWord
            Set-ItemProperty -Path 'HKCU:\\SOFTWARE\\Microsoft\\GameBar' -Name 'ShowStartupPanel' -Value 0 -Type DWord
            Set-ItemProperty -Path 'HKCU:\\SOFTWARE\\Microsoft\\GameBar' -Name 'UseNexusForGameBarEnabled' -Value 0 -Type DWord
            Get-AppxPackage -AllUsers Microsoft.XboxGamingOverlay | Remove-AppxPackage
            """
            tasks.append(("Corrigir Gaming Overlay (Game Bar/GameDVR) p/ Resolume", gamebar_cmd))

        if self.chk_kill_defender.isChecked():
            tasks.append(("Matar Windows Defender", self.task_kill_defender))
        if self.chk_smartscreen.isChecked():
            tasks.append(("Desativar SmartScreen", self.task_smartscreen))
        if self.chk_sac.isChecked():
            tasks.append(("Desativar Smart App Control", self.task_sac))
        if self.chk_sechealth.isChecked():
            tasks.append(("Remover Windows Security (SecHealthUI)", "Get-AppxPackage -AllUsers Microsoft.SecHealthUI | Remove-AppxPackage -ErrorAction SilentlyContinue; exit 0"))
        if self.chk_vbs.isChecked():
            tasks.append(("Desativar Core Isolation / VBS", self.task_vbs))
        if self.chk_sounds.isChecked():
            tasks.append(("Silenciar Sons do Sistema", self.task_sounds))
        if self.chk_firewall.isChecked():
            tasks.append(("Desativar Windows Firewall", self.task_firewall))
        if self.chk_uac.isChecked():
            tasks.append(("UAC: Elevação Silenciosa", self.task_uac))

        if self.chk_pwplan_rt.isChecked():
            pwplan_rt_cmd = """
            $ErrorActionPreference = 'SilentlyContinue'
            $line = (powercfg -getactivescheme)
            $guid = [regex]::Match(($line -join ' '), '([0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12})').Groups[1].Value
            if (-not $guid) { $guid = '381b4222-f694-41f0-9685-ff5bb260df2e' }
            powercfg -setacvalueindex $guid SUB_PROCESSOR CPMINCORE 100
            powercfg -setacvalueindex $guid SUB_PROCESSOR PROCTHROTTLEMIN 100
            powercfg -setacvalueindex $guid SUB_PROCESSOR PERFINCPOL 2
            powercfg -setacvalueindex $guid SUB_PROCESSOR PERFEPP 0
            powercfg -setacvalueindex $guid SUB_PROCESSOR PERFBOOSTMODE 1
            powercfg -setacvalueindex $guid SUB_PCIEXPRESS ASPM 0
            powercfg -setacvalueindex $guid SUB_USB USBSELECTIVESUSPEND 0
            powercfg -setacvalueindex $guid 2a737441-1930-4402-8d77-b2bebba308a3 48e6b7a6-50f5-4782-a5d4-53bb8f07e226 0
            powercfg -setactive $guid
            exit 0
            """
            tasks.append(("Otimizar Power Plan p/ Tempo Real", pwplan_rt_cmd))
        if self.chk_throttling.isChecked():
            tasks.append(("Desativar Power Throttling", self.task_throttling))
        if self.chk_multimedia.isChecked():
            tasks.append(("Perfil Multimédia do Windows", self.task_multimedia))
        if self.chk_netdpc.isChecked():
            netdpc_cmd = """
            $ErrorActionPreference = 'SilentlyContinue'
            Get-NetAdapter -Physical | ForEach-Object {
                $props = Get-NetAdapterAdvancedProperty -Name $_.Name
                foreach ($p in $props) {
                    $dn = $p.DisplayName.ToLower()
                    if ($dn -like '*interrupt moderation*' -or $dn -like '*wake on magic*' -or $dn -like '*wake on pattern*' -or $dn -like '*green ethernet*' -or $dn -like '*energy efficient*') {
                        try { Set-NetAdapterAdvancedProperty -Name $_.Name -DisplayName $p.DisplayName -RegistryValue 0 -ErrorAction Stop } catch {}
                    }
                }
            }
            exit 0
            """
            tasks.append(("Otimizar Placas de Rede p/ DPC Baixo", netdpc_cmd))
        if self.chk_wifi_off.isChecked():
            wifi_cmd = """
            $ErrorActionPreference = 'SilentlyContinue'
            Get-NetAdapter | Where-Object { $_.PhysicalMediaType -match 'Native 802.11|Bluetooth' -or $_.InterfaceDescription -match 'wireless|wi-fi|wifi|802.11|bluetooth' } | ForEach-Object { Disable-NetAdapter -Name $_.Name -Confirm:$false }
            Get-PnpDevice -Class Bluetooth -Status OK | Disable-PnpDevice -Confirm:$false
            exit 0
            """
            tasks.append(("Desativar Wi-Fi/Bluetooth", wifi_cmd))
        if self.chk_dptf.isChecked():
            dptf_cmd = """
            $ErrorActionPreference = 'SilentlyContinue'
            Get-PnpDevice | Where-Object { $_.FriendlyName -match 'Dynamic Platform and Thermal Framework|DPTF' } | Disable-PnpDevice -Confirm:$false
            Get-Service | Where-Object { $_.Name -match 'esifsvc|dptf' } | ForEach-Object { Stop-Service $_.Name -Force; Set-Service $_.Name -StartupType Disabled }
            exit 0
            """
            tasks.append(("Desativar Intel DPTF (termal)", dptf_cmd))
        if self.chk_atk.isChecked():
            atk_cmd = """
            $ErrorActionPreference = 'SilentlyContinue'
            Get-Service | Where-Object { $_.Name -match 'ATK|ASUS' } | ForEach-Object { Stop-Service $_.Name -Force; Set-Service $_.Name -StartupType Disabled }
            exit 0
            """
            tasks.append(("Desativar serviços ASUS ATK", atk_cmd))
        if self.chk_latency_notes.isChecked():
            tasks.append(("Recomendações de Latência (BIOS/Drivers)", self.task_latency_notes))

        for _n, _v in _saved.items():
            getattr(self, _n).setChecked(_v)

        if not tasks:
            QMessageBox.warning(self, "Aviso", "Nenhuma opção selecionada nesta secção!")
            return

        self.btn_run.setEnabled(False)
        self.btn_drv_backup.setEnabled(False)
        self.btn_drv_restore.setEnabled(False)
        self.progress_bar.setValue(0)
        _sec = self._section_order[self.manage_menu.currentRow()]
        self.log(f"--- A EXECUTAR: {_sec} ---", 0)

        self.thread = WorkerThread(tasks)
        self.thread.log_signal.connect(self.log)
        self.thread.finished_signal.connect(self.on_finished)
        self.thread.start()

    def on_finished(self):
        self.btn_run.setEnabled(True)
        self.log("🔁 Reinicie o PC para aplicar as mudanças (Defender, Smart App Control, VBS e Sons).", 100)
        QMessageBox.information(self, "Sucesso", "Ambiente Workstation blindado com sucesso!\n🔁 Reinicie o PC para aplicar as mudanças de segurança.\nA janela continuará aberta para validação dos logs.")

def _elevate_if_needed():
    """Relança o Hub elevado (UAC). Devolve True se relançou e este processo deve sair."""
    if is_admin():
        return False
    try:
        if getattr(sys, 'frozen', False):
            target = sys.executable
            params = " ".join('"%s"' % a for a in sys.argv[1:])
        else:
            target = sys.executable
            script = '"%s"' % os.path.abspath(sys.argv[0])
            params = (script + " " + " ".join('"%s"' % a for a in sys.argv[1:])).strip()
        rc = ctypes.windll.shell32.ShellExecuteW(None, "runas", target, params, None, 1)
        return rc > 32  # >32 = relançou com sucesso
    except Exception:
        return False


if __name__ == "__main__":
    if _elevate_if_needed():
        sys.exit(0)
    app = QApplication(sys.argv)
    window = MasterStudioOptimizer()
    window.show()
    if not is_admin():
        QMessageBox.warning(window, "Sem privilégios de Administrador",
            "A elevação foi recusada. Alguns ajustes de sistema serão bloqueados pelo Windows.\nFeche e abra com o botão direito → 'Executar como administrador'.")
    sys.exit(app.exec())