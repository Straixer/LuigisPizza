import os, random
from PIL import Image, ImageChops, ImageDraw, ImageFilter

ROOT = os.path.dirname(os.path.abspath(__file__))
TEX = os.path.join(ROOT, "Textures")
os.makedirs(TEX, exist_ok=True)
random.seed(7)

def grain(size, base, amp, blotch=0):
    im = Image.new("RGB", (size, size), base)
    noise = Image.effect_noise((size, size), amp * 3).point(lambda v: 128 + (v - 128) // 3)
    im = ImageChops.add(im, Image.merge("RGB", [noise] * 3), 1.0, -128)
    if blotch:
        low = Image.effect_noise((16, 16), 60)
        tiled = Image.new("L", (48, 48))
        for i in range(3):
            for j in range(3):
                tiled.paste(low, (i * 16, j * 16))
        big = tiled.resize((size * 3, size * 3), Image.BICUBIC).crop((size, size, size * 2, size * 2))
        big = big.point(lambda v: int(128 + (v - 128) * blotch))
        im = ImageChops.add(im, Image.merge("RGB", [big] * 3), 1.0, -128)
    return im

def speckle(im, n, colors, r):
    d = ImageDraw.Draw(im)
    w, h = im.size
    for _ in range(n):
        x, y, s = random.random() * w, random.random() * h, random.uniform(0.6, r)
        d.ellipse((x - s, y - s, x + s, y + s), fill=random.choice(colors))

im = grain(1024, (78, 78, 77), 10, 0.07)
speckle(im, 5200, [(96, 96, 94), (62, 62, 62), (112, 110, 106)], 2.2)
d = ImageDraw.Draw(im)
for start in ((150, 180), (640, 560)):
    x, y = start
    for i in range(26):
        nx, ny = x + random.uniform(4, 16), y + random.uniform(-12, 14)
        d.line((x, y, nx, ny), fill=(48, 48, 48), width=2)
        if i % 9 == 4:
            d.line((x, y, x + 12, y + 30), fill=(56, 56, 56), width=1)
        x, y = nx, ny
im.save(os.path.join(TEX, "T_Road_Asphalt.png"))

im = grain(1024, (214, 198, 166), 6)
d = ImageDraw.Draw(im)
for i in range(4):
    for j in range(4):
        x, y = i * 256, j * 256
        tone = random.randint(-9, 9)
        patch = im.crop((x, y, x + 256, y + 256)).point(lambda v: max(0, min(255, v + tone)))
        im.paste(patch, (x, y))
        d.rectangle((x, y, x + 255, y + 255), outline=(150, 138, 114), width=4)
im.save(os.path.join(TEX, "T_Road_Paving.png"))

im = grain(512, (172, 170, 165), 9, 0.08)
speckle(im, 1800, [(120, 118, 114), (205, 203, 198)], 2.0)
ImageDraw.Draw(im).rectangle((0, 0, 4, 512), fill=(112, 110, 106))
im.save(os.path.join(TEX, "T_Road_Curb.png"))

im = grain(512, (112, 138, 68), 14, 0.3)
d = ImageDraw.Draw(im)
for _ in range(2600):
    x, y = random.random() * 512, random.random() * 512
    d.line((x, y, x + random.uniform(-4, 4), y - random.uniform(4, 11)), fill=random.choice([(92, 118, 52), (138, 164, 84), (150, 170, 96)]), width=2)
im.save(os.path.join(TEX, "T_Road_Grass.png"))

im = grain(512, (214, 170, 74), 6)
d = ImageDraw.Draw(im)
for i in range(8):
    for j in range(8):
        x, y = 32 + i * 64, 32 + j * 64
        d.ellipse((x - 17, y - 14, x + 19, y + 22), fill=(166, 126, 48))
        d.ellipse((x - 19, y - 19, x + 17, y + 17), fill=(232, 192, 98))
im.save(os.path.join(TEX, "T_Road_Tactile.png"))
