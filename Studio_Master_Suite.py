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
                             QStackedWidget, QComboBox, QProgressBar)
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
        if os.name == 'win32':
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
                spacing: 10px;
                color: #C2C7D0;
                padding: 4px 0px;
                background-color: transparent;
            }
            QCheckBox::indicator {
                width: 42px;
                height: 22px;
                border-radius: 11px;
                border: none;
                background-color: #3A3A3A;
                image: url("data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='42' height='22'><circle cx='11' cy='11' r='8' fill='%23D7D7D7'/></svg>");
            }
            QCheckBox::indicator:checked {
                background-color: #00C2CB;
                image: url("data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='42' height='22'><circle cx='31' cy='11' r='8' fill='%23FFFFFF'/></svg>");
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
        self.hub_page = HubPage(self.optimizer_page, self.optimizer_scroll, self.manage_sections)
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

    def init_optimizer_page(self):
        page = QWidget()
        main_layout = QVBoxLayout(page)
        main_layout.setContentsMargins(15, 15, 15, 15)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        
        scroll_content = QWidget()
        scroll_content.setObjectName("scrollContent")
        
        scroll_layout = QVBoxLayout(scroll_content)
        scroll_layout.setSpacing(12)
        scroll_layout.setContentsMargins(0, 0, 8, 0)

        header_layout = QHBoxLayout()
        
        self.btn_back = QPushButton("⬅ Voltar")
        self.btn_back.setObjectName("btnBack")
        self.btn_back.setFixedWidth(90)
        self.btn_back.clicked.connect(lambda: self.go_back_home())

        header_titles = QVBoxLayout()
        self.lbl_suite_title = QLabel("RESOLUME & PIXERA — STUDIO CONTROL SUITE")
        self.lbl_suite_title.setFont(QFont("Segoe UI", 15, QFont.Bold))
        self.lbl_suite_title.setStyleSheet("color: #FFFFFF; background: transparent;")
        
        self.lbl_suite_sub = QLabel("Otimização de Kernel para Windows 11 Pro for Workstations")
        self.lbl_suite_sub.setStyleSheet("color: #8B949E; font-size: 12px; background: transparent;")

        header_titles.addWidget(self.lbl_suite_title)
        header_titles.addWidget(self.lbl_suite_sub)

        header_layout.addWidget(self.btn_back)
        header_layout.addLayout(header_titles)
        scroll_layout.addLayout(header_layout)

        # 1. Sistema Operacional & Estabilidade
        sys_group = QGroupBox("1. Sistema Operacional, Kernel & Estabilidade Crítica")
        sys_layout = QVBoxLayout()
        sys_layout.setSpacing(4)
        
        self.chk_power = QCheckBox("Ativar Plano de Energia 'Desempenho Máximo' (Ultimate Performance)")
        self.chk_power.setChecked(True)
        self.chk_mpo = QCheckBox("Desativar MPO (Multiplane Overlay - Elimina Stuttering de Vídeo)")
        self.chk_mpo.setChecked(True)
        self.chk_priority = QCheckBox("Ajustar Win32PrioritySeparation (Prioridade de Threads em Primeiro Plano)")
        self.chk_priority.setChecked(True)
        self.chk_pagefile = QCheckBox("Definir Pagefile (Memória Virtual) Fixo em 16GB no C:\\")
        self.chk_pagefile.setChecked(True)
        self.chk_bsod = QCheckBox("Desativar Reinicialização Automática em caso de BSOD (Tela Azul)")
        self.chk_bsod.setChecked(True)

        for chk in [self.chk_power, self.chk_mpo, self.chk_priority, self.chk_pagefile, self.chk_bsod]:
            sys_layout.addWidget(chk)
        sys_group.setLayout(sys_layout)
        scroll_layout.addWidget(sys_group)

        # 2. Limpeza de Caches
        cache_group = QGroupBox("2. Limpeza de Caches & Arquivos Temporários")
        cache_layout = QVBoxLayout()
        self.chk_clean_cache = QCheckBox("Executar Limpeza Profunda (Resolume Cache + Temp Windows + DirectX Shaders)")
        self.chk_clean_cache.setChecked(True)
        cache_layout.addWidget(self.chk_clean_cache)
        cache_group.setLayout(cache_layout)
        scroll_layout.addWidget(cache_group)

        # 3. Rede
        net_group = QGroupBox("3. Rede & Protocolos de Controle (ArtNet / sACN / NDI)")
        net_layout = QVBoxLayout()
        self.chk_eee = QCheckBox("Desativar 'Energy Efficient Ethernet' (Previne jitter em pacotes DMX/Rede)")
        self.chk_eee.setChecked(True)
        net_layout.addWidget(self.chk_eee)
        net_group.setLayout(net_layout)
        scroll_layout.addWidget(net_group)

        # 4. Debloat Profundo & Defender
        debloat_group = QGroupBox("4. Limpeza de Bloatware, Apps UWP & Windows Defender")
        debloat_layout = QVBoxLayout()
        debloat_layout.setSpacing(4)
        
        self.chk_uwp = QCheckBox("Remover Apps UWP Nativos (Xbox, Cortana, Maps, Skype, Zune, etc.)")
        self.chk_uwp.setChecked(True)
        self.chk_onedrive = QCheckBox("Encerrar e Desativar Microsoft OneDrive")
        self.chk_onedrive.setChecked(True)
        self.chk_update_block = QCheckBox("Bloquear Totalmente o Serviço do Windows Update (wuauserv)")
        self.chk_update_block.setChecked(True)
        self.chk_defender = QCheckBox("Configurar Políticas de Desativação do Windows Defender")
        self.chk_defender.setChecked(True)

        for chk in [self.chk_uwp, self.chk_onedrive, self.chk_update_block, self.chk_defender]:
            debloat_layout.addWidget(chk)
        debloat_group.setLayout(debloat_layout)
        scroll_layout.addWidget(debloat_group)

        # 5. GPU
        self.gpu_group = QGroupBox("5. Ajustes de Placa de Vídeo & Renderização")
        gpu_layout = QVBoxLayout()
        gpu_layout.setSpacing(4)
        
        self.chk_gpu_power = QCheckBox("Forçar Gerenciamento de Energia para 'Desempenho Máximo'")
        self.chk_gpu_power.setChecked(True)
        self.chk_hags = QCheckBox("Desativar HAGS (Hardware-Accelerated GPU Scheduling)")
        self.chk_hags.setChecked(True)
        self.chk_gamebar = QCheckBox("Corrigir Gaming Overlay (Game Bar / GameDVR) ao abrir o Resolume Arena")
        self.chk_gamebar.setChecked(True)

        gpu_layout.addWidget(self.chk_gpu_power)
        gpu_layout.addWidget(self.chk_hags)
        gpu_layout.addWidget(self.chk_gamebar)
        self.gpu_group.setLayout(gpu_layout)
        scroll_layout.addWidget(self.gpu_group)

        # 6. Backup de Drivers
        drivers_group = QGroupBox("6. Backup & Clonagem de Drivers (para PC idêntico)")
        drivers_layout = QVBoxLayout()
        drivers_layout.setSpacing(6)

        lbl_drivers = QLabel("Exporta todos os drivers instalados (DISM) para C:\\Drivers_Backup.\nCopie a pasta para outro PC com o mesmo modelo e Windows e clique em Restaurar.")
        lbl_drivers.setWordWrap(True)
        lbl_drivers.setStyleSheet("color: #8B949E; font-size: 12px; background: transparent;")
        drivers_layout.addWidget(lbl_drivers)

        drivers_btn_row = QHBoxLayout()
        drivers_btn_row.setSpacing(10)
        self.btn_drv_backup = QPushButton("💾 Backup de Drivers")
        self.btn_drv_backup.clicked.connect(self.run_driver_backup)
        self.btn_drv_restore = QPushButton("🔧 Restaurar Drivers")
        self.btn_drv_restore.clicked.connect(self.run_driver_restore)
        drivers_btn_row.addWidget(self.btn_drv_backup)
        drivers_btn_row.addWidget(self.btn_drv_restore)
        drivers_layout.addLayout(drivers_btn_row)
        drivers_group.setLayout(drivers_layout)
        scroll_layout.addWidget(drivers_group)

        # 7. Blindagem Total de Segurança
        sec_group = QGroupBox("7. Blindagem Total de Segurança & Silêncio (Produção em Tempo Real)")
        sec_layout = QVBoxLayout()
        sec_layout.setSpacing(4)

        self.chk_tamper = QCheckBox("Desativar Proteção Tamper (se bloqueada, seguir instruções do log)")
        self.chk_tamper.setChecked(True)
        self.chk_kill_defender = QCheckBox("Matar Windows Defender (serviços, proteção em tempo real e políticas)")
        self.chk_kill_defender.setChecked(True)
        self.chk_smartscreen = QCheckBox("Desativar SmartScreen (Explorer, Edge e Apps)")
        self.chk_smartscreen.setChecked(True)
        self.chk_sac = QCheckBox("Desativar Smart App Control (requer reinício)")
        self.chk_sac.setChecked(True)
        self.chk_sechealth = QCheckBox("Remover app Windows Security e silenciar Security Center")
        self.chk_sechealth.setChecked(True)
        self.chk_vbs = QCheckBox("Desativar Core Isolation / VBS / Memory Integrity (requer reinício)")
        self.chk_vbs.setChecked(True)
        self.chk_sounds = QCheckBox("Silenciar Sons do Sistema (esquema 'Sem Sons')")
        self.chk_sounds.setChecked(True)
        self.chk_firewall = QCheckBox("Desativar Windows Firewall (apenas redes de show isoladas)")
        self.chk_firewall.setChecked(False)
        self.chk_uac = QCheckBox("UAC: elevar sem prompt (administração silenciosa)")
        self.chk_uac.setChecked(False)

        for chk in [self.chk_tamper, self.chk_kill_defender, self.chk_smartscreen, self.chk_sac,
                    self.chk_sechealth, self.chk_vbs, self.chk_sounds, self.chk_firewall, self.chk_uac]:
            sec_layout.addWidget(chk)
        sec_group.setLayout(sec_layout)
        scroll_layout.addWidget(sec_group)

        # 8. Latência DPC em Tempo Real
        lat_group = QGroupBox("8. Latência DPC/ISR em Tempo Real (Áudio & Vídeo)")
        lat_layout = QVBoxLayout()
        lat_layout.setSpacing(4)

        self.chk_pwplan_rt = QCheckBox("Otimizar Power Plan p/ Tempo Real (CPU min 100%, boost agressivo, PCIe/USB sem economia)")
        self.chk_pwplan_rt.setChecked(True)
        self.chk_throttling = QCheckBox("Desativar Power Throttling do Windows")
        self.chk_throttling.setChecked(True)
        self.chk_multimedia = QCheckBox("Perfil Multimédia (SystemResponsiveness=10, NetworkThrottlingIndex=máx)")
        self.chk_multimedia.setChecked(True)
        self.chk_netdpc = QCheckBox("Otimizar placas de rede (Interrupt Moderation OFF, Wake-on-LAN OFF)")
        self.chk_netdpc.setChecked(True)
        self.chk_wifi_off = QCheckBox("Desativar Wi-Fi/Bluetooth (reduz DPC — use cabo de rede)")
        self.chk_wifi_off.setChecked(False)
        self.chk_dptf = QCheckBox("Desativar Intel DPTF (termal) — elimina ISR do esif_lf.sys")
        self.chk_dptf.setChecked(True)
        self.chk_atk = QCheckBox("Desativar serviços ASUS (ATK Package/Hotkeys) — reduz ACPI/WDF")
        self.chk_atk.setChecked(True)
        self.chk_latency_notes = QCheckBox("Mostrar recomendações BIOS/drivers para latência baixa")
        self.chk_latency_notes.setChecked(True)

        for chk in [self.chk_pwplan_rt, self.chk_throttling, self.chk_multimedia,
                    self.chk_netdpc, self.chk_wifi_off, self.chk_dptf, self.chk_atk,
                    self.chk_latency_notes]:
            lat_layout.addWidget(chk)
        lat_group.setLayout(lat_layout)
        scroll_layout.addWidget(lat_group)

        self.progress_bar = QProgressBar()
        self.progress_bar.setValue(0)
        scroll_layout.addWidget(self.progress_bar)

        self.log_box = QTextEdit()
        self.log_box.setReadOnly(True)
        self.log_box.setMinimumHeight(110)
        scroll_layout.addWidget(self.log_box)

        actions_layout = QHBoxLayout()
        actions_layout.setSpacing(10)

        self.btn_guide = QPushButton("📄 Gerar Guia (TXT)")
        self.btn_guide.clicked.connect(self.generate_field_guide)

        self.btn_latmon = QPushButton("📊 LatencyMon")
        self.btn_latmon.clicked.connect(self.open_latencymon)

        for btn in [self.btn_guide, self.btn_latmon]:
            actions_layout.addWidget(btn)

        scroll_layout.addLayout(actions_layout)

        self.btn_run = QPushButton("EXECUTAR BLINDAGEM COMPLETA DO SISTEMA")
        self.btn_run.setObjectName("btnAction")
        self.btn_run.clicked.connect(self.run_optimizations)
        scroll_layout.addWidget(self.btn_run)

        scroll.setWidget(scroll_content)
        main_layout.addWidget(scroll)

        self.optimizer_scroll = scroll
        self.manage_sections = [
            ("Sistema & Kernel", sys_group),
            ("Limpeza de Cache", cache_group),
            ("Rede & Protocolos", net_group),
            ("Debloat & Defender", debloat_group),
            ("GPU & Render", self.gpu_group),
            ("Drivers", drivers_group),
            ("Segurança & Silêncio", sec_group),
            ("Latência DPC/ISR", lat_group),
        ]
        self.optimizer_page = page

    def go_to_optimizer(self):
        selected_idx = self.gpu_combo.currentIndex()
        if selected_idx == 0:
            self.gpu_mode = "nvidia"
            self.lbl_suite_title.setText("RESOLUME & PIXERA — NVIDIA STUDIO SUITE")
            self.lbl_suite_sub.setText("Win 11 Pro for Workstations | NVIDIA RTX A4000 / Quadro")
            self.chk_gpu_power.setText("Forçar Gerenciamento de Energia para 'Prefer Maximum Performance'")
        elif selected_idx == 1:
            self.gpu_mode = "amd"
            self.lbl_suite_title.setText("RESOLUME & PIXERA — AMD RADEON PRO SUITE")
            self.lbl_suite_sub.setText("Win 11 Pro for Workstations | AMD Radeon Pro W6800")
            self.chk_gpu_power.setText("Otimizar Perfil de Desempenho Workstation para AMD Pro")
        else:
            self.gpu_mode = "gtx1060_laptop"
            self.lbl_suite_title.setText("RESOLUME & PIXERA — GTX 1060 LAPTOP SUITE")
            self.lbl_suite_sub.setText("Win 11 Pro for Workstations | NVIDIA GTX 1060 Mobile Portátil")
            self.chk_gpu_power.setText("Forçar Máximo Desempenho Energético na GTX 1060 Mobile")
        
        self.resize(1180, 820)
        self.hub_page.tabs.buttons()[0].setChecked(True)
        self.hub_page.stack.setCurrentIndex(0)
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

    def open_latencymon(self):
        possible_paths = [
            r"C:\Program Files\Resplendence\LatencyMon\latencymon.exe",
            r"C:\Program Files (x86)\Resplendence\LatencyMon\latencymon.exe"
        ]
        launched = False
        for path in possible_paths:
            if os.path.exists(path):
                subprocess.Popen([path])
                self.log(f"🚀 LatencyMon aberto: {path}", self.progress_bar.value())
                launched = True
                break
        if not launched:
            webbrowser.open("https://resplendence.com/latencymon")
            self.log("⚠️ LatencyMon não encontrado. A abrir site oficial...", self.progress_bar.value())
            QMessageBox.information(self, "LatencyMon", "O LatencyMon não está instalado.\nAbrimos o site oficial para download.")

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
        if os.name == 'win32':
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

        tasks.append(("Criar Atalho na Área de Trabalho", lambda log_cb: self.create_desktop_shortcut()))

        if not tasks:
            QMessageBox.warning(self, "Aviso", "Nenhuma opção selecionada!")
            return

        self.btn_run.setEnabled(False)
        self.progress_bar.setValue(0)
        self.log("--- INICIANDO BLINDAGEM DO WORKSTATION ---", 0)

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