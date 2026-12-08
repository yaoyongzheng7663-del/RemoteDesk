"""剪贴板文本读写（Windows，基于 pywin32）。"""

try:
    import win32clipboard
    import win32con
    _AVAILABLE = True
except Exception:  # pywin32 未安装时降级为不可用
    _AVAILABLE = False


def available() -> bool:
    return _AVAILABLE


def get_text():
    """返回剪贴板文本，无文本或失败返回 None。"""
    if not _AVAILABLE:
        return None
    try:
        win32clipboard.OpenClipboard()
        try:
            if win32clipboard.IsClipboardFormatAvailable(win32con.CF_UNICODETEXT):
                return win32clipboard.GetClipboardData(win32con.CF_UNICODETEXT)
        finally:
            win32clipboard.CloseClipboard()
    except Exception:
        return None
    return None


def set_text(text: str) -> bool:
    """把文本写入剪贴板，成功返回 True。"""
    if not _AVAILABLE:
        return False
    try:
        win32clipboard.OpenClipboard()
        try:
            win32clipboard.EmptyClipboard()
            win32clipboard.SetClipboardText(text, win32con.CF_UNICODETEXT)
        finally:
            win32clipboard.CloseClipboard()
        return True
    except Exception:
        return False