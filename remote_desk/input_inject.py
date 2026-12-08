"""输入注入：在 Windows 上合成鼠标/键盘事件。

鼠标坐标使用归一化值 0.0~1.0（相对主屏宽高），由被控端映射到实际像素。
"""

import ctypes

_user32 = ctypes.windll.user32

# 鼠标事件标志
_MOUSEEVENTF_LEFTDOWN = 0x0002
_MOUSEEVENTF_LEFTUP = 0x0004
_MOUSEEVENTF_RIGHTDOWN = 0x0008
_MOUSEEVENTF_RIGHTUP = 0x0010
_MOUSEEVENTF_MIDDLEDOWN = 0x0020
_MOUSEEVENTF_MIDDLEUP = 0x0040
_MOUSEEVENTF_WHEEL = 0x0800

_KEYEVENTF_KEYUP = 0x0002

_BUTTON_FLAGS_DOWN = {
    "left": _MOUSEEVENTF_LEFTDOWN,
    "right": _MOUSEEVENTF_RIGHTDOWN,
    "middle": _MOUSEEVENTF_MIDDLEDOWN,
}
_BUTTON_FLAGS_UP = {
    "left": _MOUSEEVENTF_LEFTUP,
    "right": _MOUSEEVENTF_RIGHTUP,
    "middle": _MOUSEEVENTF_MIDDLEUP,
}

# 主屏尺寸（注入时用于归一化坐标换算）
_SCREEN_W = _user32.GetSystemMetrics(0)
_SCREEN_H = _user32.GetSystemMetrics(1)

# 统一设置函数签名，避免 64 位下参数宽度问题
_user32.SetCursorPos.argtypes = [ctypes.c_int, ctypes.c_int]
_user32.SetCursorPos.restype = ctypes.c_bool
_user32.mouse_event.argtypes = [
    ctypes.c_ulong, ctypes.c_ulong, ctypes.c_ulong, ctypes.c_long, ctypes.c_void_p
]
_user32.keybd_event.argtypes = [
    ctypes.c_byte, ctypes.c_byte, ctypes.c_ulong, ctypes.c_void_p
]


def mouse_move(nx: float, ny: float):
    x = int(max(0.0, min(1.0, nx)) * (_SCREEN_W - 1))
    y = int(max(0.0, min(1.0, ny)) * (_SCREEN_H - 1))
    _user32.SetCursorPos(x, y)


def mouse_button(button: str, down: bool):
    flags = (_BUTTON_FLAGS_DOWN if down else _BUTTON_FLAGS_UP).get(button)
    if flags is None:
        return
    _user32.mouse_event(flags, 0, 0, 0, None)


def mouse_wheel(delta: int):
    # delta 为 120 的整数倍；正=上滚，负=下滚
    _user32.mouse_event(_MOUSEEVENTF_WHEEL, 0, 0, int(delta), None)


def key_event(vk: int, down: bool):
    vk = int(vk) & 0xFF
    _user32.keybd_event(vk, 0, 0 if down else _KEYEVENTF_KEYUP, None)


def handle_mouse(msg: dict):
    """根据协议鼠标消息执行注入。"""
    action = msg.get("action")
    if action == "move":
        mouse_move(msg["nx"], msg["ny"])
    elif action == "down":
        mouse_move(msg["nx"], msg["ny"])
        mouse_button(msg["button"], True)
    elif action == "up":
        mouse_button(msg["button"], False)
    elif action == "wheel":
        mouse_wheel(msg.get("delta", 0))


def get_screen_size():
    return _SCREEN_W, _SCREEN_H