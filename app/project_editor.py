# -*- coding: utf-8 -*-
"""Project editor: step-by-step rebuilt editor shell.

Step 1: dark nav bar, left and right gray strips, black center.
Step 2: 3D model page with a full-spectrum disc, sliders and placement.
"""
import json
import os
from PySide6.QtCore import Qt, Signal, QTimer
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QFrame,
    QPushButton, QLabel, QSlider, QStackedWidget, QInputDialog,
    QMessageBox, QApplication,
)

from .title_bar import VsTitleBar
from .color_wheel import ColorWheel


class ClearModeButton(QPushButton):
    """Single click toggles delete mode, double click clears everything.

    Qt has no native doubleClicked on QPushButton, and a naive clicked
    connection fires once before the double click. A short timer separates
    the two gestures without ever emitting both.
    """
    singleClicked = Signal()
    doubleClicked = Signal()

    def __init__(self, text, parent=None):
        super().__init__(text, parent)
        self.setCheckable(True)
        self._count = 0
        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.timeout.connect(self._emit_single)

    def mouseReleaseEvent(self, e):
        if e.button() != Qt.LeftButton:
            super().mouseReleaseEvent(e)
            return
        self._count += 1
        if self._count >= 2:
            self._timer.stop()
            self._count = 0
            self.doubleClicked.emit()
        else:
            self._timer.start(240)

    def _emit_single(self):
        self._count = 0
        self.singleClicked.emit()


