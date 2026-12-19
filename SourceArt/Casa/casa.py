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


PALETTE = ["trim", "wood", "dkwood", "steel", "dksteel", "black", "white", "cream",
           "plaster", "brick", "sofa", "green", "leaf", "dkleaf", "soil", "grass",
           "red", "pink", "yellow", "purple", "blue", "porcelain", "terracotta", "rug",
           "rug2", "stone", "dkstone", "roofdk", "light", "brass", "linen", "sage"]
PAL_HEX = ["EFE6CC", "A06A3A", "6B4426", "B9C0C4", "6B7378", "222224", "F4F4F0", "E8DCC0",
           "E9E0C8", "9A5540", "B89B74", "5E7D4F", "5C8A3C", "3E6630", "5A4230", "86A25A",
           "B23A30", "D98AA0", "E6C240", "8E74B8", "4C6E96", "F6F6F4", "B5603C", "C9B48E",
           "A9573F", "B4A68C", "8A7F6C", "6E5A44", "FFDFA0", "B08A45", "D9D2BE", "7E8F6A"]

def tex_palette():
    a = np.zeros((256, 256, 3), np.float32)
    for i, h in enumerate(PAL_HEX):
        r, c = divmod(i, 8)
        a[r*32:(r+1)*32, c*32:(c+1)*32] = hexc(h)
    return save_img("T_Palette", a)

def noise(n, amp):
    return rng.normal(0, amp, (n, n, 1)).astype(np.float32)

def tex_laps(name, base, vertical=False, count=8, n=256):
    a = np.zeros((n, n, 3), np.float32) + hexc(base)
    step = n // count
    for i in range(count):
        a[i*step:i*step+4] *= 0.68
        a[i*step+4:i*step+8] *= 1.07
    if vertical:
        a = np.transpose(a, (1, 0, 2))
    return save_img(name, np.clip(a + noise(n, 0.012), 0, 1))

