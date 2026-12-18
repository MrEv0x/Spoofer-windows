from pathlib import Path
from PySide6.QtCore import Qt
from PySide6.QtGui import QGuiApplication, QPixmap, QPainter
from PySide6.QtSvg import QSvgRenderer
from PIL import Image

root = Path(__file__).resolve().parents[1]
svg = root / "assets" / "frost-spoofer-icon.svg"
renderer = QSvgRenderer(str(svg))
if not renderer.isValid():
    raise SystemExit("Invalid icon SVG")
app = QGuiApplication([])
pix = QPixmap(512, 512)
pix.fill(Qt.transparent)
p = QPainter(pix)
renderer.render(p)
p.end()
png = root / "assets" / "frost-spoofer-icon.png"
pix.save(str(png), "PNG")
Image.open(png).convert("RGBA").save(
    root / "assets" / "frost-spoofer.ico",
    format="ICO",
    sizes=[(256,256),(128,128),(64,64),(48,48),(32,32),(16,16)]
)
print("Created PNG and multi-resolution ICO")
