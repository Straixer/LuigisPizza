import bpy, bmesh, math, os
import numpy as np
from mathutils import Vector

ROOT = os.path.dirname(os.path.abspath(__file__))
TEX = os.path.join(ROOT, "Textures")
FBX = os.path.join(ROOT, "FBX")
REN = os.path.join(ROOT, "Renders")
for d in (TEX, FBX, REN):
    os.makedirs(d, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
rng = np.random.default_rng(7)

# ---------------- texturas ----------------
def hexc(h):
    return np.array([int(h[i:i+2], 16) / 255 for i in (0, 2, 4)], dtype=np.float32)

def save_img(name, arr):
    h, w = arr.shape[:2]
    rgba = np.ones((h, w, 4), dtype=np.float32)
    rgba[..., :arr.shape[2]] = arr
    img = bpy.data.images.new(name, w, h, alpha=True)
    img.pixels.foreach_set(np.flipud(rgba).ravel())
    img.filepath_raw = os.path.join(TEX, name + ".png")
    img.file_format = "PNG"
    img.save()
    return img

PALETTE = ["cream", "red", "green", "dkgreen", "wood", "dkwood", "steel", "dksteel",
           "black", "white", "yellow", "blue", "grey", "concrete", "plaster", "crust",
           "cheese", "pepperoni", "terracotta", "leaf", "neonblue", "neonred", "neongreen", "light",
           "chalk", "brickdk", "porcelain", "dough", "rubber", "brass", "stone", "brown"]
PAL_HEX = ["EFE3C2", "B3322B", "3F6B3A", "2F4B3C", "9A6236", "5A3721", "B9C0C4", "6B7378",
           "1E1E20", "F2F2EE", "E2B32A", "2C5F9E", "8C9094", "A9A59C", "E6D8BC", "C98A3D",
           "F2C75C", "A32A20", "B5603C", "4C7F35", "4FA8FF", "FF5A4A", "63E06A", "FFE3A0",
           "26302B", "8E3F2A", "F4F4F2", "EBD7A8", "2A2A2C", "B08A45", "CDBF9F", "7A4A2E"]

def tex_palette():
    a = np.zeros((256, 256, 3), np.float32)
    for i, h in enumerate(PAL_HEX):
        r, c = divmod(i, 8)
        a[r*32:(r+1)*32, c*32:(c+1)*32] = hexc(h)
    return save_img("T_Palette", a)

def tex_brick():
    n = 512; rows = 8; cols = 4
    a = np.zeros((n, n, 3), np.float32) + hexc("C9B29A")
    bh, bw, m = n // rows, n // cols, 6
    for r in range(rows):
        off = (bw // 2) if r % 2 else 0
        for c in range(cols):
            col = hexc(["A9533A", "B25E41", "9C4A34", "B86A48"][rng.integers(4)])
            xs = (np.arange(c*bw + off + m//2, (c+1)*bw + off - m//2)) % n
            a[r*bh+m//2:(r+1)*bh-m//2, xs] = col
    a += rng.normal(0, 0.025, (n, n, 1)).astype(np.float32)
    return save_img("T_Brick", np.clip(a, 0, 1))

def tex_wood():
    n = 512; a = np.zeros((n, n, 3), np.float32)
    pw = n // 8
    for i in range(8):
        col = hexc(["A86B39", "B87A45", "9C6233", "B0713F"][rng.integers(4)])
        a[:, i*pw:(i+1)*pw] = col
        a[:, i*pw:i*pw+3] = col * 0.6
        cut = rng.integers(n)
        a[cut:cut+3, i*pw:(i+1)*pw] = col * 0.6
    grain = np.repeat(rng.normal(0, 0.03, (1, n, 1)), n, 0)
    return save_img("T_Wood", np.clip(a + grain.astype(np.float32), 0, 1))

def tex_tile():
    n = 256; a = np.zeros((n, n, 3), np.float32) + hexc("E4E2DA")
    for k in (0, 128):
        a[k:k+4, :] = hexc("AFAEA8"); a[:, k:k+4] = hexc("AFAEA8")
    a += rng.normal(0, 0.012, (n, n, 1)).astype(np.float32)
    return save_img("T_Tile", np.clip(a, 0, 1))

def tex_checker(name, c1, c2, cells=4, n=256):
    y, x = np.mgrid[0:n, 0:n]
    k = ((x * cells // n) + (y * cells // n)) % 2
    a = np.where(k[..., None] == 0, hexc(c1), hexc(c2)).astype(np.float32)
    return save_img(name, a)

def tex_logo():
    n = 512; y, x = np.mgrid[0:n, 0:n].astype(np.float32)
    x = (x - n/2) / (n/2); y = (n/2 - y) / (n/2)
    r = np.hypot(x, y); t = np.arctan2(y, x)
    a = np.zeros((n, n, 3), np.float32) + hexc("EFE3C2")
    L = x < 0
    a[L & (r <= 1)] = hexc("C98A3D")
    a[L & (r <= 0.84)] = hexc("F2C75C")
    for ang in (90, 135, 180, 225, 270):
        d = math.radians(ang)
        dist = np.abs(x*math.sin(d) - y*math.cos(d))
        a[L & (r < 0.84) & (dist < 0.012) & (x*math.cos(d) + y*math.sin(d) > 0)] = hexc("8A5A22")
    for px, py in ((-.55, .42), (-.25, .62), (-.62, 0), (-.3, .12), (-.5, -.45), (-.2, -.62), (-.22, -.25)):
        a[L & (np.hypot(x-px, y-py) < 0.11)] = hexc("A32A20")
    R = ~L
    a[R & (r <= 1)] = hexc("2A2A2C")
    a[R & (r <= 0.78)] = hexc("B9C0C4")
    a[R & (r <= 0.70)] = hexc("EFE3C2")
    spoke = np.abs(((t * 24 / (2*math.pi)) % 1) - 0.5) * (2*math.pi/24) * r < 0.012
    a[R & (r <= 0.70) & spoke] = hexc("6B7378")
    a[R & (r <= 0.13)] = hexc("6B7378")
    a[(np.abs(x) < 0.015) & (r <= 1)] = hexc("2A2A2C")
    return save_img("T_Logo", a)

imgs = {
    "M_Palette": (tex_palette(), 1.0),
    "M_Brick": (tex_brick(), 1.0),
    "M_Wood": (tex_wood(), 1.6),
    "M_Tile": (tex_tile(), 0.8),
    "M_Checker": (tex_checker("T_Checker", "EDE6D4", "262626"), 0.6),
    "M_Fabric": (tex_checker("T_Fabric", "B3322B", "F0E6D8", 8), 0.6),
    "M_Logo": (tex_logo(), 1.0),
}

def make_mat(name, img, rough=0.75, emit=0.0, alpha=1.0, color=None):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Roughness"].default_value = rough
    if img is not None:
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = img
        nt.links.new(t.outputs["Color"], bsdf.inputs["Base Color"])
        if emit:
            nt.links.new(t.outputs["Color"], bsdf.inputs["Emission Color"])
    else:
        bsdf.inputs["Base Color"].default_value = (*color, 1)
    if emit:
        bsdf.inputs["Emission Strength"].default_value = emit
    if alpha < 1:
        bsdf.inputs["Alpha"].default_value = alpha
        m.surface_render_method = "BLENDED"
    return m

MATS = {k: make_mat(k, v[0]) for k, v in imgs.items()}
MATS["M_Neon"] = make_mat("M_Neon", imgs["M_Palette"][0], emit=2.5)
MATS["M_Glass"] = make_mat("M_Glass", None, rough=0.08, alpha=0.22, color=(0.35, 0.5, 0.55))

# ---------------- geometria ----------------
def pal_uv(c):
    i = PALETTE.index(c); r, col = divmod(i, 8)
    return ((col*32 + 16) / 256, 1 - (r*32 + 16) / 256)

class Mod:
    all = []
    def __init__(self, name, origin=(0, 0, 0)):
        self.name, self.origin = name, Vector(origin)
        self.v, self.f, self.m, self.uv, self.col = [], [], [], [], []
        Mod.all.append(self)

    def face(self, pts, mat, uvs=None):
        base = len(self.v)
        pts = [Vector(p) for p in pts]
        self.v += pts
        self.f.append(list(range(base, base + len(pts))))
        if mat in PALETTE:
            mname, uvs = "M_Palette", [pal_uv(mat)] * len(pts)
        elif mat.startswith("neon:"):
            mname, uvs = "M_Neon", [pal_uv(mat[5:])] * len(pts)
        else:
            mname = mat
            if uvs is None:
                n = Vector((0, 0, 0))
                for i in range(len(pts)):
                    a, b = pts[i], pts[(i+1) % len(pts)]
                    n += a.cross(b)
                ax = max(range(3), key=lambda i: abs(n[i]))
                s = imgs[mat][1] if mat in imgs else 1.0
                if ax == 0:
                    uvs = [((p.y if n.x > 0 else -p.y)/s, p.z/s) for p in pts]
                elif ax == 1:
                    uvs = [((p.x if n.y < 0 else -p.x)/s, p.z/s) for p in pts]
                else:
                    uvs = [(p.x/s, p.y/s) for p in pts]
        self.m.append(mname)
        self.uv.append(uvs)

    def box(self, x0, x1, y0, y1, z0, z1, mat, skip="", col=False):
        p = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
             (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
        faces = {"b": (0, 3, 2, 1), "t": (4, 5, 6, 7), "f": (0, 1, 5, 4),
                 "k": (2, 3, 7, 6), "l": (3, 0, 4, 7), "r": (1, 2, 6, 5)}
        for k, idx in faces.items():
            if k not in skip:
                self.face([p[i] for i in idx], mat)
        if col:
            self.col.append((x0, x1, y0, y1, z0, z1))

    def tube(self, a, b, r0, r1, mat, seg=8, caps="ab"):
        a, b = Vector(a), Vector(b)
        d = (b - a).normalized()
        u = d.orthogonal().normalized()
        w = d.cross(u)
        ring = lambda c, r: [c + (u*math.cos(2*math.pi*i/seg) + w*math.sin(2*math.pi*i/seg))*r for i in range(seg)]
        A, B = ring(a, r0), ring(b, r1)
        for i in range(seg):
            j = (i+1) % seg
            self.face([A[i], A[j], B[j], B[i]], mat)
        if "b" in caps:
            self.face(B, mat)
        if "a" in caps:
            self.face(A[::-1], mat)

    def cyl(self, x, y, z0, z1, r, mat, seg=10, caps="ab"):
        self.tube((x, y, z0), (x, y, z1), r, r, mat, seg, caps)

    def disc(self, c, r, axis, mat, seg=12):
        c = Vector(c)
        U, W = {"-y": ((1, 0, 0), (0, 0, 1)), "+x": ((0, 1, 0), (0, 0, 1)),
                "+y": ((-1, 0, 0), (0, 0, 1)), "+z": ((1, 0, 0), (0, 1, 0)),
                "-z": ((0, 1, 0), (1, 0, 0))}[axis]
        U, W = Vector(U), Vector(W)
        pts = [c + U*r*math.cos(2*math.pi*i/seg) + W*r*math.sin(2*math.pi*i/seg) for i in range(seg)]
        uv = None
        if mat == "M_Logo":
            uv = [(0.5 + 0.5*math.cos(2*math.pi*i/seg), 0.5 + 0.5*math.sin(2*math.pi*i/seg)) for i in range(seg)]
        self.face(pts, mat, uv)

    def text(self, body, c, size, mat, facing="-y", font=None, line=1.0):
        cu = bpy.data.curves.new("t", "FONT")
        cu.body, cu.size, cu.align_x, cu.align_y = body, size, "CENTER", "CENTER"
        cu.resolution_u, cu.space_line = 2, line
        if font and os.path.exists(font):
            cu.font = bpy.data.fonts.load(font, check_existing=True)
        ob = bpy.data.objects.new("t", cu)
        scene.collection.objects.link(ob)
        me = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        cx, cy, cz = c
        conv = {"-y": lambda p: (cx+p.x, cy, cz+p.y), "+x": lambda p: (cx, cy+p.x, cz+p.y),
                "+y": lambda p: (cx-p.x, cy, cz+p.y)}[facing]
        for poly in me.polygons:
            self.face([conv(me.vertices[i].co) for i in poly.vertices], mat)
        bpy.data.objects.remove(ob)
        bpy.data.meshes.remove(me)

    def build(self):
        me = bpy.data.meshes.new(self.name)
        me.from_pydata([v - self.origin for v in self.v], [], self.f)
        names = sorted(set(self.m))
        for n in names:
            me.materials.append(MATS[n])
        uvl = me.uv_layers.new(name="UVMap")
        for poly, mname, uvs in zip(me.polygons, self.m, self.uv):
            poly.material_index = names.index(mname)
            for li, uv in zip(poly.loop_indices, uvs):
                uvl.data[li].uv = uv
        bm = bmesh.new(); bm.from_mesh(me)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0005)
        bm.to_mesh(me); bm.free()
        me.validate()
        ob = bpy.data.objects.new(self.name, me)
        ob.location = self.origin
        scene.collection.objects.link(ob)
        cols = []
        for i, (x0, x1, y0, y1, z0, z1) in enumerate(self.col, 1):
            tmp = Mod.__new__(Mod)
            tmp.v, tmp.f, tmp.m, tmp.uv, tmp.col = [], [], [], [], []
            tmp.box(x0, x1, y0, y1, z0, z1, "grey")
            cm = bpy.data.meshes.new("c")
            cm.from_pydata([v - self.origin for v in tmp.v], [], tmp.f)
            bm = bmesh.new(); bm.from_mesh(cm)
            bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0005)
            bm.to_mesh(cm); bm.free()
            co = bpy.data.objects.new("UCX_%s_%02d" % (self.name, i), cm)
            co.location = self.origin
            co.hide_render = True
            scene.collection.objects.link(co)
            cols.append(co)
        return ob, cols

def wall(mod, axis, t0, t1, a0, a1, z0, z1, mat, openings=(), col=None):
    def seg(u0, u1, w0, w1):
        if u1 - u0 < 0.001 or w1 - w0 < 0.001:
            return
        b = (u0, u1, t0, t1) if axis == "x" else (t0, t1, u0, u1)
        mod.box(*b, w0, w1, mat)
        if col:
            c = (u0, u1, col[0], col[1]) if axis == "x" else (col[0], col[1], u0, u1)
            mod.col.append((*c, w0, w1))
    cur = a0
    for o0, o1, oz0, oz1 in sorted(openings):
        seg(cur, o0, z0, z1)
        seg(o0, o1, z0, oz0)
        seg(o0, o1, oz1, z1)
        cur = o1
    seg(cur, a1, z0, z1)

# ---------------- edificio ----------------
W, D, H = 3.5, 15.0, 4.2
front_op = [(-3.0, -0.78, 0.65, 2.55), (-0.62, 0.62, 0.0, 2.55), (0.78, 3.0, 0.65, 2.55)]
right_op = [(1.6, 3.0, 1.15, 2.25), (6.55, 7.55, 0.0, 2.3)]
rear_op = [(-0.15, 0.95, 0.0, 2.3)]

shell = Mod("SM_Pizzeria_Walls")
wall(shell, "x", 0.0, 0.15, -W, W, 0, H, "M_Brick", front_op, col=(0.0, 0.25))
wall(shell, "x", 0.15, 0.25, -3.25, 3.25, 0, H, "plaster", front_op)
wall(shell, "y", -W, -3.35, 0.15, D-0.15, 0, H, "M_Brick", col=(-W, -3.25))
wall(shell, "y", -3.35, -3.25, 0.25, D-0.25, 0, H, "plaster")
wall(shell, "y", 3.35, W, 0.15, D-0.15, 0, H, "M_Brick", right_op, col=(3.25, W))
wall(shell, "y", 3.25, 3.35, 0.25, D-0.25, 0, H, "plaster", right_op)
wall(shell, "x", D-0.15, D, -W, W, 0, H, "M_Brick", rear_op, col=(D-0.25, D))
wall(shell, "x", D-0.25, D-0.15, -3.25, 3.25, 0, H, "plaster", rear_op)
# coronacion de piedra
for x0, x1, y0, y1 in ((-W-.05, -3.2, .25, D), (3.2, W+.05, .25, D), (-3.2, 3.2, D-.3, D+.05)):
    shell.box(x0, x1, y0, y1, H, H+0.1, "stone")
for x0, x1 in ((-3.0, -1.9), (1.9, 3.0)):
    shell.box(x0, x1, -0.05, 0.3, H, H+0.1, "stone")
shell.box(-1.9, 1.9, 0.0, 0.25, H, 4.95, "M_Brick", skip="b")
shell.box(-1.95, 1.95, -0.05, 0.3, 4.95, 5.07, "stone")
for x0, x1 in ((-3.62, -3.0), (3.0, 3.62)):
    shell.box(x0, x1, -0.12, 0.45, 0, 4.45, "M_Brick", skip="b")
    shell.box(x0-.05, x1+.05, -0.17, 0.5, 4.45, 4.58, "stone")
    shell.box(x0-.02, x1+.02, -0.14, 0.47, 3.22, 3.32, "stone")

roof = Mod("SM_Pizzeria_Roof")
roof.box(-3.25, 3.25, 0.25, D-0.25, 3.6, 3.75, "concrete", col=True)
roof.box(-2.9, -1.7, 9.0, 10.2, 3.75, 4.65, "dksteel", skip="b")
roof.disc((-2.3, 8.99, 4.2), 0.35, "-y", "black")
roof.cyl(2.2, 12.6, 3.75, 5.0, 0.14, "steel")
roof.cyl(2.2, 12.6, 5.0, 5.12, 0.24, "dksteel")
roof.cyl(-2.1, 13.6, 3.75, 4.9, 0.28, "steel", 12)
roof.tube((-2.1, 13.6, 4.9), (-2.1, 13.6, 5.15), 0.45, 0.25, "dksteel", 12)

floor = Mod("SM_Pizzeria_Floor")
floor.box(-3.25, 3.25, 0.25, 6.1, -0.1, 0.02, "M_Wood", skip="b", col=True)
floor.box(-3.25, 3.25, 6.1, D-0.25, -0.1, 0.02, "M_Tile", skip="b", col=True)
floor.box(-0.62, 0.62, 0.0, 0.25, -0.1, 0.02, "stone", skip="b", col=True)

walk = Mod("SM_Sidewalk")
for b in ((-5.0, 5.0, -2.6, 0.0), (-5.0, -3.5, 0.0, D), (3.5, 5.0, 0.0, D), (-5.0, 5.0, D, D+2.0)):
    walk.box(*b, -0.15, 0.0, "concrete", skip="b", col=True)

# ---------------- fachada ----------------
fac = Mod("SM_Facade_Details")
glass = Mod("SM_Pizzeria_Glass")
for x0, x1 in ((-3.0, -0.78), (0.78, 3.0)):
    for z0, z1 in ((0.65, 0.73), (2.47, 2.55)):
        fac.box(x0, x1, -0.03, 0.12, z0, z1, "dkwood")
    mid = (x0 + x1) / 2
    for a in (x0, mid-0.035, x1-0.07):
        fac.box(a, a+0.07, -0.02, 0.11, 0.73, 2.47, "dkwood", skip="tb")
    glass.face([(x0, 0.08, 0.73), (x1, 0.08, 0.73), (x1, 0.08, 2.47), (x0, 0.08, 2.47)], "M_Glass")
for a in (-0.68, 0.62):
    fac.box(a, a+0.06, -0.04, 0.16, 0, 2.55, "dkwood", skip="b")
fac.box(-0.62, 0.62, -0.02, 0.12, 2.3, 2.38, "dkwood")
glass.face([(-0.62, 0.08, 2.38), (0.62, 0.08, 2.38), (0.62, 0.08, 2.55), (-0.62, 0.08, 2.55)], "M_Glass")
for x0, x1 in ((-3.0, -0.68), (0.68, 3.0)):
    fac.box(x0, x1, -0.05, 0.0, 0, 0.62, "M_Checker", skip="bk")
    fac.box(x0, x1, -0.08, 0.0, 0.62, 0.68, "stone", skip="k")
for x in (-3.31, 3.31):
    fac.box(x-.33, x+.33, -0.16, -0.12, 0, 0.62, "M_Checker", skip="bk")

# toldo a rayas con festón
n = 31; x0, x1 = -3.05, 3.05; sw = (x1-x0)/n
stripes = ["red", "cream", "green", "cream"]
for i in range(n):
    a, b, c = x0+i*sw, x0+(i+1)*sw, stripes[i % 4]
    top = [(a, -0.85, 2.72), (b, -0.85, 2.72), (b, 0.0, 3.18), (a, 0.0, 3.18)]
    fac.face(top, c)
    fac.face([(p[0], p[1], p[2]-0.02) for p in top][::-1], c)
    m = (a+b)/2
    arc = [(a, -0.85, 2.72), (a, -0.85, 2.60)]
    arc += [(m - (sw/2)*math.cos(math.pi*k/4), -0.85, 2.60 - 0.07*math.sin(math.pi*k/4)) for k in (1, 2, 3)]
    arc += [(b, -0.85, 2.60), (b, -0.85, 2.72)]
    fac.face(arc, c)
    fac.face([(p[0], -0.848, p[2]) for p in arc][::-1], c)
for x in (x0, x1):
    tri = [(x, -0.85, 2.72), (x, 0.0, 3.18), (x, 0.0, 2.72)]
    fac.face(tri if x > 0 else tri[::-1], "red")
    fac.face(tri[::-1] if x > 0 else tri, "red")

FONT = r"C:\Windows\Fonts\georgiaz.ttf"
SANS = r"C:\Windows\Fonts\arialbd.ttf"
# logo y rotulo
fac.tube((0, 0.0, 4.34), (0, -0.07, 4.34), 0.56, 0.56, "dksteel", 32, caps="")
fac.disc((0, -0.07, 4.34), 0.56, "-y", "M_Logo", 32)
fac.box(-1.55, 1.55, -0.13, 0.0, 3.4, 4.12, "dkgreen", skip="k")
fac.box(-1.47, 1.47, -0.15, -0.13, 3.47, 4.05, "cream", skip="k")
fac.text("PizzaXpress", (0, -0.156, 3.78), 0.46, "red", font=FONT)
fac.box(-1.0, 1.0, -0.155, -0.15, 3.52, 3.545, "red", skip="k")

def gooseneck(mod, x, y, z, out):
    o = Vector(out)
    p0 = Vector((x, y, z)); p1 = p0 + Vector((0, 0, 0.25)) + o*0.2; p2 = p0 + Vector((0, 0, 0.22)) + o*0.55
    p3 = p2 + Vector((0, 0, -0.14)) + o*0.05
    for a, b in ((p0, p1), (p1, p2), (p2, p3)):
        mod.tube(a, b, 0.022, 0.022, "black", 6)
    mod.tube(p3 + Vector((0, 0, -0.16)), p3, 0.22, 0.05, "dkgreen", 12, caps="b")
    mod.disc(p3 + Vector((0, 0, -0.145)), 0.17, "-z", "neon:light", 10)

for x in (-2.3, 2.3):
    gooseneck(fac, x, 0.0, 3.85, (0, -1, 0))

neon = Mod("SM_Neon_Signs")
neon.text("OPEN", (-2.45, 0.05, 1.98), 0.24, "neon:neonred", font=SANS)
ring = [(-2.45 + 0.46*math.cos(2*math.pi*i/20), 0.05, 1.98 + 0.21*math.sin(2*math.pi*i/20)) for i in range(20)]
for i in range(20):
    neon.tube(ring[i], ring[(i+1) % 20], 0.012, 0.012, "neon:neonblue", 4, caps="")
neon.text("PIZZA", (-1.33, 0.05, 2.14), 0.24, "neon:neonred", font=SANS)
neon.text("BY THE", (-1.33, 0.05, 1.92), 0.17, "neon:neongreen", font=SANS)
neon.text("SLICE", (-1.33, 0.05, 1.69), 0.24, "neon:neongreen", font=SANS)

# cartel de pizarra
board = Mod("SM_Prop_Chalkboard", origin=(1.75, -1.45, 0))
for s in (-1, 1):
    yb, yt = -1.45 + s*0.28, -1.45 + s*0.02
    q = [(1.45, yb, 0.02), (2.05, yb, 0.02), (2.05, yt, 1.0), (1.45, yt, 1.0)]
    board.face(q if s < 0 else q[::-1], "chalk")
    board.face(q[::-1] if s < 0 else q, "dkwood")
    for x in (1.44, 2.06):
        board.tube((x, yb+s*0.01, 0), (x, yt, 1.04), 0.025, 0.025, "wood", 4)
    board.tube((1.44, yt, 1.02), (2.06, yt, 1.02), 0.025, 0.025, "wood", 4)
for i, w in enumerate((0.38, 0.44, 0.3, 0.4, 0.34, 0.42)):
    z = 0.86 - i*0.11
    y = -1.45 - (0.28 - (z/1.0)*0.26) - 0.012
    board.face([(1.75-w/2, y, z), (1.75+w/2, y, z), (1.75+w/2, y+0.006, z+0.025), (1.75-w/2, y+0.006, z+0.025)], "cream")
board.col.append((1.42, 2.08, -1.75, -1.15, 0, 1.05))

# cartel colgante de porción
sg = Mod("SM_Prop_SliceSign", origin=(3.32, -0.12, 3.7))
sg.tube((3.32, -0.12, 3.72), (3.32, -1.15, 3.72), 0.025, 0.025, "black", 6)
sg.tube((3.32, -0.12, 3.35), (3.32, -0.6, 3.72), 0.015, 0.015, "black", 4)
for y in (-0.45, -1.0):
    sg.tube((3.32, y, 3.72), (3.32, y, 3.48), 0.008, 0.008, "black", 4)
def slab(mod, pts, x0, x1, mat):
    a = [(x1, p[0], p[1]) for p in pts]; b = [(x0, p[0], p[1]) for p in pts]
    mod.face(a, mat); mod.face(b[::-1], mat)
    for i in range(len(pts)):
        j = (i+1) % len(pts)
        mod.face([a[j], a[i], b[i], b[j]], mat)
slab(sg, [(-1.08, 3.38), (-0.72, 2.55), (-0.36, 3.38)], 3.28, 3.36, "cheese")
slab(sg, [(-1.14, 3.36), (-0.30, 3.36), (-0.34, 3.48), (-0.72, 3.54), (-1.10, 3.48)], 3.26, 3.38, "crust")
for y, z, r in ((-0.88, 3.2, 0.09), (-0.56, 3.16, 0.08), (-0.72, 2.9, 0.075)):
    sg.disc((3.365, y, z), r, "+x", "pepperoni", 8)
    sg.tube((3.28, y, z), (3.275, y, z), r, r, "pepperoni", 8, caps="b")

# ---------------- lateral derecho ----------------
side = Mod("SM_Side_Details")
for y in (1.6, 2.93):
    side.box(3.46, 3.54, y, y+0.07, 1.15, 2.25, "dkwood")
for z in (1.15, 2.18):
    side.box(3.46, 3.54, 1.67, 2.93, z, z+0.07, "dkwood")
side.box(3.46, 3.54, 2.27, 2.33, 1.22, 2.18, "dkwood", skip="tb")
side.box(3.25, 3.75, 1.5, 3.1, 1.09, 1.15, "wood")
glass.face([(3.47, 1.67, 1.22), (3.47, 2.93, 1.22), (3.47, 2.93, 2.18), (3.47, 1.67, 2.18)], "M_Glass")
for i, c in enumerate(("yellow", "red")):
    side.cyl(3.66, 1.72+i*0.14, 1.15, 1.36, 0.045, c, 8)
side.box(3.5, 3.55, 1.55, 3.05, 2.32, 2.62, "cream")
side.text("PICK-UP / DELIVERIES", (3.556, 2.3, 2.47), 0.13, "brown", facing="+x", font=SANS)
ns = 9; sw = 1.8/ns
for i in range(ns):
    a, b, c = 1.4+i*sw, 1.4+(i+1)*sw, stripes[i % 4]
    q = [(4.05, a, 2.68), (4.05, b, 2.68), (3.5, b, 3.05), (3.5, a, 3.05)]
    side.face(q, c); side.face([(p[0], p[1], p[2]-0.02) for p in q][::-1], c)
    v = [(4.05, a, 2.68), (4.05, a, 2.56), (4.05, (a+b)/2, 2.5), (4.05, b, 2.56), (4.05, b, 2.68)]
    side.face(v, c); side.face([(4.048, p[1], p[2]) for p in v][::-1], c)
gooseneck(side, 3.5, 2.3, 3.25, (1, 0, 0))
side.box(3.5, 3.54, 3.5, 4.05, 1.25, 2.05, "cream", skip="l")
side.text("MENU", (3.546, 3.775, 1.9), 0.12, "red", facing="+x", font=SANS)
for i in range(6):
    side.box(3.54, 3.543, 3.58, 3.97, 1.72-i*0.075, 1.745-i*0.075, "brown", skip="l")
for y in (6.47, 7.55):
    side.box(3.47, 3.55, y, y+0.08, 0, 2.38, "dkwood", skip="b")
side.box(3.47, 3.55, 6.55, 7.55, 2.3, 2.38, "dkwood")
gooseneck(side, 3.5, 7.05, 2.55, (0.7, 0, 0))

def plant(mod, x, y, z, s):
    mod.tube((x, y, z), (x, y, z+0.4*s), 0.16*s, 0.23*s, "terracotta", 10, caps="a")
    mod.disc((x, y, z+0.37*s), 0.21*s, "+z", "dkwood", 10)
    for i in range(11):
        a = i*2.4; r = 0.2*s + 0.1*s*(i % 3); h = z + s*(0.65 + 0.09*(i % 5))
        base = Vector((x, y, z+0.37*s)); tip = Vector((x+r*math.cos(a), y+r*math.sin(a), h))
        mid = base.lerp(tip, 0.6); side_v = Vector((-math.sin(a), math.cos(a), 0))*0.09*s
        leaf = [base, mid+side_v, tip, mid-side_v]
        mod.face(leaf, "leaf"); mod.face(leaf[::-1], "leaf")

plant(side, 3.85, 8.4, 0, 1.15)
plant(side, 3.8, 9.1, 0, 0.9)
# contadores, tuberia y conducto
for y in (11.3, 12.1):
    side.box(3.5, 3.68, y, y+0.45, 1.1, 1.75, "grey", skip="l")
    side.disc((3.685, y+0.22, 1.52), 0.14, "+x", "white", 10)
    side.tube((3.57, y+0.22, 1.75), (3.57, y+0.22, 3.2), 0.025, 0.025, "steel", 6)
side.tube((3.57, 4.6, 3.2), (3.57, 13.0, 3.2), 0.03, 0.03, "steel", 6)
side.box(3.5, 3.66, 4.45, 4.75, 3.08, 3.32, "grey", skip="l")
for y in (10.3, 10.8):
    side.tube((3.58, y, 0), (3.58, y, 0.75), 0.035, 0.035, "dksteel", 6)
side.tube((3.58, 10.3, 0.55), (3.58, 10.8, 0.55), 0.035, 0.035, "dksteel", 6)
side.box(3.5, 3.95, 8.9, 9.5, 2.55, 2.95, "steel", col=False)
side.box(3.5, 3.95, 9.5, 9.95, 2.55, 4.75, "steel")
side.box(3.45, 4.0, 9.35, 10.05, 4.75, 5.15, "dksteel")
for z in (3.2, 4.0):
    side.box(3.5, 3.97, 9.48, 9.97, z, z+0.05, "dksteel")
for y in (0.6, D-0.3):
    side.tube((3.58, y, 0.1), (3.58, y, H), 0.05, 0.05, "dksteel", 8)

left = Mod("SM_LeftSide_Details")
for y in (0.6, D-0.3):
    left.tube((-3.58, y, 0.1), (-3.58, y, H), 0.05, 0.05, "dksteel", 8)
left.tube((-3.55, 1.0, 3.3), (-3.55, 12.0, 3.3), 0.03, 0.03, "steel", 6)

# ---------------- trasera ----------------
rear = Mod("SM_Rear_Details")
for x in (-0.23, 0.95):
    rear.box(x, x+0.08, D-0.03, D+0.05, 0, 2.38, "dksteel", skip="b")
rear.box(-0.15, 0.95, D-0.03, D+0.05, 2.3, 2.38, "dksteel")
gooseneck(rear, 0.4, D, 2.6, (0, 0.7, 0))
rear.box(-1.6, -0.9, D, D+0.45, 2.3, 4.7, "steel", skip="f")
rear.box(-1.68, -0.82, D-0.02, D+0.53, 4.7, 4.85, "dksteel")
rear.tube((-1.25, D+0.22, 4.85), (-1.25, D+0.22, 5.2), 0.22, 0.22, "steel", 12)
rear.tube((-1.25, D+0.22, 5.2), (-1.25, D+0.22, 5.35), 0.42, 0.18, "dksteel", 12)
for x in (-2.38, -3.18):
    rear.box(x, x+0.7, D, D+0.35, 2.4, 3.05, "white", skip="f")
    rear.disc((x+0.3, D+0.352, 2.72), 0.25, "+y", "dksteel", 14)
    rear.disc((x+0.3, D+0.354, 2.72), 0.08, "+y", "black", 8)
rear.box(1.35, 1.65, D, D+0.12, 1.3, 1.75, "grey", skip="f")
rear.tube((1.5, D+0.06, 1.75), (1.5, D+0.06, 3.4), 0.02, 0.02, "steel", 6)
for x in (-3.3, 3.3):
    rear.tube((x, D+0.08, 0.1), (x, D+0.08, H), 0.06, 0.06, "dksteel", 8)
    rear.box(x-.14, x+.14, D, D+0.2, H-0.2, H, "dksteel", skip="f")
for x in (-0.55, 1.55, 2.9):
    rear.cyl(x, D+0.55, 0, 0.85, 0.07, "yellow", 8)
    rear.col.append((x-.07, x+.07, D+0.48, D+0.62, 0, 0.85))
for x in (1.8, 2.15, 2.5):
    rear.face([(x, D+0.2, 0.005), (x+0.08, D+0.2, 0.005), (x+0.38, D+1.2, 0.005), (x+0.3, D+1.2, 0.005)], "yellow")

bins = Mod("SM_Prop_Bins", origin=(-2.2, D+0.5, 0))
def bin_(x0, x1, h, body, lid):
    bins.box(x0, x1, D+0.15, D+0.75, 0.08, h, body)
    bins.box(x0-.03, x1+.03, D+0.12, D+0.8, h, h+0.09, lid)
    for x in (x0+0.08, x1-0.08):
        bins.tube((x-.04, D+0.7, 0.09), (x+.04, D+0.7, 0.09), 0.09, 0.09, "rubber", 8)
    bins.col.append((x0, x1, D+0.12, D+0.8, 0, h+0.09))
bin_(-1.55, -0.95, 1.0, "blue", "blue")
bin_(-2.25, -1.68, 1.0, "black", "black")
bin_(-3.4, -2.4, 1.15, "green", "dkgreen")
bins.box(-3.05, -2.75, D+0.751, D+0.755, 0.55, 0.75, "white", skip="f")

# ---------------- puertas (pivote en la bisagra) ----------------
dfront = Mod("SM_Door_Front", origin=(-0.62, 0.08, 0))
for x0, x1, z0, z1 in ((-0.62, -0.5, 0, 2.3), (0.5, 0.62, 0, 2.3), (-0.5, 0.5, 0, 0.55), (-0.5, 0.5, 2.15, 2.3)):
    dfront.box(x0, x1, 0.05, 0.11, z0, z1, "wood")
dfront.face([(-0.5, 0.08, 0.55), (0.5, 0.08, 0.55), (0.5, 0.08, 2.15), (-0.5, 0.08, 2.15)], "M_Glass")
dfront.box(-0.2, 0.2, 0.04, 0.05, 1.35, 1.6, "cream")
dfront.text("OPEN", (0, 0.036, 1.475), 0.11, "red", font=SANS)
for y in (0.02, 0.12):
    dfront.box(0.38, 0.44, y, y+0.02, 0.95, 1.25, "brass")
dfront.col.append((-0.62, 0.62, 0.05, 0.11, 0, 2.3))

dside = Mod("SM_Door_Side", origin=(3.42, 6.55, 0))
dside.box(3.39, 3.45, 6.55, 7.55, 0.02, 2.3, "brown", col=True)
dside.box(3.451, 3.455, 6.75, 7.35, 1.35, 1.95, "dksteel", skip="l")
dside.box(3.451, 3.46, 6.6, 7.5, 0.05, 0.3, "steel", skip="l")
dside.box(3.45, 3.5, 7.35, 7.45, 1.0, 1.06, "brass")

drear = Mod("SM_Door_Rear", origin=(-0.15, D-0.06, 0))
drear.box(-0.15, 0.95, D-0.09, D-0.03, 0.02, 2.3, "grey", col=True)
drear.box(0.08, 0.72, D-0.03, D-0.022, 1.35, 1.95, "white", skip="f")
drear.text("EMPLOYEES\nONLY\n&\nDELIVERY", (0.4, D-0.018, 1.65), 0.1, "red", facing="+y", font=SANS, line=1.05)
drear.box(0.02, 0.18, D-0.03, D+0.02, 1.0, 1.06, "steel")

# ---------------- comedor ----------------
din = Mod("SM_Dining_Booths")
def bench(y0, y1, back_low):
    din.box(-3.25, -1.55, y0, y1, 0.02, 0.36, "dkwood", skip="b")
    din.box(-3.22, -1.58, y0+0.02, y1-0.02, 0.36, 0.5, "M_Fabric")
    by = (y0, y0+0.14) if back_low else (y1-0.14, y1)
    din.box(-3.25, -1.55, by[0], by[1], 0.5, 1.25, "M_Fabric")
    din.box(-3.27, -1.53, by[0]-.01, by[1]+.01, 1.25, 1.31, "dkwood")
    din.col.append((-3.25, -1.55, y0, y1, 0, 0.5))
    din.col.append((-3.25, -1.55, by[0], by[1], 0.5, 1.3))
for y in (0.45, 2.55):
    bench(y, y+0.55, True)
    bench(y+1.45, y+2.0, False)
    din.box(-3.2, -1.75, y+0.67, y+1.33, 0.73, 0.79, "cream")
    din.box(-3.2, -1.75, y+0.66, y+1.34, 0.70, 0.73, "wood")
    din.cyl(-2.45, y+1.0, 0.02, 0.70, 0.06, "dksteel", 8, caps="")
    din.cyl(-2.45, y+1.0, 0.02, 0.05, 0.28, "dksteel", 10, caps="b")
    din.cyl(-2.7, y+1.0, 0.79, 0.92, 0.045, "brass", 8)
    din.col.append((-3.2, -1.75, y+0.67, y+1.33, 0, 0.79))

bar = Mod("SM_Dining_Bar")
bar.box(2.72, 3.25, 0.6, 5.0, 0.02, 1.0, "dkwood", skip="b", col=True)
bar.box(2.55, 3.25, 0.55, 5.05, 1.0, 1.07, "M_Wood", col=True)
bar.box(2.8, 3.15, 0.75, 1.15, 1.07, 1.28, "black", skip="b")
bar.box(2.82, 2.9, 0.8, 1.1, 1.28, 1.45, "dksteel")
bar.cyl(2.9, 4.6, 1.07, 1.42, 0.14, "cream", 10)

def stool(mod, x, y):
    mod.cyl(x, y, 0.02, 0.05, 0.2, "dksteel", 10, caps="b")
    mod.cyl(x, y, 0.05, 0.68, 0.035, "steel", 8, caps="")
    mod.cyl(x, y, 0.68, 0.78, 0.19, "red", 12)
    mod.col.append((x-.19, x+.19, y-.19, y+.19, 0, 0.78))
for y in (1.6, 2.6, 3.6, 4.6):
    stool(bar, 2.25, y)

def pizza(mod, x, y, z, r, seed=0):
    mod.cyl(x, y, z, z+0.025, r, "crust", 14, caps="b")
    mod.disc((x, y, z+0.028), r*0.86, "+z", "cheese", 14)
    for i in range(7):
        a = i*2.4 + seed; d = r*0.6*math.sqrt((i+0.5)/7)
        mod.disc((x+d*math.cos(a), y+d*math.sin(a), z+0.031), r*0.13, "+z", "pepperoni", 6)

cnt = Mod("SM_Counter_Service")
cnt.box(-0.2, 3.25, 6.0, 6.6, 0.02, 1.0, "dkwood", skip="b", col=True)
cnt.box(-0.3, 3.25, 5.9, 6.65, 1.0, 1.07, "cream", col=True)
for x in (0.6, 1.35):
    cnt.cyl(x, 6.28, 1.07, 1.09, 0.34, "steel", 16)
    pizza(cnt, x, 6.28, 1.09, 0.3, x)
cnt.box(2.3, 2.75, 6.1, 6.45, 1.07, 1.3, "black", skip="b")
cnt.box(2.35, 2.7, 6.12, 6.16, 1.3, 1.55, "dksteel")
for x in (0.3, 1.2, 2.1):
    stool(cnt, x, 5.55)
cnt.box(-3.25, -1.9, 6.05, 6.15, 0.02, 2.2, "plaster", skip="b", col=True)
cnt.box(-3.25, -1.88, 6.03, 6.17, 2.2, 2.26, "dkwood")
plant(cnt, -2.8, 5.65, 0.02, 1.1)

lamps = Mod("SM_Interior_Lamps")
for x, y in ((-2.45, 1.45), (-2.45, 3.55), (1.0, 6.28), (-0.2, 9.4), (-0.2, 11.6)):
    lamps.tube((x, y, 2.5), (x, y, 3.6), 0.008, 0.008, "black", 4, caps="")
    lamps.tube((x, y, 2.3), (x, y, 2.5), 0.23, 0.06, "dkgreen", 12, caps="b")
    lamps.disc((x, y, 2.32), 0.18, "-z", "neon:light", 10)

# ---------------- cocina ----------------
kit = Mod("SM_Kitchen_Counters")
def unit(x0, x1, y0, y1):
    kit.box(x0+0.04, x1-0.04, y0+0.02, y1-0.02, 0.12, 0.86, "steel")
    for x in (x0+0.08, x1-0.08):
        for y in (y0+0.1, y1-0.1):
            kit.cyl(x, y, 0.02, 0.12, 0.025, "dksteel", 6, caps="")
    kit.box(x0, x1, y0, y1, 0.86, 0.92, "steel")
    kit.col.append((x0, x1, y0, y1, 0, 0.92))
unit(-3.25, -2.5, 6.45, 11.7)
unit(2.5, 3.25, 7.9, 11.6)
for y in (7.7, 9.0, 10.3):
    kit.box(-2.52, -2.5, y-0.35, y-0.05, 0.72, 0.76, "dksteel")
# fregaderos y bandejas
for x0, x1, y0, y1 in ((-3.1, -2.65, 7.3, 8.0), (2.65, 3.1, 8.1, 8.8)):
    kit.box(x0, x1, y0, y1, 0.921, 0.93, "dksteel", skip="b")
    xb = x0 if x0 < 0 else x1
    kit.tube((xb, (y0+y1)/2, 0.92), (xb, (y0+y1)/2, 1.22), 0.022, 0.022, "steel", 6)
    kit.tube((xb, (y0+y1)/2, 1.22), ((x0+x1)/2, (y0+y1)/2, 1.22), 0.022, 0.022, "steel", 6)
for i in range(3):
    for j, c in enumerate(("red", "leaf", "cheese", "pepperoni")):
        x, y = -3.05 + (j % 2)*0.26, 8.7 + i*0.42 + (j//2)*0.19
        kit.box(x, x+0.22, y, y+0.16, 0.92, 0.99, "dksteel", skip="b")
        kit.box(x+.02, x+.2, y+.02, y+.14, 0.99, 1.0, c, skip="b")
kit.box(-3.2, -2.7, 10.4, 11.1, 0.92, 1.25, "steel")
kit.box(-3.25, -2.95, 6.8, 11.2, 1.65, 1.7, "steel")
for y in (7.0, 7.5, 9.4, 9.9, 10.9):
    kit.cyl(-3.08, y, 1.7, 1.92, 0.09, "cream", 8)
for i in range(5):
    kit.box(2.62, 3.12, 10.2, 11.2, 0.92+i*0.07, 0.975+i*0.07, "wood")
kit.box(2.45, 3.25, 11.75, 12.7, 0.02, 2.05, "steel", skip="b", col=True)
kit.box(2.43, 2.45, 12.2, 12.23, 0.1, 1.98, "dksteel")
for y in (12.1, 12.3):
    kit.box(2.40, 2.43, y, y+0.03, 0.9, 1.5, "black")

isl = Mod("SM_Kitchen_Island")
isl.box(-0.9, 0.5, 8.3, 10.7, 0.84, 0.92, "steel")
for x in (-0.84, 0.44):
    for y in (8.36, 10.64):
        isl.cyl(x, y, 0.02, 0.84, 0.03, "dksteel", 6, caps="")
isl.box(-0.84, 0.44, 8.36, 10.64, 0.28, 0.32, "steel")
isl.col.append((-0.9, 0.5, 8.3, 10.7, 0, 0.92))
isl.cyl(-0.3, 8.8, 0.92, 0.94, 0.3, "wood", 16)
isl.cyl(-0.3, 8.8, 0.94, 0.965, 0.22, "dough", 16)
isl.box(-0.55, 0.1, 9.35, 9.8, 0.92, 0.95, "wood")
pizza(isl, 0.0, 10.25, 0.92, 0.27, 1)
isl.tube((-0.65, 10.0, 0.96), (-0.25, 10.25, 0.96), 0.04, 0.04, "wood", 8)
for i in range(3):
    isl.cyl(0.3, 8.6+i*0.2, 0.92, 0.99, 0.08, "dough", 8)
for y in (8.6, 9.2, 9.8):
    isl.box(-0.6, 0.2, y, y+0.45, 0.32, 0.55, "dksteel", skip="b")

oven = Mod("SM_Oven", origin=(-2.15, 13.6, 0))
cx, cy = -2.15, 13.6
oven.cyl(cx, cy, 0.02, 0.9, 1.05, "M_Brick", 20, caps="")
oven.cyl(cx, cy, 0.9, 0.98, 1.1, "stone", 20)
R, SG, RG = 1.02, 20, 6
def dp(i, j):
    a, b = 2*math.pi*i/SG, (math.pi/2)*j/RG
    return (cx + R*math.cos(b)*math.cos(a), cy + R*math.cos(b)*math.sin(a), 0.98 + 1.05*math.sin(b))
for j in range(RG):
    for i in range(SG):
        q = [dp(i, j), dp(i+1, j), dp(i+1, j+1), dp(i, j+1)]
        if j == RG-1:
            q = q[:3]
        oven.face(q, "M_Brick")
oven.cyl(cx, cy, 1.95, 3.6, 0.24, "black", 12, caps="")
oven.cyl(cx, cy, 1.95, 2.1, 0.32, "brickdk", 12)
# boca mirando en diagonal a la cocina
fw = Vector((1, -1, 0)).normalized(); rt = Vector((1, 1, 0)).normalized()
def mouth(r, depth, n=10):
    c = Vector((cx, cy, 1.0)) + fw*depth
    return [c + rt*r*math.cos(math.pi*i/n) + Vector((0, 0, r*math.sin(math.pi*i/n))) for i in range(n+1)]
out, inn, back = mouth(0.56, 1.14), mouth(0.40, 1.14), mouth(0.56, 0.75)
for i in range(10):
    oven.face([out[i], out[i+1], inn[i+1], inn[i]], "brickdk")
    oven.face([back[i], back[i+1], out[i+1], out[i]], "brickdk")
oven.face(inn, "black")
emb = mouth(0.26, 1.145, 6)
oven.face(emb, "neon:yellow")
c0 = Vector((cx, cy, 0.99)) + fw*1.15
oven.face([c0 - rt*0.6 - fw*0.2, c0 - rt*0.6 + fw*0.2, c0 + rt*0.6 + fw*0.2, c0 + rt*0.6 - fw*0.2], "stone")
oven.col.append((cx-1.08, cx+1.08, cy-1.08, cy+1.08, 0, 2.05))

bath = Mod("SM_Bathroom")
wall(bath, "y", 1.3, 1.4, 12.9, D-0.25, 0.02, 3.6, "plaster", col=(1.3, 1.4))
wall(bath, "x", 12.9, 13.0, 1.4, 3.25, 0.02, 3.6, "plaster", [(1.6, 2.45, 0.0, 2.2)], col=(12.9, 13.0))
for x in (1.53, 2.45):
    bath.box(x, x+0.07, 12.87, 13.03, 0.02, 2.27, "dkwood")
bath.box(1.6, 2.45, 12.87, 13.03, 2.2, 2.27, "dkwood")
bath.box(2.62, 3.02, 14.55, 14.75, 0.45, 0.85, "porcelain", skip="k", col=True)
bath.tube((2.82, 14.3, 0.02), (2.82, 14.3, 0.42), 0.12, 0.2, "porcelain", 10)
bath.cyl(2.82, 14.3, 0.42, 0.46, 0.22, "white", 12)
bath.col.append((2.6, 3.04, 14.08, 14.55, 0, 0.46))
bath.box(2.85, 3.25, 13.3, 13.85, 0.78, 0.9, "porcelain", skip="r", col=True)
bath.disc((3.02, 13.575, 0.902), 0.15, "+z", "grey", 10)
bath.tube((3.2, 13.575, 0.9), (3.08, 13.575, 1.05), 0.018, 0.018, "steel", 6)
bath.box(3.235, 3.25, 13.3, 13.85, 1.25, 1.95, "steel", skip="r")

# ---------------- construir, exportar y comprobar ----------------
built = {}
for m in Mod.all:
    built[m.name] = m.build()

def tris(o):
    return sum(len(p.vertices) - 2 for p in o.data.polygons)

report = []
for name, (ob, cols) in built.items():
    report.append((name, tris(ob), len(cols), len(ob.data.materials)))
    bpy.ops.object.select_all(action="DESELECT")
    keep = ob.location.copy()
    for o in [ob] + cols:
        o.location = (0, 0, 0)
        o.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.export_scene.fbx(filepath=os.path.join(FBX, name + ".fbx"), use_selection=True,
                             object_types={"MESH"}, mesh_smooth_type="FACE",
                             apply_unit_scale=True, path_mode="RELATIVE", add_leaf_bones=False,
                             bake_anim=False)
    for o in [ob] + cols:
        o.location = keep

with open(os.path.join(ROOT, "medidas.txt"), "w", encoding="utf-8") as fh:
    fh.write("pieza;triangulos;colisiones;materiales;pivote_x_m;pivote_y_m;pivote_z_m\n")
    for name, t, c, m in report:
        p = built[name][0].location
        fh.write("%s;%d;%d;%d;%.2f;%.2f;%.2f\n" % (name, t, c, m, p.x, p.y, p.z))
    fh.write("TOTAL;%d\n" % sum(r[1] for r in report))
print("TOTAL_TRIS", sum(r[1] for r in report), "PIEZAS", len(report))
for r in report:
    print("PIEZA", r)

for _, cols in built.values():
    for c in cols:
        c.hide_set(True)

# ---------------- renders ----------------
scene.render.engine = "BLENDER_EEVEE"
world = bpy.data.worlds.new("w"); scene.world = world; world.use_nodes = True
bg = world.node_tree.nodes["Background"]
bg.inputs["Color"].default_value = (0.75, 0.8, 0.9, 1)
bg.inputs["Strength"].default_value = 0.8
sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
sun.data.energy = 2.5; sun.rotation_euler = (math.radians(48), 0, math.radians(30))
scene.collection.objects.link(sun)
scene.view_settings.view_transform = "Standard"
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
scene.collection.objects.link(cam); scene.camera = cam

def shot(name, loc, rot=None, target=None, ortho=None, lens=40, res=(1600, 1000), hide=()):
    cam.location = loc
    if target:
        cam.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    else:
        cam.rotation_euler = [math.radians(a) for a in rot]
    cam.data.type = "ORTHO" if ortho else "PERSP"
    if ortho:
        cam.data.ortho_scale = ortho
    cam.data.lens = lens
    for h in hide:
        built[h][0].hide_render = True
    scene.render.resolution_x, scene.render.resolution_y = res
    scene.render.filepath = os.path.join(REN, name + ".png")
    bpy.ops.render.render(write_still=True)
    for h in hide:
        built[h][0].hide_render = False

shot("01_frontal", (0, -25, 2.5), rot=(90, 0, 0), ortho=10.5)
shot("02_lateral", (30, 7.2, 2.5), rot=(90, 0, 90), ortho=19, res=(1800, 800))
shot("03_trasera", (0, 40, 2.5), rot=(90, 0, 180), ortho=10.5)
shot("04_planta", (0, 7.4, 30), rot=(0, 0, 90), ortho=17.5, res=(1800, 900),
     hide=("SM_Pizzeria_Roof", "SM_Interior_Lamps"))
shot("05_perspectiva", (13, -12, 7), target=(0, 3.5, 2.0))
shot("06_interior_comedor", (1.7, 0.6, 2.4), target=(-1.2, 5.5, 0.9), lens=18)
shot("07_interior_cocina", (1.6, 6.9, 2.5), target=(-1.2, 12.5, 0.9), lens=18)
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(ROOT, "Pizzeria.blend"))
print("FIN")
