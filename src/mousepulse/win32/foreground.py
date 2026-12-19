"""Privacy-preserving Win32 foreground application detection."""

from __future__ import annotations

import ctypes
import ctypes.wintypes as wt
import logging
import sys
import time
from pathlib import Path

from mousepulse.core.foreground import NO_FOREGROUND_APP, friendly_app_name
from mousepulse.core.models import AppIdentity

logger = logging.getLogger("mousepulse.win32.foreground")

PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
TH32CS_SNAPPROCESS = 0x00000002
INVALID_HANDLE_VALUE = ctypes.c_void_p(-1).value


class PROCESSENTRY32W(ctypes.Structure):
    """Win32 PROCESSENTRY32W layout for CreateToolhelp32Snapshot fallback."""

    _fields_ = [
        ("dwSize", wt.DWORD),
        ("cntUsage", wt.DWORD),
        ("th32ProcessID", wt.DWORD),
        ("th32DefaultHeapID", ctypes.c_size_t),
        ("th32ModuleID", wt.DWORD),
        ("cntThreads", wt.DWORD),
        ("th32ParentProcessID", wt.DWORD),
        ("pcPriClassBase", wt.LONG),
        ("dwFlags", wt.DWORD),
        ("szExeFile", wt.WCHAR * 260),
    ]


WNDENUMPROC = ctypes.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)


