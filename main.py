# -*- coding: utf-8 -*-
"""MC Mod Compiler - entry point. UI text is Chinese; code stays English."""
import os
import sys
import traceback

BASE = os.path.dirname(os.path.abspath(__file__))
VENDOR = os.path.join(BASE, "vendor")
SITE = os.path.join(VENDOR, "site-packages")
for p in (SITE, VENDOR, BASE):
    if os.path.isdir(p) and p not in sys.path:
        sys.path.insert(0, p)
os.environ["PYTHONPATH"] = os.pathsep.join(
    [p for p in (SITE, VENDOR, os.environ.get("PYTHONPATH", "")) if p])
QTBIN = os.path.join(SITE, "PySide6")
if os.path.isdir(QTBIN):
    if hasattr(os, "add_dll_directory"):
        try:
            os.add_dll_directory(QTBIN)
        except Exception:
            pass
    os.environ["PATH"] = QTBIN + os.pathsep + os.environ.get("PATH", "")
try:
    os.chdir(BASE)
except Exception:
    pass

try:
    from PySide6.QtWidgets import QApplication, QMessageBox
    from app.main_window import MainWindow
    from app.theme import DARK_QSS
except ImportError as e:
    print("ERROR: Failed to import runtime modules. Run run.bat first.")
    print(e)
    input("Press Enter to exit...")
    sys.exit(1)


def _excepthook(exc_type, exc_value, tb):
    text = "".join(traceback.format_exception(exc_type, exc_value, tb))
    try:
        with open(os.path.join(BASE, "error.log"), "a", encoding="utf-8") as f:
            f.write(text + "\n")
    except Exception:
        pass
    print(text, file=sys.stderr)
    try:
        QMessageBox.warning(None, "测试中 - 异常已拦截",
                            "程序没有崩溃，详情已写入 error.log。\n\n" + str(exc_value))
    except Exception:
        pass


def main():
    sys.excepthook = _excepthook
    app = QApplication(sys.argv)
    app.setApplicationName("MCModCompiler")
    app.setStyleSheet(DARK_QSS)
    win = MainWindow()
    # Do not show the window before the intro, otherwise the loaded caption
    # flashes for one frame and then disappears.
    try:
        from app.intro import play_intro
        play_intro(win.show_after_intro)
    except Exception:
        win.show_after_intro()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
