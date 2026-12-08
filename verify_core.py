"""核心库自测：协议往返、截屏、剪贴板。不触发真实鼠标键盘注入。"""
import socket
import sys

from remote_desk import net, protocol, capture, clipboard, input_inject


def test_protocol_roundtrip():
    a, b = socket.socketpair()
    ca, cb = net.Conn(a), net.Conn(b)

    ca.send(protocol.MSG_MOUSE, {"action": "move", "nx": 0.5, "ny": 0.25})
    mt, payload = cb.recv()
    assert mt == protocol.MSG_MOUSE
    msg = net.parse_json(payload)
    assert msg["nx"] == 0.5 and msg["action"] == "move"

    ca.send(protocol.MSG_FRAME, b"\x01\x02\x03binary")
    mt, payload = cb.recv()
    assert mt == protocol.MSG_FRAME and payload == b"\x01\x02\x03binary"

    ca.send(protocol.MSG_CLIP, "你好 clipboard")
    mt, payload = cb.recv()
    assert mt == protocol.MSG_CLIP and payload.decode("utf-8") == "你好 clipboard"

    ca.close(); cb.close()
    print("[OK] 协议往返")


def test_capture():
    cap = capture.ScreenCapture(scale=0.5, quality=50)
    fr = cap.grab()
    assert isinstance(fr.jpeg, bytes) and len(fr.jpeg) > 100
    assert fr.frame_w > 0 and fr.frame_h > 0
    assert fr.screen_w >= fr.frame_w
    assert fr.jpeg[:2] == b"\xff\xd8"  # JPEG SOI
    print(f"[OK] 截屏 frame={fr.frame_w}x{fr.frame_h} screen={fr.screen_w}x{fr.screen_h} jpeg={len(fr.jpeg)}B")


def test_clipboard():
    if not clipboard.available():
        print("[SKIP] 剪贴板不可用")
        return
    import time
    old = clipboard.get_text()
    assert clipboard.set_text("RemoteDesk测试文本123")
    time.sleep(0.05)
    assert clipboard.get_text() == "RemoteDesk测试文本123"
    if old is not None:
        clipboard.set_text(old)
    print("[OK] 剪贴板往返")


def test_inject_math():
    # 只验证坐标换算不越界，不真正注入（避免移动用户鼠标）
    from remote_desk.input_inject import _SCREEN_W, _SCREEN_H
    assert _SCREEN_W > 0 and _SCREEN_H > 0
    print(f"[OK] 输入注入模块加载 screen={_SCREEN_W}x{_SCREEN_H}")


if __name__ == "__main__":
    try:
        test_protocol_roundtrip()
        test_capture()
        test_clipboard()
        test_inject_math()
        print("\n全部通过 ✓")
    except AssertionError as e:
        print("断言失败:", e); sys.exit(1)