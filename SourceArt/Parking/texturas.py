import math, os, shutil
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.abspath(__file__))
TEX = os.path.join(ROOT, "Textures")
os.makedirs(TEX, exist_ok=True)
SERIF = "C:/Windows/Fonts/georgiaz.ttf"
SANS = "C:/Windows/Fonts/arialbd.ttf"
RED, CREAM, GREEN, DARK = (158, 42, 34), (238, 228, 200), (70, 110, 72), (58, 46, 38)

for source, target in (("../Carretera/Textures/T_Road_Asphalt", "T_Park_Asphalt"), ("../Carretera/Textures/T_Road_Paving", "T_Park_Paving"),
                       ("../Carretera/Textures/T_Road_Curb", "T_Park_Curb"), ("../Edificio/Textures/T_Edif_Brick", "T_Park_Brick"),
                       ("../Edificio/Textures/T_Edif_Wood", "T_Park_Wood"), ("../Edificio/Textures/T_Edif_Grass", "T_Park_Grass")):
    shutil.copy(os.path.join(ROOT, source + ".png"), os.path.join(TEX, target + ".png"))

def text(d, s, xy, size, color, font=SANS, width=None):
    f = ImageFont.truetype(font, size)
    while width and d.textlength(s, font=f) > width:
        size -= 2
        f = ImageFont.truetype(font, size)
    d.text(xy, s, font=f, fill=color, anchor="mm")

def logo(r):
    s = 512
    im = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    c, R = s/2, s/2 - 6
    d.pieslice((c-R, c-R, c+R, c+R), 90, 270, fill=(190, 112, 38))
    d.pieslice((c-R+34, c-R+34, c+R-34, c+R-34), 90, 270, fill=(236, 190, 86))
    for x, y in ((-90, -130), (-160, -30), (-70, 10), (-130, 95), (-55, 140), (-55, -70)):
        d.ellipse((c+x-30, c+y-30, c+x+30, c+y+30), fill=(150, 44, 32))
    d.pieslice((c-R, c-R, c+R, c+R), -90, 90, fill=(52, 48, 44))
    d.pieslice((c-R+46, c-R+46, c+R-46, c+R-46), -90, 90, fill=(214, 208, 192))
    for i in range(13):
        a = math.radians(-90 + i*15)
        d.line((c, c, c+(R-48)*math.cos(a), c+(R-48)*math.sin(a)), fill=(96, 98, 100), width=5)
    d.ellipse((c-26, c-26, c+26, c+26), fill=(80, 82, 86))
    return im.resize((2*r, 2*r), Image.LANCZOS)

im = Image.new("RGB", (1536, 360), CREAM)
d = ImageDraw.Draw(im)
d.rounded_rectangle((14, 14, 1522, 346), 60, outline=DARK, width=14)
text(d, "PizzaXpress", (768, 132), 190, RED, SERIF, 1350)
text(d, "—  CLIENTES Y REPARTO  —", (768, 272), 84, DARK, width=1300)
im.save(os.path.join(TEX, "T_Park_Arch.png"))

im = Image.new("RGB", (512, 512), CREAM)
im.paste(logo(246), (10, 10), logo(246))
im.save(os.path.join(TEX, "T_Park_Logo.png"))

im = Image.new("RGB", (512, 640), CREAM)
d = ImageDraw.Draw(im)
d.rounded_rectangle((14, 14, 498, 626), 34, outline=GREEN, width=14)
im.paste(logo(120), (136, 40), logo(120))
d.rectangle((40, 232, 472, 318), fill=CREAM)
text(d, "PizzaXpress", (256, 276), 80, RED, SERIF, 420)
text(d, "CUSTOMER", (256, 370), 76, GREEN, width=420)
text(d, "PARKING", (256, 450), 76, GREEN, width=420)
d.polygon([(70, 550), (170, 500), (170, 532), (440, 532), (440, 568), (170, 568), (170, 600)], fill=GREEN)
im.save(os.path.join(TEX, "T_Park_Sign.png"))

im = Image.new("RGB", (640, 400), CREAM)
d = ImageDraw.Draw(im)
d.rounded_rectangle((12, 12, 628, 388), 28, outline=DARK, width=10)
text(d, "PARKING", (320, 108), 120, DARK, width=560)
text(d, "RESERVED FOR", (320, 224), 64, DARK, width=540)
text(d, "CUSTOMERS", (320, 312), 72, DARK, width=540)
im.save(os.path.join(TEX, "T_Park_Board.png"))
