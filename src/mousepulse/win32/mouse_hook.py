"""System-wide Windows low-level mouse hook (WH_MOUSE_LL) backend."""

from __future__ import annotations

import ctypes
import ctypes.wintypes as wt
import logging
import sys
import threading
import time
from queue import SimpleQueue

from mousepulse.core.models import MouseEventType, RawMouseEvent
from mousepulse.win32.dpi import set_thread_per_monitor_dpi_awareness

logger = logging.getLogger("mousepulse.win32.mouse_hook")

WH_MOUSE_LL = 14
WM_QUIT = 0x0012

WM_MOUSEMOVE = 0x0200
WM_LBUTTONDOWN = 0x0201
WM_RBUTTONDOWN = 0x0204
WM_MBUTTONDOWN = 0x0207
WM_MOUSEWHEEL = 0x020A
WM_MOUSEHWHEEL = 0x020E

LLMHF_INJECTED = 0x00000001
LLMHF_LOWER_IL_INJECTED = 0x00000002

_EVENT_MAP: dict[int, MouseEventType] = {
    WM_MOUSEMOVE: MouseEventType.MOVE,
    WM_LBUTTONDOWN: MouseEventType.LEFT_DOWN,
    WM_RBUTTONDOWN: MouseEventType.RIGHT_DOWN,
    WM_MBUTTONDOWN: MouseEventType.MIDDLE_DOWN,
    WM_MOUSEWHEEL: MouseEventType.WHEEL_V,
    WM_MOUSEHWHEEL: MouseEventType.WHEEL_H,
}


class MSLLHOOKSTRUCT(ctypes.Structure):
    """Win32 MSLLHOOKSTRUCT layout for WH_MOUSE_LL notifications."""

    _fields_ = [
        ("pt", wt.POINT),
        ("mouseData", wt.DWORD),
        ("flags", wt.DWORD),
        ("time", wt.DWORD),
        ("dwExtraInfo", ctypes.c_size_t),
    ]


LRESULT = ctypes.c_ssize_t
HOOKPROC = ctypes.WINFUNCTYPE(LRESULT, ctypes.c_int, wt.WPARAM, wt.LPARAM)