def tex_shingles(name, cols, rows=8, per=6, n=512):
    a = np.zeros((n, n, 3), np.float32)
    rh, w = n // rows, n // per
    for r in range(rows):
        off = (w // 2) * (r % 2)
        for c in range(per):
            col = hexc(cols[rng.integers(len(cols))])
            xs = (np.arange(c*w + off, (c+1)*w + off)) % n
            a[r*rh:(r+1)*rh, xs] = col
            a[r*rh:(r+1)*rh, xs[:3]] = col * 0.7
        a[(r+1)*rh-7:(r+1)*rh] *= 0.65
    return save_img(name, np.clip(a + noise(n, 0.02), 0, 1))

def tex_stone(n=512, cells=34):
    pts = rng.random((cells, 2)) * n
    pts[:, 1] *= 1.0
    y, x = np.mgrid[0:n, 0:n].astype(np.float32)
    d1 = np.full((n, n), 1e9, np.float32); d2 = d1.copy(); idx = np.zeros((n, n), np.int32)
    for i, (px, py) in enumerate(pts):
        for ox in (-n, 0, n):
            for oy in (-n, 0, n):
                d = np.hypot((x - px - ox) * 0.8, (y - py - oy) * 1.35)
                new = d < d1
                d2 = np.where(new, d1, np.minimum(d2, d))
                idx = np.where(new, i, idx)
                d1 = np.where(new, d, d1)
    cols = np.stack([hexc(["A89C86", "B7AA90", "938773", "C2B49A", "9D8F7A"][rng.integers(5)]) for _ in range(cells)])
    a = cols[idx]
    a[(d2 - d1) < 6] = hexc("6F675A")
    return save_img("T_Stone", np.clip(a + noise(n, 0.025), 0, 1).astype(np.float32))

def tex_floor():
    n = 512; a = np.zeros((n, n, 3), np.float32); pw = n // 8
    for i in range(8):
        col = hexc(["C08A55", "CB9660", "B47F4C", "C68F58"][rng.integers(4)])
        a[:, i*pw:(i+1)*pw] = col
        a[:, i*pw:i*pw+3] = col * 0.65
        cut = rng.integers(n)
        a[cut:cut+3, i*pw:(i+1)*pw] = col * 0.65
    return save_img("T_Floor", np.clip(a + noise(n, 0.012), 0, 1))

def tex_tile():
    n = 256; a = np.zeros((n, n, 3), np.float32) + hexc("DCE0DA")
    for k in (0, 128):
        a[k:k+4] = hexc("A6ACA6"); a[:, k:k+4] = hexc("A6ACA6")
    return save_img("T_Tile", np.clip(a + noise(n, 0.01), 0, 1))

imgs = {
    "M_Palette": (tex_palette(), 1.0),
    "M_Siding": (tex_laps("T_Siding", "97A078"), 1.2),
    "M_Batten": (tex_laps("T_Batten", "97A078", True, 5), 1.2),
    "M_Shake": (tex_shingles("T_Shake", ["A9764A", "B5825A", "9A6A42"], 8, 8), 1.4),
    "M_Shingle": (tex_shingles("T_Shingle", ["806851", "8C735A", "755F4A", "94795E"], 10, 7), 2.0),
    "M_Stone": (tex_stone(), 1.5),
    "M_Floor": (tex_floor(), 1.6),
    "M_Tile": (tex_tile(), 0.8),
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


FL = 0.5          # altura del suelo interior
EV = 3.3          # alero
HW, D = 5.0, 15.0

def sloped_uv(pts, s):
    p = [Vector(q) for q in pts]
    n = (p[1]-p[0]).cross(p[2]-p[0]).normalized()
    u = Vector((0, 0, 1)).cross(n)
    u = u.normalized() if u.length > 1e-4 else Vector((1, 0, 0))
    v = n.cross(u)
    return [(q.dot(u)/s, q.dot(v)/s) for q in p]

def roof_face(mod, pts, th=0.1, under="trim"):
    p = [Vector(q) for q in pts]
    n = Vector((0, 0, 0))
    for i in range(len(p)):
        n += p[i].cross(p[(i+1) % len(p)])
    if n.z < 0:
        p = p[::-1]
    mod.face(p, "M_Shingle", sloped_uv(p, imgs["M_Shingle"][1]))
    low = [q - Vector((0, 0, th)) for q in p]
    mod.face(low[::-1], under)
    for i in range(len(p)):
        j = (i+1) % len(p)
        mod.face([p[j], p[i], low[i], low[j]], "trim")

def extrude_y(mod, pts, y0, y1, mat):
    # pts en (x, z), sentido antihorario visto de frente (-y)
    a = [(x, y0, z) for x, z in pts]; b = [(x, y1, z) for x, z in pts]
    mod.face(a, mat); mod.face(b[::-1], mat)
    for i in range(len(pts)):
        j = (i+1) % len(pts)
        mod.face([a[j], a[i], b[i], b[j]], mat)

PHI = (1 + 5**0.5) / 2
ICO_V = [Vector(v).normalized() for v in ((-1, PHI, 0), (1, PHI, 0), (-1, -PHI, 0), (1, -PHI, 0),
         (0, -1, PHI), (0, 1, PHI), (0, -1, -PHI), (0, 1, -PHI), (PHI, 0, -1), (PHI, 0, 1), (-PHI, 0, -1), (-PHI, 0, 1))]
ICO_F = [(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8),
         (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1)]

def blob(mod, c, rx, ry, rz, mat):
    c = Vector(c)
    for f in ICO_F:
        mod.face([c + Vector((ICO_V[i].x*rx, ICO_V[i].y*ry, ICO_V[i].z*rz)) for i in f], mat)

def bush(mod, x, y, r, mat="leaf", flowers=None):
    blob(mod, (x, y, r*0.7), r, r, r*0.8, mat)
    if flowers:
        for i in range(6):
            a = i*2.4
            blob(mod, (x + r*0.8*math.cos(a), y + r*0.8*math.sin(a), r*0.9 + 0.1*(i % 3)), 0.06, 0.06, 0.06, flowers)

# ---------------- paredes ----------------
front_op = [(-3.65, -1.85, 1.45, 2.75), (-0.55, 0.55, FL, 2.75), (2.2, 4.2, 1.45, 2.75)]
rear_op = [(-3.7, -2.5, 1.45, 2.75), (-0.5, 1.1, FL, 2.7), (2.5, 3.7, 1.45, 2.75)]
left_op = [(4.3, 5.3, 1.45, 2.75), (6.3, 7.6, 1.6, 2.75), (9.2, 9.9, 1.95, 2.75), (12.1, 13.3, 1.45, 2.75)]
right_op = [(1.5, 2.9, 1.45, 2.75), (5.8, 7.2, 1.45, 2.75), (9.2, 9.9, 1.95, 2.75), (12.1, 13.3, 1.45, 2.75)]

sh = Mod("SM_Casa_Paredes")
wall(sh, "x", 0.0, 0.12, -HW, 1.6, FL, EV, "M_Siding", front_op[:2], col=(0.0, 0.2))
wall(sh, "x", 0.0, 0.12, 1.6, HW, FL, EV, "M_Batten", front_op[2:], col=(0.0, 0.2))
wall(sh, "x", 0.12, 0.2, -4.8, 4.8, FL, EV, "plaster", front_op)
wall(sh, "x", D-0.12, D, -HW, HW, FL, EV, "M_Siding", rear_op, col=(D-0.2, D))
wall(sh, "x", D-0.2, D-0.12, -4.8, 4.8, FL, EV, "plaster", rear_op)
wall(sh, "y", -HW, -4.88, 0.12, D-0.12, FL, EV, "M_Siding", left_op, col=(-HW, -4.8))
wall(sh, "y", -4.88, -4.8, 0.2, D-0.2, FL, EV, "plaster", left_op)
wall(sh, "y", 4.88, HW, 0.12, D-0.12, FL, EV, "M_Siding", right_op, col=(4.8, HW))
wall(sh, "y", 4.8, 4.88, 0.2, D-0.2, FL, EV, "plaster", right_op)
for x in (-HW, HW):
    for y in (0, D):
        sh.box(x-0.07, x+0.07, y-0.07, y+0.07, FL, EV, "trim", skip="b")

base = Mod("SM_Casa_Zocalo")
wall(base, "x", -0.06, 0.12, -HW-0.06, HW+0.06, 0, FL, "M_Stone")
wall(base, "x", D-0.12, D+0.06, -HW-0.06, HW+0.06, 0, FL, "M_Stone")
base.box(-HW-0.06, -HW+0.12, 0.12, D-0.12, 0, FL, "M_Stone", skip="b")
base.box(HW-0.12, HW+0.06, 0.12, D-0.12, 0, FL, "M_Stone", skip="b")
base.box(1.6, HW+0.1, -0.14, 0.0, 0, 1.3, "M_Stone", skip="bk")
base.box(1.55, HW+0.14, -0.18, 0.0, 1.3, 1.38, "stone", skip="k")
for b in ((-HW-0.06, HW+0.06, -0.06, 0.12), (-HW-0.06, HW+0.06, D-0.12, D+0.06), (-HW-0.06, -HW+0.12, 0.12, D-0.12), (HW-0.12, HW+0.06, 0.12, D-0.12)):
    base.col.append((*b, 0, FL))
for x in (-2.0, 2.5):
    base.box(x, x+0.6, D+0.06, D+0.07, 0.15, 0.35, "dksteel", skip="f")

floor = Mod("SM_Casa_Suelo")
floor.box(-4.8, 4.8, 0.2, 8.4, FL-0.1, FL, "M_Floor", skip="b", col=True)
floor.box(-0.6, 0.8, 8.4, D-0.2, FL-0.1, FL, "M_Floor", skip="b", col=True)
floor.box(-4.8, -0.6, 8.4, 10.6, FL-0.1, FL, "M_Tile", skip="b", col=True)
floor.box(-4.8, -0.6, 10.6, D-0.2, FL-0.1, FL, "M_Floor", skip="b", col=True)
floor.box(0.8, 4.8, 8.4, 11.0, FL-0.1, FL, "M_Tile", skip="b", col=True)
floor.box(0.8, 4.8, 11.0, D-0.2, FL-0.1, FL, "M_Floor", skip="b", col=True)
floor.box(-0.55, 0.55, 0.0, 0.2, FL-0.1, FL, "dkwood", skip="b", col=True)
floor.box(-0.5, 1.1, D-0.2, D, FL-0.1, FL, "dkwood", skip="b", col=True)

# ---------------- tejado ----------------
roof = Mod("SM_Casa_Tejado")
roof.box(-4.8, 4.8, 0.2, D-0.2, EV, EV+0.08, "plaster")
o = 0.45
e = [(-HW-o, -o, EV), (HW+o, -o, EV), (HW+o, D+o, EV), (-HW-o, D+o, EV)]
TZ = 5.45
t = [(-3.7, 1.4, TZ), (3.7, 1.4, TZ), (3.7, D-1.4, TZ), (-3.7, D-1.4, TZ)]
for i in range(4):
    j = (i+1) % 4
    roof_face(roof, [e[i], e[j], t[j], t[i]])
r0, r1 = (0, 2.0, TZ+0.4), (0, D-2.0, TZ+0.4)
roof_face(roof, [t[0], r0, r1, t[3]])
roof_face(roof, [t[1], t[2], r1, r0])
roof_face(roof, [t[0], t[1], r0])
roof_face(roof, [t[2], t[3], r1])
for y in (-o, D+o):
    roof.box(-HW-o, HW+o, y-0.04, y+0.04, EV-0.14, EV, "trim")
for x in (-HW-o, HW+o):
    roof.box(x-0.04, x+0.04, -o, D+o, EV-0.14, EV, "trim")
roof.cyl(2.0, 11.5, 4.9, 6.2, 0.07, "dksteel", 8)

def gable(mod, x0, x1, apex_x, apex_z, base_z, yf, yb, over, mat, vent=True):
    d = -1 if yf < yb else 1
    tri = [(x0, base_z), (x1, base_z), (apex_x, apex_z-0.12)]
    if d < 0:
        extrude_y(mod, tri, yf, yf+0.15, mat)
    else:
        extrude_y(mod, tri, yf-0.15, yf, mat)
    front = yf + d*over
    for xe in (x0, x1):
        dx = -0.3 if xe == x0 else 0.3
        slope = (apex_z - base_z) / (apex_x - xe)
        ze = base_z + slope*dx
        roof_face(mod, [(xe+dx, front, ze+0.08), (apex_x, front, apex_z+0.08), (apex_x, yb, apex_z+0.08), (xe+dx, yb, ze+0.08)])
        mod.tube((xe+dx, front+d*0.02, ze-0.02), (apex_x, front+d*0.02, apex_z-0.02), 0.07, 0.07, "trim", 4)
    if vent:
        y = yf + d*0.02
        mod.box(apex_x-0.24, apex_x+0.24, min(y, yf), max(y, yf), apex_z-1.1, apex_z-0.5, "trim")
        for k in range(5):
            z = apex_z - 1.04 + k*0.1
            mod.box(apex_x-0.18, apex_x+0.18, min(y+d*0.01, yf), max(y+d*0.01, yf), z, z+0.04, "dksteel")
    mod.box(x0-0.1, x1+0.1, min(yf+d*0.08, yf), max(yf+d*0.08, yf), base_z-0.12, base_z+0.02, "trim")

gable(roof, -5.15, 1.65, -1.75, 5.7, EV, -0.02, 3.4, 0.45, "M_Shake")
gable(roof, -5.15, 0.9, -2.1, 5.55, EV, D+0.02, D-3.4, 0.45, "M_Shake")

# ---------------- porche ----------------
por = Mod("SM_Casa_Porche")
por.box(-HW, 1.6, -2.0, -0.06, 0.0, FL-0.06, "M_Stone", skip="b")
por.box(-HW-0.05, 1.65, -2.06, -0.06, FL-0.06, FL, "M_Floor", col=True)
por.col.append((-HW, 1.6, -2.0, -0.06, 0, FL-0.06))
roof_face(por, [(-5.35, -2.3, 3.08), (1.85, -2.3, 3.08), (1.85, 0.0, 3.5), (-5.35, 0.0, 3.5)])
por.box(-5.1, 1.55, -2.0, -1.72, 2.86, 3.06, "trim")
for x in (-4.85, -1.35, 1.35):
    por.box(x-0.27, x+0.27, -2.1, -1.6, FL, 1.3, "M_Stone", skip="b", col=True)
    por.box(x-0.31, x+0.31, -2.14, -1.56, 1.3, 1.38, "stone")
    por.tube((x, -1.85, 1.38), (x, -1.85, 2.86), 0.2, 0.13, "wood", 4, caps="")
    por.box(x-0.16, x+0.16, -2.01, -1.69, 2.8, 2.88, "dkwood")

def railing(mod, a, b, z, col=True):
    a, b = Vector((a[0], a[1], z)), Vector((b[0], b[1], z))
    up = Vector((0, 0, 1))
    mod.tube(a + up*0.9, b + up*0.9, 0.045, 0.045, "wood", 4)
    mod.tube(a + up*0.15, b + up*0.15, 0.03, 0.03, "wood", 4)
    n = max(2, int((b-a).length / 0.18))
    for i in range(n+1):
        p = a.lerp(b, i/n)
        mod.tube(p + up*0.15, p + up*0.9, 0.022, 0.022, "wood", 4, caps="")
    for p in (a, b):
        mod.tube(p, p + up*1.0, 0.06, 0.06, "dkwood", 4)
    if col:
        mod.col.append((min(a.x, b.x)-0.05, max(a.x, b.x)+0.05, min(a.y, b.y)-0.05, max(a.y, b.y)+0.05, z, z+0.95))

railing(por, (-4.95, -1.6), (-4.95, -0.15), FL)
railing(por, (1.5, -1.6), (1.5, -0.15), FL)
# gablete de entrada con entramado
for xe in (-1.85, 1.85):
    roof_face(por, [(xe*1.14, -2.45, 3.02), (0, -2.45, 4.32), (0, -0.3, 4.32), (xe*1.14, -0.3, 3.02)])
    por.tube((xe*1.14, -2.47, 2.93), (0, -2.47, 4.22), 0.07, 0.07, "trim", 4)
extrude_y(por, [(-1.7, 3.06), (1.7, 3.06), (0, 4.2)], -1.82, -1.78, "sage")
por.box(-1.8, 1.8, -2.02, -1.86, 3.04, 3.18, "wood")
por.box(-0.07, 0.07, -2.0, -1.9, 3.18, 4.12, "wood")
for s in (-1, 1):
    por.tube((0, -1.95, 3.25), (s*0.8, -1.95, 3.66), 0.05, 0.05, "wood", 4)
# escalones
for i in range(3):
    y1 = -2.06 - i*0.32
    por.box(-1.1-0.02*i, 1.1+0.02*i, y1-0.32, y1, 0, 0.375 - i*0.125, "stone", skip="b", col=True)

det = Mod("SM_Casa_Detalles_Frente")
def lantern(mod, x, y, z, out):
    o = Vector(out)
    c = Vector((x, y, z)) + o*0.1
    mod.tube((x, y, z+0.16), c + Vector((0, 0, 0.16)), 0.012, 0.012, "black", 4)
    mod.tube(c + Vector((0, 0, -0.14)), c + Vector((0, 0, 0.1)), 0.055, 0.08, "neon:light", 4, caps="a")
    mod.tube(c + Vector((0, 0, 0.1)), c + Vector((0, 0, 0.18)), 0.11, 0.02, "black", 4, caps="a")
for x in (-0.95, 0.95):
    lantern(det, x, 0.0, 2.25, (0, -1, 0))
det.box(0.88, 1.12, -0.03, 0.0, 1.65, 1.82, "steel", skip="k")
# jardinera con flores
det.box(2.15, 4.25, -0.34, -0.14, 1.14, 1.38, "wood")
for i in range(16):
    x = 2.25 + i*0.128
    blob(det, (x, -0.24, 1.43 + 0.04*(i % 3)), 0.09, 0.09, 0.08, "leaf")
    blob(det, (x+0.03, -0.3, 1.5 + 0.03*(i % 4)), 0.045, 0.045, 0.045, ("red", "pink", "white", "yellow")[i % 4])

# ---------------- ventanas y puertas ----------------
win = Mod("SM_Casa_Ventanas")
glass = Mod("SM_Casa_Cristal")
def window(axis, plane, out, a0, a1, z0, z1, panes=2):
    def box(u0, u1, d0, d1, w0, w1, mat):
        lo, hi = sorted((plane + out*d0, plane + out*d1))
        if axis == "x":
            win.box(u0, u1, lo, hi, w0, w1, mat)
        else:
            win.box(lo, hi, u0, u1, w0, w1, mat)
    box(a0-0.1, a1+0.1, -0.02, 0.05, z1, z1+0.12, "trim")
    box(a0-0.12, a1+0.12, -0.02, 0.1, z0-0.1, z0, "trim")
    box(a0-0.1, a0+0.05, -0.02, 0.04, z0, z1, "trim")
    box(a1-0.05, a1+0.1, -0.02, 0.04, z0, z1, "trim")
    w = (a1 - a0) / panes
    for i in range(1, panes):
        box(a0+i*w-0.045, a0+i*w+0.045, -0.06, 0.03, z0, z1, "trim")
    for i in range(panes):
        mid = a0 + (i+0.5)*w
        box(mid-0.012, mid+0.012, -0.055, -0.035, (z0+z1)/2, z1, "trim")
    box(a0, a1, -0.06, -0.03, (z0+z1)/2-0.025, (z0+z1)/2+0.025, "trim")
    d = plane - out*0.045
    if axis == "x":
        q = [(a0, d, z0), (a1, d, z0), (a1, d, z1), (a0, d, z1)]
    else:
        q = [(d, a0, z0), (d, a1, z0), (d, a1, z1), (d, a0, z1)]
    glass.face(q, "M_Glass")

window("x", 0.0, -1, -3.65, -1.85, 1.45, 2.75)
window("x", 0.0, -1, 2.2, 4.2, 1.45, 2.75)
window("x", D, 1, -3.7, -2.5, 1.45, 2.75)
window("x", D, 1, 2.5, 3.7, 1.45, 2.75)
for a0, a1, z0, z1 in left_op:
    window("y", -HW, -1, a0, a1, z0, z1, 1 if a1-a0 < 0.9 else 2)
for a0, a1, z0, z1 in right_op:
    window("y", HW, 1, a0, a1, z0, z1, 1 if a1-a0 < 0.9 else 2)
for x0, x1, y, outy in ((-0.55, 0.55, 0.0, -1), (-0.5, 1.1, D, 1)):
    zt = 2.75 if y == 0 else 2.7
    for a, b, c, d_ in ((x0-0.12, x0, FL, zt), (x1, x1+0.12, FL, zt), (x0-0.14, x1+0.14, zt, zt+0.14)):
        lo, hi = sorted((y + outy*0.05, y - outy*0.05))
        win.box(a, b, lo, hi, c, d_, "trim")

door = Mod("SM_Casa_Puerta_Entrada", origin=(-0.55, 0.08, FL))
door.box(-0.55, 0.55, 0.05, 0.11, FL, 2.05, "wood", col=True)
door.box(-0.55, -0.42, 0.05, 0.11, 2.05, 2.75, "wood")
door.box(0.42, 0.55, 0.05, 0.11, 2.05, 2.75, "wood")
door.box(-0.42, 0.42, 0.05, 0.11, 2.62, 2.75, "wood")
for x in (-0.14, 0.14):
    door.box(x-0.015, x+0.015, 0.06, 0.1, 2.05, 2.62, "wood")
door.box(-0.42, 0.42, 0.06, 0.1, 2.32, 2.35, "wood")
door.face([(-0.42, 0.08, 2.05), (0.42, 0.08, 2.05), (0.42, 0.08, 2.62), (-0.42, 0.08, 2.62)], "M_Glass")
for x0, x1 in ((-0.4, -0.06), (0.06, 0.4)):
    door.box(x0, x1, 0.035, 0.05, 0.75, 1.85, "dkwood")
door.box(-0.5, 0.5, 0.025, 0.05, 1.93, 2.0, "dkwood")
for y in (0.0, 0.14):
    door.box(0.36, 0.44, y, y+0.03, 1.45, 1.55, "brass")

slide = Mod("SM_Casa_Puerta_Corredera", origin=(-0.5, D-0.08, FL))
for x0, x1, y in ((-0.5, 0.33, D-0.1), (0.27, 1.1, D-0.06)):
    for a, b, c, d_ in ((x0, x0+0.07, FL, 2.7), (x1-0.07, x1, FL, 2.7), (x0+0.07, x1-0.07, FL, FL+0.1), (x0+0.07, x1-0.07, 2.6, 2.7)):
        slide.box(a, b, y-0.02, y+0.02, c, d_, "trim")
    slide.face([(x0+0.07, y, FL+0.1), (x1-0.07, y, FL+0.1), (x1-0.07, y, 2.6), (x0+0.07, y, 2.6)], "M_Glass")
slide.col.append((-0.5, 1.1, D-0.12, D-0.04, FL, 2.7))

# ---------------- chimenea ----------------
chi = Mod("SM_Casa_Chimenea", origin=(-HW, 2.45, 0))
chi.box(-5.55, -HW, 1.55, 3.35, 0, 1.9, "M_Stone", skip="b", col=True)
p = [(-5.55, 1.55, 1.9), (-HW, 1.55, 1.9), (-HW, 3.35, 1.9), (-5.55, 3.35, 1.9)]
q = [(-5.5, 1.95, 2.6), (-HW, 1.95, 2.6), (-HW, 2.95, 2.6), (-5.5, 2.95, 2.6)]
for i in range(4):
    j = (i+1) % 4
    chi.face([p[i], p[j], q[j], q[i]], "M_Stone")
chi.box(-5.5, -4.95, 1.95, 2.95, 2.6, 6.35, "M_Stone", skip="b")
chi.box(-5.56, -4.89, 1.89, 3.01, 6.35, 6.47, "stone")
chi.cyl(-5.22, 2.45, 6.47, 6.7, 0.14, "black", 10)
chi.cyl(-5.22, 2.45, 6.72, 6.78, 0.22, "dksteel", 10)
# hogar interior
chi.box(-4.8, -4.45, 1.55, 3.35, FL, 1.65, "M_Stone", skip="b", col=True)
chi.box(-4.45, -4.44, 2.0, 2.9, FL+0.05, 1.25, "black")
chi.box(-4.441, -4.439, 2.2, 2.7, FL+0.08, FL+0.35, "neon:light")
chi.box(-4.8, -4.35, 1.45, 3.45, 1.65, 1.74, "dkwood")
chi.box(-4.8, -4.6, 1.95, 2.95, 1.74, EV, "M_Stone")
chi.box(-4.45, -4.0, 1.7, 3.2, FL, FL+0.05, "dkstone")

# ---------------- terraza trasera ----------------
deck = Mod("SM_Casa_Terraza")
deck.box(-1.6, 3.6, D+0.06, D+2.2, FL-0.1, FL, "M_Floor", col=True)
for x in (-1.5, 0.0, 2.0, 3.5):
    for y in (D+0.2, D+2.1):
        deck.box(x-0.06, x+0.06, y-0.06, y+0.06, 0, FL-0.1, "dkwood", skip="b")
for y in (D+2.17,):
    for x0, x1 in ((-1.6, -0.3), (1.0, 3.6)):
        deck.box(x0, x1, y, y+0.02, 0.06, FL-0.1, "wood")
railing(deck, (-1.55, D+2.15), (-0.35, D+2.15), FL)
railing(deck, (1.05, D+2.15), (3.55, D+2.15), FL)
railing(deck, (-1.55, D+0.15), (-1.55, D+2.15), FL)
railing(deck, (3.55, D+0.15), (3.55, D+2.15), FL)
for i in range(3):
    y0 = D+2.2 + i*0.3
    deck.box(-0.3, 1.0, y0, y0+0.3, 0, 0.375 - i*0.125, "wood", skip="b", col=True)

def chair(mod, x, y, z, face, seat="wood", col=True):
    f = Vector(face); s = Vector((-f.y, f.x, 0))
    c = Vector((x, y, z))
    def bx(du, dv, wu, wv, z0, z1, mat):
        cx = c.x + f.x*du + s.x*dv; cy = c.y + f.y*du + s.y*dv
        hx = abs(f.x)*wu/2 + abs(s.x)*wv/2; hy = abs(f.y)*wu/2 + abs(s.y)*wv/2
        mod.box(cx-hx, cx+hx, cy-hy, cy+hy, z+z0, z+z1, mat)
    for du in (-0.19, 0.19):
        for dv in (-0.19, 0.19):
            bx(du, dv, 0.05, 0.05, 0, 0.44, "dkwood")
    bx(0, 0, 0.46, 0.46, 0.44, 0.5, seat)
    bx(-0.21, 0, 0.05, 0.46, 0.5, 0.98, seat)
    if col:
        mod.col.append((x-0.23, x+0.23, y-0.23, y+0.23, z, z+0.5))

def round_table(mod, x, y, z, r, h, top="wood"):
    mod.cyl(x, y, z, z+0.04, r*0.55, "dkwood", 10, caps="b")
    mod.cyl(x, y, z+0.04, z+h-0.05, 0.05, "dkwood", 8, caps="")
    mod.cyl(x, y, z+h-0.05, z+h, r, top, 16)
    mod.col.append((x-r, x+r, y-r, y+r, z, z+h))

round_table(deck, 2.3, D+1.15, FL, 0.45, 0.74)
chair(deck, 1.6, D+1.15, FL, (1, 0, 0))
chair(deck, 3.0, D+1.15, FL, (-1, 0, 0))

# ---------------- exterior trasero y lateral ----------------
ext = Mod("SM_Casa_Exterior_Props")
for x in (-1.0, 2.0):
    lantern(ext, x, D, 2.25, (0, 1, 0))
for k in range(5):
    r = 0.26 - k*0.025
    for i in range(14):
        a, b = 2*math.pi*i/14, 2*math.pi*(i+1)/14
        ext.tube((-1.6+r*math.cos(a), D+0.08+k*0.01, 1.15+r*math.sin(a)), (-1.6+r*math.cos(b), D+0.08+k*0.01, 1.15+r*math.sin(b)), 0.018, 0.018, "green", 4, caps="")
ext.box(-1.66, -1.54, D, D+0.08, 1.38, 1.5, "dksteel")
# banco de jardineria y armario
ext.box(-3.5, -2.4, D+0.1, D+0.55, 0.78, 0.84, "wood")
ext.box(-3.5, -2.4, D+0.1, D+0.55, 0.3, 0.34, "wood")
for x in (-3.48, -2.46):
    for y in (D+0.12, D+0.5):
        ext.box(x, x+0.05, y, y+0.05, 0, 0.84, "dkwood", skip="b")
for x in (-3.25, -2.75):
    ext.tube((x, D+0.3, 0.84), (x, D+0.3, 1.02), 0.08, 0.11, "terracotta", 8, caps="a")
    blob(ext, (x, D+0.3, 1.1), 0.12, 0.12, 0.12, "leaf")
ext.col.append((-3.5, -2.4, D+0.1, D+0.55, 0, 0.84))
ext.box(-4.8, -3.75, D+0.1, D+0.65, 0.05, 1.0, "linen", col=True)
ext.box(-4.86, -3.69, D+0.07, D+0.7, 1.0, 1.07, "wood")
ext.box(-4.285, -4.265, D+0.65, D+0.66, 0.1, 0.96, "dkwood", skip="f")
# aire acondicionado y contadores
ext.box(HW+0.1, HW+0.55, 9.8, 10.8, 0.08, 0.85, "white", col=True)
ext.disc((HW+0.555, 10.18, 0.47), 0.3, "+x", "dksteel", 14)
ext.disc((HW+0.558, 10.18, 0.47), 0.08, "+x", "black", 8)
for y, w in ((11.3, 0.36), (11.85, 0.2)):
    ext.box(HW, HW+0.14, y, y+w, 1.35, 1.8, "steel")
ext.disc((HW+0.145, 11.48, 1.6), 0.12, "+x", "white", 10)
ext.tube((HW+0.06, 11.48, 1.35), (HW+0.06, 11.48, 0.5), 0.025, 0.025, "dksteel", 6)
# bajantes
for x, y in ((-HW-0.1, 0.25), (HW+0.1, 0.25), (-HW-0.1, D-0.25), (HW+0.1, D-0.25)):
    ext.tube((x, y, 0.1), (x, y, EV-0.1), 0.045, 0.045, "trim", 6)
# buzon
ext.box(3.95, 4.05, -4.5, -4.4, 0, 1.05, "dkwood", skip="b", col=True)
ext.box(3.86, 4.14, -4.72, -4.25, 1.05, 1.25, "steel")
ext.tube((4.0, -4.72, 1.25), (4.0, -4.25, 1.25), 0.14, 0.14, "steel", 10)
ext.box(4.14, 4.17, -4.4, -4.36, 1.2, 1.52, "red")
ext.box(4.14, 4.17, -4.5, -4.36, 1.42, 1.52, "red")

fence = Mod("SM_Casa_Valla")
def fence_run(a, b):
    a, b = Vector((a[0], a[1], 0)), Vector((b[0], b[1], 0))
    d = (b-a).normalized(); s = Vector((-d.y, d.x, 0))*0.015
    n = int((b-a).length / 0.2)
    step = (b-a).length / n
    for i in range(n):
        p0 = a + d*(i*step + 0.015); p1 = a + d*((i+1)*step - 0.015)
        h = 1.45
        lo = [p0 - s, p1 - s, p1 + s, p0 + s]
        hi = [q + Vector((0, 0, h)) for q in lo]
        fence.face(hi, "wood")
        for k in range(4):
            m = (k+1) % 4
            fence.face([lo[k], lo[m], hi[m], hi[k]], "wood")
    fence.col.append((min(a.x, b.x)-0.04, max(a.x, b.x)+0.04, min(a.y, b.y)-0.04, max(a.y, b.y)+0.04, 0, 1.45))
fence_run((-7.4, 1.0), (-7.4, 20.0))
fence_run((-7.4, 20.0), (7.4, 20.0))
fence_run((7.4, 20.0), (7.4, 13.0))
fence_run((7.4, 13.0), (6.3, 13.0))
fence_run((-HW-0.1, 1.0), (-7.4, 1.0))
# puerta del jardin
for x in (5.1, 6.3):
    fence.box(x-0.07, x+0.07, 12.93, 13.07, 0, 1.75, "dkwood", skip="b", col=True)
gate = Mod("SM_Casa_Cancela", origin=(5.18, 13.0, 0))
for i in range(6):
    x = 5.18 + i*0.175
    h = 1.45 + 0.2*math.sin(math.pi*(i+0.5)/6)
    gate.box(x, x+0.16, 12.98, 13.02, 0.08, h, "wood")
gate.box(5.18, 6.22, 12.95, 12.98, 0.35, 0.45, "dkwood")
gate.box(5.18, 6.22, 12.95, 12.98, 1.15, 1.25, "dkwood")
gate.col.append((5.18, 6.22, 12.96, 13.04, 0, 1.6))

gr = Mod("SM_Casa_Terreno")
gr.box(-8.0, 8.0, -5.2, 21.0, -0.12, 0.0, "grass", skip="b", col=True)
for i, (w, y) in enumerate(((0.62, -3.3), (0.7, -3.75), (0.6, -4.2), (0.72, -4.65), (0.66, -5.05))):
    x = 0.12 * (-1)**i
    gr.face([(x-w, y-0.18, 0.005), (x+w*0.9, y-0.22, 0.005), (x+w, y+0.16, 0.005), (x-w*0.85, y+0.2, 0.005)], "stone")
for i in range(5):
    y = D+3.3 + i*0.42
    gr.face([(-0.15, y, 0.005), (0.85, y+0.03, 0.005), (0.78, y+0.34, 0.005), (-0.1, y+0.3, 0.005)], "stone")
for b in ((-4.9, -1.5, -2.85, -2.1), (1.4, 5.3, -0.9, -0.2)):
    gr.face([(b[0], b[2], 0.008), (b[1], b[2], 0.008), (b[1], b[3], 0.008), (b[0], b[3], 0.008)], "soil")

gar = Mod("SM_Casa_Vegetacion")
for x, r, m, fl in ((-4.4, 0.38, "leaf", None), (-3.5, 0.3, "dkleaf", "purple"), (-2.6, 0.25, "leaf", "white"), (-1.75, 0.3, "leaf", "pink")):
    bush(gar, x, -2.45, r, m, fl)
for x, r, m, fl in ((1.9, 0.34, "leaf", "red"), (2.75, 0.3, "dkleaf", "yellow"), (3.6, 0.26, "leaf", "purple"), (4.55, 0.4, "leaf", None)):
    bush(gar, x, -0.55, r, m, fl)
for y in (0.6, 4.0, 5.6, 8.3):
    bush(gar, -HW-0.55, y, 0.38, "leaf")
for y in (0.8, 3.8, 8.3):
    bush(gar, HW+0.55, y, 0.36, "dkleaf")
gar.tube((-HW-0.55, 7.0, 0), (-HW-0.55, 7.0, 1.4), 0.35, 0.02, "dkleaf", 8, caps="a")
for x, y in ((-6.3, 18.7), (6.2, 18.3)):
    gar.tube((x, y, 0), (x, y, 1.9), 0.16, 0.1, "dkwood", 8, caps="")
    for dx, dz, r in ((0, 2.5, 1.0), (-0.6, 2.1, 0.7), (0.65, 2.15, 0.65), (0.1, 3.15, 0.65)):
        blob(gar, (x+dx, y, dz), r, r, r*0.85, "leaf")
    gar.col.append((x-0.18, x+0.18, y-0.18, y+0.18, 0, 1.9))
for y in (0.0,):
    for x in (-4.3, 0.9):
        gar.tube((x, -0.55, FL), (x, -0.55, FL+0.35), 0.13, 0.19, "terracotta", 10, caps="a")
        blob(gar, (x, -0.55, FL+0.5), 0.24, 0.24, 0.22, "leaf")

bench = Mod("SM_Casa_Banco")
for x in (-3.7, -1.95):
    bench.box(x, x+0.07, -0.75, -0.2, FL, FL+0.65, "dkwood", skip="b")
bench.box(-3.7, -1.88, -0.75, -0.25, FL+0.4, FL+0.47, "wood")
bench.box(-3.7, -1.88, -0.25, -0.18, FL+0.55, FL+0.95, "wood")
bench.box(-3.7, -1.88, -0.26, -0.17, FL+0.95, FL+1.02, "dkwood")
bench.col.append((-3.7, -1.88, -0.75, -0.18, FL, FL+0.47))

# ---------------- tabiques ----------------
tab = Mod("SM_Casa_Tabiques")
Z1 = EV
def inner(axis, at, a0, a1, doors=()):
    ops = [(d, d+0.9, FL, FL+2.1) for d in doors]
    wall(tab, axis, at-0.05, at+0.05, a0, a1, FL, Z1, "plaster", ops, col=(at-0.05, at+0.05))
    for d in doors:
        for u0, u1, w0, w1 in ((d-0.07, d, FL, FL+2.17), (d+0.9, d+0.97, FL, FL+2.17), (d, d+0.9, FL+2.1, FL+2.17)):
            b = (u0, u1, at-0.07, at+0.07) if axis == "x" else (at-0.07, at+0.07, u0, u1)
            tab.box(*b, w0, w1, "trim")
inner("x", 8.4, -4.8, -0.6)
inner("y", -0.6, 8.45, D-0.2, (9.1, 11.0))
inner("y", 0.8, 8.4, D-0.2, (9.1, 11.4))
inner("x", 10.6, -4.8, -0.65)
inner("x", 8.4, 0.85, 4.8)
inner("x", 11.0, 0.85, 4.8)

# ---------------- muebles ----------------
def sofa(mod, x, y, face, width, mat="sofa"):
    f = Vector(face); s = Vector((-f.y, f.x, 0))
    def bx(du, dv, wu, wv, z0, z1, m):
        cx = x + f.x*du + s.x*dv; cy = y + f.y*du + s.y*dv
        hx = abs(f.x)*wu/2 + abs(s.x)*wv/2; hy = abs(f.y)*wu/2 + abs(s.y)*wv/2
        mod.box(cx-hx, cx+hx, cy-hy, cy+hy, FL+z0, FL+z1, m)
        return (cx-hx, cx+hx, cy-hy, cy+hy)
    base_ = bx(0, 0, 0.85, width, 0.06, 0.34, mat)
    n = max(1, round((width-0.3)/0.65))
    cw = (width-0.3)/n
    for i in range(n):
        dv = -(width-0.3)/2 + cw*(i+0.5)
        bx(0.05, dv, 0.7, cw-0.03, 0.34, 0.47, mat)
        bx(-0.21, dv, 0.16, cw-0.06, 0.47, 0.84, mat)
    bx(-0.36, 0, 0.14, width, 0.34, 0.9, mat)
    for sg in (-1, 1):
        bx(0, sg*(width/2-0.08), 0.85, 0.16, 0.34, 0.62, mat)
    for du in (-0.36, 0.36):
        for dv in (-width/2+0.07, width/2-0.07):
            bx(du, dv, 0.06, 0.06, 0, 0.06, "dkwood")
    mod.col.append((*base_, FL, FL+0.6))

def rug(mod, x0, x1, y0, y1):
    mod.box(x0, x1, y0, y1, FL, FL+0.012, "rug2", skip="b")
    mod.box(x0+0.15, x1-0.15, y0+0.15, y1-0.15, FL+0.012, FL+0.016, "rug", skip="b")

def table(mod, x0, x1, y0, y1, h, top="wood", z=FL):
    mod.box(x0, x1, y0, y1, z+h-0.06, z+h, top)
    for x in (x0+0.05, x1-0.11):
        for y in (y0+0.05, y1-0.11):
            mod.box(x, x+0.06, y, y+0.06, z, z+h-0.06, "dkwood", skip="b")
    mod.col.append((x0, x1, y0, y1, z, z+h))

sal = Mod("SM_Casa_Muebles_Salon")
# zona de chimenea
rug(sal, -4.1, -1.6, 1.0, 4.0)
sofa(sal, -2.85, 4.1, (0, -1, 0), 2.0)
sofa(sal, -1.3, 2.3, (-1, 0, 0), 0.95)
sofa(sal, -2.85, 0.75, (0, 1, 0), 0.95)
round_table(sal, -2.85, 2.4, FL, 0.45, 0.45)
# sala principal
rug(sal, 1.7, 4.4, 0.9, 3.7)
sofa(sal, 4.25, 2.3, (-1, 0, 0), 2.1)
sofa(sal, 2.6, 0.7, (0, 1, 0), 0.95)
sofa(sal, 2.6, 3.9, (0, -1, 0), 0.95)
table(sal, 2.35, 3.25, 1.95, 2.65, 0.45)
for y in (1.0, 3.65):
    table(sal, 4.2, 4.65, y-0.02, y+0.43, 0.55)
    sal.cyl(4.42, y+0.2, FL+0.55, FL+0.75, 0.04, "brass", 8)
    sal.tube((4.42, y+0.2, FL+0.72), (4.42, y+0.2, FL+0.98), 0.17, 0.1, "neon:light", 10, caps="")

com = Mod("SM_Casa_Comedor")
table(com, 2.3, 3.4, 5.4, 7.4, 0.76)
for y in (5.8, 6.4, 7.0):
    chair(com, 1.95, y, FL, (1, 0, 0))
    chair(com, 3.75, y, FL, (-1, 0, 0))
com.cyl(2.85, 6.4, FL+0.76, FL+0.92, 0.1, "terracotta", 8)
blob(com, (2.85, 6.4, FL+1.02), 0.14, 0.14, 0.12, "leaf")

coc = Mod("SM_Casa_Cocina")
def cabinet(x0, x1, y0, y1, top="stone"):
    coc.box(x0+0.03, x1-0.03, y0+0.02, y1-0.02, FL, FL+0.86, "linen", skip="b")
    coc.box(x0, x1, y0, y1, FL+0.86, FL+0.92, top)
    coc.col.append((x0, x1, y0, y1, FL, FL+0.92))
cabinet(-4.8, -4.15, 5.3, 8.35)
cabinet(-4.15, -1.5, 7.7, 8.35)
for i in range(6):
    y = 5.45 + i*0.48
    coc.box(-4.18, -4.155, y+0.14, y+0.3, FL+0.68, FL+0.71, "brass")
coc.box(-4.65, -4.3, 6.7, 7.3, FL+0.921, FL+0.93, "dksteel")
coc.tube((-4.72, 7.0, FL+0.92), (-4.72, 7.0, FL+1.2), 0.022, 0.022, "steel", 6)
coc.tube((-4.72, 7.0, FL+1.2), (-4.5, 7.0, FL+1.2), 0.022, 0.022, "steel", 6)
coc.box(-2.9, -2.1, 7.72, 8.33, FL+0.92, FL+0.94, "black")
for x in (-2.7, -2.3):
    for y in (7.87, 8.18):
        coc.disc((x, y, FL+0.942), 0.11, "+z", "dksteel", 10)
coc.box(-2.9, -2.1, 8.0, 8.35, FL+1.75, FL+1.95, "steel")
for x0, x1 in ((-4.15, -2.95), (-2.05, -1.5)):
    coc.box(x0, x1, 8.0, 8.35, FL+1.5, FL+2.3, "linen")
coc.box(-1.4, -0.65, 7.65, 8.35, FL, FL+1.95, "steel", skip="b", col=True)
coc.box(-1.3, -1.27, 7.62, 7.65, FL+0.8, FL+1.6, "black")
# isla y taburetes
cabinet(-2.9, -2.2, 5.4, 7.0, "wood")
coc.box(-2.2, -1.9, 5.4, 7.0, FL+0.86, FL+0.92, "wood")
for y in (5.7, 6.2, 6.7):
    coc.cyl(-1.75, y, FL, FL+0.03, 0.17, "dksteel", 10, caps="b")
    coc.cyl(-1.75, y, FL+0.03, FL+0.62, 0.03, "steel", 6, caps="")
    coc.cyl(-1.75, y, FL+0.62, FL+0.68, 0.17, "cream", 12)

def bed(mod, x0, x1, y0, y1, head, blanket):
    mod.box(x0, x1, y0, y1, FL+0.1, FL+0.32, "wood")
    mod.box(x0+0.04, x1-0.04, y0+0.04, y1-0.04, FL+0.32, FL+0.52, "white")
    if head == "-x":
        mod.box(x0-0.08, x0, y0, y1, FL, FL+1.1, "dkwood", skip="b")
        mod.box(x0+0.7, x1-0.02, y0+0.02, y1-0.02, FL+0.52, FL+0.57, blanket)
        for y in ((y0+y1)/2-0.55, (y0+y1)/2+0.1):
            mod.box(x0+0.12, x0+0.5, y, y+0.45, FL+0.52, FL+0.64, "linen")
    else:
        mod.box(x1, x1+0.08, y0, y1, FL, FL+1.1, "dkwood", skip="b")
        mod.box(x0+0.02, x1-0.7, y0+0.02, y1-0.02, FL+0.52, FL+0.57, blanket)
        for y in ((y0+y1)/2-0.55, (y0+y1)/2+0.1):
            mod.box(x1-0.5, x1-0.12, y, y+0.45, FL+0.52, FL+0.64, "linen")
    mod.col.append((x0, x1, y0, y1, FL, FL+0.55))

dor = Mod("SM_Casa_Dormitorios")
bed(dor, -4.7, -2.6, 11.9, 13.6, "-x", "sage")
for y in (11.4, 13.7):
    table(dor, -4.75, -4.3, y, y+0.45, 0.5)
    dor.tube((-4.52, y+0.22, FL+0.72), (-4.52, y+0.22, FL+0.9), 0.14, 0.09, "neon:light", 8, caps="")
    dor.cyl(-4.52, y+0.22, FL+0.5, FL+0.74, 0.03, "brass", 6)
dor.box(-4.75, -3.0, 10.65, 11.25, FL, FL+2.1, "wood", skip="b", col=True)
dor.box(-3.88, -3.87, 11.25, 11.26, FL+0.05, FL+2.05, "dkwood")
dor.box(-2.4, -1.2, 14.3, 14.78, FL, FL+0.85, "wood", skip="b", col=True)
bed(dor, 2.8, 4.7, 12.2, 13.5, "+x", "sage")
table(dor, 4.25, 4.7, 11.55, 12.0, 0.5)
table(dor, 4.25, 4.7, 13.7, 14.15, 0.5)
table(dor, 1.0, 1.6, 12.8, 14.1, 0.75)
chair(dor, 1.95, 13.45, FL, (-1, 0, 0))
dor.box(1.15, 1.2, 13.2, 13.7, FL+0.75, FL+1.1, "black")

ban = Mod("SM_Casa_Banos")
def toilet(x, y, face):
    f = Vector(face)
    ban.tube((x, y, FL), (x, y, FL+0.38), 0.12, 0.2, "porcelain", 10, caps="")
    ban.cyl(x, y, FL+0.38, FL+0.43, 0.22, "white", 12)
    cx, cy = x - f.x*0.3, y - f.y*0.3
    hx, hy = (0.09, 0.22) if f.x else (0.22, 0.09)
    ban.box(cx-hx, cx+hx, cy-hy, cy+hy, FL+0.4, FL+0.82, "porcelain")
    ban.col.append((x-0.25, x+0.25, y-0.25, y+0.25, FL, FL+0.45))
# bañera
ban.box(-4.8, -4.05, 8.5, 10.5, FL, FL+0.55, "porcelain", skip="bt")
ban.box(-4.73, -4.12, 8.57, 10.43, FL+0.2, FL+0.21, "blue")
for b in ((-4.8, -4.73, 8.5, 10.5), (-4.12, -4.05, 8.5, 10.5), (-4.73, -4.12, 8.5, 8.57), (-4.73, -4.12, 10.43, 10.5)):
    ban.box(b[0], b[1], b[2], b[3], FL+0.5, FL+0.55, "porcelain")
ban.tube((-4.45, 8.52, FL+0.55), (-4.45, 8.52, FL+0.8), 0.02, 0.02, "steel", 6)
ban.col.append((-4.8, -4.05, 8.5, 10.5, FL, FL+0.55))
toilet(-3.2, 8.9, (0, 1, 0))
ban.box(-2.6, -1.8, 8.46, 8.95, FL, FL+0.82, "linen", skip="b", col=True)
ban.box(-2.63, -1.77, 8.45, 8.98, FL+0.82, FL+0.88, "stone")
ban.disc((-2.2, 8.7, FL+0.882), 0.18, "+z", "porcelain", 12)
ban.box(-2.6, -1.8, 8.455, 8.465, FL+1.15, FL+1.9, "steel")
# lavadero
for x in (4.1, 3.35):
    ban.box(x, x+0.68, 8.46, 9.1, FL, FL+0.88, "white", skip="b", col=True)
    ban.face([(x+0.34+0.2*math.cos(-2*math.pi*i/12), 9.103, FL+0.45+0.2*math.sin(-2*math.pi*i/12)) for i in range(12)], "dksteel")
    ban.box(x+0.05, x+0.63, 9.1, 9.11, FL+0.74, FL+0.84, "steel")
toilet(1.5, 8.85, (0, 1, 0))
ban.box(3.8, 4.8, 9.95, 10.95, FL, FL+0.1, "porcelain", skip="b")
ban.box(3.78, 3.8, 9.95, 10.95, FL+0.1, FL+2.0, "steel")
ban.tube((4.75, 10.45, FL+2.0), (4.5, 10.45, FL+2.0), 0.02, 0.02, "steel", 6)
ban.col.append((3.78, 3.82, 9.95, 10.95, FL, FL+2.0))

lam = Mod("SM_Casa_Lamparas")
for x, y in ((-2.85, 2.4), (2.8, 2.3), (2.85, 6.4), (-2.5, 6.2), (0.1, 10.0), (0.1, 13.0), (-2.7, 9.5), (-2.7, 12.7), (2.8, 9.7), (2.8, 13.0)):
    lam.cyl(x, y, EV-0.05, EV, 0.18, "brass", 12)
    lam.tube((x, y, EV-0.17), (x, y, EV-0.05), 0.09, 0.16, "neon:light", 12, caps="a")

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

shot("01_frontal", (0, -40, 3.2), rot=(90, 0, 0), ortho=16)
shot("02_lateral_chimenea", (-45, 7.5, 3.2), rot=(90, 0, -90), ortho=28, res=(1800, 800), hide=("SM_Casa_Valla", "SM_Casa_Cancela"))
shot("03_trasera", (0, 55, 3.2), rot=(90, 0, 180), ortho=16, hide=("SM_Casa_Valla", "SM_Casa_Cancela"))
shot("04_planta", (0, 7.5, 40), rot=(0, 0, 90), ortho=24, res=(1800, 1000), hide=("SM_Casa_Tejado", "SM_Casa_Lamparas"))
shot("05_perspectiva", (15, -17, 9), target=(0, 4.0, 2.0))
shot("06_perspectiva_trasera", (-14, 31, 9), target=(0, 11, 2.0))
shot("07_interior_salon", (0.3, 0.5, 2.3), target=(-0.8, 7.0, 1.2), lens=17)
shot("08_interior_comedor", (-0.5, 7.8, 2.4), target=(3.0, 3.0, 1.0), lens=18)
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(ROOT, "Casa.blend"))
print("FIN")
