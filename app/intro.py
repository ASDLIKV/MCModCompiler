# -*- coding: utf-8 -*-
"""Startup intro: black four-point star, rotation, trailing text, rise.

Phases (driven by QTimer, painted by QPainter):
1. Star sits right of center, spins and moves left while "MC RTY" appears
   along the area it has swept.
2. Star plus text rise together to the upper center of the screen.
3. Both fade out; finished() is emitted so main window can show.

play_intro() is the stable public entry. It keeps a module level reference
so the window cannot be garbage collected, and it never swallows errors.
"""
import math
import os
import time
import traceback

from PySide6.QtCore import Qt, QTimer, Signal, QPoint
from PySide6.QtGui import QColor, QFont, QPainter, QPen, QPolygon, QBrush
from PySide6.QtWidgets import QWidget, QApplication

STAR_FILL = "#000000"
STAR_EDGE = "#9184EE"
TEXT = "#D2CCF8"
WORD = "MC RTY"

P1 = 1400.0
P2 = 2200.0
P3 = 2450.0

_ACTIVE = None
_PLAYED = False


def _ease(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3.0 - 2.0 * t)


def _log(msg):
    try:
        p = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                         "error.log")
        with open(p, "a", encoding="utf-8") as f:
            f.write("[intro] " + msg + "\n")
    except Exception:
        pass


def is_active():
    return _ACTIVE is not None


def has_played():
    return _PLAYED


def play_intro(on_done=None):
    """Show the intro fullscreen and call on_done() when it ends or is skipped."""
    global _ACTIVE, _PLAYED
    if _ACTIVE is not None or _PLAYED:
        if on_done:
            on_done()
        return None
    try:
        w = IntroWindow()
        _ACTIVE = w
        _PLAYED = True

        def done():
            global _ACTIVE
            _ACTIVE = None
            w.close()
            # Main window is opaque now, so showing it after the transparent
            # intro closes produces no desktop-colored flash.
            if on_done:
                on_done()

        w.finished.connect(done)
        w.show()
        w.repaint()
        QApplication.processEvents()
        w.start()
        return w
    except Exception:
        _log("play_intro failed\n" + traceback.format_exc())
        _ACTIVE = None
        _PLAYED = False
        if on_done:
            on_done()
        return None


class IntroWindow(QWidget):
    finished = Signal()

    def __init__(self):
        super().__init__()
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint)
        scr = QApplication.primaryScreen()
        self.setGeometry(scr.geometry() if scr else self.rect())
        # Transparency belongs to the INTRO layer, not the main window.
        # The star and text float over whatever is behind (desktop / main UI).
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_DeleteOnClose, False)

        self._t0 = time.perf_counter() * 1000.0
        self._done = False
        self._timer = QTimer(self)
        self._timer.setInterval(16)
        self._timer.timeout.connect(self._tick)

    def start(self):
        self._t0 = time.perf_counter() * 1000.0
        self._timer.start()

    def _tick(self):
        if time.perf_counter() * 1000.0 - self._t0 >= P3:
            self._finish()
        else:
            self.update()

    def _finish(self):
        if self._done:
            return
        self._done = True
        self._timer.stop()
        self.finished.emit()

    def mousePressEvent(self, event):
        self._finish()
        super().mousePressEvent(event)

    def keyPressEvent(self, event):
        self._finish()
        super().keyPressEvent(event)

    def _state(self):
        t = time.perf_counter() * 1000.0 - self._t0
        w, h = self.width(), self.height()
        p1 = _ease(t / P1)
        star_x = w * (0.68 - 0.30 * p1)
        star_y = h * 0.50
        angle = t * 360.0 / 900.0
        shown = min(len(WORD), int(p1 * len(WORD) + 0.35))
        alpha = 1.0

        if t > P1:
            p2 = _ease((t - P1) / (P2 - P1))
            star_x = w * (0.38 + 0.06 * p2)
            star_y = h * (0.50 - 0.26 * p2)
            angle = P1 * 360.0 / 900.0 + p2 * 180.0
            shown = len(WORD)
        if t > P2:
            alpha = max(0.0, 1.0 - (t - P2) / (P3 - P2))
        return star_x, star_y, angle, shown, alpha

    @staticmethod
    def _star_polygon(r=26.0, ri=8.0):
        pts = []
        for i in range(8):
            a = math.radians(i * 45.0 - 90.0)
            rad = r if i % 2 == 0 else ri
            pts.append(QPoint(int(rad * math.cos(a)), int(rad * math.sin(a))))
        return QPolygon(pts)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        # Clear to fully transparent instead of painting an opaque backdrop.
        p.setCompositionMode(QPainter.CompositionMode_Source)
        p.fillRect(self.rect(), QColor(0, 0, 0, 0))
        p.setCompositionMode(QPainter.CompositionMode_SourceOver)
        sx, sy, ang, shown, alpha = self._state()
        p.setOpacity(alpha)

        font = QFont("Segoe UI", 26)
        font.setBold(True)
        p.setFont(font)
        fm = p.fontMetrics()
        gap = 10
        widths = [fm.horizontalAdvance(c) + gap for c in WORD]
        total = sum(widths)
        tx = sx + 42
        if tx + total > self.width() - 24:
            tx = sx - 42 - total
        cx = tx
        ty = int(sy + fm.height() / 2 - fm.descent())
        for i in range(shown):
            # Thin dark outline keeps the light text readable when the
            # transparent intro sits over a bright desktop.
            p.setPen(QColor("#181818"))
            p.drawText(int(cx) + 1, ty + 1, WORD[i])
            p.setPen(QColor(TEXT))
            p.drawText(int(cx), ty, WORD[i])
            cx += widths[i]

        p.save()
        p.translate(sx, sy)
        p.rotate(ang)
        p.setBrush(QBrush(QColor(STAR_FILL)))
        p.setPen(QPen(QColor(STAR_EDGE), 1.6))
        p.drawPolygon(self._star_polygon())
        p.restore()
        p.end()
