import os
import sys
import tempfile
import traceback
from pathlib import Path

from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication



def resource_path(relative_path: str) -> Path:
    """Resolve assets both from source and from a PyInstaller one-file bundle."""
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
    return base / relative_path


def run_smoke_test() -> int:
    """Validate bundled imports, Qt platform, branding assets and window construction."""
    log_path = Path(tempfile.gettempdir()) / "frost-spoofer-self-test.log"
    try:
        import core  # noqa: F401
        from ui import MainWindow

        icon_path = resource_path("assets/frost-spoofer.ico")
        logo_path = resource_path("assets/frost-spoofer-logo.svg")
        if not icon_path.is_file():
            raise FileNotFoundError(f"Missing application icon: {icon_path}")
        if not logo_path.is_file():
            raise FileNotFoundError(f"Missing application logo: {logo_path}")

        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        app = QApplication(["FROST-SPOOFER", "--smoke-test"])
        icon = QIcon(str(icon_path))
        if icon.isNull():
            raise RuntimeError("Qt could not load the bundled ICO icon.")

        # Construct the real window without starting network/system diagnostics.
        original_refresh = MainWindow.refresh_inventory
        MainWindow.refresh_inventory = lambda self: None
        try:
            window = MainWindow()
            if window.windowTitle() != "FROST SPOOFER":
                raise RuntimeError("Unexpected main window title.")
            window.close()
        finally:
            MainWindow.refresh_inventory = original_refresh
            app.quit()

        log_path.write_text("PASS: imports, Qt, icon, logo and main window.\\n", encoding="utf-8")
        return 0
    except Exception:
        log_path.write_text(traceback.format_exc(), encoding="utf-8")
        return 1


if __name__ == "__main__":
    if "--self-test" in sys.argv:
        raise SystemExit(run_smoke_test())

    from ui import MainWindow

    app = QApplication(sys.argv)
    app.setApplicationName("FROST SPOOFER")
    app.setOrganizationName("FROST SPOOFER")
    icon = QIcon(str(resource_path("assets/frost-spoofer.ico")))
    app.setWindowIcon(icon)

    window = MainWindow()
    window.setWindowIcon(icon)
    window.show()
    sys.exit(app.exec())
