"""主控端（Viewer）Web 界面入口：浏览器显示 MJPEG 实时画面，回传鼠标键盘，支持上传文件。

用浏览器连接（无需安装任何 GUI 库）:
    直连:   python -m remote_desk.viewer --target 被控端IP:8000
    中继:   python -m remote_desk.viewer --target 中继IP:9000 --room myroom
浏览器会自动打开 http://127.0.0.1:8080
"""
import argparse
import json
import socket
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs, unquote

from . import net
from .viewer_session import ViewerSession


class FrameQueue:
    """保存最新一帧，供多个 MJPEG 消费者阻塞取帧。"""

    def __init__(self):
        self._cond = threading.Condition()
        self._frame = None
        self._seq = 0

    def put(self, jpeg: bytes):
        with self._cond:
            self._frame = jpeg
            self._seq += 1
            self._cond.notify_all()

    def get(self, last_seq: int):
        with self._cond:
            while self._seq == last_seq:
                self._cond.wait()
            return self._frame, self._seq


PAGE = """<!doctype html>
<html><head><meta charset="utf-8"><title>RemoteDesk</title>
<style>
  html,body{margin:0;height:100%;background:#000;overflow:hidden}
  body{display:flex;align-items:center;justify-content:center}
  #screen{max-width:100vw;max-height:100vh;display:block;cursor:crosshair;outline:none;user-select:none}
  #hud{position:fixed;left:8px;top:8px;color:#9f9;font:12px monospace;background:#000a;padding:3px 8px;border-radius:4px}
  #tool{position:fixed;right:8px;top:8px;background:#000a;padding:4px 8px;border-radius:4px}
  #tool a{color:#9cf;font:12px monospace}
</style></head>
<body>
<img id="screen" src="/stream" draggable="false" tabindex="0">
<div id="hud">RemoteDesk — 点击画面后可用键盘</div>
<div id="tool"><input id="fil" type="file" title="上传文件到被控端"></div>
<script>
const img = document.getElementById('screen');
function post(o){
  fetch('/input',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(o)}).catch(()=>{});
}
function norm(e){
  const r = img.getBoundingClientRect();
  return {nx:(e.clientX-r.left)/r.width, ny:(e.clientY-r.top)/r.height};
}
const BTN = {0:'left',1:'middle',2:'right'};
let lastMove = 0;
img.addEventListener('mousemove', e=>{
  const t = performance.now();
  if (t - lastMove < 15) return;
  lastMove = t;
  const p = norm(e);
  post({t:'mouse', data:{action:'move', nx:p.nx, ny:p.ny}});
});
img.addEventListener('mousedown', e=>{
  const p = norm(e);
  post({t:'mouse', data:{action:'down', button:BTN[e.button]||'left', nx:p.nx, ny:p.ny}});
  img.focus(); e.preventDefault();
});
img.addEventListener('mouseup', e=>{
  post({t:'mouse', data:{action:'up', button:BTN[e.button]||'left'}});
});
img.addEventListener('wheel', e=>{
  post({t:'mouse', data:{action:'wheel', delta: e.deltaY>0 ? -120 : 120}});
  e.preventDefault();
}, {passive:false});
img.addEventListener('contextmenu', e=>e.preventDefault());
window.addEventListener('keydown', e=>{
  post({t:'key', vk:e.keyCode, down:true});
  if (e.keyCode===116 || e.keyCode===9) e.preventDefault();
});
window.addEventListener('keyup', e=>{ post({t:'key', vk:e.keyCode, down:false}); });

document.getElementById('fil').addEventListener('change', function(){
  const f = this.files[0]; if(!f) return;
  fetch('/upload?name='+encodeURIComponent(f.name), {
    method:'POST', headers:{'Content-Type':'application/octet-stream'}, body:f
  }).catch(()=>{});
});
</script>
</body></html>"""


class Handler(BaseHTTPRequestHandler):
    fq: FrameQueue = None
    session: ViewerSession = None

    def log_message(self, *a):
        pass

    def do_GET(self):
        if self.path == "/" or self.path.startswith("/index"):
            body = PAGE.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        elif self.path.startswith("/stream"):
            self._stream()
        else:
            self.send_error(404)

    def _stream(self):
        self.send_response(200)
        self.send_header("Content-Type", "multipart/x-mixed-replace; boundary=frame")
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        last = 0
        try:
            while True:
                jpeg, last = Handler.fq.get(last)
                self.wfile.write(b"--frame\r\n")
                self.wfile.write(b"Content-Type: image/jpeg\r\n")
                self.wfile.write(("Content-Length: %d\r\n\r\n" % len(jpeg)).encode())
                self.wfile.write(jpeg)
                self.wfile.write(b"\r\n")
                self.wfile.flush()
        except (BrokenPipeError, ConnectionResetError, OSError):
            return

    def do_POST(self):
        url = urlparse(self.path)
        length = int(self.headers.get("Content-Length", 0))
        raw = self.rfile.read(length)
        if url.path == "/input":
            try:
                msg = json.loads(raw)
                self._dispatch(msg)
            except Exception:
                pass
        elif url.path == "/upload":
            name = unquote(parse_qs(url.query).get("name", ["file"])[0])
            s = Handler.session
            if s:
                s.send_file(name, raw)
        else:
            self.send_error(404)
            return
        self.send_response(204)
        self.end_headers()

    def _dispatch(self, msg):
        s = Handler.session
        if not s:
            return
        t = msg.get("t")
        if t == "mouse":
            s.send_mouse(msg["data"])
        elif t == "key":
            s.send_key(int(msg["vk"]), bool(msg["down"]))


def main():
    ap = argparse.ArgumentParser(description="RemoteDesk 主控端(Web)")
    ap.add_argument("--target", required=True, help="被控端 ip:port，或中继 ip:port")
    ap.add_argument("--room", default="", help="中继房间号（直连留空）")
    ap.add_argument("--webport", type=int, default=8080, help="本地网页端口")
    a = ap.parse_args()

    ip, port = a.target.rsplit(":", 1)
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        s.connect((ip, int(port)))
    except Exception as e:
        print(f"[viewer] 连接目标失败: {e}", flush=True)
        return
    if a.room:
        s.sendall((a.room + "\n").encode("utf-8"))

    fq = FrameQueue()
    sess = ViewerSession(net.Conn(s), on_frame=fq.put)
    sess.start()

    Handler.fq = fq
    Handler.session = sess

    httpd = ThreadingHTTPServer(("127.0.0.1", a.webport), Handler)
    url = f"http://127.0.0.1:{a.webport}"
    print(f"[viewer] 已连接 {a.target}" + (f" 房间 '{a.room}'" if a.room else ""), flush=True)
    print(f"[viewer] 在浏览器打开: {url}", flush=True)
    try:
        webbrowser.open(url)
    except Exception:
        pass
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        sess.stop()
        httpd.shutdown()
        print("[viewer] 已退出", flush=True)


if __name__ == "__main__":
    main()