class Win32ForegroundAppProvider:
    """Detects the foreground application via Win32 APIs without reading window titles."""

    def __init__(self, cache_ttl_seconds: float = 2.0) -> None:
        self._cache_ttl = max(0.1, float(cache_ttl_seconds))
        self._cache: dict[tuple[int, int, str], tuple[AppIdentity, float]] = {}
        self._initialized = False
        self._user32 = None
        self._kernel32 = None

    def _ensure_apis(self) -> None:
        if self._initialized:
            return
        user32 = ctypes.WinDLL("user32", use_last_error=True)
        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)

        user32.GetForegroundWindow.argtypes = []
        user32.GetForegroundWindow.restype = wt.HWND

        user32.GetWindowThreadProcessId.argtypes = [wt.HWND, ctypes.POINTER(wt.DWORD)]
        user32.GetWindowThreadProcessId.restype = wt.DWORD

        user32.GetClassNameW.argtypes = [wt.HWND, wt.LPWSTR, ctypes.c_int]
        user32.GetClassNameW.restype = ctypes.c_int

        user32.EnumChildWindows.argtypes = [wt.HWND, WNDENUMPROC, wt.LPARAM]
        user32.EnumChildWindows.restype = wt.BOOL

        kernel32.OpenProcess.argtypes = [wt.DWORD, wt.BOOL, wt.DWORD]
        kernel32.OpenProcess.restype = wt.HANDLE

        kernel32.QueryFullProcessImageNameW.argtypes = [
            wt.HANDLE,
            wt.DWORD,
            wt.LPWSTR,
            ctypes.POINTER(wt.DWORD),
        ]
        kernel32.QueryFullProcessImageNameW.restype = wt.BOOL

        kernel32.CloseHandle.argtypes = [wt.HANDLE]
        kernel32.CloseHandle.restype = wt.BOOL

        kernel32.CreateToolhelp32Snapshot.argtypes = [wt.DWORD, wt.DWORD]
        kernel32.CreateToolhelp32Snapshot.restype = wt.HANDLE

        kernel32.Process32FirstW.argtypes = [wt.HANDLE, ctypes.POINTER(PROCESSENTRY32W)]
        kernel32.Process32FirstW.restype = wt.BOOL

        kernel32.Process32NextW.argtypes = [wt.HANDLE, ctypes.POINTER(PROCESSENTRY32W)]
        kernel32.Process32NextW.restype = wt.BOOL

        self._user32 = user32
        self._kernel32 = kernel32
        self._initialized = True

    def get_foreground_app(self) -> AppIdentity:
        """Return the active foreground application identity without inspecting window text."""
        if sys.platform != "win32":
            return NO_FOREGROUND_APP

        self._ensure_apis()
        assert self._user32 is not None and self._kernel32 is not None

        hwnd = self._user32.GetForegroundWindow()
        if not hwnd:
            return NO_FOREGROUND_APP

        pid_val = wt.DWORD(0)
        self._user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid_val))
        pid = int(pid_val.value)
        if pid == 0:
            return NO_FOREGROUND_APP

        class_name = self._get_window_class(hwnd)
        cache_key = (int(hwnd), pid, class_name)
        now_mono = time.monotonic()
        cached = self._cache.get(cache_key)
        if cached is not None and cached[1] > now_mono:
            return cached[0]

        exe_name = self._resolve_exe_name(pid)
        effective_pid = pid
        if exe_name.lower() == "applicationframehost.exe":
            uwp_pid = self._find_uwp_child_pid(hwnd, pid)
            if uwp_pid is not None:
                uwp_exe = self._resolve_exe_name(uwp_pid)
                if uwp_exe:
                    exe_name = uwp_exe
                    effective_pid = uwp_pid

        if exe_name:
            app_name = friendly_app_name(exe_name, class_name)
        elif class_name:
            app_name = friendly_app_name("", class_name)
        else:
            app_name = f"Elevated Application (PID {effective_pid})"

        identity = AppIdentity(
            application_name=app_name,
            process_identifier=effective_pid,
            executable_name=exe_name,
        )

        if len(self._cache) >= 256:
            expired = [k for k, (_ident, exp) in self._cache.items() if exp <= now_mono]
            for k in expired:
                del self._cache[k]
            if len(self._cache) >= 256:
                self._cache.clear()
        self._cache[cache_key] = (identity, now_mono + self._cache_ttl)
        return identity

    def _get_window_class(self, hwnd: int) -> str:
        assert self._user32 is not None
        buf = ctypes.create_unicode_buffer(128)
        length = self._user32.GetClassNameW(hwnd, buf, len(buf))
        return str(buf.value[:length]) if length > 0 else ""

    def _resolve_exe_name(self, pid: int) -> str:
        assert self._kernel32 is not None
        handle = self._kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
        if handle:
            try:
                size = wt.DWORD(512)
                buf = ctypes.create_unicode_buffer(size.value)
                if self._kernel32.QueryFullProcessImageNameW(handle, 0, buf, ctypes.byref(size)):
                    full_path = buf.value[: size.value]
                    return Path(full_path).name
            finally:
                self._kernel32.CloseHandle(handle)

        return self._resolve_exe_via_snapshot(pid)

    def _resolve_exe_via_snapshot(self, pid: int) -> str:
        assert self._kernel32 is not None
        snap = self._kernel32.CreateToolhelp32Snapshot(TH32CS_SNAPPROCESS, 0)
        if not snap or snap == INVALID_HANDLE_VALUE:
            return ""
        try:
            entry = PROCESSENTRY32W()
            entry.dwSize = ctypes.sizeof(PROCESSENTRY32W)
            ok = self._kernel32.Process32FirstW(snap, ctypes.byref(entry))
            while ok:
                if int(entry.th32ProcessID) == pid:
                    return str(entry.szExeFile)
                ok = self._kernel32.Process32NextW(snap, ctypes.byref(entry))
            return ""
        finally:
            self._kernel32.CloseHandle(snap)

    def _find_uwp_child_pid(self, hwnd: int, host_pid: int) -> int | None:
        assert self._user32 is not None
        found: list[int] = []

        def enum_cb(child_hwnd: int, _lparam: int) -> bool:
            child_pid = wt.DWORD(0)
            self._user32.GetWindowThreadProcessId(child_hwnd, ctypes.byref(child_pid))
            if child_pid.value and int(child_pid.value) != host_pid:
                found.append(int(child_pid.value))
                return False
            return True

        cb = WNDENUMPROC(enum_cb)
        self._user32.EnumChildWindows(hwnd, cb, 0)
        return found[0] if found else None
