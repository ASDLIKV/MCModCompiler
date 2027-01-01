# -*- coding: utf-8 -*-
"""Visual Studio 2026 Fluent dark palette.

Tokens used (Dark theme defaults):
AccentFillDefault #9184EE, AccentFillAlt #D2CCF8,
AccentFillSelectedTextBackground #005FB7,
Dark surfaces #181818 / #1F1F1F.
"""

DARK_QSS = """
QWidget {
    background-color: #181818;
    color: #E6E6E6;
    font-family: "Segoe UI", "Microsoft YaHei", "SimHei", sans-serif;
    font-size: 13px;
}
QMainWindow, QDialog { background-color: #181818; }
QMainWindow#vsMainWindow, QWidget#vsCentral { background-color: #181818; }

QWidget#vsTitleBar {
    background-color: #1F1F1F;
    border-bottom: 1px solid #2B2B2F;
}
QLabel#vsTitleText { color: #CCCCCC; font-size: 12px; padding-left: 4px; }
QPushButton#vsCaptionBtn, QPushButton#vsCaptionBtnClose {
    background-color: transparent;
    color: #CCCCCC;
    border: none;
    border-radius: 0;
    font-size: 12px;
    padding: 0;
}
QPushButton#vsCaptionBtn:hover { background-color: #2D2D30; }
QPushButton#vsCaptionBtnClose:hover { background-color: #C42B1C; color: #FFFFFF; }
QPushButton#vsCaptionBtn:pressed, QPushButton#vsCaptionBtnClose:pressed {
    background-color: #3A3557;
}

QWidget#vsPage { background-color: #181818; }
QWidget#vsPanel { background-color: #181818; }
QWidget#vsHomePage { background-color: #000000; }
QWidget#vsEditorShell, QWidget#vsBlankPage { background-color: #000000; }
QFrame#vsEditorNav {
    background-color: #1F1F1F;
    border: 1px solid #3E3E42;
    border-radius: 4px;
}
QFrame#vsEditorSide {
    background-color: #2D2D30;
    border: 1px solid #3E3E42;
    border-radius: 4px;
}
QStackedWidget#vsCenterStage, QWidget#vsBlackStage { background-color: #000000; }
QWidget#vs3DView { background-color: #0A0A0E; }
QFrame#vsEditorSide QWidget, QFrame#vsEditorSide QLabel,
QWidget#vsColorWheel { background-color: transparent; }
QPushButton#vsModelBtn {
    background-color: #252526;
    color: #E6E6E6;
    border: 1px solid #3E3E42;
    border-radius: 4px;
    font-size: 14px;
    text-align: center;
    padding: 8px;
}
QPushButton#vsModelBtn:hover { border-color: #9184EE; }
QPushButton#vsModelBtn:pressed { background-color: #3A3557; }
QPushButton#vsModelEntry {
    background-color: #1F1F1F;
    border: 1px solid #3E3E42;
    border-radius: 4px;
    font-size: 12px;
    text-align: left;
    padding: 4px 8px;
}
QPushButton#vsModelEntry:hover { border-color: #9184EE; }
QPushButton#vsToolBtn {
    background-color: #252526;
    border: 1px solid #3E3E42;
    border-radius: 4px;
    font-size: 12px;
    padding: 4px 8px;
}
QPushButton#vsToolBtn:hover { border-color: #9184EE; }
QPushButton#vsClearBtn {
    background-color: #252526;
    border: 1px solid #3E3E42;
    border-radius: 4px;
    font-size: 13px;
}
QPushButton#vsClearBtn:hover { border-color: #9184EE; }
QPushButton#vsClearBtn:checked {
    background-color: #3A3557;
    border: 2px solid #9184EE;
    color: #FFFFFF;
}
QLabel#vsToolLabel { color: #CCCCCC; font-size: 12px; }
QLabel#vs3DError { color: #D2CCF8; font-size: 13px; }
QSlider::groove:horizontal {
    background: #3E3E42; height: 4px; border-radius: 2px;
}
QSlider::handle:horizontal {
    background: #9184EE; width: 12px; margin: -4px 0; border-radius: 6px;
}
QFrame#vsHomeFrame {
    background-color: #2D2D30;
    border: 1px solid #3E3E42;
    border-radius: 4px;
}
QWidget#vsHomeLeft, QFrame#vsHomeFrame QWidget#vsPanel,
QFrame#vsHomeFrame QLabel {
    background-color: transparent;
}
QFrame#vsButtonFrame {
    background-color: #1E1E21;
    border: 2px solid #3A3A3E;
    border-radius: 4px;
}
QFrame#vsButtonFrame QStackedWidget,
QFrame#vsButtonFrame QWidget#vsWizardPage,
QFrame#vsButtonFrame QLabel {
    background-color: transparent;
}

QLabel#title { font-size: 22px; font-weight: 600; color: #D2CCF8; }
QLabel#subtitle { font-size: 13px; color: #9D9D9D; }
QLabel#hint { color: #8A8A8A; font-size: 12px; }

QPushButton {
    background-color: #252526;
    color: #E6E6E6;
    border: 1px solid #3E3E42;
    border-radius: 4px;
    padding: 6px 12px;
}
QPushButton:hover { background-color: #2F2F33; border-color: #9184EE; }
QPushButton:pressed { background-color: #3A3557; border-color: #9184EE; }
QPushButton:checked { background-color: #3A3557; border-color: #9184EE; color: #FFFFFF; }
QPushButton:disabled { color: #6A6A6A; border-color: #2B2B2F; }
QPushButton#bigBtn { font-size: 14px; padding: 10px 14px; text-align: left; }
QPushButton#miniBtn { font-size: 11px; padding: 4px 8px; }

QLineEdit, QPlainTextEdit, QComboBox, QSpinBox, QListWidget, QTreeWidget {
    background-color: #1F1F1F;
    color: #E6E6E6;
    border: 1px solid #3E3E42;
    border-radius: 4px;
    padding: 4px;
    selection-background-color: #005FB7;
}
QLineEdit:focus, QPlainTextEdit:focus, QComboBox:focus {
    border-color: #9184EE;
}
QComboBox QAbstractItemView {
    background-color: #1F1F1F;
    border: 1px solid #3E3E42;
    selection-background-color: #3A3557;
}
QListWidget::item:selected, QTreeWidget::item:selected {
    background-color: #3A3557;
    color: #FFFFFF;
}
QTreeWidget::item:hover, QListWidget::item:hover { background-color: #2F2F33; }

QTabWidget::pane { border: 1px solid #3E3E42; top: -1px; }
QTabBar::tab {
    background: #1F1F1F;
    color: #9D9D9D;
    padding: 8px 16px;
    border: 1px solid #3E3E42;
    border-right: none;
}
QTabBar::tab:selected {
    background: #181818;
    color: #D2CCF8;
    border-bottom: 2px solid #9184EE;
}
QGroupBox { border: 1px solid #3E3E42; margin-top: 10px; padding-top: 10px; border-radius: 4px; }
QGroupBox::title { subcontrol-origin: margin; color: #9184EE; padding: 0 4px; }
QDockWidget { color: #CCCCCC; }
QDockWidget::title { background: #1F1F1F; padding: 5px; border-bottom: 1px solid #3E3E42; }
QHeaderView::section {
    background-color: #252526;
    color: #CCCCCC;
    border: 1px solid #3E3E42;
    padding: 4px;
}
QScrollBar:vertical { background: #181818; width: 10px; margin: 0; }
QScrollBar::handle:vertical { background: #3E3E42; border-radius: 5px; }
QScrollBar::handle:vertical:hover { background: #9184EE; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
QGraphicsView { background-color: #141414; border: 1px solid #3E3E42; }
QSplitter::handle { background-color: #3E3E42; }
"""
