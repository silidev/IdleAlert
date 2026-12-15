"""Win32 tray icon controller and event loop for IdleAlert."""

from __future__ import annotations

import ctypes
import time
import uuid
from ctypes import wintypes
from pathlib import Path

from .config import AlertConfig, ensure_config_file, load_config, save_config
from .icons import create_state_icon, destroy_icon
from .metrics import SystemMetricsSampler
from .monitor import IdleMonitor, MonitorStatus
from .win32_api import (
    ERROR_ALREADY_EXISTS,
    MF_CHECKED,
    MF_GRAYED,
    MF_SEPARATOR,
    MF_STRING,
    NIF_GUID,
    NIF_ICON,
    NIF_INFO,
    NIF_MESSAGE,
    NIF_TIP,
    NIIF_INFO,
    NIM_ADD,
    NIM_DELETE,
    NIM_MODIFY,
    NOTIFYICONDATAW,
    TPM_RETURNCMD,
    TPM_RIGHTBUTTON,
    WM_CONTEXTMENU,
    WM_DESTROY,
    WM_LBUTTONUP,
    WM_RBUTTONUP,
    WM_TIMER,
    WM_TRAYICON,
    WNDCLASSEXW,
    WNDPROC,
    kernel32,
    open_in_default_editor,
    promote_tray_icon,
    shell32,
    user32,
)

_TIMER_ID = 1
_CMD_TOGGLE = 1001
_CMD_OPEN_CONFIG = 1002
_CMD_RELOAD_CONFIG = 1003
_CMD_EXIT = 1004
_TRAY_GUID = uuid.UUID("{A4C92E11-8B47-4E3A-9C12-6F81D53B2049}")


