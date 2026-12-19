"""Hidden top-level Win32 window listening for display, power, and session broadcasts."""

from __future__ import annotations

import ctypes
import ctypes.wintypes as wt
import logging
import sys
import threading
from collections.abc import Callable

from mousepulse.win32.dpi import set_thread_per_monitor_dpi_awareness

logger = logging.getLogger("mousepulse.win32.power_events")

WM_CLOSE = 0x0010
WM_DESTROY = 0x0002
WM_ENDSESSION = 0x0016
WM_DISPLAYCHANGE = 0x007E
WM_POWERBROADCAST = 0x0218
WM_WTSSESSION_CHANGE = 0x02B1
WM_DPICHANGED = 0x02E0

PBT_APMSUSPEND = 0x0004
PBT_APMRESUMESUSPEND = 0x0007
PBT_APMRESUMEAUTOMATIC = 0x0012

WTS_SESSION_LOCK = 0x7
WTS_SESSION_UNLOCK = 0x8
NOTIFY_FOR_THIS_SESSION = 0

WS_OVERLAPPED = 0x00000000

LRESULT = ctypes.c_ssize_t
WNDPROC = ctypes.WINFUNCTYPE(LRESULT, wt.HWND, wt.UINT, wt.WPARAM, wt.LPARAM)


class WNDCLASSEXW(ctypes.Structure):
    """Win32 WNDCLASSEXW window class descriptor."""

    _fields_ = [
        ("cbSize", wt.UINT),
        ("style", wt.UINT),
        ("lpfnWndProc", WNDPROC),
        ("cbClsExtra", ctypes.c_int),
        ("cbWndExtra", ctypes.c_int),
        ("hInstance", wt.HINSTANCE),
        ("hIcon", wt.HICON),
        ("hCursor", wt.HANDLE),
        ("hbrBackground", wt.HBRUSH),
        ("lpszMenuName", wt.LPCWSTR),
        ("lpszClassName", wt.LPCWSTR),
        ("hIconSm", wt.HICON),
    ]


