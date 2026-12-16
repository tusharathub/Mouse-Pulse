"""Cohesive Windows-native dark surface palette and Qt stylesheet for MousePulse."""

from __future__ import annotations

from pathlib import Path

import pyqtgraph as pg

_ASSETS_DIR = Path(__file__).resolve().parent / "assets"
_CHEVRON_DOWN = (_ASSETS_DIR / "chevron-down.png").as_posix()
_CHEVRON_UP = (_ASSETS_DIR / "chevron-up.png").as_posix()
_CHECK_ICON = (_ASSETS_DIR / "check.png").as_posix()

BG_CANVAS = "#111113"
BG_SIDEBAR = "#161618"
BG_SURFACE = "#1b1b1f"
BG_ELEVATED = "#232329"
BORDER_SUBTLE = "#292930"
BORDER_STRONG = "#383842"

TEXT_PRIMARY = "#f4f4f5"
TEXT_SECONDARY = "#a1a1aa"
TEXT_MUTED = "#71717a"

ACCENT_PRIMARY = "#5e6ad2"
ACCENT_HOVER = "#4f5bc4"
ACCENT_GREEN = "#10b981"
ACCENT_AMBER = "#f59e0b"
ACCENT_RED = "#ef4444"


def style_plot_widget(plot: pg.PlotWidget, y_label: str) -> None:
    """Apply consistent neutral graphite styling to a PyQtGraph PlotWidget."""
    plot.setBackground(BG_SURFACE)
    plot.showGrid(x=False, y=True, alpha=0.14)
    plot.setMenuEnabled(False)
    plot.setMouseEnabled(x=False, y=False)
    plot.getPlotItem().hideButtons()
    plot.getPlotItem().setContentsMargins(6, 6, 10, 6)
    plot.setLabel("left", y_label, color=TEXT_SECONDARY)
    for axis_name in ("left", "bottom"):
        axis = plot.getAxis(axis_name)
        axis.setPen(pg.mkPen(BORDER_STRONG))
        axis.setTextPen(pg.mkPen(TEXT_SECONDARY))


