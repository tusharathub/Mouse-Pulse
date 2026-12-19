"""Responsive layout containers and reusable dashboard cards that never clip text."""

from __future__ import annotations

from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QColor, QPainter, QPaintEvent, QResizeEvent
from PySide6.QtWidgets import (
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QProgressBar,
    QScrollArea,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from mousepulse.ui.theme import (
    ACCENT_MOSS,
    ACCENT_TERRACOTTA,
    BG_SURFACE_ALT,
    TEXT_PRIMARY,
    TEXT_SECONDARY,
)


def wrap_in_scroll_area(content: QWidget, parent: QWidget | None = None) -> QScrollArea:
    """Wrap ``content`` in a frameless scroll area so shrinking never crushes layouts."""
    scroll = QScrollArea(parent)
    scroll.setWidgetResizable(True)
    scroll.setFrameShape(QFrame.Shape.NoFrame)
    scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
    scroll.setWidget(content)
    return scroll


class CrosshairDivider(QWidget):
    """Subtle hairline horizontal rule flanked by '+' crosshair markers."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)

        left_plus = QLabel("+", self)
        left_plus.setObjectName("CrosshairGlyph")

        line = QFrame(self)
        line.setObjectName("HairlineRule")
        line.setFrameShape(QFrame.Shape.HLine)
        line.setFrameShadow(QFrame.Shadow.Plain)

        right_plus = QLabel("+", self)
        right_plus.setObjectName("CrosshairGlyph")

        layout.addWidget(left_plus)
        layout.addWidget(line, stretch=1)
        layout.addWidget(right_plus)


class KpiCard(QFrame):
    """Metric card with guaranteed vertical minimum height so numerals never clip."""

    def __init__(
        self,
        title: str,
        value: str,
        subtitle: str,
        *,
        accent: str = "",
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setObjectName("KpiCard")
        if accent:
            self.setProperty("accent", accent)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)
        self.setMinimumHeight(108)
        self.setMinimumWidth(140)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(5)

        top_row = QHBoxLayout()
        top_row.setContentsMargins(0, 0, 0, 0)
        self.title_label = QLabel(title, self)
        self.title_label.setObjectName("KpiTitle")
        plus_lbl = QLabel("+", self)
        plus_lbl.setObjectName("KpiPlus")
        top_row.addWidget(self.title_label)
        top_row.addStretch(1)
        top_row.addWidget(plus_lbl)

        self.value_label = QLabel(value, self)
        self.value_label.setObjectName("KpiValue")
        self.value_label.setMinimumHeight(32)
        self.value_label.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)

        self.subtitle_label = QLabel(subtitle, self)
        self.subtitle_label.setObjectName("KpiSubtitle")
        self.subtitle_label.setWordWrap(True)

        layout.addLayout(top_row)
        layout.addWidget(self.value_label)
        layout.addWidget(self.subtitle_label)
        layout.addStretch(1)


class ResponsiveCardGrid(QWidget):
    """Grid that dynamically reflows cards across 4, 2, or 1 columns based on width."""

    def __init__(self, cards: list[QWidget], parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._cards = list(cards)
        self._current_cols = 0
        self._grid = QGridLayout(self)
        self._grid.setContentsMargins(0, 0, 0, 0)
        self._grid.setSpacing(12)
        self._reflow(960)

    def minimumSizeHint(self) -> QSize:
        hint = super().minimumSizeHint()
        return QSize(180, hint.height())

    def resizeEvent(self, event: QResizeEvent) -> None:
        super().resizeEvent(event)
        self._reflow(event.size().width())

    def _columns_for_width(self, width: int) -> int:
        if width >= 900:
            return 4
        if width >= 460:
            return 2
        return 1

    def _reflow(self, width: int) -> None:
        cols = self._columns_for_width(width)
        if cols == self._current_cols:
            return
        self._current_cols = cols

        while self._grid.count():
            self._grid.takeAt(0)

        for idx, card in enumerate(self._cards):
            row = idx // cols
            col = idx % cols
            self._grid.addWidget(card, row, col)

        for col in range(4):
            self._grid.setColumnStretch(col, 1 if col < cols else 0)


class ResponsiveSplitPanel(QWidget):
    """Two-panel container that sits side-by-side when wide and stacks when narrow."""

    def __init__(
        self,
        left_panel: QWidget,
        right_panel: QWidget,
        *,
        breakpoint: int = 700,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._left = left_panel
        self._right = right_panel
        self._breakpoint = breakpoint
        self._is_horizontal: bool | None = None

        self._grid = QGridLayout(self)
        self._grid.setContentsMargins(0, 0, 0, 0)
        self._grid.setSpacing(12)
        self._reflow(960)

    def minimumSizeHint(self) -> QSize:
        hint = super().minimumSizeHint()
        return QSize(220, hint.height())

    def resizeEvent(self, event: QResizeEvent) -> None:
        super().resizeEvent(event)
        self._reflow(event.size().width())

    def _reflow(self, width: int) -> None:
        horizontal = width >= self._breakpoint
        if horizontal == self._is_horizontal:
            return
        self._is_horizontal = horizontal

        while self._grid.count():
            self._grid.takeAt(0)

        if horizontal:
            self._grid.addWidget(self._left, 0, 0)
            self._grid.addWidget(self._right, 0, 1)
            self._grid.setColumnStretch(0, 13)
            self._grid.setColumnStretch(1, 10)
        else:
            self._grid.addWidget(self._left, 0, 0)
            self._grid.addWidget(self._right, 1, 0)
            self._grid.setColumnStretch(0, 1)
            self._grid.setColumnStretch(1, 0)


class AppShareRow(QWidget):
    """Single ranked application row with name, durations, and proportional terracotta bar."""

    def __init__(
        self,
        app_name: str,
        duration_text: str,
        share_percent: int,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 4, 0, 4)
        layout.setSpacing(4)

        top = QHBoxLayout()
        top.setContentsMargins(0, 0, 0, 0)
        top.setSpacing(8)

        name_lbl = QLabel(app_name, self)
        name_lbl.setStyleSheet(f"font-size: 13px; font-weight: 600; color: {TEXT_PRIMARY};")
        name_lbl.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)

        dur_lbl = QLabel(duration_text, self)
        dur_lbl.setStyleSheet(
            f'font-family: "Cascadia Mono", "Consolas", monospace; font-size: 11px; color: {TEXT_SECONDARY};'
        )
        dur_lbl.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)

        top.addWidget(name_lbl, stretch=1)
        top.addWidget(dur_lbl)

        bar = QProgressBar(self)
        bar.setObjectName("AppShareBar")
        bar.setTextVisible(False)
        bar.setRange(0, 100)
        bar.setValue(max(0, min(100, share_percent)))

        layout.addLayout(top)
        layout.addWidget(bar)


class ActivityBalanceBar(QWidget):
    """Dual-segment terracotta vs. moss bar showing real active vs. awake-idle ratio."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._active_ratio = 0.0
        self._has_data = False
        self.setFixedHeight(8)

    def set_ratio(self, active_seconds: float, idle_seconds: float) -> None:
        total = max(0.0, active_seconds) + max(0.0, idle_seconds)
        if total <= 0.0:
            self._has_data = False
            self._active_ratio = 0.0
        else:
            self._has_data = True
            self._active_ratio = max(0.0, min(1.0, active_seconds / total))
        self.update()

    def paintEvent(self, event: QPaintEvent) -> None:
        painter = QPainter(self)
        w = float(self.width())
        h = float(self.height())
        if not self._has_data:
            painter.fillRect(0, 0, int(w), int(h), QColor(BG_SURFACE_ALT))
            return
        active_w = int(round(w * self._active_ratio))
        painter.fillRect(0, 0, active_w, int(h), QColor(ACCENT_TERRACOTTA))
        painter.fillRect(active_w, 0, max(0, int(w) - active_w), int(h), QColor(ACCENT_MOSS))
