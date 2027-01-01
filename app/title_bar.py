# -*- coding: utf-8 -*-
"""Fluent style dark title bar, replaces the system white caption bar."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QWidget, QHBoxLayout, QLabel, QPushButton

CAPTION = [
    ("_", "vsCaptionBtn"),
    ("[]", "vsCaptionBtn"),
    ("X", "vsCaptionBtnClose"),
]


class VsTitleBar(QWidget):
    def __init__(self, host=None):
        super().__init__(host)
        self.setObjectName("vsTitleBar")
        self.setFixedHeight(36)
        self._drag = None

        lay = QHBoxLayout(self)
        lay.setContentsMargins(14, 0, 0, 0)
        lay.setSpacing(0)
        self.l_title = QLabel("")
        self.l_title.setObjectName("vsTitleText")
        lay.addWidget(self.l_title)
        lay.addStretch(1)

        self.b_min = QPushButton(CAPTION[0][0])
        self.b_min.setObjectName(CAPTION[0][1])
        self.b_max = QPushButton(CAPTION[1][0])
        self.b_max.setObjectName(CAPTION[1][1])
        self.b_close = QPushButton(CAPTION[2][0])
        self.b_close.setObjectName(CAPTION[2][1])
        for b in (self.b_min, self.b_max, self.b_close):
            b.setFixedSize(46, 36)
            lay.addWidget(b)

        self.b_min.clicked.connect(lambda: self.window().showMinimized())
        self.b_max.clicked.connect(self.toggle_max)
        self.b_close.clicked.connect(lambda: self.window().close())

    def bind(self, host):
        self.l_title.setText(host.windowTitle())
        try:
            host.windowTitleChanged.connect(self.l_title.setText)
        except Exception:
            pass

    def set_title(self, text):
        self.l_title.setText(text)

    def toggle_max(self):
        w = self.window()
        w.showNormal() if w.isFullScreen() else w.showFullScreen()

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            gp = self._global(event)
            self._drag = gp - self.window().pos()
            event.accept()
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if self._drag is not None and (event.buttons() & Qt.LeftButton):
            self.window().move(self._global(event) - self._drag)
            event.accept()
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        self._drag = None
        super().mouseReleaseEvent(event)

    def mouseDoubleClickEvent(self, event):
        self.toggle_max()
        super().mouseDoubleClickEvent(event)

    @staticmethod
    def _global(event):
        try:
            return event.globalPosition().toPoint()
        except AttributeError:
            return event.globalPos()
