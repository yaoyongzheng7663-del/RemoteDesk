"""真实输入注入验证：移动鼠标到屏幕中心再还原。会短暂移动一次鼠标。"""
import ctypes
import time

from remote_desk import input_inject

_user32 = ctypes.windll.user32


class POINT(ctypes.Structure):
    _fields_ = [("x", ctypes.c_long), ("y", ctypes.c_long)]


def get_pos():
    p = POINT()
    _user32.GetCursorPos(ctypes.byref(p))
    return p.x, p.y


def main():
    sw, sh = input_inject.get_screen_size()
    before = get_pos()
    input_inject.mouse_move(0.5, 0.5)
    time.sleep(0.15)
    mid = get_pos()
    expect = (int(0.5 * (sw - 1)), int(0.5 * (sh - 1)))
    # 还原
    input_inject.mouse_move(before[0] / (sw - 1), before[1] / (sh - 1))
    time.sleep(0.1)
    after = get_pos()

    print(f"screen={sw}x{sh} before={before} mid={mid} expect={expect} after={after}")
    assert abs(mid[0] - expect[0]) <= 3 and abs(mid[1] - expect[1]) <= 3, "鼠标未移动到预期坐标"
    assert abs(after[0] - before[0]) <= 3 and abs(after[1] - before[1]) <= 3, "鼠标未还原"
    print("[OK] 鼠标注入生效且已还原")


if __name__ == "__main__":
    main()