class IdleAlertTrayApp:
    """Manages the hidden Win32 window, tray icon, and CPU/Disk monitoring loop."""

    def __init__(self) -> None:
        self._config_path: Path = ensure_config_file()
        self._config_mtime_ns: int = self._read_mtime_ns()
        self._config: AlertConfig = load_config(self._config_path)
        self._monitor = IdleMonitor()
        self._sampler = SystemMetricsSampler()
        self._last_status = MonitorStatus(0.0, 0.0, 0.0, False, False, False)
        self._hwnd: int = 0
        self._icons: dict[str, int] = {
            kind: create_state_icon(kind)
            for kind in ("active", "idle_notified", "disabled")
        }
        self._taskbar_created_msg = user32.RegisterWindowMessageW("TaskbarCreated")
        self._wndproc_ref = WNDPROC(self._wndproc)

    def _read_mtime_ns(self) -> int:
        try:
            return self._config_path.stat().st_mtime_ns
        except OSError:
            return 0

    def _reload_config(self, force: bool = False) -> None:
        mtime_ns = self._read_mtime_ns()
        if force or mtime_ns != self._config_mtime_ns:
            old_poll = self._config.poll_interval_ms
            self._config = load_config(self._config_path)
            self._config_mtime_ns = mtime_ns
            if not self._config.enabled:
                self._monitor.reset()
            if self._hwnd and self._config.poll_interval_ms != old_poll:
                user32.SetTimer(self._hwnd, _TIMER_ID, self._config.poll_interval_ms, None)
            if force:
                self._update_tray_icon()

    def _current_icon_key(self) -> str:
        if not self._config.enabled:
            return "disabled"
        if self._last_status.notified:
            return "idle_notified"
        return "active"

    def _tooltip_text(self) -> str:
        if not self._config.enabled:
            return "IdleAlert: Deaktiviert"
        s = self._last_status
        elapsed = int(s.idle_elapsed_seconds)
        target = self._config.duration_seconds
        text = (
            f"IdleAlert: Aktiv (CPU {s.cpu_percent:.0f}%, "
            f"Disk {s.disk_percent:.0f}%, {elapsed}/{target}s)"
        )
        return text[:127]

    def _status_menu_label(self) -> str:
        if not self._config.enabled:
            return "Status: Deaktiviert"
        s = self._last_status
        elapsed = int(s.idle_elapsed_seconds)
        target = self._config.duration_seconds
        state = "Benachrichtigt" if s.notified else "Aktiv"
        return (
            f"Status: {state} (CPU {s.cpu_percent:.0f}% | "
            f"Disk {s.disk_percent:.0f}% | {elapsed}/{target}s)"
        )

    def _build_nid(self, flags: int) -> NOTIFYICONDATAW:
        nid = NOTIFYICONDATAW()
        nid.cbSize = ctypes.sizeof(NOTIFYICONDATAW)
        nid.hWnd = self._hwnd
        nid.uID = 1
        nid.uFlags = flags | NIF_GUID
        nid.uCallbackMessage = WM_TRAYICON
        nid.hIcon = self._icons[self._current_icon_key()]
        nid.szTip = self._tooltip_text()
        nid.guidItem = (ctypes.c_byte * 16).from_buffer_copy(_TRAY_GUID.bytes_le)
        return nid

    def _update_tray_icon(self) -> None:
        nid = self._build_nid(NIF_ICON | NIF_TIP)
        shell32.Shell_NotifyIconW(NIM_MODIFY, ctypes.byref(nid))

    def _send_notification(self) -> None:
        nid = self._build_nid(NIF_INFO)
        nid.szInfoTitle = "IdleAlert: System im Leerlauf"
        nid.szInfo = (
            f"CPU (< {self._config.cpu_min_percent:.0f}%) und "
            f"Disk IO (< {self._config.disk_min_percent:.0f}%) "
            f"seit > {self._config.duration_seconds}s ruhig."
        )
        nid.dwInfoFlags = NIIF_INFO
        shell32.Shell_NotifyIconW(NIM_MODIFY, ctypes.byref(nid))

    def _toggle_enabled(self) -> None:
        new_cfg = AlertConfig(
            enabled=not self._config.enabled,
            cpu_min_percent=self._config.cpu_min_percent,
            disk_min_percent=self._config.disk_min_percent,
            duration_seconds=self._config.duration_seconds,
            poll_interval_ms=self._config.poll_interval_ms,
        )
        self._config = new_cfg
        save_config(new_cfg, self._config_path)
        self._config_mtime_ns = self._read_mtime_ns()
        if not new_cfg.enabled:
            self._monitor.reset()
        self._update_tray_icon()

    def _poll(self) -> None:
        self._reload_config()
        cpu_pct, disk_pct = self._sampler.sample()
        self._last_status = self._monitor.update(
            cpu_pct, disk_pct, time.monotonic(), self._config
        )
        self._update_tray_icon()
        if self._last_status.should_notify:
            self._send_notification()

    def _show_context_menu(self) -> None:
        menu = user32.CreatePopupMenu()
        toggle_flags = MF_STRING | (MF_CHECKED if self._config.enabled else 0)
        user32.AppendMenuW(menu, MF_STRING | MF_GRAYED, 0, self._status_menu_label())
        user32.AppendMenuW(menu, toggle_flags, _CMD_TOGGLE, "Überwachung aktiv")
        user32.AppendMenuW(menu, MF_SEPARATOR, 0, None)
        user32.AppendMenuW(menu, MF_STRING | MF_GRAYED, 0, f"Config: {self._config_path}")
        user32.AppendMenuW(menu, MF_STRING, _CMD_OPEN_CONFIG, "config.json öffnen")
        user32.AppendMenuW(menu, MF_STRING, _CMD_RELOAD_CONFIG, "Config neu laden")
        user32.AppendMenuW(menu, MF_SEPARATOR, 0, None)
        user32.AppendMenuW(menu, MF_STRING, _CMD_EXIT, "Beenden")

        pt = wintypes.POINT()
        user32.GetCursorPos(ctypes.byref(pt))
        user32.SetForegroundWindow(self._hwnd)
        cmd = user32.TrackPopupMenu(
            menu, TPM_RIGHTBUTTON | TPM_RETURNCMD, pt.x, pt.y, 0, self._hwnd, None
        )
        user32.DestroyMenu(menu)
        if cmd == _CMD_TOGGLE:
            self._toggle_enabled()
        elif cmd == _CMD_OPEN_CONFIG:
            ensure_config_file(self._config_path)
            open_in_default_editor(self._config_path)
        elif cmd == _CMD_RELOAD_CONFIG:
            self._reload_config(force=True)
        elif cmd == _CMD_EXIT:
            user32.DestroyWindow(self._hwnd)

    def _wndproc(self, hwnd: int, msg: int, wparam: int, lparam: int) -> int:
        if msg == self._taskbar_created_msg:
            nid = self._build_nid(NIF_MESSAGE | NIF_ICON | NIF_TIP)
            shell32.Shell_NotifyIconW(NIM_ADD, ctypes.byref(nid))
            return 0
        if msg == WM_TIMER and wparam == _TIMER_ID:
            self._poll()
            return 0
        if msg == WM_TRAYICON:
            if lparam == WM_LBUTTONUP:
                self._toggle_enabled()
            elif lparam in (WM_RBUTTONUP, WM_CONTEXTMENU):
                self._show_context_menu()
            return 0
        if msg == WM_DESTROY:
            user32.KillTimer(hwnd, _TIMER_ID)
            nid = self._build_nid(0)
            shell32.Shell_NotifyIconW(NIM_DELETE, ctypes.byref(nid))
            user32.PostQuitMessage(0)
            return 0
        return int(user32.DefWindowProcW(hwnd, msg, wparam, lparam))

    def run(self) -> int:
        """Start the Win32 message loop; returns 0 on normal exit."""
        mutex = kernel32.CreateMutexW(None, True, "Local\\IdleAlert_TrayMutex")
        if kernel32.GetLastError() == ERROR_ALREADY_EXISTS:
            if mutex:
                kernel32.CloseHandle(mutex)
            return 0

        cls_name = "IdleAlertTrayWindow"
        wc = WNDCLASSEXW(
            cbSize=ctypes.sizeof(WNDCLASSEXW),
            lpfnWndProc=self._wndproc_ref,
            hInstance=kernel32.GetModuleHandleW(None),
            lpszClassName=cls_name,
        )
        user32.RegisterClassExW(ctypes.byref(wc))
        self._hwnd = user32.CreateWindowExW(
            0, cls_name, cls_name, 0, 0, 0, 0, 0, None, None, wc.hInstance, None
        )
        nid = self._build_nid(NIF_MESSAGE | NIF_ICON | NIF_TIP)
        shell32.Shell_NotifyIconW(NIM_ADD, ctypes.byref(nid))
        promote_tray_icon()
        user32.SetTimer(self._hwnd, _TIMER_ID, self._config.poll_interval_ms, None)

        msg = wintypes.MSG()
        try:
            while user32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
                user32.TranslateMessage(ctypes.byref(msg))
                user32.DispatchMessageW(ctypes.byref(msg))
        finally:
            self._sampler.close()
            for icon in self._icons.values():
                destroy_icon(icon)
            if mutex:
                kernel32.CloseHandle(mutex)
        return 0
