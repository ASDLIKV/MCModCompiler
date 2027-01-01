# -*- coding: utf-8 -*-
"""Main window: three buttons, dark theme, fullscreen / minimize.

Button 1 opens the two step wizard (loader then project type).
Buttons 2 and 3 are marked TESTING and do nothing but show a message.
"""
from PySide6.QtCore import Qt, QTimer, QPropertyAnimation, QEasingCurve
from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QPushButton,
    QLabel, QMessageBox, QFrame, QApplication,
)

from .new_project_wizard import NewProjectWizard
from .project_editor import ProjectEditor
from .title_bar import VsTitleBar


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowFlags(Qt.FramelessWindowHint)
        self.setObjectName("vsMainWindow")
        # Opaque window: only the intro layer is transparent.
        self.setWindowTitle("MC 模组编译器")
        self.resize(1120, 720)
        self._wizard = None
        self._editor = None
        self._intro_checked = False
        self._intro_anim = None

        central = QWidget()
        central.setObjectName("vsCentral")
        cv = QVBoxLayout(central)
        cv.setContentsMargins(0, 0, 0, 0)
        cv.setSpacing(0)
        self.title_bar = VsTitleBar()
        cv.addWidget(self.title_bar)
        page = QWidget()
        page.setObjectName("vsHomePage")
        cv.addWidget(page, 1)

        # Pure black gap on all four sides; the top edge stays below the
        # small white caption text in the title bar.
        pad = QVBoxLayout(page)
        pad.setContentsMargins(24, 20, 24, 24)
        pad.setSpacing(0)
        frame = QFrame()
        frame.setObjectName("vsHomeFrame")
        pad.addWidget(frame)

        outer = QHBoxLayout(frame)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        left = QWidget()
        left.setObjectName("vsHomeLeft")
        lv = QVBoxLayout(left)
        lv.setContentsMargins(48, 40, 0, 0)
        t = QLabel("MC 模组编译器")
        t.setObjectName("title")
        lv.addWidget(t, 0, Qt.AlignLeft | Qt.AlignTop)
        lv.addStretch(1)
        outer.addWidget(left, 1)

        panel = QWidget()
        panel.setObjectName("vsPanel")
        panel.setFixedWidth(560)
        outer.addWidget(panel)

        layout = QVBoxLayout(panel)
        # Right margin 72: rectangle sits right, but not against the edge.
        layout.setContentsMargins(32, 40, 72, 48)
        layout.setSpacing(12)
        layout.addSpacing(24)

        b1 = QPushButton("1  创建新的项目")
        b1.setObjectName("bigBtn")
        b1.clicked.connect(self.open_wizard)
        b2 = QPushButton("2  [测试中] 打开已有项目")
        b2.setObjectName("bigBtn")
        b2.clicked.connect(self.testing)
        b3 = QPushButton("3  [测试中] 导出 / 构建设置")
        b3.setObjectName("bigBtn")
        b3.clicked.connect(self.testing)

        # Take the longest button as the reference, add a little, then
        # make all three the same width.
        btn_w = min(b3.sizeHint().width() + 24, 400)
        for b in (b1, b2, b3):
            b.setFixedWidth(btn_w)
            b.setMinimumHeight(52)

        # A deep gray frame wraps the three buttons and extends downward,
        # so it reads as a tall rectangle instead of a tight outline.
        btn_frame = QFrame()
        btn_frame.setObjectName("vsButtonFrame")
        bf_v = QVBoxLayout(btn_frame)
        bf_v.setContentsMargins(32, 16, 0, 0)
        bf_v.setSpacing(12)
        for b in (b1, b2, b3):
            bf_v.addWidget(b, 0, Qt.AlignRight)
        bf_v.addStretch(1)
        btn_frame.setFixedWidth(btn_w + 32)
        btn_frame.setFixedHeight(3 * 52 + 2 * 12 + 16 + 180)

        layout.addWidget(btn_frame, 0, Qt.AlignRight)
        layout.addStretch(1)

        self.setCentralWidget(central)
        self.title_bar.bind(self)

    def showEvent(self, event):
        super().showEvent(event)
        if not self._intro_checked:
            self._intro_checked = True
            QTimer.singleShot(0, self._maybe_intro)

    def _maybe_intro(self):
        try:
            from .intro import play_intro, is_active, has_played
            if is_active() or has_played():
                return
            self.hide()
            play_intro(self.show_after_intro)
        except Exception:
            self.show_after_intro()

    def _place_window(self):
        """Center on the screen the window actually lives on.

        primaryScreen() is wrong on multi-monitor setups and was the reason
        the window kept landing off to one side. self.screen() is valid only
        after show(), which is exactly when this is called.
        """
        try:
            scr = self.screen() or QApplication.primaryScreen()
            g = scr.availableGeometry() if scr else None
            if g is not None:
                self.move(g.x() + (g.width() - self.width()) // 2,
                          g.y() + (g.height() - self.height()) // 2)
        except Exception:
            pass

    def show_after_intro(self):
        """Show the opaque main window with a short slide up.

        No windowOpacity animation: the main window must stay solid so the
        title bar and buttons are always readable.
        """
        self.setWindowOpacity(1.0)
        self.show()
        self.raise_()
        self._place_window()
        end = self.pos()
        start = self.pos()
        start.setY(start.y() + 60)
        self.move(start)
        try:
            slide = QPropertyAnimation(self, b"pos")
            slide.setDuration(200)
            slide.setStartValue(start)
            slide.setEndValue(end)
            slide.setEasingCurve(QEasingCurve.OutCubic)
            self._intro_anim = slide
            slide.finished.connect(self._place_window)
            slide.start()
            # One more settle after the event loop drains, in case a WM
            # repositions the frameless window during the animation.
            QTimer.singleShot(260, self._place_window)
        except Exception:
            self.move(end)

    def toggle_fullscreen(self):
        self.showNormal() if self.isFullScreen() else self.showFullScreen()

    def keyPressEvent(self, event):
        if event.key() == Qt.Key_F11:
            self.toggle_fullscreen()
        elif event.key() == Qt.Key_Escape and self.isFullScreen():
            self.showNormal()
        super().keyPressEvent(event)

    def open_wizard(self):
        if self._wizard is not None:
            self._wizard.raise_()
            return
        self._wizard = NewProjectWizard()
        self._wizard.accepted.connect(self.on_wizard_done)
        self._wizard.closed.connect(self.on_wizard_closed)
        self.hide()
        self._wizard.move(self.pos())
        self._wizard.show()
        QTimer.singleShot(0, self._wizard._place_window)

    def on_wizard_done(self, loader, ptype):
        self._wizard = None
        self._editor = ProjectEditor(loader=loader, ptype=ptype)
        self._editor.closed.connect(self.on_editor_closed)
        self._editor.show()

    def on_editor_closed(self):
        self._editor = None
        self.show()

    def on_wizard_closed(self):
        self._wizard = None
        if self._editor is None:
            self.show()

    @staticmethod
    def testing():
        QMessageBox.information(
            None, "测试中",
            "该功能标记为测试中，暂未启用。\n"
            "当前路径：选加载器 > 选类型 > 编辑 > 开始制作。\n"
            "一步步测试，一步步改进，不会崩溃。")