class LowLevelMouseHookBackend:
    """Captures global mouse moves, clicks, and scrolls via WH_MOUSE_LL on an isolated thread.

    The Win32 hook callback performs zero I/O and zero blocking locks: it pushes an
    immutable ``RawMouseEvent`` onto a C-backed ``SimpleQueue`` and immediately returns
    ``CallNextHookEx``.
    """

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._thread: threading.Thread | None = None
        self._thread_id: int = 0
        self._hook_handle: wt.HHOOK | None = None
        self._hook_proc: object | None = None
        self._running = False
        self._ready_event = threading.Event()
        self._start_error: Exception | None = None

    def start(self, event_queue: SimpleQueue[RawMouseEvent]) -> None:
        """Install the WH_MOUSE_LL hook on a dedicated Win32 message-pump thread."""
        if sys.platform != "win32":
            raise RuntimeError("LowLevelMouseHookBackend requires Windows.")

        with self._lock:
            if self._running and self._thread is not None and self._thread.is_alive():
                return
            self._ready_event.clear()
            self._start_error = None
            self._running = True
            self._thread = threading.Thread(
                target=self._run_loop,
                args=(event_queue,),
                name="MousePulse-MouseHook",
                daemon=True,
            )
            self._thread.start()

        if not self._ready_event.wait(timeout=3.0):
            self.stop()
            raise TimeoutError("Timed out waiting for WH_MOUSE_LL hook initialization.")

        if self._start_error is not None:
            err = self._start_error
            self.stop()
            raise err

    def stop(self) -> None:
        """Unhook WH_MOUSE_LL and terminate the dedicated message-pump thread."""
        with self._lock:
            thread = self._thread
            thread_id = self._thread_id
            self._running = False

        if thread is None:
            return

        if sys.platform == "win32" and thread_id:
            try:
                user32 = ctypes.WinDLL("user32", use_last_error=True)
                user32.PostThreadMessageW.argtypes = [wt.DWORD, wt.UINT, wt.WPARAM, wt.LPARAM]
                user32.PostThreadMessageW.restype = wt.BOOL
                user32.PostThreadMessageW(thread_id, WM_QUIT, 0, 0)
            except OSError as exc:
                logger.debug("PostThreadMessageW failed during hook stop: %s", exc)

        thread.join(timeout=2.0)
        with self._lock:
            self._thread = None
            self._thread_id = 0
            self._hook_handle = None
            self._hook_proc = None

    def is_healthy(self) -> bool:
        """Return True if the hook thread is alive and the hook handle is registered."""
        with self._lock:
            return (
                self._running
                and self._hook_handle is not None
                and self._thread is not None
                and self._thread.is_alive()
            )

    def _run_loop(self, event_queue: SimpleQueue[RawMouseEvent]) -> None:
        user32 = ctypes.WinDLL("user32", use_last_error=True)
        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)

        user32.SetWindowsHookExW.argtypes = [ctypes.c_int, HOOKPROC, wt.HINSTANCE, wt.DWORD]
        user32.SetWindowsHookExW.restype = wt.HHOOK
        user32.UnhookWindowsHookEx.argtypes = [wt.HHOOK]
        user32.UnhookWindowsHookEx.restype = wt.BOOL
        user32.CallNextHookEx.argtypes = [wt.HHOOK, ctypes.c_int, wt.WPARAM, wt.LPARAM]
        user32.CallNextHookEx.restype = LRESULT
        user32.GetMessageW.argtypes = [ctypes.POINTER(wt.MSG), wt.HWND, wt.UINT, wt.UINT]
        user32.GetMessageW.restype = wt.BOOL
        user32.TranslateMessage.argtypes = [ctypes.POINTER(wt.MSG)]
        user32.TranslateMessage.restype = wt.BOOL
        user32.DispatchMessageW.argtypes = [ctypes.POINTER(wt.MSG)]
        user32.DispatchMessageW.restype = LRESULT
        kernel32.GetCurrentThreadId.restype = wt.DWORD

        set_thread_per_monitor_dpi_awareness()
        self._thread_id = int(kernel32.GetCurrentThreadId())

        def hook_callback(n_code: int, w_param: int, l_param: int) -> int:
            if n_code >= 0:
                event_type = _EVENT_MAP.get(int(w_param))
                if event_type is not None:
                    info = ctypes.cast(l_param, ctypes.POINTER(MSLLHOOKSTRUCT)).contents
                    wheel_delta = 0
                    if event_type in (MouseEventType.WHEEL_V, MouseEventType.WHEEL_H):
                        wheel_delta = ctypes.c_short((info.mouseData >> 16) & 0xFFFF).value
                    injected = bool(info.flags & (LLMHF_INJECTED | LLMHF_LOWER_IL_INJECTED))
                    event_queue.put_nowait(
                        RawMouseEvent(
                            timestamp_ms=int(time.time() * 1000),
                            event_type=event_type,
                            x=int(info.pt.x),
                            y=int(info.pt.y),
                            wheel_delta=wheel_delta,
                            injected=injected,
                        )
                    )
            return user32.CallNextHookEx(None, n_code, w_param, l_param)

        proc = HOOKPROC(hook_callback)
        self._hook_proc = proc

        hook_handle = user32.SetWindowsHookExW(WH_MOUSE_LL, proc, None, 0)
        if not hook_handle:
            err = ctypes.get_last_error()
            self._start_error = OSError(err, f"SetWindowsHookExW(WH_MOUSE_LL) failed (err={err})")
            self._running = False
            self._ready_event.set()
            return

        self._hook_handle = hook_handle
        self._ready_event.set()
        logger.info("Low-level mouse hook installed (thread_id=%d)", self._thread_id)

        msg = wt.MSG()
        try:
            while self._running:
                ret = user32.GetMessageW(ctypes.byref(msg), None, 0, 0)
                if ret <= 0:
                    break
                user32.TranslateMessage(ctypes.byref(msg))
                user32.DispatchMessageW(ctypes.byref(msg))
        finally:
            if hook_handle:
                user32.UnhookWindowsHookEx(hook_handle)
            self._hook_handle = None
            self._hook_proc = None
            self._running = False
            logger.info("Low-level mouse hook uninstalled")
