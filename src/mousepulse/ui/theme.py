"""Obsidian-teal and mint visual system for MousePulse."""

from __future__ import annotations

from pathlib import Path

import pyqtgraph as pg

_ASSETS_DIR = Path(__file__).resolve().parent / "assets"
_CHEVRON_DOWN = (_ASSETS_DIR / "chevron-down.png").as_posix()
_CHEVRON_UP = (_ASSETS_DIR / "chevron-up.png").as_posix()
_CHECK_ICON = (_ASSETS_DIR / "check.png").as_posix()

BG_CANVAS = "#061013"
BG_SURFACE = "#0a181c"
BG_ELEVATED = "#0f2228"
BORDER_SUBTLE = "#163037"
BORDER_STRONG = "#22464f"

TEXT_PRIMARY = "#e7f7ed"
TEXT_SECONDARY = "#88aba3"
TEXT_MUTED = "#55756f"

ACCENT_MINT = "#98f5b8"
ACCENT_MINT_HOVER = "#b2f9ca"
ACCENT_TEAL = "#2dd4bf"
ACCENT_AMBER = "#fbbf24"
ACCENT_RED = "#f87171"


def style_plot_widget(plot: pg.PlotWidget, y_label: str) -> None:
    """Apply obsidian-teal styling to a PyQtGraph PlotWidget."""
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
    background: #1d3c44;
    border-radius: 4px;
    min-height: 28px;
}}
QScrollBar::handle:vertical:hover {{
    background: #2b5762;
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
    border: 1px solid {BORDER_STRONG};
    border-radius: 4px;
    background-color: {BG_CANVAS};
}}
QCheckBox::indicator:hover {{
    border-color: {ACCENT_MINT};
}}
QCheckBox::indicator:checked {{
    background-color: {ACCENT_MINT};
    border-color: {ACCENT_MINT};
    image: url({_CHECK_ICON});
}}
QComboBox, QDateEdit, QSpinBox {{
    background-color: {BG_CANVAS};
    color: {TEXT_PRIMARY};
    border: 1px solid {BORDER_STRONG};
    border-radius: 7px;
    padding: 4px 28px 4px 10px;
    min-height: 26px;
}}
QDateEdit {{
    min-width: 112px;
}}
QComboBox:hover, QDateEdit:hover, QSpinBox:hover {{
    border-color: {ACCENT_MINT};
}}
QComboBox::drop-down, QDateEdit::drop-down {{
    subcontrol-origin: padding;
    subcontrol-position: top right;
    width: 24px;
    border-left: 1px solid {BORDER_SUBTLE};
    background-color: {BG_ELEVATED};
    border-top-right-radius: 7px;
    border-bottom-right-radius: 7px;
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
    selection-background-color: {ACCENT_MINT};
    selection-color: {BG_CANVAS};
    outline: none;
    padding: 4px;
}}
QComboBox QAbstractItemView::item {{
    min-height: 26px;
    padding: 4px 10px;
    color: {TEXT_PRIMARY};
}}
QComboBox QAbstractItemView::item:selected {{
    background-color: {ACCENT_MINT};
    color: {BG_CANVAS};
}}
QSpinBox::up-button, QSpinBox::down-button {{
    subcontrol-origin: border;
    width: 22px;
    background-color: {BG_ELEVATED};
    border-left: 1px solid {BORDER_SUBTLE};
}}
QSpinBox::up-button {{
    subcontrol-position: top right;
    border-top-right-radius: 7px;
}}
QSpinBox::down-button {{
    subcontrol-position: bottom right;
    border-bottom-right-radius: 7px;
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
    selection-background-color: {ACCENT_MINT};
    selection-color: {BG_CANVAS};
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
    border-radius: 7px;
    padding: 6px 16px;
    min-width: 72px;
    font-size: 12px;
    font-weight: 600;
}}
QMessageBox QPushButton:hover {{
    background-color: {BORDER_STRONG};
}}
QMessageBox QPushButton:default {{
    background-color: {ACCENT_MINT};
    border-color: {ACCENT_MINT};
    color: {BG_CANVAS};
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
    background-color: {ACCENT_MINT};
    color: {BG_CANVAS};
}}

