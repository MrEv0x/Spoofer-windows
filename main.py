import sys
from pathlib import Path

from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication

from ui import MainWindow


def resource_path(relative_path: str) -> Path:
    """Resolve assets both from source and from a PyInstaller one-file bundle."""
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
    return base / relative_path


if __name__ == "__main__":
    # CI smoke test: imports ui and core before the GUI is opened.
    if "--self-test" in sys.argv:
        import core  # noqa: F401
        print("FROST SPOOFER: UI/core imports OK")
        raise SystemExit(0)

    app = QApplication(sys.argv)
    app.setApplicationName("FROST SPOOFER")
    app.setOrganizationName("FROST SPOOFER")
    icon = QIcon(str(resource_path("assets/frost-spoofer.ico")))
    app.setWindowIcon(icon)

    window = MainWindow()
    window.setWindowIcon(icon)
    window.show()
    sys.exit(app.exec())
