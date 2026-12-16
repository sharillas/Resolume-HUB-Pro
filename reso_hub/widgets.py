"""Widgets partilhados do Reso Hub: HubCard, ReaderThread e ToggleSwitch."""
from PySide6.QtCore import Qt, QThread, Signal, QRectF, QSize
from PySide6.QtGui import QColor, QPainter, QFontMetrics
from PySide6.QtWidgets import (QGroupBox, QVBoxLayout, QHBoxLayout, QLabel,
                               QPushButton, QTableWidget, QTableWidgetItem,
                               QHeaderView, QWidget, QCheckBox)

ACCENT = "#00C2CB"


class ToggleSwitch(QCheckBox):
    """Interruptor on/off desenhado (pista + bolinha deslizante) + etiqueta."""

    TRACK_W = 44
    TRACK_H = 22

    def __init__(self, text="", parent=None):
        super().__init__(text, parent)
        self.setCursor(Qt.PointingHandCursor)
        self.setMinimumHeight(28)

    def sizeHint(self):
        fm = QFontMetrics(self.font())
        return QSize(self.TRACK_W + 12 + fm.horizontalAdvance(self.text()) + 8, 30)

    def hitButton(self, pos):
        return self.rect().contains(pos)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        y = (self.height() - self.TRACK_H) // 2
        track = QRectF(0, y, self.TRACK_W, self.TRACK_H)
        on = self.isChecked()
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(ACCENT) if on else QColor("#3A3A3A"))
        p.drawRoundedRect(track, self.TRACK_H / 2, self.TRACK_H / 2)
        d = self.TRACK_H - 6
        kx = (self.TRACK_W - d - 3) if on else 3
        p.setBrush(QColor("#FFFFFF"))
        p.drawEllipse(QRectF(kx, y + 3, d, d))
        p.setPen(QColor("#CFCFCF") if self.isEnabled() else QColor("#6A6A6A"))
        tr = QRectF(self.TRACK_W + 12, 0, self.width() - self.TRACK_W - 12, self.height())
        p.drawText(tr, Qt.AlignVCenter | Qt.AlignLeft, self.text())
        p.end()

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
