# -*- coding: utf-8 -*-
"""Pixel block model editor: place, resize, move, merge, animate."""
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QColor, QBrush
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QListWidget,
    QListWidgetItem, QGraphicsView, QGraphicsScene, QGraphicsRectItem,
    QGraphicsItem, QInputDialog, QSpinBox, QComboBox, QFormLayout,
    QMessageBox, QLabel,
)

try:
    _FLAGS = QGraphicsItem.GraphicsItemFlag
    _CHANGES = QGraphicsItem.GraphicsItemChange
except AttributeError:
    _FLAGS = _CHANGES = QGraphicsItem

COLORS = ["#00c896", "#ff6b6b", "#4d9fff", "#ffd166", "#b388ff", "#ffffff"]


class BlockItem(QGraphicsRectItem):
    def __init__(self, data, on_move):
        super().__init__(data["x"], data["y"], data["w"], data["h"])
        self._data = data
        self._on_move = on_move
        self.setBrush(QBrush(QColor(data.get("color", COLORS[0]))))
        self.setFlags(_FLAGS.ItemIsMovable | _FLAGS.ItemIsSelectable | _FLAGS.ItemSendsGeometryChanges)
        self.setToolTip("%s  x=%s y=%s w=%s h=%s" % (
            data.get("name", "block"), data["x"], data["y"], data["w"], data["h"]))

    def itemChange(self, change, value):
        if change == _CHANGES.ItemPositionHasChanged:
            p = self.pos()
            self._data["x"] = int(p.x())
            self._data["y"] = int(p.y())
            self._on_move()
        return super().itemChange(change, value)


