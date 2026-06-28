"""Windows 高 DPI 支持，解决 4K 屏界面模糊。"""

from __future__ import annotations

import ctypes
import sys


def enable_win_dpi_awareness() -> None:
    """须在创建任何 Tk 窗口之前调用。"""
    if sys.platform != "win32":
        return
    # Per-Monitor V2（Win10 1703+）
    try:
        awareness = ctypes.c_int(-4)  # DPI_AWARENESS_CONTEXT_PER_MONITOR_AWARE_V2
        if ctypes.windll.user32.SetProcessDpiAwarenessContext(awareness):
            return
    except (AttributeError, OSError):
        pass
    # Per-Monitor
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(2)
        return
    except (AttributeError, OSError):
        pass
    # 系统 DPI 感知（旧系统兜底）
    try:
        ctypes.windll.user32.SetProcessDPIAware()
    except (AttributeError, OSError):
        pass


def get_win_scale_factor() -> float:
    """相对 96 DPI 的缩放倍率，例如 4K 150% 约为 1.5。"""
    if sys.platform != "win32":
        return 1.0
    try:
        dpi = ctypes.windll.user32.GetDpiForSystem()
        return max(dpi / 96.0, 1.0)
    except (AttributeError, OSError):
        pass
    try:
        hdc = ctypes.windll.user32.GetDC(0)
        dpi = ctypes.windll.gdi32.GetDeviceCaps(hdc, 88)  # LOGPIXELSX
        ctypes.windll.user32.ReleaseDC(0, hdc)
        return max(dpi / 96.0, 1.0)
    except (AttributeError, OSError):
        return 1.0


def scaled(value: float, scale: float) -> int:
    return max(int(round(value * scale)), 1)
