"""RemoteDesk - 自用远程桌面（被控/主控/中继）。"""

import ctypes

# 声明进程 DPI 感知，使截图物理像素与 GetSystemMetrics/SetCursorPos 坐标系一致（关键：否则高 DPI 下鼠标注入错位）
try:
    ctypes.windll.shcore.SetProcessDpiAwareness(2)  # PER_MONITOR_AWARE
except Exception:
    try:
        ctypes.windll.user32.SetProcessDPIAware()
    except Exception:
        pass

__version__ = "0.1.0"