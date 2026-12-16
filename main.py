import sys
from PySide6.QtWidgets import QApplication
from ui import MainWindowэ

if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setApplicationName("CUSTOM — Frost Edition")
    app.setOrganizationName("CUSTOM")
    w = MainWindow()
    w.show()
    sys.exit(app.exec())
