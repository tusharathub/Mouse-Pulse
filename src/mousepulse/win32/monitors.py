"""Win32 multi-monitor enumeration using EnumDisplayMonitors, GetMonitorInfoW, and EnumDisplaySettingsW."""

from __future__ import annotations

import ctypes
import ctypes.wintypes as wt
import logging
import sys

from mousepulse.core.models import MonitorInfo
from mousepulse.win32.dpi import set_thread_per_monitor_dpi_awareness

logger = logging.getLogger("mousepulse.win32.monitors")

MONITORINFOF_PRIMARY = 0x00000001
ENUM_CURRENT_SETTINGS = 0xFFFFFFFF
MDT_EFFECTIVE_DPI = 0


class MONITORINFOEXW(ctypes.Structure):
    """Win32 MONITORINFOEXW structure."""

    _fields_ = [
        ("cbSize", wt.DWORD),
        ("rcMonitor", wt.RECT),
        ("rcWork", wt.RECT),
        ("dwFlags", wt.DWORD),
        ("szDevice", wt.WCHAR * 32),
    ]


class DEVMODEW(ctypes.Structure):
    """Win32 DEVMODEW structure (display-relevant prefix and fields)."""

    _fields_ = [
        ("dmDeviceName", wt.WCHAR * 32),
        ("dmSpecVersion", wt.WORD),
        ("dmDriverVersion", wt.WORD),
        ("dmSize", wt.WORD),
        ("dmDriverExtra", wt.WORD),
        ("dmFields", wt.DWORD),
        ("dmPositionX", wt.LONG),
        ("dmPositionY", wt.LONG),
        ("dmDisplayOrientation", wt.DWORD),
        ("dmDisplayFixedOutput", wt.DWORD),
        ("dmColor", wt.SHORT),
        ("dmDuplex", wt.SHORT),
        ("dmYResolution", wt.SHORT),
        ("dmTTOption", wt.SHORT),
        ("dmCollate", wt.SHORT),
        ("dmFormName", wt.WCHAR * 32),
        ("dmLogPixels", wt.WORD),
        ("dmBitsPerPel", wt.DWORD),
        ("dmPelsWidth", wt.DWORD),
        ("dmPelsHeight", wt.DWORD),
        ("dmDisplayFlags", wt.DWORD),
        ("dmDisplayFrequency", wt.DWORD),
        ("dmICMMethod", wt.DWORD),
        ("dmICMIntent", wt.DWORD),
        ("dmMediaType", wt.DWORD),
        ("dmDitherType", wt.DWORD),
        ("dmReserved1", wt.DWORD),
        ("dmReserved2", wt.DWORD),
        ("dmPanningWidth", wt.DWORD),
        ("dmPanningHeight", wt.DWORD),
    ]


MONITORENUMPROC = ctypes.WINFUNCTYPE(
    wt.BOOL,
    wt.HMONITOR,
    wt.HDC,
    ctypes.POINTER(wt.RECT),
    wt.LPARAM,
)


class Win32MonitorProvider:
    """Enumerates connected Windows monitors in physical virtual-desktop pixel coordinates."""

    def get_monitors(self) -> list[MonitorInfo]:
        if sys.platform != "win32":
            return []

        set_thread_per_monitor_dpi_awareness()

        user32 = ctypes.WinDLL("user32", use_last_error=True)
        user32.EnumDisplayMonitors.argtypes = [wt.HDC, ctypes.POINTER(wt.RECT), MONITORENUMPROC, wt.LPARAM]
        user32.EnumDisplayMonitors.restype = wt.BOOL
        user32.GetMonitorInfoW.argtypes = [wt.HMONITOR, ctypes.POINTER(MONITORINFOEXW)]
        user32.GetMonitorInfoW.restype = wt.BOOL
        user32.EnumDisplaySettingsW.argtypes = [wt.LPCWSTR, wt.DWORD, ctypes.POINTER(DEVMODEW)]
        user32.EnumDisplaySettingsW.restype = wt.BOOL

        shcore = None
        try:
            shcore = ctypes.WinDLL("shcore", use_last_error=True)
            shcore.GetDpiForMonitor.argtypes = [
                wt.HMONITOR,
                ctypes.c_int,
                ctypes.POINTER(wt.UINT),
                ctypes.POINTER(wt.UINT),
            ]
            shcore.GetDpiForMonitor.restype = ctypes.HRESULT
        except OSError:
            shcore = None

        results: list[MonitorInfo] = []

        def callback(hmon: int, _hdc: int, _lprect: object, _lparam: int) -> bool:
            mi = MONITORINFOEXW()
            mi.cbSize = ctypes.sizeof(MONITORINFOEXW)
            if not user32.GetMonitorInfoW(hmon, ctypes.byref(mi)):
                return True

            device_name = str(mi.szDevice).strip() or f"MONITOR-{len(results) + 1}"
            pos_x = int(mi.rcMonitor.left)
            pos_y = int(mi.rcMonitor.top)
            width = int(mi.rcMonitor.right - mi.rcMonitor.left)
            height = int(mi.rcMonitor.bottom - mi.rcMonitor.top)

            dm = DEVMODEW()
            dm.dmSize = ctypes.sizeof(DEVMODEW)
            if user32.EnumDisplaySettingsW(device_name, ENUM_CURRENT_SETTINGS, ctypes.byref(dm)):
                if width <= 0 or height <= 0:
                    width = int(dm.dmPelsWidth)
                    height = int(dm.dmPelsHeight)
                    pos_x = int(dm.dmPositionX)
                    pos_y = int(dm.dmPositionY)

            scale_percent: int | None = None
            if shcore is not None:
                dpi_x = wt.UINT()
                dpi_y = wt.UINT()
                if shcore.GetDpiForMonitor(hmon, MDT_EFFECTIVE_DPI, ctypes.byref(dpi_x), ctypes.byref(dpi_y)) == 0:
                    if dpi_x.value > 0:
                        scale_percent = int(round(dpi_x.value * 100 / 96.0))

            results.append(
                MonitorInfo(
                    identifier=device_name,
                    resolution_width=width,
                    resolution_height=height,
                    monitor_position_x=pos_x,
                    monitor_position_y=pos_y,
                    primary_monitor=bool(mi.dwFlags & MONITORINFOF_PRIMARY),
                    scale_percent=scale_percent,
                )
            )
            return True

        enum_proc = MONITORENUMPROC(callback)
        if not user32.EnumDisplayMonitors(None, None, enum_proc, 0):
            err = ctypes.get_last_error()
            logger.warning("EnumDisplayMonitors failed (err=%s)", err)

        results.sort(key=lambda m: (not m.primary_monitor, m.monitor_position_x, m.monitor_position_y, m.identifier))
        return results
