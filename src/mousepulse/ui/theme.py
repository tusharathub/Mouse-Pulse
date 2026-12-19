"""Editorial-brutalist Warm Ivory, Charcoal, Moss, and Terracotta design system for MousePulse."""

from __future__ import annotations

from pathlib import Path

import pyqtgraph as pg

_ASSETS_DIR = Path(__file__).resolve().parent / "assets"
_CHEVRON_DOWN = (_ASSETS_DIR / "chevron-down.png").as_posix()
_CHEVRON_UP = (_ASSETS_DIR / "chevron-up.png").as_posix()
_CHECK_ICON = (_ASSETS_DIR / "check.png").as_posix()

# Core editorial palette (aligned with the MousePulse website)
BG_CANVAS = "#E9E4D8"        # Warm Ivory paper ground
BG_SURFACE = "#F3EFE6"       # Crisp archival panel ivory
BG_SURFACE_ALT = "#DFD9C9"   # Recessed warm ivory for tracks / inputs / table alt rows
BG_ELEVATED = "#DFD9C9"
BG_CHARCOAL = "#25251F"      # Broadsheet charcoal ink & studio sidebar
BG_CHARCOAL_HOVER = "#35352D"

BORDER_INK = "#25251F"
BORDER_SUBTLE = "#CFC9B9"
BORDER_STRONG = "#A4A18A"    # Muted Olive rule

TEXT_PRIMARY = "#25251F"     # High-contrast charcoal
TEXT_SECONDARY = "#595848"   # Deep olive-charcoal for readable sub-labels
TEXT_MUTED = "#77765D"       # Moss Green for metadata & quiet captions
TEXT_ON_DARK = "#E9E4D8"     # Warm Ivory on charcoal surfaces
TEXT_ON_DARK_MUTED = "#A4A18A"

ACCENT_TERRACOTTA = "#B95538"        # Primary terracotta accent
ACCENT_TERRACOTTA_SOFT = "#B66B4D"   # Warm terracotta highlight
ACCENT_TERRACOTTA_HOVER = "#9E462C"
ACCENT_MOSS = "#77765D"              # Moss Green secondary series
ACCENT_OLIVE = "#A4A18A"
ACCENT_SUCCESS = "#4F6F52"
ACCENT_AMBER = "#B66B4D"
ACCENT_RED = "#9B3626"

# Semantic aliases kept for internal callers
ACCENT_MINT = ACCENT_TERRACOTTA
ACCENT_MINT_HOVER = ACCENT_TERRACOTTA_HOVER
ACCENT_TEAL = ACCENT_MOSS


