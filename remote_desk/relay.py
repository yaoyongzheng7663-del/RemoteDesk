"""公网中继服务器：把同房间号的两个连接配对，双向透明转发字节。

部署在有公网 IP 的机器上。被控端与主控端都主动连到这里即可，无需 NAT 打洞。

运行: python -m remote_desk.relay --port 9000
"""
import argparse
import socket
import threading

_rooms = {}
_lock = threading.Lock()


def _log(msg):
    print(f"[relay] {msg}", flush=True)


def _read_line(sock: socket.socket):
    buf = bytearray()
    while True:
        try:
            ch = sock.recv(1)
        except OSError:
            return None
        if not ch:
            return None
        if ch == b"\n":
            return bytes(buf).decode("utf-8", "ignore")
        if len(buf) > 256:
            return None
        buf += ch


def _pipe(src: socket.socket, dst: socket.socket):
    try:
        while True:
            data = src.recv(65536)
            if not data:
                break
            dst.sendall(data)
    except OSError:
        pass
    finally:
        for s in (src, dst):
            try:
                s.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass
            try:
                s.close()
            except OSError:
                pass


def _handle(client: socket.socket, addr):
    room = _read_line(client)
    if not room:
        client.close()
        return
    _log(f"{addr} 加入房间 '{room}'")
    pair = None
    with _lock:
        lst = _rooms.setdefault(room, [])
        if client in lst:
            pass
        lst.append(client)
        if len(lst) >= 2:
            a, b = lst[0], lst[1]
            pair = (a, b)
            _rooms.pop(room, None)
    if pair:
        a, b = pair
        _log(f"房间 '{room}' 配对成功，开始转发")
        threading.Thread(target=_pipe, args=(a, b), daemon=True).start()
        threading.Thread(target=_pipe, args=(b, a), daemon=True).start()


def serve(port: int):
    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind(("0.0.0.0", port))
    srv.listen(16)
    _log(f"中继服务器监听 0.0.0.0:{port}")
    while True:
        try:
            c, a = srv.accept()
        except OSError:
            break
        threading.Thread(target=_handle, args=(c, a), daemon=True).start()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=9000)
    args = parser.parse_args()
    serve(args.port)