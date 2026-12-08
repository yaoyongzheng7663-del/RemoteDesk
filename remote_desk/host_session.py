"""被控端会话逻辑（无界面）：采集发送屏幕、接收注入输入、同步剪贴板、接收文件。"""
import os
import socket
import threading
import time

from . import protocol, net, capture, input_inject, clipboard


def get_local_ip() -> str:
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "127.0.0.1"


class HostSession:
    def __init__(self, conn: net.Conn, fps=15, scale=0.6, quality=60, on_status=None):
        self.conn = conn
        self.cap = capture.ScreenCapture(scale=scale, quality=quality)
        self.fps = fps
        self.on_status = on_status or (lambda s: None)
        self._stop = threading.Event()
        self._clip_lock = threading.Lock()
        self._last_clip = ""
        self._streaming = False
        # 文件接收
        self._recv_fh = None
        self._save_dir = os.path.join(os.getcwd(), "downloads")
        self._file_names = []

    def start(self):
        fr = self.cap.grab()
        self.conn.send(protocol.MSG_HELLO, {
            "screen_w": fr.screen_w, "screen_h": fr.screen_h,
            "frame_w": fr.frame_w, "frame_h": fr.frame_h,
        })
        threading.Thread(target=self._recv_loop, daemon=True).start()
        threading.Thread(target=self._clip_loop, daemon=True).start()
        self.on_status("已连接，等待主控端请求画面…")

    def _screen_loop(self):
        interval = 1.0 / max(1, self.fps)
        while not self._stop.is_set():
            t0 = time.time()
            try:
                fr = self.cap.grab()
                self.conn.send(protocol.MSG_FRAME, fr.jpeg)
            except (ConnectionError, OSError):
                break
            time.sleep(max(0.001, interval - (time.time() - t0)))
        self.stop()

    def _recv_loop(self):
        while not self._stop.is_set():
            try:
                mt, payload = self.conn.recv()
            except (ConnectionError, OSError):
                break
            if mt == protocol.MSG_MOUSE:
                input_inject.handle_mouse(net.parse_json(payload))
            elif mt == protocol.MSG_KEY:
                j = net.parse_json(payload)
                input_inject.key_event(j["vk"], j["down"])
            elif mt == protocol.MSG_CLIP:
                txt = payload.decode("utf-8", "ignore")
                with self._clip_lock:
                    self._last_clip = txt
                clipboard.set_text(txt)
            elif mt == protocol.MSG_FILE_META:
                self._recv_file_meta(net.parse_json(payload))
            elif mt == protocol.MSG_FILE_CHUNK:
                if self._recv_fh:
                    self._recv_fh.write(payload)
            elif mt == protocol.MSG_FILE_END:
                self._recv_file_finish()
            elif mt == protocol.MSG_PING:
                if not self._streaming:
                    self._streaming = True
                    threading.Thread(target=self._screen_loop, daemon=True).start()
                    self.on_status("主控端已接入，正在传输画面")
        self._recv_file_finish()
        self.stop()

    def _recv_file_meta(self, info: dict):
        self._recv_file_finish()
        name = os.path.basename(info.get("name", "file"))
        os.makedirs(self._save_dir, exist_ok=True)
        path = os.path.join(self._save_dir, name)
        self._recv_fh = open(path, "wb")
        self._file_names.append(path)
        self.on_status(f"正在接收文件: {name}")

    def _recv_file_finish(self):
        if self._recv_fh:
            try:
                self._recv_fh.close()
            except OSError:
                pass
            self._recv_fh = None
            self.on_status("文件接收完成")

    def _clip_loop(self):
        while not self._stop.is_set():
            time.sleep(0.5)
            txt = clipboard.get_text()
            if txt is None:
                continue
            with self._clip_lock:
                if txt == self._last_clip:
                    continue
                self._last_clip = txt
            try:
                self.conn.send(protocol.MSG_CLIP, txt)
            except (ConnectionError, OSError):
                break

    def stop(self):
        if self._stop.is_set():
            return
        self._stop.set()
        self._recv_file_finish()
        self.conn.close()
        self.on_status("连接已断开")