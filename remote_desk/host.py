"""被控端（Host）控制台入口。

局域网直连:
    python -m remote_desk.host --port 8000
经公网中继:
    python -m remote_desk.host --relay 中继IP:9000 --room myroom
"""
import argparse
import socket
import time

from . import net
from .host_session import HostSession, get_local_ip


def main():
    ap = argparse.ArgumentParser(description="RemoteDesk 被控端")
    ap.add_argument("--port", type=int, default=8000, help="局域网监听端口")
    ap.add_argument("--relay", default=None, help="中继服务器 ip:port（公网模式）")
    ap.add_argument("--room", default="myroom", help="中继房间号")
    ap.add_argument("--fps", type=int, default=15, help="画面帧率")
    ap.add_argument("--scale", type=float, default=0.6, help="图像缩放(0~1)")
    ap.add_argument("--quality", type=int, default=60, help="JPEG质量(10~95)")
    a = ap.parse_args()

    if a.relay:
        ip, port = a.relay.rsplit(":", 1)
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.connect((ip, int(port)))
        s.sendall((a.room + "\n").encode("utf-8"))
        print(f"[host] 已连接中继 {a.relay}，房间 '{a.room}'，等待主控端…", flush=True)
    else:
        srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        srv.bind(("0.0.0.0", a.port))
        srv.listen(1)
        print(f"[host] 本机 IP: {get_local_ip()}   监听端口: {a.port}", flush=True)
        print(f"[host] 等待主控端连接… (Ctrl+C 退出)", flush=True)
        s, addr = srv.accept()
        print(f"[host] 主控端已连接: {addr[0]}", flush=True)

    conn = net.Conn(s)
    hs = HostSession(conn, fps=a.fps, scale=a.scale, quality=a.quality,
                     on_status=lambda t: print(f"[host] {t}", flush=True))
    hs.start()
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        hs.stop()
        print("[host] 已退出", flush=True)


if __name__ == "__main__":
    main()