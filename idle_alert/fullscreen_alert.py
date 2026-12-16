"""Warning-red fullscreen Win32 alert window with Windows default sound."""

from __future__ import annotations

import ctypes
import os
import winsound
from ctypes import wintypes

from .win32_api import WNDCLASSEXW, WNDPROC, kernel32, user32

gdi32 = ctypes.windll.gdi32

_WS_POPUP = 0x80000000
_WS_VISIBLE = 0x10000000
_WS_EX_TOPMOST = 0x00000008
_WS_EX_TOOLWINDOW = 0x00000080

_SM_CXSCREEN = 0
_SM_CYSCREEN = 1
_SM_XVIRTUALSCREEN = 76
_SM_YVIRTUALSCREEN = 77
_SM_CXVIRTUALSCREEN = 78
_SM_CYVIRTUALSCREEN = 79

_WM_DESTROY = 0x0002
_WM_PAINT = 0x000F
_WM_KEYDOWN = 0x0100
_WM_LBUTTONDOWN = 0x0201
_WM_RBUTTONDOWN = 0x0204
_WM_MBUTTONDOWN = 0x0207

_VK_RETURN = 0x0D
_VK_ESCAPE = 0x1B
_VK_SPACE = 0x20

_DT_CENTER = 0x00000001
_DT_WORDBREAK = 0x00000010
_DT_CALCRECT = 0x00000400
_TRANSPARENT = 1
_FW_BOLD = 700
_IDC_ARROW = 32512

# COLORREF is 0x00BBGGRR: bright warning red RGB(212, 24, 24)
_WARNING_RED_COLORREF = 0x001818D4
_WHITE_COLORREF = 0x00FFFFFF

DEFAULT_ALERT_MESSAGE = "IdleAlert: System ist idle\nKlicken zum Schließen"
DEFAULT_SOUND_ALIAS = r"C:\Windows\Media\Alarm07.wav"


class _PAINTSTRUCT(ctypes.Structure):
    _fields_ = [
        ("hdc", wintypes.HDC),
        ("fErase", wintypes.BOOL),
        ("rcPaint", wintypes.RECT),
        ("fRestore", wintypes.BOOL),
        ("fIncUpdate", wintypes.BOOL),
        ("rgbReserved", ctypes.c_byte * 32),
    ]


user32.GetSystemMetrics.argtypes = [ctypes.c_int]
user32.GetSystemMetrics.restype = ctypes.c_int
user32.LoadCursorW.argtypes = [wintypes.HINSTANCE, wintypes.LPCWSTR]
user32.LoadCursorW.restype = wintypes.HANDLE
user32.BeginPaint.argtypes = [wintypes.HWND, ctypes.POINTER(_PAINTSTRUCT)]
user32.BeginPaint.restype = wintypes.HDC
user32.EndPaint.argtypes = [wintypes.HWND, ctypes.POINTER(_PAINTSTRUCT)]
user32.EndPaint.restype = wintypes.BOOL
user32.DrawTextW.argtypes = [
    wintypes.HDC,
    wintypes.LPCWSTR,
    ctypes.c_int,
    ctypes.POINTER(wintypes.RECT),
    wintypes.UINT,
]
user32.DrawTextW.restype = ctypes.c_int

gdi32.CreateSolidBrush.argtypes = [wintypes.COLORREF]
gdi32.CreateSolidBrush.restype = wintypes.HBRUSH
gdi32.DeleteObject.argtypes = [wintypes.HGDIOBJ]
gdi32.DeleteObject.restype = wintypes.BOOL
gdi32.SetBkMode.argtypes = [wintypes.HDC, ctypes.c_int]
gdi32.SetBkMode.restype = ctypes.c_int
gdi32.SetTextColor.argtypes = [wintypes.HDC, wintypes.COLORREF]
gdi32.SetTextColor.restype = wintypes.COLORREF
gdi32.SelectObject.argtypes = [wintypes.HDC, wintypes.HGDIOBJ]
gdi32.SelectObject.restype = wintypes.HGDIOBJ
gdi32.CreateFontW.argtypes = [
    ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int,
    wintypes.DWORD, wintypes.DWORD, wintypes.DWORD, wintypes.DWORD,
    wintypes.DWORD, wintypes.DWORD, wintypes.DWORD, wintypes.DWORD,
    wintypes.LPCWSTR,
]
gdi32.CreateFontW.restype = wintypes.HFONT


def play_default_alert_sound(sound_alias: str = DEFAULT_SOUND_ALIAS) -> None:
    """Play a Windows .wav file or sound alias asynchronously."""
    flags = (
        winsound.SND_FILENAME
        if sound_alias.lower().endswith(".wav") or os.path.isfile(sound_alias)
        else winsound.SND_ALIAS
    )
    try:
        winsound.PlaySound(sound_alias, flags | winsound.SND_ASYNC)
    except RuntimeError:
        pass


