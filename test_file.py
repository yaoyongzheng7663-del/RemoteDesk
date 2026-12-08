"""文件传输自测：viewer 发送文件 -> host 接收落盘。"""
import os
import socket
import threading
import time

from remote_desk import net, host_session, viewer_session


def free_port():
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    p = s.getsockname()[1]
    s.close()
    return p


def main():
    payload = b"RemoteDesk file transfer OK!\n" + bytes(range(256)) * 50
    name = "_selftest_upload.bin"
    out = os.path.join(os.getcwd(), "downloads", name)
    try:
        if os.path.exists(out):
            os.remove(out)
    except OSError:
        pass

    port = free_port()
    srv = socket.socket()
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind(("127.0.0.1", port))
    srv.listen(1)

    def accept_host():
        c, _ = srv.accept()
        hs = host_session.HostSession(net.Conn(c), fps=5, scale=0.2)
        hs.start()
        globals()["_hs"] = hs

    threading.Thread(target=accept_host, daemon=True).start()
    time.sleep(0.2)

    s = socket.socket()
    s.connect(("127.0.0.1", port))
    vs = viewer_session.ViewerSession(net.Conn(s), on_frame=lambda j: None)
    vs.start()
    time.sleep(0.4)  # 等 host 收 PING 再发文件（顺序无关，但稳妥）
    vs.send_file(name, payload)
    time.sleep(1.0)

    assert os.path.exists(out), "文件未落盘"
    with open(out, "rb") as f:
        got = f.read()
    assert got == payload, f"内容不一致 got={len(got)} want={len(payload)}"
    print(f"[OK] 文件传输: {name} {len(got)} 字节一致")

    os.remove(out)


if __name__ == "__main__":
    main()