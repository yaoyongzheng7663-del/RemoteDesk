"""端到端自测（无GUI）：验证直连链路与中继链路都能收到屏幕帧。

不注入真实鼠标键盘（不发 MOUSE/KEY 消息）。
"""
import socket
import threading
import time

from remote_desk import net, host_session, viewer_session, relay


def free_port():
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    p = s.getsockname()[1]
    s.close()
    return p


def test_direct():
    port = free_port()
    srv = socket.socket()
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind(("127.0.0.1", port))
    srv.listen(1)

    def accept_host():
        client, _ = srv.accept()
        hs = host_session.HostSession(net.Conn(client), fps=10, scale=0.4, quality=50)
        hs.start()
        globals()["_host1"] = hs

    threading.Thread(target=accept_host, daemon=True).start()

    s = socket.socket()
    s.connect(("127.0.0.1", port))
    frames, hello = [], []
    vs = viewer_session.ViewerSession(
        net.Conn(s),
        on_frame=lambda j: frames.append(j),
        on_hello=lambda info: hello.append(info),
    )
    vs.start()
    time.sleep(2.0)
    vs.stop()

    assert hello, "直连: 未收到 HELLO"
    assert len(frames) >= 2, f"直连: 帧太少 {len(frames)}"
    assert frames[0][:2] == b"\xff\xd8", "直连: 帧不是 JPEG"
    print(f"[OK] 直连: HELLO={hello[0]} 帧数={len(frames)}")


def test_relay():
    rport = free_port()
    threading.Thread(target=relay.serve, args=(rport,), daemon=True).start()
    time.sleep(0.3)
    room = "testroom"

    frames, hello = [], []
    viewer_done = threading.Event()

    def run_viewer():
        time.sleep(0.3)
        s = socket.socket()
        s.connect(("127.0.0.1", rport))
        s.sendall((room + "\n").encode())
        vs = viewer_session.ViewerSession(
            net.Conn(s),
            on_frame=lambda j: frames.append(j),
            on_hello=lambda info: hello.append(info),
        )
        vs.start()
        time.sleep(2.0)
        vs.stop()
        viewer_done.set()

    hs_sock = socket.socket()
    hs_sock.connect(("127.0.0.1", rport))
    hs_sock.sendall((room + "\n").encode())
    hs = host_session.HostSession(net.Conn(hs_sock), fps=10, scale=0.4, quality=50)
    hs.start()
    globals()["_host2"] = hs

    threading.Thread(target=run_viewer, daemon=True).start()
    viewer_done.wait(6)

    assert hello, "中继: 未收到 HELLO"
    assert len(frames) >= 2, f"中继: 帧太少 {len(frames)}"
    print(f"[OK] 中继: HELLO={hello[0]} 帧数={len(frames)}")


if __name__ == "__main__":
    print("== 直连 ==")
    test_direct()
    print("== 中继 ==")
    test_relay()
    print("\n端到端全部通过 ✓")