def show_fullscreen_alert(
    message: str = DEFAULT_ALERT_MESSAGE,
    sound_alias: str = DEFAULT_SOUND_ALIAS,
) -> None:
    """Play Windows alert sound and show a click-to-close warning-red fullscreen window."""
    play_default_alert_sound(sound_alias)

    vx = user32.GetSystemMetrics(_SM_XVIRTUALSCREEN)
    vy = user32.GetSystemMetrics(_SM_YVIRTUALSCREEN)
    vw = user32.GetSystemMetrics(_SM_CXVIRTUALSCREEN) or user32.GetSystemMetrics(_SM_CXSCREEN)
    vh = user32.GetSystemMetrics(_SM_CYVIRTUALSCREEN) or user32.GetSystemMetrics(_SM_CYSCREEN)
    pw = user32.GetSystemMetrics(_SM_CXSCREEN) or vw
    ph = user32.GetSystemMetrics(_SM_CYSCREEN) or vh

    brush = gdi32.CreateSolidBrush(_WARNING_RED_COLORREF)
    font = gdi32.CreateFontW(
        -56, 0, 0, 0, _FW_BOLD, 0, 0, 0, 1, 0, 0, 0, 0, "Segoe UI"
    )

    def _wndproc(hwnd: int, msg: int, wparam: int, lparam: int) -> int:
        if msg in (_WM_LBUTTONDOWN, _WM_RBUTTONDOWN, _WM_MBUTTONDOWN):
            user32.DestroyWindow(hwnd)
            return 0
        if msg == _WM_KEYDOWN and wparam in (_VK_ESCAPE, _VK_RETURN, _VK_SPACE):
            user32.DestroyWindow(hwnd)
            return 0
        if msg == _WM_PAINT:
            ps = _PAINTSTRUCT()
            hdc = user32.BeginPaint(hwnd, ctypes.byref(ps))
            gdi32.SetBkMode(hdc, _TRANSPARENT)
            gdi32.SetTextColor(hdc, _WHITE_COLORREF)
            old_font = gdi32.SelectObject(hdc, font) if font else None
            # Center text on primary monitor within virtual-screen client coordinates
            left = -vx + 40
            right = -vx + pw - 40
            calc_rect = wintypes.RECT(left, 0, right, ph)
            text_h = user32.DrawTextW(
                hdc, message, -1, ctypes.byref(calc_rect),
                _DT_CENTER | _DT_WORDBREAK | _DT_CALCRECT,
            )
            top = -vy + max(40, (ph - text_h) // 2)
            draw_rect = wintypes.RECT(left, top, right, top + text_h + 20)
            user32.DrawTextW(
                hdc, message, -1, ctypes.byref(draw_rect),
                _DT_CENTER | _DT_WORDBREAK,
            )
            if old_font:
                gdi32.SelectObject(hdc, old_font)
            user32.EndPaint(hwnd, ctypes.byref(ps))
            return 0
        if msg == _WM_DESTROY:
            user32.PostQuitMessage(0)
            return 0
        return int(user32.DefWindowProcW(hwnd, msg, wparam, lparam))

    wndproc_ref = WNDPROC(_wndproc)
    cls_name = "IdleAlertFullscreenWindow"
    hinst = kernel32.GetModuleHandleW(None)
    wc = WNDCLASSEXW(
        cbSize=ctypes.sizeof(WNDCLASSEXW),
        lpfnWndProc=wndproc_ref,
        hInstance=hinst,
        hCursor=user32.LoadCursorW(None, ctypes.cast(_IDC_ARROW, wintypes.LPCWSTR)),
        hbrBackground=brush,
        lpszClassName=cls_name,
    )
    user32.RegisterClassExW(ctypes.byref(wc))

    hwnd = user32.CreateWindowExW(
        _WS_EX_TOPMOST | _WS_EX_TOOLWINDOW,
        cls_name,
        "IdleAlert",
        _WS_POPUP | _WS_VISIBLE,
        vx,
        vy,
        vw,
        vh,
        None,
        None,
        hinst,
        None,
    )
    if hwnd:
        user32.SetForegroundWindow(hwnd)
        msg = wintypes.MSG()
        while user32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
            user32.TranslateMessage(ctypes.byref(msg))
            user32.DispatchMessageW(ctypes.byref(msg))

    if font:
        gdi32.DeleteObject(font)
    if brush:
        gdi32.DeleteObject(brush)
