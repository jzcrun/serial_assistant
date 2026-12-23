# -*- coding: utf-8 -*-
"""生成「串口收发助手」应用图标资产。

产出：
  assets/icon.svg         彩色主图标（渐变底板 + 白色 glyph）
  assets/icon_light.svg   浅色模式变体（白底 + 深蓝 glyph）
  assets/icon_compact.svg 小尺寸简化版（16/32px 可读）
  assets/icon_256.png     256px 预览
  assets/icon_preview.png 变体与小尺寸展示板
  SerialAssistant.ico     多尺寸 Windows 图标（供 PyInstaller --icon 使用）

渲染依赖：PyQt5(QtSvg)、Pillow（本机均已安装）。
MuPDF 的 SVG 解析器不支持 linearGradient（渐变会退化成黑色），故用 QtSvg。
"""
import io
import os
import struct

from PIL import Image, ImageDraw, ImageFont
from PyQt5.QtCore import QBuffer, QByteArray, QIODevice, Qt
from PyQt5.QtGui import QImage, QPainter
from PyQt5.QtSvg import QSvgRenderer
from PyQt5.QtWidgets import QApplication

_QT_APP = None

ROOT = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(ROOT, "assets")
os.makedirs(ASSETS, exist_ok=True)

# 单一视觉隐喻：端口外框 + 上下相向箭头（TX 发送 / RX 接收）。
# 所有形状共用 512 keyline、同一圆角与描边语言。
FRAME = '  <rect x="96" y="132" width="320" height="244" rx="44" fill="none" stroke="{ink}" stroke-width="{fw}"/>\n'
TX = '  <path d="M168 200 H340 M304 166 L340 200 L304 234" fill="none" stroke="{ink}" stroke-width="{aw}" stroke-linecap="round" stroke-linejoin="round"/>\n'
RX = '  <path d="M344 308 H172 M208 274 L172 308 L208 342" fill="none" stroke="{ink}" stroke-width="{aw}" stroke-linecap="round" stroke-linejoin="round"/>\n'
PINS = ('  <circle cx="176" cy="428" r="15" fill="{ink}" opacity="0.95"/>\n'
        '  <circle cx="256" cy="428" r="15" fill="{ink}" opacity="0.5"/>\n'
        '  <circle cx="336" cy="428" r="15" fill="{ink}" opacity="0.95"/>\n')


def make_svg(mode="color", compact=False):
    """mode: color=渐变底板白 glyph, light=白底深蓝 glyph。compact 用于小尺寸。"""
    light = mode == "light"
    ink = "#0B1437" if light else "#FFFFFF"
    fw = 38 if compact else 26
    aw = 40 if compact else 32

    s = ['<svg xmlns="http://www.w3.org/2000/svg" width="512" height="512" viewBox="0 0 512 512">\n']
    s.append('  <defs>\n')
    s.append('    <linearGradient id="tile" x1="0%" y1="0%" x2="100%" y2="100%">\n'
             '      <stop offset="0%" stop-color="#1E3A8A"/>\n'
             '      <stop offset="52%" stop-color="#2F6BFF"/>\n'
             '      <stop offset="100%" stop-color="#22D3EE"/>\n'
             '    </linearGradient>\n')
    s.append('    <linearGradient id="sheen" x1="0%" y1="0%" x2="0%" y2="100%">\n'
             '      <stop offset="0%" stop-color="#FFFFFF" stop-opacity="0.20"/>\n'
             '      <stop offset="100%" stop-color="#FFFFFF" stop-opacity="0"/>\n'
             '    </linearGradient>\n')
    s.append('  </defs>\n')

    s.append('  <rect width="512" height="512" rx="112" fill="%s"/>\n' %
             ("#FFFFFF" if light else "url(#tile)"))
    if not light:
        s.append('  <path d="M0 112 A112 112 0 0 1 112 0 H400 A112 112 0 0 1 512 112 V288 H0 Z" fill="url(#sheen)"/>\n')
    else:
        s.append('  <rect x="2" y="2" width="508" height="508" rx="110" fill="none" stroke="#E3E9F2" stroke-width="4"/>\n')

    s.append(FRAME.format(ink=ink, fw=fw))
    s.append(TX.format(ink=ink, aw=aw))
    s.append(RX.format(ink=ink, aw=aw))
    if not compact:
        s.append(PINS.format(ink=ink))
    s.append('</svg>\n')
    return "".join(s)