class ModelEditor(QWidget):
    def __init__(self, log=None):
        super().__init__()
        self.log = log or (lambda m: None)
        self.models = {}
        self.current = "Model_1"
        self.models[self.current] = []
        self.frames = []

        root = QHBoxLayout(self)
        left = QVBoxLayout()
        left.addWidget(QLabel("模型（按住 Ctrl 多选）"))
        self.list = QListWidget()
        self.list.setSelectionMode(QListWidget.ExtendedSelection)
        self.list.currentTextChanged.connect(self.switch_model)
        left.addWidget(self.list)
        b_add = QPushButton("+ 新建模型")
        b_add.clicked.connect(self.add_model)
        b_merge = QPushButton("把选中的合并成一个模型")
        b_merge.clicked.connect(self.merge_models)
        left.addWidget(b_add)
        left.addWidget(b_merge)
        left.addSpacing(10)
        left.addWidget(QLabel("像素块"))
        b_block = QPushButton("+ 添加像素块")
        b_block.clicked.connect(self.add_block)
        b_del = QPushButton("删除选中的像素块")
        b_del.clicked.connect(self.del_block)
        left.addWidget(b_block)
        left.addWidget(b_del)
        left.addSpacing(10)
        left.addWidget(QLabel("动画"))
        b_key = QPushButton("用当前画面加关键帧")
        b_key.clicked.connect(self.add_keyframe)
        b_play = QPushButton("播放帧")
        b_play.clicked.connect(self.play_frames)
        left.addWidget(b_key)
        left.addWidget(b_play)
        left.addStretch(1)
        root.addLayout(left, 1)

        center = QVBoxLayout()
        self.scene = QGraphicsScene(0, 0, 800, 600)
        self.view = QGraphicsView(self.scene)
        center.addWidget(self.view)
        self.l_status = QLabel("")
        self.l_status.setObjectName("hint")
        center.addWidget(self.l_status)
        root.addLayout(center, 3)

        right = QFormLayout()
        self.e_x = QSpinBox(); self.e_x.setRange(-9999, 9999)
        self.e_y = QSpinBox(); self.e_y.setRange(-9999, 9999)
        self.e_w = QSpinBox(); self.e_w.setRange(1, 512); self.e_w.setValue(16)
        self.e_h = QSpinBox(); self.e_h.setRange(1, 512); self.e_h.setValue(16)
        self.c_color = QComboBox(); self.c_color.addItems(COLORS)
        for lab, w in [("X", self.e_x), ("Y", self.e_y), ("宽", self.e_w),
                       ("高", self.e_h), ("颜色", self.c_color)]:
            right.addRow(lab, w)
        b_apply = QPushButton("应用到选中项")
        b_apply.clicked.connect(self.apply_props)
        right.addRow(b_apply)
        b_test = QPushButton("[测试中] 导入 / 导出模型")
        b_test.clicked.connect(self.testing)
        right.addRow(b_test)
        holder = QWidget(); holder.setLayout(right)
        root.addWidget(holder, 1)

        self.scene.selectionChanged.connect(self.sync_props)
        self.refresh_list()

    def refresh_list(self):
        self.list.clear()
        for name in self.models:
            self.list.addItem(QListWidgetItem(name + "  (" + str(len(self.models[name])) + " 个像素块)"))
        self.list.setCurrentRow(list(self.models.keys()).index(self.current))
        self._draw()
        self.l_status.setText(self.current + " : " + str(len(self.models[self.current])) +
                              " 个像素块 / " + str(len(self.frames)) + " 帧")

    def _draw(self):
        self.scene.clear()
        try:
            self.scene.selectionChanged.disconnect(self.sync_props)
        except (RuntimeError, TypeError):
            pass
        for d in self.models.get(self.current, []):
            self.scene.addItem(BlockItem(d, lambda: None))
        self.scene.selectionChanged.connect(self.sync_props)

    def switch_model(self, text):
        if not text:
            return
        name = text.split("  (")[0]
        if name in self.models:
            self.current = name
            self._draw()
            self.l_status.setText(self.current + " : " + str(len(self.models[self.current])) + " 个像素块")

    def add_model(self):
        name, ok = QInputDialog.getText(self, "新建模型", "名称：")
        if ok and name.strip():
            name = name.strip()
            if name not in self.models:
                self.models[name] = []
                self.current = name
                self.refresh_list()
                self.log("模型已创建：" + name)

    def merge_models(self):
        picked = [i.text().split("  (")[0] for i in self.list.selectedItems()]
        if len(picked) < 2:
            QMessageBox.information(self, "合并", "请至少选择 2 个模型。")
            return
        merged = []
        for n in picked:
            merged.extend([dict(d) for d in self.models[n]])
        name, ok = QInputDialog.getText(self, "合并模型", "名称：", text="Merged_Model")
        if ok and name.strip():
            name = name.strip()
            self.models[name] = merged
            self.current = name
            self.refresh_list()
            self.log("已把 " + str(len(picked)) + " 个模型合并为 " + name)

    def add_block(self):
        d = {"x": self.e_x.value(), "y": self.e_y.value(),
             "w": self.e_w.value(), "h": self.e_h.value(),
             "color": self.c_color.currentText(), "name": "block"}
        self.models[self.current].append(d)
        self._draw()
        self.l_status.setText(self.current + " : " + str(len(self.models[self.current])) + " 个像素块")
        self.log("已向 " + self.current + " 添加像素块")

    def del_block(self):
        for it in self.scene.selectedItems():
            if isinstance(it, BlockItem) and it._data in self.models[self.current]:
                self.models[self.current].remove(it._data)
        self._draw()

    def sync_props(self):
        items = [i for i in self.scene.selectedItems() if isinstance(i, BlockItem)]
        if items:
            d = items[0]._data
            self.e_x.setValue(d["x"]); self.e_y.setValue(d["y"])
            self.e_w.setValue(d["w"]); self.e_h.setValue(d["h"])
            self.c_color.setCurrentText(d.get("color", COLORS[0]))

    def apply_props(self):
        for it in self.scene.selectedItems():
            if isinstance(it, BlockItem):
                d = it._data
                d["x"], d["y"] = self.e_x.value(), self.e_y.value()
                d["w"], d["h"] = self.e_w.value(), self.e_h.value()
                d["color"] = self.c_color.currentText()
                it.setRect(d["x"], d["y"], d["w"], d["h"])
                it.setBrush(QBrush(QColor(d["color"])))

    def add_keyframe(self):
        self.frames.append([dict(d) for d in self.models[self.current]])
        self.log("已添加第 " + str(len(self.frames)) + " 帧")
        self.l_status.setText(self.current + " : " + str(len(self.models[self.current])) +
                              " 个像素块 / " + str(len(self.frames)) + " 帧")

    def play_frames(self):
        if not self.frames:
            self.testing()
            return
        self._fi = 0
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._next_frame)
        self._timer.start(400)

    def _next_frame(self):
        if self._fi >= len(self.frames):
            self._timer.stop()
            return
        self.models[self.current] = [dict(d) for d in self.frames[self._fi]]
        self._draw()
        self._fi += 1

    @staticmethod
    def testing():
        QMessageBox.information(None, "测试中", "该功能标记为测试中，暂未启用。")