/* Top Monospace Tab Bar */
#TopNavBar {{
    background-color: {BG_CANVAS};
    border-bottom: 1px solid {BORDER_SUBTLE};
}}
#TopNavList {{
    background-color: transparent;
    border: none;
    outline: none;
    font-family: "Cascadia Mono", "Consolas", monospace;
    font-size: 12px;
}}
#TopNavList::item {{
    color: {TEXT_MUTED};
    padding: 9px 14px;
    margin-right: 4px;
    border-bottom: 2px solid transparent;
}}
#TopNavList::item:selected {{
    color: {ACCENT_MINT};
    font-weight: 600;
    border-bottom: 2px solid {ACCENT_MINT};
    background-color: transparent;
}}
#TopNavList::item:hover:!selected {{
    color: {TEXT_PRIMARY};
    background-color: transparent;
}}
#PrivacyMonoTag {{
    font-family: "Cascadia Mono", "Consolas", monospace;
    font-size: 11px;
    color: {TEXT_MUTED};
}}

/* Hero Header & Crosshair Motif */
#PageTitle {{
    font-size: 24px;
    font-weight: 600;
    color: {ACCENT_MINT};
    letter-spacing: -0.4px;
}}
#PageSubtitle {{
    font-family: "Cascadia Mono", "Consolas", monospace;
    font-size: 11px;
    color: {TEXT_SECONDARY};
}}
#CrosshairGlyph {{
    font-family: "Cascadia Mono", "Consolas", monospace;
    font-size: 14px;
    color: {ACCENT_MINT};
}}
#HairlineRule {{
    background-color: {BORDER_SUBTLE};
    max-height: 1px;
    min-height: 1px;
}}
#SectionTitle {{
    font-size: 13px;
    font-weight: 600;
    color: {TEXT_PRIMARY};
}}

/* Cards */
#SurfaceCard, #KpiCard {{
    background-color: {BG_SURFACE};
    border: 1px solid {BORDER_SUBTLE};
    border-radius: 10px;
}}
#KpiTitle {{
    font-family: "Cascadia Mono", "Consolas", monospace;
    font-size: 11px;
    font-weight: 600;
    color: {TEXT_SECONDARY};
    letter-spacing: 0.5px;
}}
#KpiPlus {{
    font-family: "Cascadia Mono", "Consolas", monospace;
    font-size: 12px;
    color: {BORDER_STRONG};
}}
#KpiValue {{
    font-size: 23px;
    font-weight: 700;
    color: {TEXT_PRIMARY};
}}
#KpiCard[accent="mint"] #KpiValue {{
    color: {ACCENT_MINT};
}}
#KpiSubtitle {{
    font-size: 12px;
    color: {TEXT_MUTED};
}}
#SystemStrip {{
    background-color: {BG_SURFACE};
    border: 1px solid {BORDER_SUBTLE};
    border-radius: 8px;
}}
#SystemStripText {{
    font-family: "Cascadia Mono", "Consolas", monospace;
    font-size: 11px;
    color: {TEXT_SECONDARY};
}}

/* Floating Bottom Mint Command Dock */
#MintDock {{
    background-color: {ACCENT_MINT};
    border-radius: 14px;
}}
#DockBrandBadge {{
    background-color: {BG_CANVAS};
    color: {ACCENT_MINT};
    border-radius: 9px;
    padding: 6px 14px;
    font-size: 13px;
    font-weight: 700;
}}
#DockStateText {{
    font-family: "Cascadia Mono", "Consolas", monospace;
    font-size: 12px;
    font-weight: 700;
    color: {BG_CANVAS};
}}
#DockTelemetryText {{
    font-family: "Cascadia Mono", "Consolas", monospace;
    font-size: 11px;
    color: #123228;
}}
#DockPrimaryButton {{
    background-color: {BG_CANVAS};
    color: {ACCENT_MINT};
    border: none;
    border-radius: 9px;
    padding: 7px 14px;
    font-size: 12px;
    font-weight: 600;
}}
#DockPrimaryButton:hover {{
    background-color: #0e242a;
}}
#DockPrimaryButton:disabled {{
    background-color: #214038;
    color: #6b9183;
}}
#DockSecondaryButton {{
    background-color: transparent;
    color: {BG_CANVAS};
    border: 1px solid rgba(6, 16, 19, 0.35);
    border-radius: 9px;
    padding: 6px 12px;
    font-size: 12px;
    font-weight: 600;
}}
#DockSecondaryButton:hover {{
    background-color: rgba(6, 16, 19, 0.10);
}}
#DockSecondaryButton:disabled {{
    color: rgba(6, 16, 19, 0.35);
    border-color: rgba(6, 16, 19, 0.18);
}}

