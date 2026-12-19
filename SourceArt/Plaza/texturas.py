import os, random
from PIL import Image, ImageChops, ImageDraw, ImageFilter

ROOT = os.path.dirname(os.path.abspath(__file__))
TEX = os.path.join(ROOT, "Textures")
os.makedirs(TEX, exist_ok=True)
random.seed(5)
S = 512

def shade(c, k):
    return tuple(max(0, min(255, int(v + k))) for v in c)

def grain(im, amount):
    n = Image.effect_noise((S, S), amount)
    return ImageChops.add(im, Image.merge("RGB", [n]*3), 1.0, -128)

def blocks(name, rows, cols, base, joint, var, gap, radius, noise):
    im = Image.new("RGB", (S, S), joint)
    d = ImageDraw.Draw(im)
    h = S / rows
    w = S / cols
    for j in range(rows):
        off = (j % 2) * w / 2
        tones = [random.uniform(-var, var) for _ in range(cols)]
        for i in range(-1, cols + 1):
            x = i*w + off
            d.rounded_rectangle((x+gap, j*h+gap, x+w-gap, (j+1)*h-gap), radius=radius, fill=shade(base, tones[i % cols]))
    grain(im, noise).save(os.path.join(TEX, name + ".png"))

blocks("T_Plaza_Cobble", 8, 6, (170, 160, 142), (112, 104, 90), 18, 3, 16, 18)
blocks("T_Plaza_Stone", 4, 2, (200, 184, 150), (138, 124, 100), 12, 2, 6, 16)
blocks("T_Plaza_Carved", 1, 1, (206, 194, 166), (206, 194, 166), 0, 0, 0, 22)

def speckle(name, base, dots, n, r0, r1, noise):
    im = Image.new("RGB", (S, S), base)
    d = ImageDraw.Draw(im)
    for _ in range(n):
        x, y = random.uniform(0, S), random.uniform(0, S)
        r = random.uniform(r0, r1)
        c = random.choice(dots)
        for dx in (-S, 0, S):
            for dy in (-S, 0, S):
                d.ellipse((x+dx-r, y+dy-r*0.7, x+dx+r, y+dy+r*0.7), fill=c)
    grain(im, noise).save(os.path.join(TEX, name + ".png"))

speckle("T_Plaza_Gravel", (202, 180, 142), [(182, 160, 122), (218, 198, 162), (160, 140, 108)], 2600, 1.5, 4.5, 20)
speckle("T_Plaza_Grass", (104, 142, 60), [(88, 126, 48), (124, 160, 72), (96, 134, 54), (140, 168, 80)], 3800, 1.5, 5, 24)

im = Image.new("RGB", (S, S), (150, 96, 54))
d = ImageDraw.Draw(im)
for _ in range(230):
    y = random.uniform(0, S)
    x = random.uniform(-100, S)
    d.line((x, y, x + random.uniform(60, 420), y + random.uniform(-4, 4)), fill=shade((150, 96, 54), random.uniform(-38, 26)), width=random.randint(1, 4))
grain(im.filter(ImageFilter.GaussianBlur(0.6)), 14).save(os.path.join(TEX, "T_Plaza_Wood.png"))