APP_STYLESHEET = f"""
QMainWindow, QWidget {{
    font-family: "Segoe UI Variable Text", "Segoe UI", sans-serif;
}}
QMainWindow {{
    background-color: {BG_CANVAS};
    color: {TEXT_PRIMARY};
}}
QLabel {{
    color: {TEXT_PRIMARY};
    background-color: transparent;
}}
QScrollArea {{
    background-color: transparent;
    border: none;
}}
QScrollArea > QWidget > QWidget {{
    background-color: transparent;
}}
QScrollBar:vertical {{
    background: transparent;
    width: 8px;
    margin: 2px;
}}
QScrollBar::handle:vertical {{
    background: #32323a;
    border-radius: 4px;
    min-height: 28px;
}}
QScrollBar::handle:vertical:hover {{
    background: #464652;
}}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
    height: 0px;
}}
QCheckBox {{
    color: {TEXT_PRIMARY};
    spacing: 8px;
}}
QCheckBox::indicator {{
    width: 15px;
    height: 15px;
    border: 1px solid #525260;
    border-radius: 4px;
    background-color: {BG_CANVAS};
}}
QCheckBox::indicator:hover {{
    border-color: {TEXT_SECONDARY};
}}
QCheckBox::indicator:checked {{
    background-color: {ACCENT_PRIMARY};
    border-color: {ACCENT_PRIMARY};
    image: url({_CHECK_ICON});
}}
QComboBox, QDateEdit, QSpinBox {{
    background-color: {BG_CANVAS};
    color: {TEXT_PRIMARY};
    border: 1px solid {BORDER_STRONG};
    border-radius: 6px;
    padding: 4px 28px 4px 10px;
    min-height: 26px;
}}
QDateEdit {{
    min-width: 112px;
}}
QComboBox:hover, QDateEdit:hover, QSpinBox:hover {{
    border-color: #525260;
}}
QComboBox::drop-down, QDateEdit::drop-down {{
    subcontrol-origin: padding;
    subcontrol-position: top right;
    width: 24px;
    border-left: 1px solid {BORDER_SUBTLE};
    background-color: {BG_ELEVATED};
    border-top-right-radius: 6px;
    border-bottom-right-radius: 6px;
}}
QComboBox::down-arrow, QDateEdit::down-arrow {{
    image: url({_CHEVRON_DOWN});
    width: 12px;
    height: 12px;
}}
QComboBox QAbstractItemView {{
    background-color: {BG_SURFACE};
    color: {TEXT_PRIMARY};
    border: 1px solid {BORDER_STRONG};
    selection-background-color: {ACCENT_PRIMARY};
    selection-color: #ffffff;
    outline: none;
    padding: 4px;
}}
QComboBox QAbstractItemView::item {{
    min-height: 26px;
    padding: 4px 10px;
    color: {TEXT_PRIMARY};
}}
QComboBox QAbstractItemView::item:selected {{
    background-color: {ACCENT_PRIMARY};
    color: #ffffff;
}}
QSpinBox::up-button, QSpinBox::down-button {{
    subcontrol-origin: border;
    width: 22px;
    background-color: {BG_ELEVATED};
    border-left: 1px solid {BORDER_SUBTLE};
}}
QSpinBox::up-button {{
    subcontrol-position: top right;
    border-top-right-radius: 6px;
}}
QSpinBox::down-button {{
    subcontrol-position: bottom right;
    border-bottom-right-radius: 6px;
}}
QSpinBox::up-button:hover, QSpinBox::down-button:hover {{
    background-color: {BORDER_STRONG};
}}
QSpinBox::up-arrow {{
    image: url({_CHEVRON_UP});
    width: 10px;
    height: 10px;
}}
QSpinBox::down-arrow {{
    image: url({_CHEVRON_DOWN});
    width: 10px;
    height: 10px;
}}
QCalendarWidget QWidget {{
    background-color: {BG_SURFACE};
    color: {TEXT_PRIMARY};
    alternate-background-color: {BG_ELEVATED};
}}
QCalendarWidget QAbstractItemView:enabled {{
    background-color: {BG_CANVAS};
    color: {TEXT_PRIMARY};
    selection-background-color: {ACCENT_PRIMARY};
    selection-color: #ffffff;
}}
QCalendarWidget QToolButton {{
    color: {TEXT_PRIMARY};
    background-color: {BG_ELEVATED};
    border: 1px solid {BORDER_SUBTLE};
    border-radius: 4px;
    padding: 3px 8px;
}}
QCalendarWidget QMenu {{
    background-color: {BG_SURFACE};
    color: {TEXT_PRIMARY};
    border: 1px solid {BORDER_STRONG};
}}
QMessageBox, QDialog {{
    background-color: {BG_SURFACE};
    color: {TEXT_PRIMARY};
}}
QMessageBox QLabel {{
    color: {TEXT_PRIMARY};
    font-size: 13px;
}}
QMessageBox QPushButton {{
    background-color: {BG_ELEVATED};
    color: {TEXT_PRIMARY};
    border: 1px solid {BORDER_STRONG};
    border-radius: 6px;
    padding: 6px 16px;
    min-width: 72px;
    font-size: 12px;
    font-weight: 600;
}}
QMessageBox QPushButton:hover {{
    background-color: {BORDER_STRONG};
}}
QMessageBox QPushButton:default {{
    background-color: {ACCENT_PRIMARY};
    border-color: {ACCENT_PRIMARY};
    color: #ffffff;
}}
QMenu {{
    background-color: {BG_SURFACE};
    color: {TEXT_PRIMARY};
    border: 1px solid {BORDER_STRONG};
    padding: 4px;
}}
QMenu::item {{
    padding: 6px 16px;
    border-radius: 4px;
    color: {TEXT_PRIMARY};
}}
QMenu::item:selected {{
    background-color: {ACCENT_PRIMARY};
    color: #ffffff;
}}
#Sidebar {{
    background-color: {BG_SIDEBAR};
    border-right: 1px solid {BORDER_SUBTLE};
}}
#BrandTitle {{
    font-size: 16px;
    font-weight: 700;
    color: {TEXT_PRIMARY};
    letter-spacing: -0.2px;
}}
#BrandVersion {{
    font-size: 11px;
    color: {TEXT_MUTED};
}}
#NavList {{
    background-color: transparent;
    border: none;
    outline: none;
    color: {TEXT_SECONDARY};
    font-size: 13px;
}}
#NavList::item {{
    padding: 9px 12px;
    border-radius: 7px;
    margin-bottom: 2px;
}}
#NavList::item:selected {{
    background-color: {BG_ELEVATED};
    color: {TEXT_PRIMARY};
    font-weight: 600;
    border-left: 3px solid {ACCENT_PRIMARY};
}}
#NavList::item:hover:!selected {{
    background-color: #1c1c21;
    color: {TEXT_PRIMARY};
}}
#PrivacyFooter {{
    background-color: {BG_SURFACE};
    border: 1px solid {BORDER_SUBTLE};
    border-radius: 8px;
    padding: 10px 12px;
    color: {TEXT_MUTED};
    font-size: 11px;
}}
#TopHeader {{
    background-color: {BG_CANVAS};
    border-bottom: 1px solid {BORDER_SUBTLE};
}}
#PageTitle {{
    font-size: 19px;
    font-weight: 600;
    color: {TEXT_PRIMARY};
}}
#PageSubtitle {{
    font-size: 12px;
    color: {TEXT_MUTED};
}}
#SectionTitle {{
    font-size: 13px;
    font-weight: 600;
    color: {TEXT_PRIMARY};
}}
#StatusPill {{
    background-color: {BG_ELEVATED};
    color: {TEXT_SECONDARY};
    border: 1px solid {BORDER_STRONG};
    padding: 4px 12px;
    border-radius: 12px;
    font-size: 12px;
    font-weight: 600;
    max-height: 20px;
}}
#StatusPill[state="running"] {{
    background-color: rgba(16, 185, 129, 0.14);
    border-color: rgba(16, 185, 129, 0.45);
    color: #34d399;
}}
#StatusPill[state="paused"] {{
    background-color: rgba(245, 158, 11, 0.14);
    border-color: rgba(245, 158, 11, 0.45);
    color: #fbbf24;
}}
#StatusPill[state="error"] {{
    background-color: rgba(239, 68, 68, 0.16);
    border-color: rgba(239, 68, 68, 0.45);
    color: #f87171;
}}
#PrimaryButton {{
    background-color: {ACCENT_PRIMARY};
    color: #ffffff;
    border: none;
    border-radius: 7px;
    padding: 7px 14px;
    font-size: 12px;
    font-weight: 600;
}}
#PrimaryButton:hover {{
    background-color: {ACCENT_HOVER};
}}
#PrimaryButton:disabled {{
    background-color: {BG_ELEVATED};
    color: {TEXT_MUTED};
}}
#SecondaryButton {{
    background-color: {BG_SURFACE};
    color: {TEXT_PRIMARY};
    border: 1px solid {BORDER_STRONG};
    border-radius: 7px;
    padding: 6px 12px;
    font-size: 12px;
    font-weight: 500;
}}
#SecondaryButton:hover {{
    background-color: {BG_ELEVATED};
}}
#SecondaryButton:disabled {{
    color: {TEXT_MUTED};
    border-color: {BORDER_SUBTLE};
}}
#DangerButton {{
    background-color: rgba(239, 68, 68, 0.16);
    color: #fca5a5;
    border: 1px solid rgba(239, 68, 68, 0.5);
    border-radius: 7px;
    padding: 6px 14px;
    font-size: 12px;
    font-weight: 600;
}}
#DangerButton:hover {{
    background-color: rgba(239, 68, 68, 0.28);
    color: #ffffff;
}}
#SurfaceCard, #KpiCard {{
    background-color: {BG_SURFACE};
    border: 1px solid {BORDER_SUBTLE};
    border-radius: 10px;
}}
#KpiTitle {{
    font-size: 11px;
    font-weight: 600;
    color: {TEXT_SECONDARY};
    text-transform: uppercase;
    letter-spacing: 0.5px;
}}
#KpiValue {{
    font-size: 21px;
    font-weight: 700;
    color: {TEXT_PRIMARY};
}}
#KpiSubtitle {{
    font-size: 12px;
    color: {TEXT_MUTED};
}}
#SystemStrip {{
    background-color: {BG_SIDEBAR};
    border: 1px solid {BORDER_SUBTLE};
    border-radius: 8px;
}}
#SystemStripText {{
    font-size: 12px;
    color: {TEXT_SECONDARY};
}}
#AppsTable {{
    background-color: {BG_SURFACE};
    alternate-background-color: #1f1f24;
    border: 1px solid {BORDER_SUBTLE};
    border-radius: 10px;
    gridline-color: {BORDER_SUBTLE};
    color: {TEXT_PRIMARY};
    font-size: 13px;
    selection-background-color: rgba(94, 106, 210, 0.25);
    selection-color: {TEXT_PRIMARY};
}}
#AppsTable QHeaderView::section {{
    background-color: {BG_SIDEBAR};
    color: {TEXT_SECONDARY};
    border: none;
    border-bottom: 1px solid {BORDER_SUBTLE};
    padding: 8px 10px;
    font-size: 12px;
    font-weight: 600;
}}
QProgressBar#AppShareBar {{
    background-color: {BG_ELEVATED};
    border: none;
    border-radius: 2px;
    max-height: 5px;
    min-height: 5px;
}}
QProgressBar#AppShareBar::chunk {{
    background-color: {ACCENT_PRIMARY};
    border-radius: 2px;
}}
QStatusBar {{
    background-color: {BG_SIDEBAR};
    color: {TEXT_MUTED};
    border-top: 1px solid {BORDER_SUBTLE};
    font-size: 11px;
}}
"""