/* Buttons inside Settings / Subpages */
#PrimaryButton {{
    background-color: {ACCENT_MINT};
    color: {BG_CANVAS};
    border: none;
    border-radius: 7px;
    padding: 7px 14px;
    font-size: 12px;
    font-weight: 700;
}}
#PrimaryButton:hover {{
    background-color: {ACCENT_MINT_HOVER};
}}
#PrimaryButton:disabled {{
    background-color: {BG_ELEVATED};
    color: {TEXT_MUTED};
}}
#SecondaryButton {{
    background-color: {BG_ELEVATED};
    color: {TEXT_PRIMARY};
    border: 1px solid {BORDER_STRONG};
    border-radius: 7px;
    padding: 6px 12px;
    font-size: 12px;
    font-weight: 500;
}}
#SecondaryButton:hover {{
    border-color: {ACCENT_MINT};
}}
#SecondaryButton:disabled {{
    color: {TEXT_MUTED};
    border-color: {BORDER_SUBTLE};
}}
#DangerButton {{
    background-color: rgba(248, 113, 113, 0.14);
    color: #fca5a5;
    border: 1px solid rgba(248, 113, 113, 0.45);
    border-radius: 7px;
    padding: 6px 14px;
    font-size: 12px;
    font-weight: 600;
}}
#DangerButton:hover {{
    background-color: rgba(248, 113, 113, 0.25);
    color: #ffffff;
}}

/* Tables & Progress Bars */
#AppsTable {{
    background-color: {BG_SURFACE};
    alternate-background-color: #0d1f24;
    border: 1px solid {BORDER_SUBTLE};
    border-radius: 10px;
    gridline-color: {BORDER_SUBTLE};
    color: {TEXT_PRIMARY};
    font-size: 13px;
    selection-background-color: rgba(152, 245, 184, 0.18);
    selection-color: {TEXT_PRIMARY};
}}
#AppsTable QHeaderView::section {{
    background-color: {BG_CANVAS};
    color: {TEXT_SECONDARY};
    border: none;
    border-bottom: 1px solid {BORDER_SUBTLE};
    padding: 8px 10px;
    font-family: "Cascadia Mono", "Consolas", monospace;
    font-size: 11px;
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
    background-color: {ACCENT_MINT};
    border-radius: 2px;
}}
QStatusBar {{
    background-color: {BG_CANVAS};
    color: {TEXT_MUTED};
    border-top: 1px solid {BORDER_SUBTLE};
    font-family: "Cascadia Mono", "Consolas", monospace;
    font-size: 10px;
}}

/* Frameless Startup Splash Screen */
#SplashCard {{
    background-color: {BG_CANVAS};
    border: 1px solid {BORDER_STRONG};
    border-radius: 14px;
}}
#SplashTitle {{
    font-size: 21px;
    font-weight: 700;
    color: {ACCENT_MINT};
    letter-spacing: -0.4px;
}}
#SplashSubtitle {{
    font-family: "Cascadia Mono", "Consolas", monospace;
    font-size: 10px;
    font-weight: 600;
    color: {TEXT_SECONDARY};
    letter-spacing: 0.7px;
}}
#SplashVersionBadge {{
    background-color: {BG_SURFACE};
    color: {ACCENT_MINT};
    border: 1px solid {BORDER_STRONG};
    border-radius: 6px;
    padding: 3px 8px;
    font-family: "Cascadia Mono", "Consolas", monospace;
    font-size: 10px;
    font-weight: 600;
}}
#SplashStatus {{
    font-family: "Cascadia Mono", "Consolas", monospace;
    font-size: 11px;
    color: {TEXT_PRIMARY};
}}
#SplashPercent {{
    font-family: "Cascadia Mono", "Consolas", monospace;
    font-size: 11px;
    font-weight: 700;
    color: {ACCENT_MINT};
}}
QProgressBar#SplashProgress {{
    background-color: {BG_ELEVATED};
    border: none;
    border-radius: 3px;
    max-height: 6px;
    min-height: 6px;
}}
QProgressBar#SplashProgress::chunk {{
    background-color: {ACCENT_MINT};
    border-radius: 3px;
}}
#SplashFooter {{
    font-family: "Cascadia Mono", "Consolas", monospace;
    font-size: 10px;
    color: {TEXT_MUTED};
}}
"""
