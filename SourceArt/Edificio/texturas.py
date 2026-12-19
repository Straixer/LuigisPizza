import os, random, shutil
from PIL import Image, ImageChops, ImageDraw

ROOT = os.path.dirname(os.path.abspath(__file__))
TEX = os.path.join(ROOT, "Textures")
os.makedirs(TEX, exist_ok=True)
random.seed(13)
S = 512

def shade(c, k):
    return tuple(max(0, min(255, int(v + k))) for v in c)

def save(im, name, noise):
    n = Image.effect_noise((S, S), noise)
    ImageChops.add(im, Image.merge("RGB", [n]*3), 1.0, -128).save(os.path.join(TEX, name + ".png"))

im = Image.new("RGB", (S, S), (188, 168, 146))
d = ImageDraw.Draw(im)
rows, cols = 16, 5
h, w = S/rows, S/cols
for j in range(rows):
    off = (j % 2)*w/2
    tones = [random.choice((-22, -10, -4, 0, 6, 12, 18)) for _ in range(cols)]
    for i in range(-1, cols + 1):
        x = i*w + off
        d.rectangle((x+3, j*h+3, x+w-3, (j+1)*h-3), fill=shade((166, 80, 58), tones[i % cols]))
save(im, "T_Edif_Brick", 24)

for source, target in (("T_Plaza_Stone", "T_Edif_Stone"), ("T_Plaza_Cobble", "T_Edif_Paving"),
                       ("T_Plaza_Grass", "T_Edif_Grass"), ("T_Plaza_Wood", "T_Edif_Wood"), ("T_Plaza_Carved", "T_Edif_Carved")):
    shutil.copy(os.path.join(ROOT, "..", "Plaza", "Textures", source + ".png"), os.path.join(TEX, target + ".png"))
