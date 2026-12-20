"""Rivet-inspired Stone Ivory, Matte Black, Signal Orange, and Peach design system for MousePulse."""

from __future__ import annotations

from pathlib import Path

import pyqtgraph as pg

_ASSETS_DIR = Path(__file__).resolve().parent / "assets"
_CHEVRON_DOWN = (_ASSETS_DIR / "chevron-down.png").as_posix()
_CHEVRON_UP = (_ASSETS_DIR / "chevron-up.png").as_posix()
_CHECK_ICON = (_ASSETS_DIR / "check.png").as_posix()

# Core industrial Swiss palette (matching the Rivet Dept. aesthetic)
BG_CANVAS = "#EBEAE2"        # Stone Ivory paper ground
BG_SURFACE = "#F4F3ED"       # Clean archival surface for inputs, cards & plots
BG_SURFACE_ALT = "#E2E1D8"   # Recessed warm stone for tracks & footer
BG_ELEVATED = "#E2E1D8"
BG_BLACK = "#1A1B19"         # Matte near-black header bar & primary ink
BG_BLACK_HOVER = "#2B2C29"
BG_CHARCOAL = BG_BLACK

BORDER_INK = "#1A1B19"
BORDER_SUBTLE = "#CECDC4"
BORDER_STRONG = "#AEADA4"

TEXT_PRIMARY = "#1A1B19"     # Heavy industrial ink
TEXT_SECONDARY = "#52524B"   # Secondary technical text
TEXT_MUTED = "#72726A"       # Quiet monospace labels
TEXT_ON_DARK = "#F4F3ED"
TEXT_ON_DARK_MUTED = "#9C9B93"

ACCENT_ORANGE = "#FF501F"          # Signal Orange brand accent
ACCENT_ORANGE_HOVER = "#E04116"
ACCENT_PEACH = "#FFB078"           # Interactive row highlight peach
ACCENT_SLATE = "#6E6E66"           # Secondary comparison series
ACCENT_RED = "#C8321F"

# Semantic aliases kept for internal callers
ACCENT_MINT = ACCENT_ORANGE
ACCENT_MINT_HOVER = ACCENT_ORANGE_HOVER
ACCENT_TEAL = ACCENT_SLATE
ACCENT_TERRACOTTA = ACCENT_ORANGE
ACCENT_TERRACOTTA_SOFT = ACCENT_PEACH
ACCENT_MOSS = ACCENT_SLATE


def style_plot_widget(plot: pg.PlotWidget, y_label: str) -> None:
    """Apply Stone Ivory & Matte Ink styling to a PyQtGraph PlotWidget."""
    plot.setBackground(BG_SURFACE)
    plot.showGrid(x=False, y=True, alpha=0.18)
    plot.setMenuEnabled(False)
    plot.setMouseEnabled(x=False, y=False)
    plot.getPlotItem().hideButtons()
    plot.getPlotItem().setContentsMargins(8, 8, 12, 8)
    plot.setLabel("left", y_label, color=TEXT_SECONDARY)
    for axis_name in ("left", "bottom"):
        axis = plot.getAxis(axis_name)
        axis.setPen(pg.mkPen(BORDER_INK, width=1.2))
        axis.setTextPen(pg.mkPen(TEXT_SECONDARY))


