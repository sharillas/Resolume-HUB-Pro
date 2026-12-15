"""Medidor em anel e barras de nucleo estilo Pixera Hub (QPainter)."""
from PySide6.QtCore import Qt, QRectF
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import QWidget


class CoreBars(QWidget):
    """Barras horizontais por nucleo (o 'Core Usage' do Pixera)."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._vals = []
        self.setMinimumSize(170, 120)

    def set_values(self, vals):
        self._vals = list(vals or [])
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        n = len(self._vals)
        if n:
            w = self.width()
            h = self.height()
            gap = 6
            bar_h = min(14, max(4, (h - gap * (n - 1)) / n))
            p.setPen(Qt.NoPen)
            for i, v in enumerate(self._vals):
                y = i * (bar_h + gap)
                p.setBrush(QColor("#3A3A3A"))
                p.drawRoundedRect(QRectF(0, y, w, bar_h), bar_h / 2, bar_h / 2)
                fw = max(0.0, min(100.0, float(v))) / 100.0 * w
                if fw > 0:
                    p.setBrush(QColor("#F5C518"))
                    p.drawRoundedRect(QRectF(0, y, fw, bar_h), bar_h / 2, bar_h / 2)
        p.end()

ACCENT = "#F5C518"
TRACK = "#3A3A3A"


def span_16(pct):
    """Angulo de varrimento em 1/16 de grau para 'pct' (0-100), sentido horario."""
    p = max(0.0, min(100.0, float(pct)))
    return -int(round(360 * 16 * p / 100.0))


class RingGauge(QWidget):
    """Anel com valor ao centro e etiqueta por baixo."""

    def __init__(self, label="", parent=None):
        super().__init__(parent)
        self._pct = 0.0
        self._value_text = "—"
        self._label = label
        self._accent = ACCENT
        self.setMinimumSize(120, 140)

    def set_value(self, pct, value_text=None, accent=None):
        self._pct = 0.0 if pct is None else float(pct)
        self._value_text = value_text if value_text is not None else f"{int(round(self._pct))}%"
        if accent:
            self._accent = accent
        self.update()

    def set_unknown(self, value_text="—"):
        self._pct = 0.0
        self._value_text = value_text
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        side = min(self.width(), self.height() - 24)
        thickness = max(8, side // 12)
        m = thickness / 2 + 2
        rect = QRectF(
            (self.width() - side) / 2 + m,
            m + 4,
            side - 2 * m,
            side - 2 * m,
        )

        pen = QPen(QColor(TRACK), thickness, Qt.SolidLine, Qt.RoundCap)
        p.setPen(pen)
        p.drawArc(rect, 0, 360 * 16)

        if self._pct > 0:
            pen.setColor(QColor(self._accent))
            p.setPen(pen)
            p.drawArc(rect, 90 * 16, span_16(self._pct))

        p.setPen(QColor("#FFFFFF"))
        f = p.font()
        f.setPointSize(max(11, side // 9))
        f.setBold(True)
        p.setFont(f)
        p.drawText(rect, Qt.AlignCenter, self._value_text)

        p.setPen(QColor("#9A9A9A"))
        f2 = p.font()
        f2.setPointSize(10)
        f2.setBold(False)
        p.setFont(f2)
        label_rect = QRectF(0, rect.bottom() + 2, self.width(), 20)
        p.drawText(label_rect, Qt.AlignHCenter | Qt.AlignTop, self._label)
        p.end()
