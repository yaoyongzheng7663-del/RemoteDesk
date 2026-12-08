"""线上消息帧协议。

帧结构: [payload 长度: 4 字节大端][消息类型: 1 字节][payload]

所有数值型字段使用 JSON 序列化，屏幕帧用 JPEG 原始字节。
"""

import struct

# ---- 消息类型 ----
MSG_HELLO = 0x01       # 握手：json {screen_w, screen_h, frame_w, frame_h}
MSG_FRAME = 0x02       # 屏幕帧：JPEG 字节
MSG_MOUSE = 0x03       # 鼠标：json {action, nx, ny, button, delta}
MSG_KEY = 0x04         # 键盘：json {vk, down}
MSG_CLIP = 0x05        # 剪贴板：utf-8 文本
MSG_FILE_META = 0x06   # 文件元信息：json {name, size}
MSG_FILE_CHUNK = 0x07  # 文件分块：原始字节
MSG_FILE_END = 0x08    # 文件结束
MSG_PING = 0x09        # 保活/心跳

# 头部: 长度(4字节大端) + 类型(1字节)
HEADER = struct.Struct(">IB")
HEADER_SIZE = HEADER.size

# 鼠标动作
MOUSE_MOVE = "move"
MOUSE_DOWN = "down"
MOUSE_UP = "up"
MOUSE_WHEEL = "wheel"

# 鼠标按键
BUTTON_LEFT = "left"
BUTTON_RIGHT = "right"
BUTTON_MIDDLE = "middle"