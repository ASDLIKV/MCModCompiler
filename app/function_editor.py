# -*- coding: utf-8 -*-
"""Function editor: create mcfunction by filling a form."""
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QListWidget,
    QPlainTextEdit, QLineEdit, QLabel, QInputDialog, QMessageBox,
)


class FunctionEditor(QWidget):
    def __init__(self, log=None):
        super().__init__()
        self.log = log or (lambda m: None)
        self.functions = {}
        self.current = ""

        root = QHBoxLayout(self)
        left = QVBoxLayout()
        left.addWidget(QLabel("函数"))
        self.list = QListWidget()
        self.list.currentTextChanged.connect(self.switch_fn)
        left.addWidget(self.list)
        b_new = QPushButton("+ 新建函数")
        b_new.clicked.connect(self.new_fn)
        b_del = QPushButton("删除函数")
        b_del.clicked.connect(self.del_fn)
        left.addWidget(b_new)
        left.addWidget(b_del)
        b_test = QPushButton("[测试中] 函数模板")
        b_test.clicked.connect(self.testing)
        left.addWidget(b_test)
        left.addStretch(1)
        root.addLayout(left, 1)

        right = QVBoxLayout()
        right.addWidget(QLabel("名称："))
        self.e_name = QLineEdit()
        right.addWidget(self.e_name)
        right.addWidget(QLabel("命令（每行一条）："))
        self.e_body = QPlainTextEdit()
        self.e_body.setPlaceholderText("say hello\ngive @s minecraft:diamond 1")
        right.addWidget(self.e_body)
        b_save = QPushButton("保存函数")
        b_save.setObjectName("bigBtn")
        b_save.clicked.connect(self.save_fn)
        right.addWidget(b_save)
        root.addLayout(right, 3)

    def refresh_list(self):
        self.list.clear()
        self.list.addItems(self.functions.keys())
        if self.current in self.functions:
            self.list.setCurrentRow(list(self.functions.keys()).index(self.current))

    def switch_fn(self, name):
        if name in self.functions:
            self.current = name
            self.e_name.setText(name)
            self.e_body.setPlainText(self.functions[name])

    def new_fn(self):
        name, ok = QInputDialog.getText(self, "新建函数", "名称（不带扩展名）：")
        if ok and name.strip():
            self.current = name.strip()
            self.functions[self.current] = ""
            self.e_name.setText(self.current)
            self.e_body.setPlainText("")
            self.refresh_list()
            self.log("函数已创建：" + self.current)

    def save_fn(self):
        name = self.e_name.text().strip()
        if not name:
            QMessageBox.information(self, "保存", "名称不能为空。")
            return
        if self.current and self.current != name and self.current in self.functions:
            del self.functions[self.current]
        self.functions[name] = self.e_body.toPlainText()
        self.current = name
        self.refresh_list()
        self.log("函数已保存：" + name)

    def del_fn(self):
        if self.current in self.functions:
            del self.functions[self.current]
            self.current = ""
            self.e_name.clear()
            self.e_body.clear()
            self.refresh_list()

    @staticmethod
    def testing():
        QMessageBox.information(None, "测试中", "该功能标记为测试中，暂未启用。")
