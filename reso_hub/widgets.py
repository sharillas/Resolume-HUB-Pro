"""Widgets partilhados do Reso Hub: HubCard e ReaderThread."""
from PySide6.QtCore import Qt, QThread, Signal
from PySide6.QtWidgets import (QGroupBox, QVBoxLayout, QHBoxLayout, QLabel,
                               QPushButton, QTableWidget, QTableWidgetItem,
                               QHeaderView, QWidget)

_STATUS_COLORS = {"ok": "#3FB950", "warn": "#D29922", "error": "#F85149"}
_NEUTRAL = "#8B949E"


def status_color(status):
    """Devolve a cor do estado; desconhecido -> neutro."""
    return _STATUS_COLORS.get(status, _NEUTRAL)


class ReaderThread(QThread):
    """Corre uma funcao de leitura fora da GUI."""
    result_signal = Signal(object)
    error_signal = Signal(str)

    def __init__(self, fn):
        super().__init__()
        self.fn = fn

    def run(self):
        try:
            self.result_signal.emit(self.fn())
        except Exception as e:  # noqa: BLE001 - qualquer falha vira erro no cartao
            self.error_signal.emit(str(e))


class HubCard(QGroupBox):
    """Cartao de subsistema: estado em tabela + acoes + botao Verificar."""
    refresh_requested = Signal()

    def __init__(self, title):
        super().__init__(title)
        layout = QVBoxLayout(self)
        layout.setSpacing(8)

        self._status = QLabel("—")
        self._status.setStyleSheet(f"color: {_NEUTRAL}; font-weight: bold; background: transparent;")
        layout.addWidget(self._status)

        self._table = QTableWidget(0, 2)
        self._table.setHorizontalHeaderLabels(["Campo", "Valor"])
        self._table.verticalHeader().setVisible(False)
        self._table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeToContents)
        self._table.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
        self._table.setEditTriggers(QTableWidget.NoEditTriggers)
        self._table.setMinimumHeight(120)
        layout.addWidget(self._table)

        self._actions_row = QHBoxLayout()
        self._actions_host = QWidget()
        self._actions_host.setLayout(self._actions_row)
        layout.addWidget(self._actions_host)

        btn_row = QHBoxLayout()
        btn_row.addStretch(1)
        self._btn_refresh = QPushButton("🔄 Verificar")
        self._btn_refresh.clicked.connect(self.refresh_requested.emit)
        btn_row.addWidget(self._btn_refresh)
        layout.addLayout(btn_row)

    def _set_status(self, text, status):
        self._status.setText(text)
        self._status.setStyleSheet(
            f"color: {status_color(status)}; font-weight: bold; background: transparent;")

    def set_state(self, rows, status):
        """rows: lista de (campo, valor); status: ok|warn|error."""
        self._table.setRowCount(len(rows))
        for r, (label, value) in enumerate(rows):
            self._table.setItem(r, 0, QTableWidgetItem(str(label)))
            self._table.setItem(r, 1, QTableWidgetItem(str(value)))
        label_txt = {"ok": "● OK", "warn": "● Atenção", "error": "● Erro"}.get(status, "●")
        self._set_status(label_txt, status)
        self._btn_refresh.setEnabled(True)

    def set_actions(self, buttons):
        while self._actions_row.count():
            item = self._actions_row.takeAt(0)
            w = item.widget()
            if w is not None:
                w.setParent(None)
        for b in buttons:
            self._actions_row.addWidget(b)
        self._actions_row.addStretch(1)

    def show_busy(self):
        self._set_status("A ler…", "neutral")
        self._btn_refresh.setEnabled(False)

    def show_error(self, msg):
        self._set_status(f"● {msg}", "error")
        self._btn_refresh.setEnabled(True)