APP_STYLESHEET = f"""
QMainWindow, QWidget {{
    font-family: "Segoe UI Variable Text", "Segoe UI", sans-serif;
    color: {TEXT_PRIMARY};
}}
QMainWindow {{
    background-color: {BG_CANVAS};
}}
QLabel {{
    color: {TEXT_PRIMARY};
    background-color: transparent;
}}
QToolTip {{
    background-color: {BG_BLACK};
    color: {TEXT_ON_DARK};
    border: 1px solid {ACCENT_ORANGE};
    padding: 5px 8px;
    font-family: "Cascadia Mono", "Consolas", monospace;
    font-size: 11px;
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
    background: {BORDER_STRONG};
    min-height: 28px;
}}
QScrollBar::handle:vertical:hover {{
    background: {BG_BLACK};
}}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
    height: 0px;
}}

/* Form Inputs, Checkboxes, Combos & Spinners */
QCheckBox {{
    color: {TEXT_PRIMARY};
    spacing: 9px;
    font-size: 13px;
}}
QCheckBox::indicator {{
    width: 16px;
    height: 16px;
    border: 1.5px solid {BORDER_INK};
    border-radius: 2px;
    background-color: {BG_SURFACE};
}}
QCheckBox::indicator:hover {{
    border-color: {ACCENT_ORANGE};
}}
QCheckBox::indicator:checked {{
    background-color: {ACCENT_ORANGE};
    border-color: {ACCENT_ORANGE};
    image: url({_CHECK_ICON});
}}
QComboBox, QDateEdit, QSpinBox {{
    background-color: {BG_SURFACE};
    color: {TEXT_PRIMARY};
    border: 1px solid {BORDER_INK};
    border-radius: 3px;
    padding: 5px 30px 5px 10px;
    min-height: 26px;
    font-family: "Cascadia Mono", "Consolas", monospace;
    font-size: 12px;
}}
QDateEdit {{
    min-width: 122px;
}}
QComboBox:hover, QDateEdit:hover, QSpinBox:hover {{
    border-color: {ACCENT_ORANGE};
}}
QComboBox:focus, QDateEdit:focus, QSpinBox:focus {{
    border: 1.5px solid {ACCENT_ORANGE};
}}
QComboBox::drop-down, QDateEdit::drop-down {{
    subcontrol-origin: padding;
    subcontrol-position: top right;
    width: 26px;
    border-left: 1px solid {BORDER_INK};
    background-color: {BG_SURFACE_ALT};
    border-top-right-radius: 3px;
    border-bottom-right-radius: 3px;
}}
QComboBox::down-arrow, QDateEdit::down-arrow {{
    image: url({_CHEVRON_DOWN});
    width: 11px;
    height: 11px;
}}
QComboBox QAbstractItemView {{
    background-color: {BG_SURFACE};
    color: {TEXT_PRIMARY};
    border: 1.5px solid {BORDER_INK};
    selection-background-color: {ACCENT_PEACH};
    selection-color: {TEXT_PRIMARY};
    outline: none;
    padding: 3px;
}}
QComboBox QAbstractItemView::item {{
    min-height: 26px;
    padding: 4px 10px;
    color: {TEXT_PRIMARY};
}}
QComboBox QAbstractItemView::item:selected {{
    background-color: {ACCENT_PEACH};
    color: {TEXT_PRIMARY};
}}
QSpinBox::up-button, QSpinBox::down-button {{
    subcontrol-origin: border;
    width: 22px;
    background-color: {BG_SURFACE_ALT};
    border-left: 1px solid {BORDER_INK};
}}
QSpinBox::up-button {{
    subcontrol-position: top right;
    border-bottom: 1px solid {BORDER_SUBTLE};
}}
QSpinBox::down-button {{
    subcontrol-position: bottom right;
}}
QSpinBox::up-button:hover, QSpinBox::down-button:hover {{
    background-color: {ACCENT_PEACH};
}}
QSpinBox::up-arrow {{
    image: url({_CHEVRON_UP});
    width: 9px;
    height: 9px;
}}
QSpinBox::down-arrow {{
    image: url({_CHEVRON_DOWN});
    width: 9px;
    height: 9px;
}}

/* Calendar & Dialogs */
QCalendarWidget QWidget {{
    background-color: {BG_SURFACE};
    color: {TEXT_PRIMARY};
    alternate-background-color: {BG_SURFACE_ALT};
}}
QCalendarWidget QAbstractItemView:enabled {{
    background-color: {BG_SURFACE};
    color: {TEXT_PRIMARY};
    selection-background-color: {ACCENT_PEACH};
    selection-color: {TEXT_PRIMARY};
}}
QCalendarWidget QToolButton {{
    color: {TEXT_PRIMARY};
    background-color: {BG_SURFACE_ALT};
    border: 1px solid {BORDER_INK};
    padding: 3px 8px;
}}
QCalendarWidget QMenu {{
    background-color: {BG_SURFACE};
    color: {TEXT_PRIMARY};
    border: 1px solid {BORDER_INK};
}}
QMessageBox, QDialog {{
    background-color: {BG_CANVAS};
    color: {TEXT_PRIMARY};
}}
QMessageBox QLabel {{
    color: {TEXT_PRIMARY};
    font-size: 13px;
}}
QMessageBox QPushButton {{
    background-color: {BG_SURFACE};
    color: {TEXT_PRIMARY};
    border: 1px solid {BORDER_INK};
    border-radius: 3px;
    padding: 6px 16px;
    min-width: 78px;
    font-family: "Cascadia Mono", "Consolas", monospace;
    font-size: 11px;
    font-weight: 600;
}}
QMessageBox QPushButton:hover {{
    background-color: {ACCENT_PEACH};
}}
QMessageBox QPushButton:default {{
    background-color: {BG_BLACK};
    border-color: {BG_BLACK};
    color: {BG_SURFACE};
}}
QMenu {{
    background-color: {BG_SURFACE};
    color: {TEXT_PRIMARY};
    border: 1.5px solid {BORDER_INK};
    padding: 4px;
}}
QMenu::item {{
    padding: 6px 16px;
    color: {TEXT_PRIMARY};
}}
QMenu::item:selected {{
    background-color: {ACCENT_PEACH};
    color: {TEXT_PRIMARY};
}}

/* Top Matte-Black Header Bar (RIVET DEPT. inspired) */
#TopNavBar {{
    background-color: {BG_BLACK};
    border-bottom: 1px solid {BG_BLACK};
}}
#RivetBrandTitle {{
    font-family: "Impact", "Bahnschrift", "Arial Black", sans-serif;
    font-size: 20px;
    font-weight: 700;
    color: {TEXT_ON_DARK};
    letter-spacing: 0.5px;
}}
#TopNavList {{
    background-color: transparent;
    border: none;
    outline: none;
    font-family: "Cascadia Mono", "Consolas", monospace;
    font-size: 11px;
    letter-spacing: 0.6px;
}}
#TopNavList::item {{
    color: {TEXT_ON_DARK_MUTED};
    padding: 8px 12px;
    margin-right: 2px;
    border-bottom: 2px solid transparent;
}}
#TopNavList::item:selected {{
    color: {TEXT_ON_DARK};
    font-weight: 700;
    border-bottom: 2px solid {ACCENT_ORANGE};
    background-color: {BG_BLACK_HOVER};
}}
#TopNavList::item:hover:!selected {{
    color: {ACCENT_PEACH};
    background-color: transparent;
}}
#PrivacyMonoTag {{
    font-family: "Cascadia Mono", "Consolas", monospace;
    font-size: 10px;
    color: {TEXT_ON_DARK_MUTED};
    letter-spacing: 0.6px;
}}

/* Stone Ivory Workspace Header */
#BreadcrumbMono {{
    font-family: "Cascadia Mono", "Consolas", monospace;
    font-size: 10px;
    font-weight: 600;
    color: {TEXT_MUTED};
    letter-spacing: 0.9px;
}}
#PageTitle {{
    font-family: "Bahnschrift", "Segoe UI Variable Display", "Segoe UI", sans-serif;
    font-size: 32px;
    font-weight: 700;
    color: {TEXT_PRIMARY};
    letter-spacing: -1.0px;
}}
#PageSubtitle {{
    font-family: "Cascadia Mono", "Consolas", monospace;
    font-size: 11px;
    color: {TEXT_SECONDARY};
}}
#CrosshairGlyph {{
    font-family: "Cascadia Mono", "Consolas", monospace;
    font-size: 12px;
    font-weight: 700;
    color: {ACCENT_ORANGE};
}}
#HairlineRule {{
    border: none;
    background-color: {BORDER_INK};
    max-height: 2px;
    min-height: 2px;
}}
#SectionTitle {{
    font-family: "Bahnschrift", "Segoe UI Variable Display", "Segoe UI", sans-serif;
    font-size: 15px;
    font-weight: 700;
    color: {TEXT_PRIMARY};
    letter-spacing: -0.2px;
}}

/* Surfaces & Catalog KPI Blocks */
#SurfaceCard, #KpiCard {{
    background-color: {BG_SURFACE};
    border: 1px solid {BORDER_STRONG};
    border-top: 2px solid {BORDER_INK};
    border-radius: 0px;
}}
#KpiCard[accent="mint"] {{
    border-top: 3px solid {ACCENT_ORANGE};
}}
#KpiTitle {{
    font-family: "Cascadia Mono", "Consolas", monospace;
    font-size: 10px;
    font-weight: 600;
    color: {TEXT_MUTED};
    letter-spacing: 0.7px;
}}
#KpiPlus {{
    font-family: "Cascadia Mono", "Consolas", monospace;
    font-size: 12px;
    color: {BORDER_STRONG};
}}
#KpiValue {{
    font-family: "Bahnschrift", "Segoe UI Variable Display", "Segoe UI", sans-serif;
    font-size: 25px;
    font-weight: 700;
    color: {TEXT_PRIMARY};
    letter-spacing: -0.4px;
}}
#KpiCard[accent="mint"] #KpiValue {{
    color: {ACCENT_ORANGE};
}}
#KpiSubtitle {{
    font-family: "Cascadia Mono", "Consolas", monospace;
    font-size: 11px;
    color: {TEXT_SECONDARY};
}}
#SystemStrip {{
    background-color: {BG_SURFACE_ALT};
    border: 1px solid {BORDER_STRONG};
    border-left: 3px solid {ACCENT_ORANGE};
}}
#SystemStripText {{
    font-family: "Cascadia Mono", "Consolas", monospace;
    font-size: 10px;
    color: {TEXT_SECONDARY};
}}

/* Bottom Command Strip */
#MintDock {{
    background-color: {BG_BLACK};
    border-top: 1px solid {BG_BLACK};
}}
#DockBrandBadge {{
    background-color: {ACCENT_ORANGE};
    color: {TEXT_ON_DARK};
    border-radius: 2px;
    padding: 4px 10px;
    font-family: "Cascadia Mono", "Consolas", monospace;
    font-size: 11px;
    font-weight: 700;
}}
#DockStateText {{
    font-family: "Cascadia Mono", "Consolas", monospace;
    font-size: 11px;
    font-weight: 700;
    color: {ACCENT_PEACH};
}}
#DockTelemetryText {{
    font-family: "Cascadia Mono", "Consolas", monospace;
    font-size: 11px;
    color: {TEXT_ON_DARK};
}}
#DockPrimaryButton {{
    background-color: {ACCENT_ORANGE};
    color: {TEXT_ON_DARK};
    border: 1px solid {ACCENT_ORANGE};
    border-radius: 2px;
    padding: 6px 14px;
    font-family: "Cascadia Mono", "Consolas", monospace;
    font-size: 11px;
    font-weight: 700;
}}
#DockPrimaryButton:hover {{
    background-color: {ACCENT_ORANGE_HOVER};
    border-color: {ACCENT_ORANGE_HOVER};
}}
#DockPrimaryButton:disabled {{
    background-color: #363733;
    border-color: #363733;
    color: #84837c;
}}
#DockSecondaryButton {{
    background-color: transparent;
    color: {TEXT_ON_DARK};
    border: 1px solid rgba(244, 243, 237, 0.35);
    border-radius: 2px;
    padding: 6px 12px;
    font-family: "Cascadia Mono", "Consolas", monospace;
    font-size: 11px;
    font-weight: 600;
}}
#DockSecondaryButton:hover {{
    border-color: {ACCENT_PEACH};
    color: {ACCENT_PEACH};
}}
#DockSecondaryButton:disabled {{
    color: rgba(244, 243, 237, 0.28);
    border-color: rgba(244, 243, 237, 0.14);
}}

/* Buttons inside Settings / Subpages */
#PrimaryButton {{
    background-color: {BG_BLACK};
    color: {BG_SURFACE};
    border: 1px solid {BG_BLACK};
    border-radius: 3px;
    padding: 7px 16px;
    font-family: "Cascadia Mono", "Consolas", monospace;
    font-size: 11px;
    font-weight: 600;
}}
#PrimaryButton:hover {{
    background-color: {ACCENT_ORANGE};
    border-color: {ACCENT_ORANGE};
}}
#PrimaryButton:disabled {{
    background-color: {BG_SURFACE_ALT};
    border-color: {BORDER_SUBTLE};
    color: {TEXT_MUTED};
}}
#SecondaryButton {{
    background-color: {BG_SURFACE};
    color: {TEXT_PRIMARY};
    border: 1px solid {BORDER_INK};
    border-radius: 3px;
    padding: 6px 14px;
    font-family: "Cascadia Mono", "Consolas", monospace;
    font-size: 11px;
    font-weight: 600;
}}
#SecondaryButton:hover {{
    background-color: {ACCENT_PEACH};
}}
#SecondaryButton:disabled {{
    color: {TEXT_MUTED};
    border-color: {BORDER_SUBTLE};
}}
#DangerButton {{
    background-color: {BG_SURFACE};
    color: {ACCENT_RED};
    border: 1.5px solid {ACCENT_RED};
    border-radius: 3px;
    padding: 6px 14px;
    font-family: "Cascadia Mono", "Consolas", monospace;
    font-size: 11px;
    font-weight: 600;
}}
#DangerButton:hover {{
    background-color: {ACCENT_RED};
    color: {BG_SURFACE};
}}

/* Rivet-Style Catalog Tables & Bars (Peach Row Selection & Hover!) */
#AppsTable {{
    background-color: {BG_CANVAS};
    alternate-background-color: {BG_SURFACE};
    border: none;
    border-top: 2px solid {BORDER_INK};
    border-bottom: 1.5px solid {BORDER_INK};
    gridline-color: {BORDER_SUBTLE};
    color: {TEXT_PRIMARY};
    font-family: "Cascadia Mono", "Consolas", monospace;
    font-size: 12px;
    selection-background-color: {ACCENT_PEACH};
    selection-color: {TEXT_PRIMARY};
}}
#AppsTable::item {{
    border-bottom: 1px solid {BORDER_SUBTLE};
    padding: 4px 8px;
}}
#AppsTable::item:hover {{
    background-color: #FFD1AE;
    color: {TEXT_PRIMARY};
}}
#AppsTable::item:selected {{
    background-color: {ACCENT_PEACH};
    color: {TEXT_PRIMARY};
}}
#AppsTable QHeaderView::section {{
    background-color: {BG_CANVAS};
    color: {TEXT_SECONDARY};
    border: none;
    border-bottom: 2px solid {BORDER_INK};
    padding: 8px 10px;
    font-family: "Cascadia Mono", "Consolas", monospace;
    font-size: 10px;
    font-weight: 700;
    letter-spacing: 0.6px;
}}
QProgressBar#AppShareBar {{
    background-color: {BG_SURFACE_ALT};
    border: none;
    border-radius: 0px;
    max-height: 5px;
    min-height: 5px;
}}
QProgressBar#AppShareBar::chunk {{
    background-color: {ACCENT_ORANGE};
    border-radius: 0px;
}}
QStatusBar {{
    background-color: {BG_SURFACE_ALT};
    color: {TEXT_SECONDARY};
    border-top: 1px solid {BORDER_STRONG};
    font-family: "Cascadia Mono", "Consolas", monospace;
    font-size: 10px;
}}

/* Frameless Startup Splash Screen */
#SplashCard {{
    background-color: {BG_CANVAS};
    border: 1.5px solid {BORDER_INK};
    border-top: 5px solid {ACCENT_ORANGE};
    border-radius: 0px;
}}
#SplashTitle {{
    font-family: "Bahnschrift", "Segoe UI Variable Display", "Segoe UI", sans-serif;
    font-size: 25px;
    font-weight: 700;
    color: {TEXT_PRIMARY};
    letter-spacing: -0.6px;
}}
#SplashSubtitle {{
    font-family: "Cascadia Mono", "Consolas", monospace;
    font-size: 10px;
    font-weight: 600;
    color: {TEXT_MUTED};
    letter-spacing: 0.8px;
}}
#SplashVersionBadge {{
    background-color: {BG_BLACK};
    color: {TEXT_ON_DARK};
    padding: 3px 8px;
    font-family: "Cascadia Mono", "Consolas", monospace;
    font-size: 10px;
    font-weight: 700;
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
    color: {ACCENT_ORANGE};
}}
QProgressBar#SplashProgress {{
    background-color: {BG_SURFACE_ALT};
    border: 1px solid {BORDER_INK};
    border-radius: 0px;
    max-height: 7px;
    min-height: 7px;
}}
QProgressBar#SplashProgress::chunk {{
    background-color: {ACCENT_ORANGE};
}}
#SplashFooter {{
    font-family: "Cascadia Mono", "Consolas", monospace;
    font-size: 10px;
    color: {TEXT_MUTED};
}}
"""
