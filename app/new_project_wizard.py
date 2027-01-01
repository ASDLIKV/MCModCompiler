# -*- coding: utf-8 -*-
"""Create New Project: step 1 select loader, step 2 select type.

Both steps share the same shell as the home page: pure black gap, gray
frame, left title / hint, right deep gray rectangle with the controls,
and three small nav buttons in the bottom right corner.
Undescribed features are marked [TESTING] and only show a message.
"""
from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QPushButton,
    QLabel, QComboBox, QStackedWidget, QMessageBox, QFrame, QApplication,
)

from .loader_panel import LOADERS, LOADER_LABELS, TYPE_LABELS
from .title_bar import VsTitleBar

PROJECT_TYPES = ["Mod", "Resource Pack", "Function Pack"]
PANEL_W = 560
# Fixed width of the deep gray rectangle; its position is decided by
# AlignRight in the panel layout, so it is independent of the right margin.
PANEL_CONTENT_W = 416
CONTENT_W = PANEL_CONTENT_W - 4
FRAME_H = 460
NAV_BTN_W = 110
NAV_BTN_H = 32

TYPE_DESC = {
    "Mod": "生成加载器入口文件 + 函数 + NBT 规则 + 模型动画数据",
    "Resource Pack": "pack.mcmeta 与 assets 结构，像素模型转 JSON",
    "Function Pack": "pack.mcmeta 与 data/<名称>/function 函数文件",
}


