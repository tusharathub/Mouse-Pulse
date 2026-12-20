"""Generate a multi-resolution Windows .ico file for MousePulse."""

from __future__ import annotations

import os
import struct
import sys
from pathlib import Path

from PySide6.QtCore import QBuffer, QIODevice, QPointF, Qt
from PySide6.QtGui import QColor, QImage, QPainter, QPen, QPolygonF
from PySide6.QtWidgets import QApplication

ICON_SIZES = (16, 32, 48, 64, 128, 256)


def _render_png(size: int) -> bytes:
    img = QImage(size, size, QImage.Format.Format_RGBA8888)
    img.fill(Qt.GlobalColor.transparent)

    painter = QPainter(img)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)

    s = float(size)
    margin = s * 0.0625
    border = max(1.0, s * 0.0625)
    radius = s * 0.22

    painter.setBrush(QColor("#1A1B19"))
    painter.setPen(QPen(QColor("#AEADA4"), max(1.0, border * 0.75)))
    painter.drawRoundedRect(
        margin,
        margin,
        s - 2.0 * margin,
        s - 2.0 * margin,
        radius,
        radius,
    )

    # Stylized stone-ivory cursor pointer scaled to icon resolution
    pts = [
        (0.28, 0.22),
        (0.28, 0.70),
        (0.41, 0.57),
        (0.50, 0.76),
        (0.60, 0.71),
        (0.50, 0.53),
        (0.67, 0.50),
    ]
    poly = QPolygonF([QPointF(x * s, y * s) for x, y in pts])
    painter.setBrush(QColor("#EBEAE2"))
    painter.setPen(Qt.PenStyle.NoPen)
    painter.drawPolygon(poly)

    # Active signal-orange indicator dot
    dot_d = s * 0.26
    dot_x = s * 0.63
    dot_y = s * 0.63
    painter.setBrush(QColor("#FF501F"))
    painter.setPen(QPen(QColor("#1A1B19"), max(1.0, s * 0.045)))
    painter.drawEllipse(int(dot_x), int(dot_y), int(dot_d), int(dot_d))
    painter.end()

    buf = QBuffer()
    buf.open(QIODevice.OpenModeFlag.WriteOnly)
    img.save(buf, "PNG")
    return bytes(buf.data())


def build_ico(output_path: Path) -> Path:
    """Write a multi-size Windows .ico containing PNG frames."""
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    _ = QApplication.instance() or QApplication([])

    frames = [(size, _render_png(size)) for size in ICON_SIZES]
    header = struct.pack("<HHH", 0, 1, len(frames))

    offset = 6 + 16 * len(frames)
    directory = bytearray()
    payload = bytearray()
    for size, png_bytes in frames:
        w = 0 if size >= 256 else size
        h = 0 if size >= 256 else size
        directory.extend(
            struct.pack(
                "<BBBBHHII",
                w,
                h,
                0,
                0,
                1,
                32,
                len(png_bytes),
                offset,
            )
        )
        payload.extend(png_bytes)
        offset += len(png_bytes)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_bytes(header + bytes(directory) + bytes(payload))
    return output_path


def main() -> int:
    target = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).with_name("mousepulse.ico")
    out = build_ico(target)
    print(f"Generated {out} ({out.stat().st_size} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