class Win32SystemEventMonitor:
    """Listens for Windows display, power, and session notifications on a hidden top-level window.

    Uses a hidden overlapped window (not ``HWND_MESSAGE``) because Windows only delivers
    system broadcast messages such as ``WM_DISPLAYCHANGE`` and ``WM_POWERBROADCAST`` to
    top-level windows.
    """

    def __init__(
        self,
        *,
        on_display_change: Callable[[], None] | None = None,
        on_power_suspend: Callable[[], None] | None = None,
        on_power_resume: Callable[[], None] | None = None,
        on_session_lock: Callable[[], None] | None = None,
        on_session_unlock: Callable[[], None] | None = None,
        on_system_shutdown: Callable[[], None] | None = None,
    ) -> None:
        self._on_display_change = on_display_change
        self._on_power_suspend = on_power_suspend
        self._on_power_resume = on_power_resume
        self._on_session_lock = on_session_lock
        self._on_session_unlock = on_session_unlock
        self._on_system_shutdown = on_system_shutdown

        self._lock = threading.Lock()
        self._thread: threading.Thread | None = None
        self._hwnd: wt.HWND | None = None
        self._wndproc_ref: object | None = None
        self._running = False
        self._ready_event = threading.Event()
        self._start_error: Exception | None = None

    def start(self) -> None:
        """Start the hidden message window thread."""
        if sys.platform != "win32":
            return

        with self._lock:
            if self._running and self._thread is not None and self._thread.is_alive():
                return
            self._ready_event.clear()
            self._start_error = None
            self._running = True
            self._thread = threading.Thread(
                target=self._run_loop,
                name="MousePulse-SystemEvents",
                daemon=True,
            )
            self._thread.start()

        if not self._ready_event.wait(timeout=3.0):
            self.stop()
            raise TimeoutError("Timed out waiting for Win32 system event window initialization.")

        if self._start_error is not None:
            err = self._start_error
            self.stop()
            raise err

    def stop(self) -> None:
        """Close the hidden window and join its message loop thread."""
        with self._lock:
            thread = self._thread
            hwnd = self._hwnd
            self._running = False

        if thread is None:
            return

        if sys.platform == "win32" and hwnd:
            try:
                user32 = ctypes.WinDLL("user32", use_last_error=True)
                user32.PostMessageW.argtypes = [wt.HWND, wt.UINT, wt.WPARAM, wt.LPARAM]
                user32.PostMessageW.restype = wt.BOOL
                user32.PostMessageW(hwnd, WM_CLOSE, 0, 0)
            except OSError as exc:
                logger.debug("PostMessageW(WM_CLOSE) failed: %s", exc)

        thread.join(timeout=2.0)
        with self._lock:
            self._thread = None
            self._hwnd = None
            self._wndproc_ref = None

    def is_running(self) -> bool:
        """Return True when the event window is active."""
        with self._lock:
            return (
                self._running
                and self._hwnd is not None
                and self._thread is not None
                and self._thread.is_alive()
            )

    def _safe_invoke(self, callback: Callable[[], None] | None, event_name: str) -> None:
        if callback is None:
            return
        try:
            callback()
        except Exception:
            logger.exception("Error handling system event %s", event_name)

    def _run_loop(self) -> None:
        user32 = ctypes.WinDLL("user32", use_last_error=True)
        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)

        user32.DefWindowProcW.argtypes = [wt.HWND, wt.UINT, wt.WPARAM, wt.LPARAM]
        user32.DefWindowProcW.restype = LRESULT
        user32.RegisterClassExW.argtypes = [ctypes.POINTER(WNDCLASSEXW)]
        user32.RegisterClassExW.restype = wt.ATOM
        user32.UnregisterClassW.argtypes = [wt.LPCWSTR, wt.HINSTANCE]
        user32.UnregisterClassW.restype = wt.BOOL
        user32.CreateWindowExW.argtypes = [
            wt.DWORD,
            wt.LPCWSTR,
            wt.LPCWSTR,
            wt.DWORD,
            ctypes.c_int,
            ctypes.c_int,
            ctypes.c_int,
            ctypes.c_int,
            wt.HWND,
            wt.HMENU,
            wt.HINSTANCE,
            wt.LPVOID,
        ]
        user32.CreateWindowExW.restype = wt.HWND
        user32.DestroyWindow.argtypes = [wt.HWND]
        user32.DestroyWindow.restype = wt.BOOL
        user32.GetMessageW.argtypes = [ctypes.POINTER(wt.MSG), wt.HWND, wt.UINT, wt.UINT]
        user32.GetMessageW.restype = wt.BOOL
        user32.TranslateMessage.argtypes = [ctypes.POINTER(wt.MSG)]
        user32.TranslateMessage.restype = wt.BOOL
        user32.DispatchMessageW.argtypes = [ctypes.POINTER(wt.MSG)]
        user32.DispatchMessageW.restype = LRESULT
        user32.PostQuitMessage.argtypes = [ctypes.c_int]
        user32.PostQuitMessage.restype = None
        kernel32.GetModuleHandleW.argtypes = [wt.LPCWSTR]
        kernel32.GetModuleHandleW.restype = wt.HMODULE

        set_thread_per_monitor_dpi_awareness()
        hinstance = kernel32.GetModuleHandleW(None)
        class_name = f"MousePulseSystemEventWindow_{id(self)}"

        def wndproc(hwnd: int, msg: int, wparam: int, lparam: int) -> int:
            if msg == WM_DISPLAYCHANGE:
                self._safe_invoke(self._on_display_change, "WM_DISPLAYCHANGE")
            elif msg == WM_DPICHANGED:
                self._safe_invoke(self._on_display_change, "WM_DPICHANGED")
            elif msg == WM_POWERBROADCAST:
                wp = int(wparam)
                if wp == PBT_APMSUSPEND:
                    self._safe_invoke(self._on_power_suspend, "PBT_APMSUSPEND")
                elif wp in (PBT_APMRESUMESUSPEND, PBT_APMRESUMEAUTOMATIC):
                    self._safe_invoke(self._on_power_resume, "PBT_APMRESUME")
            elif msg == WM_WTSSESSION_CHANGE:
                wp = int(wparam)
                if wp == WTS_SESSION_LOCK:
                    self._safe_invoke(self._on_session_lock, "WTS_SESSION_LOCK")
                elif wp == WTS_SESSION_UNLOCK:
                    self._safe_invoke(self._on_session_unlock, "WTS_SESSION_UNLOCK")
            elif msg == WM_ENDSESSION and wparam:
                self._safe_invoke(self._on_system_shutdown, "WM_ENDSESSION")
            elif msg == WM_CLOSE:
                user32.DestroyWindow(hwnd)
                return 0
            elif msg == WM_DESTROY:
                user32.PostQuitMessage(0)
                return 0
            return user32.DefWindowProcW(hwnd, msg, wparam, lparam)

        wndproc_ref = WNDPROC(wndproc)
        self._wndproc_ref = wndproc_ref

        wc = WNDCLASSEXW()
        wc.cbSize = ctypes.sizeof(WNDCLASSEXW)
        wc.lpfnWndProc = wndproc_ref
        wc.hInstance = hinstance
        wc.lpszClassName = class_name

        atom = user32.RegisterClassExW(ctypes.byref(wc))
        if not atom:
            err = ctypes.get_last_error()
            self._start_error = OSError(err, f"RegisterClassExW failed (err={err})")
            self._running = False
            self._ready_event.set()
            return

        hwnd = user32.CreateWindowExW(
            0,
            class_name,
            "MousePulseSystemEventWindow",
            WS_OVERLAPPED,
            0,
            0,
            0,
            0,
            None,
            None,
            hinstance,
            None,
        )
        if not hwnd:
            err = ctypes.get_last_error()
            user32.UnregisterClassW(class_name, hinstance)
            self._start_error = OSError(err, f"CreateWindowExW failed (err={err})")
            self._running = False
            self._ready_event.set()
            return

        wts_registered = False
        try:
            wtsapi32 = ctypes.WinDLL("wtsapi32", use_last_error=True)
            wtsapi32.WTSRegisterSessionNotification.argtypes = [wt.HWND, wt.DWORD]
            wtsapi32.WTSRegisterSessionNotification.restype = wt.BOOL
            wts_registered = bool(wtsapi32.WTSRegisterSessionNotification(hwnd, NOTIFY_FOR_THIS_SESSION))
        except OSError as exc:
            logger.debug("WTSRegisterSessionNotification unavailable: %s", exc)

        self._hwnd = hwnd
        self._ready_event.set()
        logger.info("Win32 system event monitor started (hwnd=%s, wts=%s)", hwnd, wts_registered)

        msg = wt.MSG()
        try:
            while self._running:
                ret = user32.GetMessageW(ctypes.byref(msg), None, 0, 0)
                if ret <= 0:
                    break
                user32.TranslateMessage(ctypes.byref(msg))
                user32.DispatchMessageW(ctypes.byref(msg))
        finally:
            if wts_registered:
                try:
                    wtsapi32.WTSUnRegisterSessionNotification.argtypes = [wt.HWND]
                    wtsapi32.WTSUnRegisterSessionNotification.restype = wt.BOOL
                    wtsapi32.WTSUnRegisterSessionNotification(hwnd)
                except OSError:
                    pass
            user32.UnregisterClassW(class_name, hinstance)
            self._hwnd = None
            self._wndproc_ref = None
            self._running = False
            logger.info("Win32 system event monitor stopped")
