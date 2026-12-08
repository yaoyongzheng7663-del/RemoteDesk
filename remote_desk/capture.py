"""屏幕采集：抓屏 + 缩放 + JPEG 压缩。

使用 Pillow 的 ImageGrab（Windows 下底层为 BitBlt）。
"""

import io
from dataclasses import dataclass

from PIL import ImageGrab

try:  # Pillow >= 9 支持 LANCZOS 顶级常量
    from PIL.Image import Resampling
    _RESAMPLE = Resampling.BILINEAR
except Exception:  # 旧版本兜底
    _RESAMPLE = 1


@dataclass
class Frame:
    jpeg: bytes          # 压缩后的 JPEG 数据
    frame_w: int         # 缩放后宽度（即发送给主控端的画面尺寸）
    frame_h: int
    screen_w: int        # 被控端原始屏幕宽度
    screen_h: int


class ScreenCapture:
    def __init__(self, scale: float = 0.6, quality: int = 60):
        """scale: 缩放比例(0~1)；quality: JPEG 质量(1~95)。"""
        self.scale = max(0.1, min(1.0, scale))
        self.quality = max(10, min(95, quality))

    def grab(self) -> Frame:
        im = ImageGrab.grab()  # 主屏，RGB
        screen_w, screen_h = im.size

        if self.scale < 1.0:
            new_w = max(2, int(screen_w * self.scale))
            new_h = max(2, int(screen_h * self.scale))
            im = im.resize((new_w, new_h), _RESAMPLE)
        frame_w, frame_h = im.size

        buf = io.BytesIO()
        im.save(buf, format="JPEG", quality=self.quality)
        return Frame(buf.getvalue(), frame_w, frame_h, screen_w, screen_h)