class NewProjectWizard(QMainWindow):
    accepted = Signal(str, str)
    closed = Signal()

    def __init__(self):
        super().__init__()
        self.setWindowFlags(Qt.FramelessWindowHint)
        self.setWindowTitle("创建新的项目 - 选择模组加载器")
        self.resize(1120, 720)
        self.step = 0
        self.loader_keys = list(LOADERS.keys())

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

        # Same pure black gap and gray frame as the home page.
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
        lv.setContentsMargins(48, 40, 0, 40)
        t = QLabel("MC 模组编译器")
        t.setObjectName("title")
        lv.addWidget(t, 0, Qt.AlignLeft | Qt.AlignTop)
        lv.addStretch(1)
        self.l_hint = QLabel("然后点击下一步选择项目类型")
        self.l_hint.setObjectName("hint")
        self.l_hint.setWordWrap(True)
        lv.addWidget(self.l_hint, 0, Qt.AlignLeft | Qt.AlignBottom)
        outer.addWidget(left, 1)

        panel = QWidget()
        panel.setObjectName("vsPanel")
        panel.setFixedWidth(PANEL_W)
        outer.addWidget(panel)

        playout = QVBoxLayout(panel)
        # Same right margin as the home page, so the rectangle sits at the
        # same horizontal position on both pages.
        playout.setContentsMargins(32, 40, 72, 48)
        playout.setSpacing(12)

        self.l_title = QLabel("1. 选择模组加载器")
        self.l_title.setObjectName("title")
        playout.addWidget(self.l_title)
        playout.addSpacing(12)

        # Deep gray tall rectangle, same look as the home page button frame.
        btn_frame = QFrame()
        btn_frame.setObjectName("vsButtonFrame")
        btn_frame.setFixedWidth(PANEL_CONTENT_W)
        btn_frame.setFixedHeight(FRAME_H)
        bf = QVBoxLayout(btn_frame)
        bf.setContentsMargins(0, 16, 0, 16)
        bf.setSpacing(0)
        self.stack = QStackedWidget()
        self.stack.addWidget(self._page_loader())
        self.stack.addWidget(self._page_type())
        bf.addWidget(self.stack, 1)

        # Nav lives INSIDE the rectangle now, pinned to its bottom right.
        # Both steps share this one nav, so step 2 stays identical.
        nav = QHBoxLayout()
        nav.setContentsMargins(0, 0, 12, 12)
        nav.setSpacing(8)
        self.b_back = QPushButton("<- 上一步")
        self.b_back.clicked.connect(self.go_back)
        self.b_cancel = QPushButton("取消")
        self.b_cancel.clicked.connect(self.close)
        self.b_next = QPushButton("下一步 ->")
        self.b_next.clicked.connect(self.go_next)
        nav.addStretch(1)
        for b in (self.b_back, self.b_cancel, self.b_next):
            b.setObjectName("miniBtn")
            b.setFixedSize(NAV_BTN_W, NAV_BTN_H)
            nav.addWidget(b)
        bf.addLayout(nav)

        playout.addWidget(btn_frame, 0, Qt.AlignRight)
        playout.addStretch(1)

        self.setCentralWidget(central)
        self.title_bar.bind(self)
        self._sync()

    def _place_window(self):
        """Center on the actual screen; called after show() by the caller."""
        try:
            scr = self.screen() or QApplication.primaryScreen()
            g = scr.availableGeometry() if scr else None
            if g is not None:
                self.move(g.x() + (g.width() - self.width()) // 2,
                          g.y() + (g.height() - self.height()) // 2)
        except Exception:
            pass

    def _loader_key(self):
        return self.loader_keys[self.c_loader.currentIndex()]

    def _page_loader(self):
        w = QWidget()
        w.setObjectName("vsWizardPage")
        v = QVBoxLayout(w)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(8)
        self.c_loader = QComboBox()
        for k in self.loader_keys:
            self.c_loader.addItem(LOADER_LABELS[k])
        self.c_loader.setMinimumHeight(38)
        self.c_loader.setFixedWidth(CONTENT_W)
        self.c_loader.currentIndexChanged.connect(self._sync_desc)
        lab = QLabel("模组加载器：")
        lab.setAlignment(Qt.AlignLeft)
        v.addWidget(lab, 0, Qt.AlignLeft)
        v.addWidget(self.c_loader, 0, Qt.AlignLeft)
        self.l_desc = QLabel("")
        self.l_desc.setObjectName("hint")
        self.l_desc.setWordWrap(True)
        self.l_desc.setFixedWidth(CONTENT_W)
        self.l_desc.setAlignment(Qt.AlignLeft)
        v.addWidget(self.l_desc, 0, Qt.AlignLeft)
        v.addSpacing(8)
        b_test = QPushButton("[测试中] 自定义加载器源")
        b_test.setFixedWidth(CONTENT_W)
        b_test.clicked.connect(self.testing)
        v.addWidget(b_test, 0, Qt.AlignLeft)
        v.addStretch(1)
        self._sync_desc()
        return w

    def _page_type(self):
        w = QWidget()
        w.setObjectName("vsWizardPage")
        v = QVBoxLayout(w)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(12)
        v.addWidget(QLabel("项目类型："), 0, Qt.AlignLeft)
        self.type_buttons = []
        for t in PROJECT_TYPES:
            b = QPushButton(TYPE_LABELS[t] + "\n" + TYPE_DESC[t])
            b.setObjectName("bigBtn")
            b.setFixedWidth(CONTENT_W)
            b.setMinimumHeight(64)
            b.setCheckable(True)
            b.clicked.connect(lambda _, x=t: self._pick_type(x))
            v.addWidget(b, 0, Qt.AlignLeft)
            self.type_buttons.append(b)
        b_test = QPushButton("[测试中] 更多类型（混合 / 插件 / 附加包）")
        b_test.setFixedWidth(CONTENT_W)
        b_test.clicked.connect(self.testing)
        v.addWidget(b_test, 0, Qt.AlignLeft)
        v.addStretch(1)
        self.ptype = PROJECT_TYPES[0]
        self._pick_type(self.ptype)
        return w

    def _pick_type(self, t):
        self.ptype = t
        for b, name in zip(self.type_buttons, PROJECT_TYPES):
            b.setChecked(name == t)

    def _sync_desc(self, _index=None):
        key = self._loader_key()
        self.l_desc.setText(LOADERS[key]["desc"] + "   ->   " + LOADERS[key]["entry"])

    def _sync(self):
        self.stack.setCurrentIndex(self.step)
        self.b_back.setEnabled(self.step == 1)
        self.b_next.setText("进入编辑器 ->" if self.step == 1 else "下一步 ->")
        if self.step == 0:
            self.setWindowTitle("创建新的项目 - 选择模组加载器")
            self.l_title.setText("1. 选择模组加载器")
            self.l_hint.setText("然后点击下一步选择项目类型")
        else:
            self.setWindowTitle("创建新的项目 - 选择类型")
            self.l_title.setText("2. 选择类型")
            self.l_hint.setText("已选加载器：" + LOADER_LABELS[self._loader_key()])

    def go_next(self):
        if self.step == 0:
            self.step = 1
            self._sync()
            return
        self.accepted.emit(self._loader_key(), self.ptype)
        self.close()

    def go_back(self):
        if self.step == 1:
            self.step = 0
            self._sync()

    @staticmethod
    def testing():
        QMessageBox.information(
            None, "测试中",
            "该功能标记为测试中，暂未启用。\n"
            "一步步测试，一步步改进，不会崩溃。")

    def toggle_fullscreen(self):
        self.showNormal() if self.isFullScreen() else self.showFullScreen()

    def keyPressEvent(self, event):
        if event.key() == Qt.Key_F11:
            self.toggle_fullscreen()
        elif event.key() == Qt.Key_Escape and self.isFullScreen():
            self.showNormal()
        super().keyPressEvent(event)

    def closeEvent(self, event):
        self.closed.emit()
        super().closeEvent(event)
