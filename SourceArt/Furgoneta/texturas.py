import math, os, random
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

ROOT = os.path.dirname(os.path.abspath(__file__))
TEX = os.path.join(ROOT, "Textures")
os.makedirs(TEX, exist_ok=True)
random.seed(11)

CREAM, RED, WHITE = (226, 212, 180), (168, 66, 52), (240, 232, 214)
SERIF = "C:/Windows/Fonts/georgiaz.ttf"
SANS = "C:/Windows/Fonts/arialbd.ttf"
PXM = 420

class Sheet:
    def __init__(self, umin, umax, zmin, zmax, base=CREAM):
        self.umin, self.zmax = umin, zmax
        self.size = (int((umax-umin)*PXM), int((zmax-zmin)*PXM))
        self.im = Image.new("RGB", self.size, base)

    def p(self, u, z):
        return ((u - self.umin)*PXM, (self.zmax - z)*PXM)

    def draw(self):
        return ImageDraw.Draw(self.im)

    def poly(self, pts, color):
        self.draw().polygon([self.p(*q) for q in pts], fill=color)

    def rect(self, u0, u1, z0, z1, color):
        self.poly([(u0, z0), (u1, z0), (u1, z1), (u0, z1)], color)

    def line(self, pts, color, width=0.008):
        self.draw().line([self.p(*q) for q in pts], fill=color, width=max(1, int(width*PXM)), joint="curve")

    def outline(self, u0, u1, z0, z1, color=(92, 78, 62), width=0.009, radius=0.05):
        a, b = self.p(u0, z1), self.p(u1, z0)
        d = self.draw()
        d.rounded_rectangle((*a, *b), radius=radius*PXM, outline=color, width=max(1, int(width*PXM)))
        d.rounded_rectangle((a[0]+4, a[1]+4, b[0]+4, b[1]+4), radius=radius*PXM, outline=(244, 236, 214), width=2)

    def text(self, s, u, z, height, color, font=SANS, width=None):
        size = int(height*PXM)
        f = ImageFont.truetype(font, size)
        while width and self.draw().textlength(s, font=f) > width*PXM:
            size -= 2
            f = ImageFont.truetype(font, size)
        self.draw().text(self.p(u, z), s, font=f, fill=color, anchor="mm")

    def blend(self, color, mask):
        self.im.paste(Image.new("RGB", self.size, color), (0, 0), mask)

    def rust(self, u, z, ru, rz, strength=1.0):
        ru, rz = ru*0.85, rz*0.75
        cx, cy = self.p(u, z)
        w, h = int(ru*PXM*4) + 4, int(rz*PXM*4) + 4
        shape = Image.new("L", (w, h), 0)
        ImageDraw.Draw(shape).ellipse((w/2-ru*PXM, h/2-rz*PXM, w/2+ru*PXM, h/2+rz*PXM), fill=255)
        shape = shape.filter(ImageFilter.GaussianBlur(min(ru, rz)*PXM*0.55))
        layers = Image.new("L", (w, h), 128)
        for cell, amp in ((34, 0.55), (12, 0.3), (4, 0.15)):
            n = Image.effect_noise((max(2, w//cell), max(2, h//cell)), 75).resize((w, h), Image.BICUBIC)
            layers = ImageChops.add(layers, n.point(lambda v: int(128 + (v-128)*amp*2.4)), 1.0, -128)
        field = ImageChops.add(shape, layers, 1.0, -176)
        field = ImageChops.multiply(field, shape.point(lambda v: min(255, v*3)))
        x, y = int(cx-w/2), int(cy-h/2)
        for thr, color, a in ((48, (184, 146, 106), 0.5), (92, (146, 84, 42), 0.85), (142, (100, 52, 28), 0.9)):
            mask = field.point(lambda v: int(255*a*strength) if v > thr else 0).filter(ImageFilter.GaussianBlur(0.8))
            self.im.paste(Image.new("RGB", (w, h), color), (x, y), mask)

    def streaks(self, u0, u1, z, n, length):
        mask = Image.new("L", self.size, 0)
        d = ImageDraw.Draw(mask)
        for _ in range(n):
            u = random.uniform(u0, u1)
            a = self.p(u, z + random.uniform(-0.02, 0.02))
            b = self.p(u + random.uniform(-0.008, 0.008), z - random.uniform(0.3, 1.0)*length)
            d.line((a, b), fill=random.randint(50, 120), width=random.randint(2, 6))
        self.blend((134, 84, 48), mask.filter(ImageFilter.GaussianBlur(2)))

    def scratches(self, n, u0, u1, z0, z1):
        d = self.draw()
        for _ in range(n):
            u, z = random.uniform(u0, u1), random.uniform(z0, z1)
            du = random.uniform(0.02, 0.12)*random.choice((-1, 1))
            dz = random.uniform(-0.03, 0.03)
            d.line((self.p(u, z), self.p(u+du, z+dz)), fill=random.choice([(246, 240, 224), (150, 136, 112), (120, 110, 96)]), width=random.randint(1, 3))

    def dent(self, u, z, r):
        for off, color, a in ((0.35, (120, 104, 82), 100), (-0.35, (255, 250, 232), 120)):
            mask = Image.new("L", self.size, 0)
            x, y = self.p(u + off*r*0.5, z - off*r*0.5)
            ImageDraw.Draw(mask).ellipse((x-r*PXM, y-r*PXM*0.6, x+r*PXM, y+r*PXM*0.6), fill=a)
            self.blend(color, mask.filter(ImageFilter.GaussianBlur(r*PXM*0.3)))

    def grime(self, z0, z1, top=0, bottom=120):
        col = Image.new("L", (1, self.size[1]), 0)
        for y in range(self.size[1]):
            z = self.zmax - y/PXM
            t = min(1.0, max(0.0, (z1 - z)/(z1 - z0)))
            col.putpixel((0, y), int(top + (bottom - top)*t*t))
        noise = Image.effect_noise((self.size[0]//14, self.size[1]//14), 70).resize(self.size, Image.BICUBIC)
        self.blend((128, 104, 78), ImageChops.multiply(col.resize(self.size), noise.point(lambda v: min(255, v*2))))

    def mottle(self, amount=26):
        noise = Image.effect_noise((self.size[0]//40, self.size[1]//40), 80).resize(self.size, Image.BICUBIC)
        self.blend((188, 166, 128), noise.point(lambda v: int(max(0, v-128)*amount/32)))
        fine = Image.effect_noise(self.size, 26).point(lambda v: 128 + (v-128)//4)
        self.im = ImageChops.add(self.im, Image.merge("RGB", [fine]*3), 1.0, -128)

    def logo(self, u, z, r, mirrored=False):
        s = 512
        im = Image.new("RGBA", (s, s), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        c, R = s/2, s/2 - 6
        d.pieslice((c-R, c-R, c+R, c+R), 90, 270, fill=(196, 118, 40))
        d.pieslice((c-R+34, c-R+34, c+R-34, c+R-34), 90, 270, fill=(236, 190, 86))
        for x, y in ((-90, -130), (-160, -30), (-70, 10), (-130, 95), (-55, 140), (-55, -70)):
            d.ellipse((c+x-30, c+y-30, c+x+30, c+y+30), fill=(150, 44, 32))
        for a in range(90, 271, 45):
            d.line((c, c, c+(R-34)*math.cos(math.radians(a)), c+(R-34)*math.sin(math.radians(a))), fill=(176, 122, 50), width=4)
        d.pieslice((c-R, c-R, c+R, c+R), -90, 90, fill=(52, 48, 44))
        d.pieslice((c-R+46, c-R+46, c+R-46, c+R-46), -90, 90, fill=(214, 208, 192))
        for i in range(13):
            a = math.radians(-90 + i*15)
            d.line((c, c, c+(R-48)*math.cos(a), c+(R-48)*math.sin(a)), fill=(96, 98, 100), width=5)
        d.ellipse((c-26, c-26, c+26, c+26), fill=(80, 82, 86))
        size = int(2*r*PXM)
        im = im.resize((size, size), Image.LANCZOS)
        x, y = self.p(u, z)
        self.im.paste(im, (int(x-size/2), int(y-size/2)), im)

    def save(self, name):
        self.im.save(os.path.join(TEX, name + ".png"))

# u en los laterales = metros desde el extremo izquierdo visto de frente a ese lado
def side(name, right):
    s = Sheet(-2.4, 2.4, 0, 2.1)
    X = (lambda x: x) if right else (lambda x: -x)
    def span(a, b):
        return tuple(sorted((X(a), X(b))))
    s.mottle()
    s.rect(*span(-2.4, 2.4), 1.10, 1.36, RED)
    s.poly([(X(x), z) for x, z in ((2.4, 1.10), (2.4, 1.36), (2.02, 1.40), (1.45, 1.93), (1.02, 1.93), (0.70, 1.36))], RED)
    s.rect(*span(-2.4, 1.3), 1.86, 2.1, (214, 196, 164))
    s.outline(*span(0.64, 1.80), 0.52, 1.86)
    if right:
        s.outline(*span(-1.02, 0.56), 0.52, 1.82)
        s.line([(X(-1.02), 1.07), (X(-2.05), 1.07)], (92, 78, 62), 0.014)
    else:
        s.outline(*span(-0.80, 0.56), 0.52, 1.82)
    s.rect(*span(0.74, 0.90), 1.02, 1.055, (70, 62, 54))
    s.rect(*span(-0.86, -0.70), 1.02, 1.055, (70, 62, 54))
    s.outline(*span(-1.92, -1.74), 0.90, 1.08, radius=0.03)
    s.logo(X(-0.02 if right else 0.38), 1.60, 0.21)
    title = -0.98 if right else -0.62
    s.text("PizzaXpress", X(title), 1.60, 0.30, (158, 48, 40), SERIF, width=1.46)
    mid = -0.72
    s.text("HOT & FRESH DELIVERY - TEL: 555-PIZZA", X(mid), 1.23, 0.135, WHITE, width=2.35)
    s.text("¡REPARTO RÁPIDO A DOMICILIO!", X(mid), 0.95, 0.125, (150, 46, 38), width=1.9)
    s.grime(0.35, 1.25)
    for x, z, ru, rz in ((2.12, 0.70, 0.16, 0.14), (1.05, 0.55, 0.20, 0.13), (0.72, 0.50, 0.14, 0.09), (0.0, 0.47, 0.55, 0.09),
                         (-0.82, 0.62, 0.20, 0.20), (-1.78, 0.62, 0.18, 0.20), (-2.14, 0.55, 0.16, 0.16), (-2.12, 1.30, 0.08, 0.20),
                         (1.98, 1.33, 0.12, 0.05), (0.66, 1.12, 0.05, 0.14), (-1.3, 1.88, 0.40, 0.04), (-0.35, 0.80, 0.07, 0.04)):
        s.rust(X(x), z, ru, rz)
    for x in (1.55, -1.30):
        for a in range(10, 180, 24):
            s.rust(X(x + 0.47*math.cos(math.radians(a))), 0.35 + 0.47*math.sin(math.radians(a)), 0.07, 0.05, 0.9)
    s.streaks(-2.2, 2.2, 1.88, 26, 0.45)
    s.streaks(-2.1, 0.9, 1.08, 30, 0.35)
    s.scratches(150, -2.2, 2.2, 0.5, 1.2)
    s.scratches(40, -2.2, 2.2, 1.2, 1.8)
    for x, z, r in ((-1.55, 0.86, 0.14), (1.28, 0.80, 0.10), (-0.4, 1.45, 0.09)):
        s.dent(X(x), z, r)
    s.save(name)

side("T_Van_SideR", True)
side("T_Van_SideL", False)

s = Sheet(-1.05, 1.05, 0, 2.1)
s.mottle()
s.rect(-1.05, -0.80, 1.34, 2.1, RED)
s.rect(0.80, 1.05, 1.34, 2.1, RED)
s.rect(-1.05, 1.05, 1.90, 2.1, RED)
s.text("PizzaXpress", 0, 1.125, 0.14, (158, 48, 40), SERIF, width=1.1)
s.line([(-0.86, 1.31), (0.86, 1.31)], (100, 86, 68), 0.012)
s.line([(-0.92, 1.09), (0.92, 1.09)], (100, 86, 68), 0.010)
s.grime(0.35, 1.2)
for u, z, ru, rz in ((-0.88, 1.08, 0.10, 0.12), (0.90, 0.72, 0.09, 0.14), (-0.70, 0.66, 0.16, 0.06), (0.45, 1.32, 0.18, 0.04), (0.92, 1.36, 0.07, 0.08)):
    s.rust(u, z, ru, rz)
s.streaks(-0.9, 0.9, 1.08, 14, 0.3)
s.scratches(70, -0.95, 0.95, 0.6, 1.3)
s.save("T_Van_Front")

s = Sheet(-1.05, 1.05, 0, 2.1)
s.mottle()
s.rect(-1.05, 1.05, 1.10, 1.36, RED)
s.outline(-0.86, -0.005, 0.56, 1.86)
s.outline(0.005, 0.86, 0.56, 1.86)
s.logo(-0.42, 1.22, 0.20)
s.rect(-0.70, -0.14, 1.14, 1.23, CREAM)
s.text("PizzaXpress", -0.42, 1.185, 0.085, (158, 48, 40), SERIF, width=0.52)
for u in (-0.09, 0.09):
    s.rect(u-0.055, u+0.055, 1.02, 1.055, (70, 62, 54))
s.grime(0.35, 1.2)
for u, z, ru, rz in ((-0.80, 0.66, 0.14, 0.14), (0.78, 0.62, 0.16, 0.10), (0.0, 0.60, 0.20, 0.05), (0.84, 1.55, 0.04, 0.20), (-0.3, 1.86, 0.22, 0.04), (0.10, 0.95, 0.04, 0.08)):
    s.rust(u, z, ru, rz)
s.streaks(-0.9, 0.9, 1.08, 18, 0.4)
s.scratches(80, -0.9, 0.9, 0.6, 1.3)
s.dent(0.55, 0.85, 0.11)
s.save("T_Van_Rear")

s = Sheet(-2.4, 2.4, -1.05, 1.05, (222, 210, 180))
s.mottle(30)
s.rect(1.95, 2.4, -1.05, 1.05, CREAM)
for z in (-0.93, 0.87):
    s.rect(1.3, 2.4, z, z+0.06, RED)
s.rect(1.20, 1.42, -1.05, 1.05, (196, 112, 90))
for u, z, ru, rz in ((0.55, 0.62, 0.22, 0.14), (-0.65, -0.30, 0.14, 0.20), (-1.85, 0.35, 0.18, 0.28), (-0.2, -0.70, 0.30, 0.07),
                     (1.05, -0.55, 0.10, 0.14), (-2.05, -0.55, 0.14, 0.12), (0.95, 0.10, 0.06, 0.06), (-1.45, 0.75, 0.24, 0.05)):
    s.rust(u, z, ru, rz)
for _ in range(46):
    s.rust(random.uniform(-2.0, 1.1), random.uniform(-0.8, 0.8), 0.025, 0.02, 0.8)
s.scratches(120, -2.1, 2.2, -0.9, 0.9)
s.save("T_Van_Roof")

s = Sheet(0, 1.0, 0, 0.5, (176, 172, 164))
s.mottle(12)
for u, z, ru, rz in ((0.12, 0.10, 0.10, 0.06), (0.62, 0.36, 0.14, 0.07), (0.86, 0.12, 0.07, 0.09), (0.40, 0.04, 0.18, 0.03)):
    s.rust(u, z, ru, rz)
s.scratches(90, 0, 1, 0, 0.5)
s.save("T_Van_Metal")

s = Sheet(0, 0.34, 0, 0.17, (228, 222, 204))
s.outline(0.012, 0.328, 0.012, 0.158, (90, 80, 70), 0.006, 0.015)
s.text("555-PZA", 0.17, 0.082, 0.07, (58, 60, 70), width=0.28)
s.text("DELIVERY #3", 0.17, 0.137, 0.026, (150, 46, 38))
s.rust(0.03, 0.02, 0.05, 0.03)
s.save("T_Van_Plate")

s = Sheet(0, 0.42, 0, 0.10, (176, 50, 40))
s.text("DELIVERS HOT!", 0.21, 0.05, 0.062, (244, 238, 222), width=0.39)
s.rust(0.40, 0.02, 0.04, 0.025, 0.8)
s.scratches(14, 0, 0.42, 0, 0.1)
s.save("T_Van_Sticker")