class ProjectEditor(QMainWindow):
    closed = Signal()

    def __init__(self, loader="Fabric", ptype="Mod"):
        super().__init__()
        self.setWindowFlags(Qt.FramelessWindowHint)
        self.loader = loader
        self.ptype = ptype
        self.setWindowTitle("MC 模组编译器 - 编辑器")
        self.resize(1120, 720)
        self._placed = False
        self.view = None
        self._view_failed = False
        self.clear_mode = False
        self.brush = QColor.fromHsv(200, 200, 255)

        shell = QWidget()
        shell.setObjectName("vsEditorShell")
        sv = QVBoxLayout(shell)
        sv.setContentsMargins(0, 0, 0, 0)
        sv.setSpacing(0)
        self.title_bar = VsTitleBar()
        sv.addWidget(self.title_bar)

        canvas = QWidget()
        canvas.setObjectName("vsBlankPage")
        sv.addWidget(canvas, 1)

        root = QVBoxLayout(canvas)
        root.setContentsMargins(24, 20, 24, 24)
        root.setSpacing(12)

        nav = QFrame()
        nav.setObjectName("vsEditorNav")
        nav.setFixedHeight(40)
        root.addWidget(nav)

        body = QHBoxLayout()
        body.setContentsMargins(0, 0, 0, 0)
        body.setSpacing(12)
        left = QFrame()
        left.setObjectName("vsEditorSide")
        left.setFixedWidth(200)
        right = QFrame()
        right.setObjectName("vsEditorSide")
        right.setFixedWidth(200)

        self.stage = QStackedWidget()
        self.stage.setObjectName("vsCenterStage")
        blank = QWidget()
        blank.setObjectName("vsBlackStage")
        self.stage.addWidget(blank)

        body.addWidget(left)
        body.addWidget(self.stage, 1)
        body.addWidget(right)
        root.addLayout(body, 1)

        self._build_left(left)
        self._build_right(right)

        self.setCentralWidget(shell)
        self.title_bar.bind(self)

    def _build_left(self, left):
        v = QVBoxLayout(left)
        v.setContentsMargins(12, 12, 12, 12)
        v.setSpacing(10)
        btn = QPushButton("模型")
        btn.setObjectName("vsModelBtn")
        btn.setFixedHeight(44)
        btn.clicked.connect(self.open_model_page)
        v.addWidget(btn)

        self.clear_btn = ClearModeButton("清除")
        self.clear_btn.setObjectName("vsClearBtn")
        self.clear_btn.setFixedHeight(36)
        self.clear_btn.singleClicked.connect(self.toggle_clear_mode)
        self.clear_btn.doubleClicked.connect(self.clear_all)
        v.addWidget(self.clear_btn)

        self.entries = QWidget()
        self.entries_v = QVBoxLayout(self.entries)
        self.entries_v.setContentsMargins(0, 0, 0, 0)
        self.entries_v.setSpacing(6)
        self.entries_v.addStretch(1)
        v.addWidget(self.entries, 1)
        self._load_entries()

    def _build_right(self, right):
        v = QVBoxLayout(right)
        v.setContentsMargins(12, 12, 12, 12)
        v.setSpacing(10)
        self.tools = QWidget()
        tv = QVBoxLayout(self.tools)
        tv.setContentsMargins(0, 0, 0, 0)
        tv.setSpacing(10)

        self.wheel = ColorWheel()
        self.wheel.colorChanged.connect(self.on_color)
        tv.addWidget(self.wheel, 0, Qt.AlignHCenter)

        self.color_preview = QFrame()
        self.color_preview.setObjectName("vsColorPreview")
        self.color_preview.setFixedHeight(18)
        tv.addWidget(self.color_preview)

        self.sat_row, self.sat_lab, self.sat_slider = self._slider_row(
            "饱和度", 0, 255, 200, self.on_saturation)
        self.res_row, self.res_lab, self.res_slider = self._slider_row(
            "分辨率", 2, 24, 8, self.on_resolution)
        self.dist_row, self.dist_lab, self.dist_slider = self._slider_row(
            "距离", 0, 24, 0, self.on_distance)
        for w in (self.sat_row, self.res_row, self.dist_row):
            tv.addWidget(w)

        fix = QPushButton("修正视角")
        fix.setObjectName("vsToolBtn")
        fix.setFixedHeight(30)
        fix.clicked.connect(self.on_fix_view)
        tv.addWidget(fix)

        tv.addStretch(1)

        bottom = QHBoxLayout()
        bottom.setSpacing(8)
        cancel = QPushButton("取消")
        cancel.setObjectName("vsToolBtn")
        cancel.setFixedHeight(30)
        cancel.clicked.connect(self.on_cancel)
        save = QPushButton("保存")
        save.setObjectName("vsToolBtn")
        save.setFixedHeight(30)
        save.clicked.connect(self.on_save)
        bottom.addWidget(cancel)
        bottom.addWidget(save)
        tv.addLayout(bottom)

        self.tools.setVisible(False)
        v.addWidget(self.tools, 1)

        # One source of truth for the whole color chain.
        self.wheel.set_saturation_max(self.sat_slider.value())
        self.wheel.set_saturation(self.sat_slider.value())
        self.on_color(self.wheel.color())
        self.tools.raise_()

    @staticmethod
    def _slider_row(name, lo, hi, val, slot):
        w = QWidget()
        v = QVBoxLayout(w)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(2)
        lab = QLabel(name + "  " + str(val))
        lab.setObjectName("vsToolLabel")
        s = QSlider(Qt.Horizontal)
        s.setRange(lo, hi)
        s.setValue(val)
        s.valueChanged.connect(slot)
        v.addWidget(lab)
        v.addWidget(s)
        return w, lab, s

    def _model_folder(self):
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        return os.path.join(root, "models")

    def _load_entries(self):
        folder = self._model_folder()
        if not os.path.isdir(folder):
            return
        for fn in sorted(os.listdir(folder)):
            if fn.lower().endswith(".json"):
                self._add_entry(os.path.splitext(fn)[0])

    def _add_entry(self, name):
        b = QPushButton(name)
        b.setObjectName("vsModelEntry")
        b.setFixedHeight(32)
        self.entries_v.insertWidget(self.entries_v.count() - 1, b)

    def _ensure_view(self):
        if self.view is not None or self._view_failed:
            return
        try:
            from .voxel_view import VoxelView
            self.view = VoxelView()
            self.stage.addWidget(self.view)
            self.view.set_brush(self.brush)
            self.view.set_resolution(self.res_slider.value())
            self.view.set_distance(self.dist_slider.value())
            self.view.set_delete_mode(self.clear_mode)
        except Exception as e:
            self._view_failed = True
            lab = QLabel("Qt3D 模块不可用，请确认已安装 PySide6 Addons\n" + str(e))
            lab.setObjectName("vs3DError")
            lab.setWordWrap(True)
            lab.setAlignment(Qt.AlignCenter)
            self.stage.addWidget(lab)

    def open_model_page(self):
        self._ensure_view()
        self.stage.setCurrentIndex(1)
        self.tools.setVisible(True)

    def on_color(self, color):
        """Only exit for preview, label and brush; placed blocks never change."""
        c = QColor(color)
        self.brush = c
        name = c.name()
        self.color_preview.setStyleSheet(
            "background-color: " + name + ";"
            "border: 1px solid #3E3E42; border-radius: 4px;")
        self.sat_lab.setText("饱和度  " + str(self.wheel.saturation()))
        if self.view is not None:
            self.view.set_brush(c)

    def on_saturation(self, v):
        self.wheel.set_saturation_max(v)
        self.wheel.set_saturation(v)

    def on_resolution(self, v):
        self.res_lab.setText("分辨率  " + str(v))
        if self.view is not None:
            self.view.set_resolution(v)

    def on_distance(self, v):
        self.dist_lab.setText("距离  " + str(v))
        if self.view is not None:
            self.view.set_distance(v)

    def toggle_clear_mode(self):
        self.clear_mode = not self.clear_mode
        self.clear_btn.setChecked(self.clear_mode)
        if self.view is not None:
            self.view.set_delete_mode(self.clear_mode)

    def clear_all(self):
        self.clear_mode = False
        self.clear_btn.setChecked(False)
        if self.view is not None:
            self.view.set_delete_mode(False)
            self.view.clear_blocks()

    def on_fix_view(self):
        if self.view is not None:
            self.view.reset_view()

    def on_cancel(self):
        if self.view is not None:
            self.view.clear_blocks()
            self.view.reset_view()

    def on_save(self):
        if self.view is None or not self.view.blocks:
            QMessageBox.information(self, "保存模型", "当前没有色块可保存。")
            return
        name, ok = QInputDialog.getText(self, "保存模型", "模型名称：")
        if not ok or not name.strip():
            return
        name = name.strip()
        data = {
            "name": name,
            "resolution": self.view.resolution,
            "distance": self.view.distance,
            "pixel": self.view.pixel_size(),
            "saturation": self.wheel.saturation(),
            "hue": self.wheel.hue(),
            "blocks": self.view.blocks,
        }
        folder = self._model_folder()
        try:
            os.makedirs(folder, exist_ok=True)
            with open(os.path.join(folder, name + ".json"), "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
        except Exception as e:
            QMessageBox.warning(self, "保存模型", "保存失败：" + str(e))
            return
        self._add_entry(name)

    def showEvent(self, event):
        super().showEvent(event)
        if not self._placed:
            self._placed = True
            self.showFullScreen()
            QTimer.singleShot(0, self.open_model_page)

    def _place_window(self):
        try:
            scr = self.screen() or QApplication.primaryScreen()
            g = scr.availableGeometry() if scr else None
            if g is not None:
                self.move(g.x() + (g.width() - self.width()) // 2,
                          g.y() + (g.height() - self.height()) // 2)
        except Exception:
            pass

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
