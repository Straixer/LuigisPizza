import math, os, shutil
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.abspath(__file__))
TEX = os.path.join(ROOT, "Textures")
os.makedirs(TEX, exist_ok=True)
FONT = "C:/Windows/Fonts/arialbd.ttf"
RED, CREAM, GREEN = (122, 22, 24), (236, 224, 194), (62, 104, 62)

def fit(draw, lines, box, color, spacing=1.12):
    x0, y0, x1, y1 = box
    size = 400
    while True:
        font = ImageFont.truetype(FONT, size)
        w = max(draw.textlength(t, font=font) for t in lines)
        if w <= x1 - x0 and size * spacing * len(lines) <= y1 - y0:
            break
        size -= 2
    top = (y0 + y1) / 2 - size * spacing * len(lines) / 2
    for i, t in enumerate(lines):
        draw.text(((x0 + x1) / 2, top + size * spacing * (i + 0.5)), t, font=font, fill=color, anchor="mm")

im = Image.new("RGB", (1024, 512), RED)
d = ImageDraw.Draw(im)
d.ellipse((14, 10, 1010, 502), fill=CREAM)
d.ellipse((34, 28, 990, 484), outline=GREEN, width=10)
fit(d, ["PizzaXpress"], (110, 140, 914, 372), RED)
im.save(os.path.join(TEX, "T_Moto_Tank.png"))

im = Image.new("RGB", (1024, 128), CREAM)
d = ImageDraw.Draw(im)
d.rectangle((0, 0, 1024, 10), fill=GREEN)
d.rectangle((0, 118, 1024, 128), fill=GREEN)
fit(d, ["DELIVERY #1"], (180, 12, 844, 116), RED)
im.save(os.path.join(TEX, "T_Moto_Fender.png"))

def stripes(w, h):
    im = Image.new("RGB", (w, h), CREAM)
    d = ImageDraw.Draw(im)
    for a, b in ((0, 0.14), (0.86, 1.0)):
        d.rectangle((0, a * h, w, b * h), fill=RED)
    for y in (0.18, 0.82):
        d.rectangle((0, y * h - 5, w, y * h + 5), fill=GREEN)
    return im, d

im, d = stripes(1024, 614)
fit(d, ["HOT & FRESH", "DELIVERY"], (214, 140, 810, 470), RED)
im.save(os.path.join(TEX, "T_Moto_Box.png"))

im, d = stripes(1024, 666)
cx, cy, r = 512, 333, 190
d.pieslice((cx - r, cy - r, cx + r, cy + r), 90, 270, fill=(226, 158, 40))
d.pieslice((cx - r + 30, cy - r + 30, cx + r - 30, cy + r - 30), 90, 270, fill=(240, 200, 92))
for x, y in ((-70, -100), (-120, -20), (-50, 10), (-100, 70), (-40, 110), (-45, -55)):
    d.ellipse((cx + x - 24, cy + y - 24, cx + x + 24, cy + y + 24), fill=(160, 40, 30))
d.arc((cx - r, cy - r, cx + r, cy + r), 270, 90, fill=(40, 38, 36), width=30)
d.arc((cx - r + 34, cy - r + 34, cx + r - 34, cy + r - 34), 270, 90, fill=(120, 124, 128), width=8)
for i in range(9):
    a = math.radians(-90 + i * 22.5)
    d.line((cx, cy, cx + (r - 36) * math.cos(a), cy + (r - 36) * math.sin(a)), fill=(90, 94, 98), width=6)
d.ellipse((cx - 16, cy - 16, cx + 16, cy + 16), fill=(70, 72, 76))
im.save(os.path.join(TEX, "T_Moto_Logo.png"))

im = Image.new("RGB", (512, 512), (178, 134, 86))
d = ImageDraw.Draw(im)
d.ellipse((60, 60, 452, 452), outline=RED, width=14)
fit(d, ["Pizza", "Xpress"], (110, 150, 402, 362), RED)
im.save(os.path.join(TEX, "T_Moto_Carton.png"))