def render(svg_text, size):
    """SVG -> 指定尺寸的 RGBA 图像（QtSvg 渲染，支持渐变与透明通道）。"""
    global _QT_APP
    if _QT_APP is None:
        _QT_APP = QApplication.instance() or QApplication([])
    renderer = QSvgRenderer(QByteArray(svg_text.encode("utf-8")))
    if not renderer.isValid():
        raise RuntimeError("SVG 解析失败")
    qimg = QImage(size, size, QImage.Format_ARGB32_Premultiplied)
    qimg.fill(Qt.transparent)
    painter = QPainter(qimg)
    painter.setRenderHint(QPainter.Antialiasing, True)
    painter.setRenderHint(QPainter.SmoothPixmapTransform, True)
    renderer.render(painter)
    painter.end()
    buf = QBuffer()
    buf.open(QIODevice.WriteOnly)
    qimg.save(buf, "PNG")
    img = Image.open(io.BytesIO(bytes(buf.data()))).convert("RGBA")
    buf.close()
    return img


def save_ico(path, images):
    """手动组装 ICO：每个尺寸独立 PNG 源，避免小尺寸被大图缩放糊掉。

    ICONDIR: reserved(0), type(1), count
    ICONDIRENTRY: w, h, colorCount, reserved, planes(1), bitCount(32), size, offset
    Vista+ 支持 ICO 内嵌 PNG 数据。
    """
    entries = []
    for size in sorted(images):
        buf = io.BytesIO()
        images[size].save(buf, format="PNG")
        entries.append((size, buf.getvalue()))
    n = len(entries)
    out = struct.pack("<HHH", 0, 1, n)
    off = 6 + 16 * n
    for size, data in entries:
        b = size if size < 256 else 0
        out += struct.pack("<BBBBHHII", b, b, 0, 0, 1, 32, len(data), off)
        off += len(data)
    for _, data in entries:
        out += data
    with open(path, "wb") as f:
        f.write(out)
    return [s for s, _ in entries]


def font(sz):
    for p in (r"C:\Windows\Fonts\msyh.ttc", r"C:\Windows\Fonts\segoeui.ttf"):
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, sz)
            except OSError:
                pass
    return ImageFont.load_default()


def preview(color, light, smalls):
    W, H = 1000, 500
    canvas = Image.new("RGB", (W, H), "#EDF2F9")
    d = ImageDraw.Draw(canvas)
    title = font(30)
    label = font(19)
    d.text((48, 30), "串口收发助手 · 应用图标", font=title, fill="#1B2B4B")

    def tile(img, x, y, cap):
        canvas.paste(img, (x, y), img)
        d.text((x, y + img.height + 14), cap, font=label, fill="#5C6B85")

    big = color.resize((256, 256), Image.LANCZOS)
    lite = light.resize((256, 256), Image.LANCZOS)
    tile(big, 48, 100, "彩色主图标")
    tile(lite, 360, 100, "浅色模式变体")

    d.text((690, 100), "小尺寸可读性", font=label, fill="#5C6B85")
    x = 690
    for sz in (64, 32, 16):
        im = smalls[sz]
        y = 156 + (64 - sz) // 2
        canvas.paste(im, (x, y), im)
        d.text((x, 240), "%d px" % sz, font=font(16), fill="#8492A8")
        x += 96
    d.text((48, 430), "端口外框 + 相向箭头 = 串口收发（TX / RX）", font=font(18), fill="#8492A8")
    canvas.save(os.path.join(ASSETS, "icon_preview.png"))


def main():
    svgs = {
        "icon.svg": make_svg("color"),
        "icon_light.svg": make_svg("light"),
        "icon_compact.svg": make_svg("color", compact=True),
    }
    for name, text in svgs.items():
        with open(os.path.join(ASSETS, name), "w", encoding="utf-8") as f:
            f.write(text)

    color = render(svgs["icon.svg"], 512)
    light = render(svgs["icon_light.svg"], 512)
    compact = svgs["icon_compact.svg"]

    color.resize((256, 256), Image.LANCZOS).save(os.path.join(ASSETS, "icon_256.png"))

    sizes = (16, 24, 32, 48, 64, 128, 256)
    images = {}
    for s in sizes:
        images[s] = render(compact, s) if s <= 32 else render(svgs["icon.svg"], s)

    ico = os.path.join(ROOT, "SerialAssistant.ico")
    got = save_ico(ico, images)
    preview(color, light, images)
    print("SVG  :", ", ".join(svgs))
    print("ICO  :", ico, "sizes:", got, "bytes:", os.path.getsize(ico))
    print("PNG  : assets/icon_256.png, assets/icon_preview.png")


if __name__ == "__main__":
    main()
