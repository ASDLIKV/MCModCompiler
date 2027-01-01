# -*- coding: utf-8 -*-
"""NBT tree editor: add tags, set trigger and appearance condition.

Combo items display Chinese labels; internal values stay in English keys.
"""
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QTreeWidget,
    QTreeWidgetItem, QLineEdit, QComboBox, QFormLayout, QLabel, QMessageBox,
)

NBT_TYPES = [
    ("字节", "Byte"), ("短整型", "Short"), ("整型", "Int"), ("长整型", "Long"),
    ("单精度浮点", "Float"), ("双精度浮点", "Double"), ("字符串", "String"),
    ("列表", "List"), ("复合", "Compound"), ("字节数组", "ByteArray"),
]
TRIGGERS = [
    ("", ""), ("右键点击", "OnRightClick"), ("左键点击", "OnLeftClick"),
    ("使用物品", "OnUseItem"), ("放置方块", "OnPlaceBlock"),
    ("破坏方块", "OnBreakBlock"), ("命中实体", "OnEntityHit"),
    ("每刻", "OnTick"), ("进入世界", "OnJoinWorld"), ("拾取物品", "OnPickup"),
]
CONDITIONS = [
    ("", ""), ("总是", "Always"), ("潜行时", "Sneaking"),
    ("未潜行", "NotSneaking"), ("在水中", "InWater"), ("燃烧时", "OnFire"),
    ("拥有权限", "HasPermission"), ("白天", "DayTime"), ("夜晚", "NightTime"),
    ("指定维度", "SpecificDimension"), ("生命低于一半", "HealthBelowHalf"),
]


def _fill(combo, pairs):
    for label, key in pairs:
        combo.addItem(label, key)


class NBTEditor(QWidget):
    def __init__(self, log=None):
        super().__init__()
        self.log = log or (lambda m: None)
        self.rules = {}

        root = QVBoxLayout(self)
        self.tree = QTreeWidget()
        self.tree.setHeaderLabels(["NBT 树", "值", "触发什么", "什么情况下出现"])
        self.tree.setColumnWidth(0, 260)
        self.root_item = QTreeWidgetItem(["根节点", "Compound", "", ""])
        self.tree.addTopLevelItem(self.root_item)
        self.tree.expandAll()
        root.addWidget(self.tree, 3)

        form = QFormLayout()
        self.e_path = QLineEdit("")
        self.e_path.setPlaceholderText("父路径，留空 = 根节点")
        self.e_name = QLineEdit("")
        self.e_name.setPlaceholderText("标签名")
        self.c_type = QComboBox(); _fill(self.c_type, NBT_TYPES)
        self.e_value = QLineEdit("")
        self.c_trigger = QComboBox(); _fill(self.c_trigger, TRIGGERS)
        self.c_cond = QComboBox(); _fill(self.c_cond, CONDITIONS)
        self.c_func = QComboBox()
        self.c_func.setEditable(True)
        self.c_func.lineEdit().setPlaceholderText("要调用的函数（可选）")
        for lab, w in [("父节点", self.e_path), ("标签名", self.e_name),
                       ("类型", self.c_type), ("值", self.e_value),
                       ("触发什么", self.c_trigger), ("什么情况下出现", self.c_cond),
                       ("函数", self.c_func)]:
            form.addRow(lab, w)
        holder = QWidget(); holder.setLayout(form)
        root.addWidget(holder)

        row = QHBoxLayout()
        b_add = QPushButton("+ 添加 NBT 标签")
        b_add.setObjectName("bigBtn")
        b_add.clicked.connect(self.apply_form)
        b_del = QPushButton("删除选中节点")
        b_del.clicked.connect(self.del_node)
        b_test = QPushButton("[测试中] 从文件导入 NBT")
        b_test.clicked.connect(self.testing)
        row.addWidget(b_add)
        row.addWidget(b_del)
        row.addWidget(b_test)
        row.addStretch(1)
        root.addLayout(row)

    def _find(self, path):
        if not path:
            return self.root_item
        node = self.root_item
        for part in [p for p in path.split("/") if p]:
            found = None
            for i in range(node.childCount()):
                if node.child(i).text(0) == part:
                    found = node.child(i)
                    break
            if found is None:
                return None
            node = found
        return node

    def apply_form(self):
        name = self.e_name.text().strip()
        if not name:
            QMessageBox.information(self, "添加 NBT", "标签名不能为空。")
            return
        parent = self._find(self.e_path.text().strip())
        if parent is None:
            QMessageBox.information(self, "添加 NBT", "找不到父路径。")
            return
        trig = TRIGGERS[self.c_trigger.currentIndex()][1]
        cond = CONDITIONS[self.c_cond.currentIndex()][1]
        item = QTreeWidgetItem([name, self.e_value.text(),
                                self.c_trigger.currentText(), self.c_cond.currentText()])
        parent.addChild(item)
        self.tree.expandAll()
        self.rules[name] = {
            "type": NBT_TYPES[self.c_type.currentIndex()][1],
            "value": self.e_value.text(),
            "trigger": trig, "condition": cond,
            "function": self.c_func.currentText(),
        }
        self.log("已添加 NBT：" + name + " 触发=" + (self.c_trigger.currentText() or "无"))
        self.e_name.clear()
        self.e_value.clear()

    def del_node(self):
        it = self.tree.currentItem()
        if it is None or it is self.root_item:
            return
        self.rules.pop(it.text(0), None)
        (it.parent() or self.tree.invisibleRootItem()).removeChild(it)

    @staticmethod
    def testing():
        QMessageBox.information(None, "测试中", "该功能标记为测试中，暂未启用。")
