# -*- coding: utf-8 -*-
"""Radial HSV disc covering the full visible spectrum.

Angle = hue (0..359), radius = saturation (center = white, outer = pure
spectral color). The whole disc is pickable. Built once into a cached QImage
so dragging never repaints pixel by pixel.

Every interaction leaves through ONE signal (colorChanged), which makes it
impossible for the preview / brush / placed blocks to fall out of sync.
"""
import math
from PySide6.QtCore import Qt, Signal, QPointF, QTimer, QEvent
from PySide6.QtGui import QImage, QColor, QPainter, QPen
from PySide6.QtWidgets import QWidget


class ColorWheel(QWidget):
    colorChanged = Signal(QColor)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("vsColorWheel")
        self.setFixedSize(168, 168)
        self.setMouseTracking(True)
        self._hue = 200
        self._sat = 200
        self._sat_max = 255
        self._image = None
        self._pending = False
        self._build_image()
        # Fallback path: even if mousePressEvent is swallowed by a native
        # sibling window, the event filter still sees the press/move.
        self.installEventFilter(self)

    def hue(self):
        return self._hue

    def saturation(self):
        return self._sat

    def color(self):
        return QColor.fromHsv(self._hue, self._sat, 255)

    def emit_color(self):
        self.colorChanged.emit(self.color())

    def set_saturation(self, s):
        self._sat = max(0, min(255, int(s)))
        self.update()
        self.emit_color()

    def set_saturation_max(self, s, emit=True):
        """Slider changes the purity of the outer ring; rebuild throttled."""
        self._sat_max = max(1, min(255, int(s)))
        if self._pending:
            return
        self._pending = True
        QTimer.singleShot(0, self._rebuild)
        if emit:
            self.emit_color()

    def _rebuild(self):
        self._pending = False
        self._build_image()
        self.update()

    def _build_image(self):
        w, h = self.width(), self.height()
        img = QImage(w, h, QImage.Format_ARGB32)
        img.fill(QColor(0, 0, 0, 0))
        cx, cy = w / 2.0, h / 2.0
        r = min(w, h) / 2.0 - 4.0
        for y in range(h):
            dy = cy - y
            for x in range(w):
                dx = x - cx
                d = math.hypot(dx, dy)
                if d > r:
                    continue
                ang = math.degrees(math.atan2(dx, dy))
                hue = int(ang) % 360
                sat = int(self._sat_max * (d / r))
                img.setPixelColor(x, y, QColor.fromHsv(hue, sat, 255))
        self._image = img

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        if self._image is not None:
            p.drawImage(0, 0, self._image)
        c = QPointF(self.width() / 2.0, self.height() / 2.0)
        r = min(self.width(), self.height()) / 2.0 - 4.0
        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(QColor("#3E3E42"), 1))
        p.drawEllipse(c, r, r)
        ratio = min(1.0, self._sat / 255.0)
        a = math.radians(self._hue)
        rr = r * ratio
        x = c.x() + rr * math.sin(a)
        y = c.y() - rr * math.cos(a)
        p.setBrush(QColor(0, 0, 0, 0))
        p.setPen(QPen(QColor("#FFFFFF"), 2))
        p.drawEllipse(QPointF(x, y), 5, 5)
        p.setPen(QPen(QColor("#181818"), 1))
        p.drawEllipse(QPointF(x, y), 6, 6)

    def _pick(self, pos):
        c = QPointF(self.width() / 2.0, self.height() / 2.0)
        dx, dy = pos.x() - c.x(), pos.y() - c.y()
        d = math.hypot(dx, dy)
        r = min(self.width(), self.height()) / 2.0 - 4.0
        if d > r:
            d, dx, dy = r, dx * r / d, dy * r / d
        self._hue = int(math.degrees(math.atan2(dx, -dy))) % 360
        self._sat = int(self._sat_max * (min(d, r) / r))
        self.update()
        self.emit_color()

    @staticmethod
    def _pos(e):
        # e.pos() is a QPoint in every PySide6 version; position() is QPointF.
        try:
            return e.pos()
        except Exception:
            return e.position()

    def eventFilter(self, obj, ev):
        if obj is self:
            t = ev.type()
            if t == QEvent.MouseButtonPress and ev.button() == Qt.LeftButton:
                self._pick(self._pos(ev))
            elif t == QEvent.MouseMove and (ev.buttons() & Qt.LeftButton):
                self._pick(self._pos(ev))
        return super().eventFilter(obj, ev)
