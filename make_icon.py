"""Render the original SVG at each size using Qt, then write a PNG-backed ICO."""
from pathlib import Path
import struct
from PySide6.QtCore import QBuffer, QIODevice, Qt
from PySide6.QtGui import QImage, QPainter
from PySide6.QtSvg import QSvgRenderer

path = Path(__file__).parent / "assets"
svg = QSvgRenderer(str(path / "geneacheck.svg"))
assert svg.isValid()
image = QImage(2048, 2048, QImage.Format_ARGB32_Premultiplied)
image.fill(Qt.transparent)
painter = QPainter(image)
svg.render(painter)
painter.end()

def png(n):
    buf = QBuffer()
    buf.open(QIODevice.WriteOnly)
    assert image.scaledToWidth(n, Qt.SmoothTransformation).save(buf, "PNG")
    return bytes(buf.data())

(path / "geneacheck.png").write_bytes(png(1024))
sizes = [16, 20, 24, 32, 40, 48, 64, 96, 128, 256]
header = struct.pack("<HHH", 0, 1, len(sizes))
data = bytearray()
for n in sizes:
    blob = png(n)
    header += struct.pack("<BBBBHHII", n % 256, n % 256, 0, 0, 1, 32,
                          len(blob), 6 + 16 * len(sizes) + len(data))
    data.extend(blob)
(path / "geneacheck.ico").write_bytes(header + data)
