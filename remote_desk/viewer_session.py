"""主控端会话逻辑（无界面）：接收屏幕帧、发送鼠标键盘、同步剪贴板、发送文件。"""
import threading

from . import protocol, net, clipboard


class ViewerSession:
    def __init__(self, conn: net.Conn, on_frame, on_hello=None, on_close=None):
        self.conn = conn
        self.on_frame = on_frame
        self.on_hello = on_hello or (lambda info: None)
        self.on_close = on_close or (lambda: None)
        self._stop = threading.Event()

    def start(self):
        self.conn.send(protocol.MSG_PING)
        threading.Thread(target=self._recv_loop, daemon=True).start()

    def _recv_loop(self):
        while not self._stop.is_set():
            try:
                mt, payload = self.conn.recv()
            except (ConnectionError, OSError):
                break
            if mt == protocol.MSG_FRAME:
                self.on_frame(payload)
            elif mt == protocol.MSG_HELLO:
                self.on_hello(net.parse_json(payload))
            elif mt == protocol.MSG_CLIP:
                clipboard.set_text(payload.decode("utf-8", "ignore"))
        self.on_close()

    def send_mouse(self, msg: dict):
        try:
            self.conn.send(protocol.MSG_MOUSE, msg)
        except (ConnectionError, OSError):
            pass

    def send_key(self, vk: int, down: bool):
        if vk <= 0:
            return
        try:
            self.conn.send(protocol.MSG_KEY, {"vk": vk, "down": down})
        except (ConnectionError, OSError):
            pass

    def send_file(self, name: str, data: bytes, chunk: int = 32 * 1024):
        try:
            self.conn.send(protocol.MSG_FILE_META, {"name": name, "size": len(data)})
            for i in range(0, len(data), chunk):
                self.conn.send(protocol.MSG_FILE_CHUNK, data[i:i + chunk])
            self.conn.send(protocol.MSG_FILE_END, b"")
        except (ConnectionError, OSError):
            pass

    def stop(self):
        self._stop.set()
        self.conn.close()