def style_plot_widget(plot: pg.PlotWidget, y_label: str) -> None:
    """Apply Warm Ivory archival styling to a PyQtGraph PlotWidget."""
    plot.setBackground(BG_SURFACE)
    plot.showGrid(x=False, y=True, alpha=0.20)
    plot.setMenuEnabled(False)
    plot.setMouseEnabled(x=False, y=False)
    plot.getPlotItem().hideButtons()
    plot.getPlotItem().setContentsMargins(8, 8, 12, 8)
    plot.setLabel("left", y_label, color=TEXT_SECONDARY)
    for axis_name in ("left", "bottom"):
        axis = plot.getAxis(axis_name)
        axis.setPen(pg.mkPen(BORDER_INK, width=1))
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
    background-color: {BG_CHARCOAL};
    color: {TEXT_ON_DARK};
    border: 1px solid {ACCENT_TERRACOTTA};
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
    background: {BG_CHARCOAL};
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
    border-color: {ACCENT_TERRACOTTA};
}}
QCheckBox::indicator:checked {{
    background-color: {ACCENT_TERRACOTTA};
    border-color: {ACCENT_TERRACOTTA};
    image: url({_CHECK_ICON});
}}
QComboBox, QDateEdit, QSpinBox {{
    background-color: {BG_SURFACE};
    color: {TEXT_PRIMARY};
    border: 1px solid {BORDER_INK};
    border-radius: 2px;
    padding: 5px 30px 5px 10px;
    min-height: 26px;
    font-size: 12px;
    font-weight: 500;
}}
QDateEdit {{
    min-width: 118px;
}}
QComboBox:hover, QDateEdit:hover, QSpinBox:hover {{
    border-color: {ACCENT_TERRACOTTA};
}}
QComboBox:focus, QDateEdit:focus, QSpinBox:focus {{
    border: 1.5px solid {ACCENT_TERRACOTTA};
}}
QComboBox::drop-down, QDateEdit::drop-down {{
    subcontrol-origin: padding;
    subcontrol-position: top right;
    width: 26px;
    border-left: 1px solid {BORDER_INK};
    background-color: {BG_SURFACE_ALT};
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
    selection-background-color: {BG_CHARCOAL};
    selection-color: {BG_SURFACE};
    outline: none;
    padding: 3px;
}}
QComboBox QAbstractItemView::item {{
    min-height: 26px;
    padding: 4px 10px;
    color: {TEXT_PRIMARY};
}}
QComboBox QAbstractItemView::item:selected {{
    background-color: {BG_CHARCOAL};
    color: {BG_SURFACE};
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
    background-color: {BORDER_STRONG};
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
    selection-background-color: {ACCENT_TERRACOTTA};
    selection-color: {BG_SURFACE};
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
    border-radius: 2px;
    padding: 6px 16px;
    min-width: 78px;
    font-family: "Cascadia Mono", "Consolas", monospace;
    font-size: 11px;
    font-weight: 600;
}}
QMessageBox QPushButton:hover {{
    background-color: {BG_SURFACE_ALT};
}}
QMessageBox QPushButton:default {{
    background-color: {BG_CHARCOAL};
    border-color: {BG_CHARCOAL};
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
    background-color: {BG_CHARCOAL};
    color: {BG_SURFACE};
}}

/* Left Charcoal Broadsheet Sidebar */
#StudioSidebar {{
    background-color: {BG_CHARCOAL};
    border-right: 1.5px solid {BORDER_INK};
}}
#SidebarMonogram {{
    background-color: {ACCENT_TERRACOTTA};
    color: {BG_SURFACE};
    border-radius: 15px;
    font-family: "Cascadia Mono", "Consolas", monospace;
    font-size: 11px;
    font-weight: 700;
}}
#SidebarBrandTitle {{
    font-family: "Georgia", "Times New Roman", serif;
    font-size: 17px;
    font-weight: 700;
    color: {TEXT_ON_DARK};
    letter-spacing: 0.4px;
}}
#SidebarBrandSub {{
    font-family: "Cascadia Mono", "Consolas", monospace;
    font-size: 9px;
    color: {TEXT_ON_DARK_MUTED};
    letter-spacing: 1px;
}}
#SidebarRule {{
    background-color: rgba(233, 228, 216, 0.18);
    max-height: 1px;
    min-height: 1px;
}}
#TopNavBar {{
    background-color: transparent;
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
    padding: 10px 12px;
    border-left: 3px solid transparent;
    margin-bottom: 2px;
}}
#TopNavList::item:selected {{
    color: {BG_SURFACE};
    background-color: {BG_CHARCOAL_HOVER};
    font-weight: 600;
    border-left: 3px solid {ACCENT_TERRACOTTA};
}}
#TopNavList::item:hover:!selected {{
    color: {TEXT_ON_DARK};
    background-color: rgba(233, 228, 216, 0.06);
}}
#SidebarLedgerBox {{
    background-color: rgba(233, 228, 216, 0.05);
    border: 1px solid rgba(233, 228, 216, 0.18);
}}
#DockStateText {{
    font-family: "Cascadia Mono", "Consolas", monospace;
    font-size: 11px;
    font-weight: 700;
    color: {ACCENT_TERRACOTTA_SOFT};
}}
#DockTelemetryText {{
    font-family: "Cascadia Mono", "Consolas", monospace;
    font-size: 11px;
    color: {TEXT_ON_DARK};
}}
#DockPrimaryButton {{
    background-color: {ACCENT_TERRACOTTA};
    color: {BG_SURFACE};
    border: 1px solid {ACCENT_TERRACOTTA};
    border-radius: 2px;
    padding: 8px 12px;
    font-family: "Cascadia Mono", "Consolas", monospace;
    font-size: 11px;
    font-weight: 600;
}}
#DockPrimaryButton:hover {{
    background-color: {ACCENT_TERRACOTTA_HOVER};
    border-color: {ACCENT_TERRACOTTA_HOVER};
}}
#DockPrimaryButton:disabled {{
    background-color: #3d3c34;
    border-color: #3d3c34;
    color: #848171;
}}
#DockSecondaryButton {{
    background-color: transparent;
    color: {TEXT_ON_DARK};
    border: 1px solid rgba(233, 228, 216, 0.35);
    border-radius: 2px;
    padding: 7px 10px;
    font-family: "Cascadia Mono", "Consolas", monospace;
    font-size: 11px;
    font-weight: 600;
}}
#DockSecondaryButton:hover {{
    border-color: {TEXT_ON_DARK};
    background-color: rgba(233, 228, 216, 0.08);
}}
#DockSecondaryButton:disabled {{
    color: rgba(233, 228, 216, 0.30);
    border-color: rgba(233, 228, 216, 0.14);
}}

