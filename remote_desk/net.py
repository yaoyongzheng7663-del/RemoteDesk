"""带帧协议的 socket 读写封装（线程安全的发送）。"""

import json
import socket
import threading

from .protocol import HEADER, HEADER_SIZE


class Conn:
    """对已建立的 socket 做 send/recv 帧封装。

    send 加锁，允许多个线程安全地向同一连接写消息。
    """

    def __init__(self, sock: socket.socket):
        self.sock = sock
        self._send_lock = threading.Lock()
        self._closed = False

    # ---------------- 发送 ----------------
    def send(self, mtype: int, payload=b""):
        if isinstance(payload, str):
            payload = payload.encode("utf-8")
        elif isinstance(payload, (dict, list)):
            payload = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        frame = HEADER.pack(len(payload), mtype) + payload
        with self._send_lock:
            if self._closed:
                raise ConnectionError("connection closed")
            self.sock.sendall(frame)

    # ---------------- 接收 ----------------
    def _recv_exact(self, n: int) -> bytes:
        buf = bytearray(n)
        view = memoryview(buf)
        got = 0
        while got < n:
            chunk = self.sock.recv(n - got)
            if not chunk:
                raise ConnectionError("peer closed connection")
            view[got:got + len(chunk)] = chunk
            got += len(chunk)
        return bytes(buf)

    def recv(self):
        """阻塞读取一条消息，返回 (mtype, payload)。对端关闭时抛 ConnectionError。"""
        header = self._recv_exact(HEADER_SIZE)
        length, mtype = HEADER.unpack(header)
        payload = self._recv_exact(length) if length else b""
        return mtype, payload

    # ---------------- 关闭 ----------------
    def close(self):
        self._closed = True
        try:
            self.sock.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass
        try:
            self.sock.close()
        except OSError:
            pass

    @property
    def closed(self) -> bool:
        return self._closed


def parse_json(payload: bytes):
    return json.loads(payload.decode("utf-8"))