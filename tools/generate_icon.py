from pathlib import Path
from PySide6.QtGui import QGuiApplication, QPixmap
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtCore import Qt
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets"
svg = ASSETS / "frost-spoofer-logo.svg"
if not svg.exists():
    raise SystemExit("Missing assets/frost-spoofer-logo.svg")

app = QGuiApplication([])
renderer = QSvgRenderer(str(svg))
if not renderer.isValid():
    raise SystemExit("Invalid FROST SPOOFER SVG logo")
pixmap = QPixmap(512, 512)
pixmap.fill(Qt.transparent)
from PySide6.QtGui import QPainter
painter = QPainter(pixmap)
renderer.render(painter)
painter.end()

# Use a square crop of the shield area for the Windows executable icon.
source = pixmap.toImage()
source = source.copy(0, 0, 330, 330)
icon_pixmap = QPixmap.fromImage(source).scaled(256, 256, Qt.KeepAspectRatio, Qt.SmoothTransformation)
png_path = ASSETS / "frost-spoofer-icon.png"
icon_pixmap.save(str(png_path), "PNG")
image = Image.open(png_path).convert("RGBA")
image.save(ASSETS / "frost-spoofer.ico", format="ICO",
           sizes=[(256,256),(128,128),(64,64),(48,48),(32,32),(16,16)])
print("Generated frost-spoofer-icon.png and frost-spoofer.ico")