/* Right Warm Ivory Workspace Masthead */
#PrivacyMonoTag {{
    font-family: "Cascadia Mono", "Consolas", monospace;
    font-size: 10px;
    color: {TEXT_MUTED};
    letter-spacing: 0.7px;
}}
#PageTitle {{
    font-family: "Georgia", "Times New Roman", serif;
    font-size: 30px;
    font-weight: 700;
    color: {TEXT_PRIMARY};
    letter-spacing: -0.5px;
}}
#PageSubtitle {{
    font-family: "Cascadia Mono", "Consolas", monospace;
    font-size: 11px;
    color: {TEXT_SECONDARY};
}}
#CrosshairGlyph {{
    font-family: "Cascadia Mono", "Consolas", monospace;
    font-size: 13px;
    font-weight: 600;
    color: {ACCENT_TERRACOTTA};
}}
#HairlineRule {{
    border: none;
    background-color: {BORDER_INK};
    max-height: 1px;
    min-height: 1px;
}}
#SectionTitle {{
    font-family: "Georgia", "Times New Roman", serif;
    font-size: 15px;
    font-weight: 700;
    color: {TEXT_PRIMARY};
}}

/* Archival Surfaces & Ruled KPI Cells */
#SurfaceCard {{
    background-color: {BG_SURFACE};
    border: 1px solid {BORDER_STRONG};
    border-top: 2px solid {BORDER_INK};
    border-radius: 0px;
}}
#KpiCard {{
    background-color: {BG_SURFACE};
    border: 1px solid {BORDER_STRONG};
    border-top: 2px solid {BORDER_INK};
    border-radius: 0px;
}}
#KpiCard[accent="mint"] {{
    border-top: 3px solid {ACCENT_TERRACOTTA};
}}
#KpiTitle {{
    font-family: "Cascadia Mono", "Consolas", monospace;
    font-size: 10px;
    font-weight: 600;
    color: {TEXT_MUTED};
    letter-spacing: 0.8px;
}}
#KpiPlus {{
    font-family: "Cascadia Mono", "Consolas", monospace;
    font-size: 12px;
    color: {BORDER_STRONG};
}}
#KpiValue {{
    font-family: "Cascadia Mono", "Consolas", monospace;
    font-size: 22px;
    font-weight: 700;
    color: {TEXT_PRIMARY};
}}
#KpiCard[accent="mint"] #KpiValue {{
    color: {ACCENT_TERRACOTTA};
}}
#KpiSubtitle {{
    font-size: 12px;
    color: {TEXT_SECONDARY};
}}
#SystemStrip {{
    background-color: {BG_SURFACE_ALT};
    border: 1px solid {BORDER_STRONG};
    border-left: 3px solid {ACCENT_TERRACOTTA};
}}
#SystemStripText {{
    font-family: "Cascadia Mono", "Consolas", monospace;
    font-size: 10px;
    color: {TEXT_SECONDARY};
}}

