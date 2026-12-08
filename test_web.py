"""Web 主控端自测：验证 HTTP 页面、MJPEG 流、输入回传端点。不触发真实注入。"""
import socket
import threading
import time
import urllib.request
from http.server import ThreadingHTTPServer

from remote_desk import net, host_session, viewer_session
from remote_desk.viewer import Handler, FrameQueue


def free_port():
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    p = s.getsockname()[1]
    s.close()
    return p


def main():
    port = free_port()
    srv = socket.socket()
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind(("127.0.0.1", port))
    srv.listen(1)

    def accept_host():
        client, _ = srv.accept()
        hs = host_session.HostSession(net.Conn(client), fps=10, scale=0.4, quality=50)
        hs.start()
        globals()["_h"] = hs

    threading.Thread(target=accept_host, daemon=True).start()
    time.sleep(0.3)

    s = socket.socket()
    s.connect(("127.0.0.1", port))
    fq = FrameQueue()
    vs = viewer_session.ViewerSession(net.Conn(s), on_frame=fq.put)
    vs.start()

    Handler.fq = fq
    Handler.session = vs
    wport = free_port()
    httpd = ThreadingHTTPServer(("127.0.0.1", wport), Handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    time.sleep(0.6)

    # 1) 页面
    with urllib.request.urlopen(f"http://127.0.0.1:{wport}/", timeout=3) as r:
        html = r.read().decode("utf-8")
    assert "RemoteDesk" in html and "/stream" in html and "/input" in html
    print(f"[OK] 页面 {len(html)} 字节")

    # 2) MJPEG 流
    with urllib.request.urlopen(f"http://127.0.0.1:{wport}/stream", timeout=3) as r:
        chunk = r.read(2000)
    assert b"--frame" in chunk and b"Content-Type: image/jpeg" in chunk
    assert b"\xff\xd8" in chunk
    print(f"[OK] MJPEG 流 {len(chunk)} 字节含帧")

    # 3) 输入端点（noop 不触发真实注入）
    req = urllib.request.Request(
        f"http://127.0.0.1:{wport}/input",
        data=b'{"t":"noop"}',
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=3) as r:
        assert r.status == 204
    print("[OK] /input 端点返回 204")

    print("\nWeb 主控端自测通过 ✓")


if __name__ == "__main__":
    main()