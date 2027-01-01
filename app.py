"""Forensara Cyber Triage desktop prototype: entry point."""
from __future__ import annotations

import sys
from pathlib import Path

from PySide6.QtGui import QFont, QFontDatabase
from PySide6.QtWidgets import QApplication

from login_ui import AuthAppWindow
from ui import theme


def load_fonts() -> None:
    font_dir = Path(__file__).resolve().parent / "assets" / "fonts"
    for name in ("ForensaraSans-Regular.ttf", "ForensaraSans-SemiBold.ttf", "ForensaraSans-Bold.ttf"):
        if (font_dir / name).exists():
            QFontDatabase.addApplicationFont(str(font_dir / name))


def main() -> None:
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    load_fonts()
    app.setFont(QFont("Forensara Sans", 10))
    theme.apply_theme()
    window = AuthAppWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