/* Buttons inside Settings / Subpages */
#PrimaryButton {{
    background-color: {BG_CHARCOAL};
    color: {BG_SURFACE};
    border: 1px solid {BG_CHARCOAL};
    border-radius: 2px;
    padding: 7px 16px;
    font-family: "Cascadia Mono", "Consolas", monospace;
    font-size: 11px;
    font-weight: 600;
}}
#PrimaryButton:hover {{
    background-color: {ACCENT_TERRACOTTA};
    border-color: {ACCENT_TERRACOTTA};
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
    border-radius: 2px;
    padding: 6px 14px;
    font-family: "Cascadia Mono", "Consolas", monospace;
    font-size: 11px;
    font-weight: 600;
}}
#SecondaryButton:hover {{
    background-color: {BG_CHARCOAL};
    color: {BG_SURFACE};
}}
#SecondaryButton:disabled {{
    color: {TEXT_MUTED};
    border-color: {BORDER_SUBTLE};
}}
#DangerButton {{
    background-color: {BG_SURFACE};
    color: {ACCENT_RED};
    border: 1.5px solid {ACCENT_RED};
    border-radius: 2px;
    padding: 6px 14px;
    font-family: "Cascadia Mono", "Consolas", monospace;
    font-size: 11px;
    font-weight: 600;
}}
#DangerButton:hover {{
    background-color: {ACCENT_RED};
    color: {BG_SURFACE};
}}

/* Tables & Progress Bars */
#AppsTable {{
    background-color: {BG_SURFACE};
    alternate-background-color: #EDE8DC;
    border: 1px solid {BORDER_INK};
    border-radius: 0px;
    gridline-color: {BORDER_SUBTLE};
    color: {TEXT_PRIMARY};
    font-size: 13px;
    selection-background-color: rgba(185, 85, 56, 0.16);
    selection-color: {TEXT_PRIMARY};
}}
#AppsTable QHeaderView::section {{
    background-color: {BG_CHARCOAL};
    color: {TEXT_ON_DARK};
    border: none;
    border-right: 1px solid rgba(233, 228, 216, 0.16);
    padding: 8px 10px;
    font-family: "Cascadia Mono", "Consolas", monospace;
    font-size: 10px;
    font-weight: 600;
    letter-spacing: 0.5px;
}}
QProgressBar#AppShareBar {{
    background-color: {BG_SURFACE_ALT};
    border: none;
    border-radius: 0px;
    max-height: 5px;
    min-height: 5px;
}}
QProgressBar#AppShareBar::chunk {{
    background-color: {ACCENT_TERRACOTTA};
    border-radius: 0px;
}}
QStatusBar {{
    background-color: {BG_SURFACE_ALT};
    color: {TEXT_SECONDARY};
    border-top: 1px solid {BORDER_INK};
    font-family: "Cascadia Mono", "Consolas", monospace;
    font-size: 10px;
}}

/* Frameless Startup Splash Screen */
#SplashCard {{
    background-color: {BG_CANVAS};
    border: 1.5px solid {BORDER_INK};
    border-top: 4px solid {ACCENT_TERRACOTTA};
    border-radius: 0px;
}}
#SplashTitle {{
    font-family: "Georgia", "Times New Roman", serif;
    font-size: 24px;
    font-weight: 700;
    color: {TEXT_PRIMARY};
    letter-spacing: -0.4px;
}}
#SplashSubtitle {{
    font-family: "Cascadia Mono", "Consolas", monospace;
    font-size: 10px;
    font-weight: 600;
    color: {TEXT_MUTED};
    letter-spacing: 0.9px;
}}
#SplashVersionBadge {{
    background-color: {BG_CHARCOAL};
    color: {TEXT_ON_DARK};
    border: 1px solid {BG_CHARCOAL};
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
    color: {ACCENT_TERRACOTTA};
}}
QProgressBar#SplashProgress {{
    background-color: {BG_SURFACE_ALT};
    border: 1px solid {BORDER_STRONG};
    border-radius: 0px;
    max-height: 7px;
    min-height: 7px;
}}
QProgressBar#SplashProgress::chunk {{
    background-color: {ACCENT_TERRACOTTA};
}}
#SplashFooter {{
    font-family: "Cascadia Mono", "Consolas", monospace;
    font-size: 10px;
    color: {TEXT_MUTED};
}}
"""
