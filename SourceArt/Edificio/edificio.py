import bpy, bmesh, math, os, random
from mathutils import Vector

ROOT = os.path.dirname(os.path.abspath(__file__))
FBX = os.path.join(ROOT, "FBX")
TEX = os.path.join(ROOT, "Textures")
REN = os.path.join(ROOT, "Renders")
for d in (FBX, REN):
    os.makedirs(d, exist_ok=True)
random.seed(3)

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

# nombre: (color, metalico, rugosidad, emision, textura, metros por textura)
MATERIALS = {
    "Brick": ("FFFFFF", 0.0, 0.85, 0, "T_Edif_Brick", 1.2),
    "Stone": ("FFFFFF", 0.0, 0.8, 0, "T_Edif_Stone", 1.2),
    "Carved": ("FFFFFF", 0.0, 0.75, 0, "T_Edif_Carved", 1.5),
    "Paving": ("FFFFFF", 0.0, 0.85, 0, "T_Edif_Paving", 1.4),
    "Grass": ("FFFFFF", 0.0, 0.95, 0, "T_Edif_Grass", 2.4),
    "Wood": ("FFFFFF", 0.0, 0.6, 0, "T_Edif_Wood", 1.2),
    "Plaster": ("BEB4A2", 0.0, 0.95, 0, "", 1),
    "Glass": ("2C3A42", 0.6, 0.08, 0, "", 1),
    "Frame": ("7C8078", 0.2, 0.5, 0, "", 1),
    "Iron": ("2A2C2E", 0.8, 0.45, 0, "", 1),
    "Metal": ("8A8C8C", 0.7, 0.5, 0, "", 1),
    "Roof": ("77736C", 0.0, 0.95, 0, "", 1),
    "Soil": ("5C4430", 0.0, 1.0, 0, "", 1),
    "Bark": ("6A4A30", 0.0, 0.95, 0, "", 1),
    "Leaf": ("6E9440", 0.0, 0.85, 0, "", 1),
    "LeafDark": ("4C762E", 0.0, 0.85, 0, "", 1),
    "Terracotta": ("A85A38", 0.0, 0.85, 0, "", 1),
    "Lamp": ("FFE2A0", 0.0, 0.3, 1.5, "", 1),
    "M_Road_Asphalt": ("FFFFFF", 0.0, 0.9, 0, "T_Road_Asphalt", 5.5),
    "M_Road_Paving": ("FFFFFF", 0.0, 0.85, 0, "T_Road_Paving", 2.0),
    "M_Road_Curb": ("FFFFFF", 0.0, 0.8, 0, "T_Road_Curb", 1.1),
    "M_Road_White": ("E4E4DE", 0.0, 0.7, 0, "", 1),
    "M_Road_Concrete": ("8E8B84", 0.0, 0.9, 0, "", 1),
}

def lin(h):
    c = [int(h[i:i+2], 16)/255 for i in (0, 2, 4)]
    return [v/12.92 if v <= 0.04045 else ((v+0.055)/1.055)**2.4 for v in c]

def full(name):
    return name if name.startswith("M_Road_") else "M_Edif_" + name

MATS = {}
for name, (hexa, metal, rough, emit, tex, _) in MATERIALS.items():
    m = bpy.data.materials.new(full(name))
    m.use_nodes = True
    m.use_backface_culling = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*lin(hexa), 1)
    bsdf.inputs["Metallic"].default_value = metal
    bsdf.inputs["Roughness"].default_value = rough
    if emit:
        bsdf.inputs["Emission Color"].default_value = (*lin(hexa), 1)
        bsdf.inputs["Emission Strength"].default_value = emit
    if tex:
        folder = os.path.join(ROOT, "..", "Carretera", "Textures") if name.startswith("M_Road_") else TEX
        node = m.node_tree.nodes.new("ShaderNodeTexImage")
        node.image = bpy.data.images.load(os.path.join(folder, tex + ".png"))
        m.node_tree.links.new(node.outputs["Color"], bsdf.inputs["Base Color"])
    MATS[name] = m

V = Vector

class Mod:
    all = []
    def __init__(self, name):
        self.name = name
        self.v, self.f, self.m, self.uv, self.col = [], [], [], [], []
        Mod.all.append(self)

    def face(self, pts, mat, up=None):
        pts = [V(p) for p in pts]
        n = V((0, 0, 0))
        for i in range(len(pts)):
            n += pts[i].cross(pts[(i+1) % len(pts)])
        if up is not None and n.dot(V(up)) < 0:
            pts.reverse()
            n = -n
        s = MATERIALS[mat][5]
        ax = max(range(3), key=lambda i: abs(n[i]))
        if ax == 2:
            uvs = [(p.x/s, p.y/s) for p in pts]
        elif ax == 1:
            uvs = [(p.x/s, p.z/s) for p in pts]
        else:
            uvs = [(p.y/s, p.z/s) for p in pts]
        base = len(self.v)
        self.v += pts
        self.f.append(list(range(base, base + len(pts))))
        self.m.append(mat)
        self.uv.append(uvs)

    def prism(self, poly, z0, z1, mat, side=None, col=False):
        side = side or mat
        self.face([(x, y, z1) for x, y in poly], mat, (0, 0, 1))
        c = V((sum(p[0] for p in poly)/len(poly), sum(p[1] for p in poly)/len(poly), 0))
        area = sum(poly[i][0]*poly[(i+1) % len(poly)][1] - poly[(i+1) % len(poly)][0]*poly[i][1] for i in range(len(poly)))
        ring = poly if area > 0 else poly[::-1]
        for i in range(len(ring)):
            (ax, ay), (bx, by) = ring[i], ring[(i+1) % len(ring)]
            self.face([(ax, ay, z0), (bx, by, z0), (bx, by, z1), (ax, ay, z1)], side)
        if col:
            self.col.append([(x, y, z) for x, y in poly for z in (z0, z1)])

    def box(self, x0, x1, y0, y1, z0, z1, mat, col=False):
        self.prism([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], z0, z1, mat, col=col)

    def tube(self, a, b, r0, r1, mat, seg=10, caps="ab"):
        a, b = V(a), V(b)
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

    def blob(self, c, r, mat, jitter=0.12, sub=2):
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=r)
        for v in bm.verts:
            v.co *= 1 + random.uniform(-jitter, jitter)
        for f in bm.faces:
            self.face([V(c) + v.co for v in f.verts], mat)
        bm.free()

    def build(self):
        me = bpy.data.meshes.new(self.name)
        me.from_pydata(self.v, [], self.f)
        names = sorted(set(self.m))
        for n in names:
            me.materials.append(MATS[n])
        uvl = me.uv_layers.new(name="UVMap")
        for poly, mname, uvs in zip(me.polygons, self.m, self.uv):
            poly.material_index = names.index(mname)
            for li, uv in zip(poly.loop_indices, uvs):
                uvl.data[li].uv = uv
        bm = bmesh.new(); bm.from_mesh(me)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0003)
        bm.to_mesh(me); bm.free()
        me.validate()
        for p in me.polygons:
            p.use_smooth = True
        me.set_sharp_from_angle(angle=math.radians(35))
        ob = bpy.data.objects.new(self.name, me)
        scene.collection.objects.link(ob)
        cols = []
        for i, pts in enumerate(self.col, 1):
            bm = bmesh.new()
            verts = [bm.verts.new(p) for p in pts]
            bmesh.ops.convex_hull(bm, input=verts)
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
            cm = bpy.data.meshes.new("c")
            bm.to_mesh(cm); bm.free()
            co = bpy.data.objects.new("UCX_%s_%02d" % (self.name, i), cm)
            co.hide_render = True
            scene.collection.objects.link(co)
            cols.append(co)
        return ob, cols

HALF = 5.5        # media casilla
ROAD = 3.5        # media calzada
CURB = 0.2
H = 0.15          # altura de la acera
BASE = -0.25

def straight_line(s, d):
    return (-HALF + 2*HALF*s, d)

def arc_line(s, d):
    a = math.radians(90)*s
    r = HALF + d
    return (-HALF + r*math.cos(a), -HALF + r*math.sin(a))

def sweep(mod, line, n, d0, d1, z0, z1, mat, side=None, col=False, s0=0.0, s1=1.0):
    for i in range(n):
        a, b = s0 + (s1-s0)*i/n, s0 + (s1-s0)*(i+1)/n
        mod.prism([line(a, d0), line(b, d0), line(b, d1), line(a, d1)], z0, z1, mat, side, col)

def flat(mod, line, n, d0, d1, z, mat, s0=0.0, s1=1.0):
    for i in range(n):
        a, b = s0 + (s1-s0)*i/n, s0 + (s1-s0)*(i+1)/n
        mod.face([(*line(a, d0), z), (*line(b, d0), z), (*line(b, d1), z), (*line(a, d1), z)], mat, (0, 0, 1))

def road_base(mod):
    mod.face([(-HALF, -HALF, 0), (HALF, -HALF, 0), (HALF, HALF, 0), (-HALF, HALF, 0)], "M_Road_Asphalt", (0, 0, 1))
    for p, q, n in (((-HALF, -HALF), (HALF, -HALF), (0, -1, 0)), ((HALF, -HALF), (HALF, HALF), (1, 0, 0)),
                    ((HALF, HALF), (-HALF, HALF), (0, 1, 0)), ((-HALF, HALF), (-HALF, -HALF), (-1, 0, 0))):
        mod.face([(*p, BASE), (*q, BASE), (*q, 0), (*p, 0)], "M_Road_Concrete", n)
    mod.col.append([(x, y, z) for x in (-HALF, HALF) for y in (-HALF, HALF) for z in (BASE, 0)])

def sidewalk(mod, line, n, sign, curve=False, pave=True):
    d = lambda v: sign*v
    sweep(mod, line, n, d(ROAD), d(ROAD+CURB), 0, H, "M_Road_Curb", col=True)
    if pave:
        sweep(mod, line, n, d(ROAD+CURB), d(HALF), 0, H - 0.004, "M_Road_Paving", "M_Road_Concrete", col=True)

def dashes(mod, line, n_total=4, length=1.5, arc=False, skip=()):
    total = (math.pi/2*HALF) if arc else 2*HALF
    for i in range(n_total):
        if i in skip:
            continue
        c = (i+0.5)/n_total
        h = length/2/total
        flat(mod, line, 3 if arc else 1, -0.06, 0.06, 0.006, "M_Road_White", c-h, c+h)

def edge_lines(mod, line, n, sides=(-1, 1), s0=0.0, s1=1.0):
    for s in sides:
        flat(mod, line, n, s*3.2, s*3.08, 0.006, "M_Road_White", s0, s1)

def drain(mod, x, sign):
    mod.face([(x-0.35, sign*3.08, 0.008), (x+0.35, sign*3.08, 0.008), (x+0.35, sign*3.48, 0.008), (x-0.35, sign*3.48, 0.008)], "Hole", (0, 0, 1))
    for i in range(6):
        u = x - 0.30 + i*0.12
        y0, y1 = sorted((sign*3.10, sign*3.46))
        mod.box(u-0.025, u+0.025, y0, y1, 0.008, 0.02, "Iron")
    for v in (3.08, 3.46):
        y0, y1 = sorted((sign*v, sign*(v+0.03)))
        mod.box(x-0.38, x+0.38, y0, y1, 0.008, 0.022, "Iron")

def inlet(mod, x, sign):
    y0, y1 = sorted((sign*3.495, sign*3.9))
    mod.box(x-0.45, x+0.45, y0, y1, H-0.004, H+0.012, "M_Road_Concrete")
    mod.box(x-0.38, x+0.38, *sorted((sign*3.57, sign*3.83)), H+0.012, H+0.018, "Iron")
    face = sign*3.495
    mod.face([(x-0.35, face, 0.02), (x+0.35, face, 0.02), (x+0.35, face, 0.10), (x-0.35, face, 0.10)], "Hole", (0, -sign, 0))

XC, HW = -3.05, 1.8
m = Mod("SM_Road_Vado")
road_base(m)
edge_lines(m, straight_line, 1)
dashes(m, straight_line)
sidewalk(m, straight_line, 1, -1)

def low(x, d):
    t = max((d - ROAD)/1.4, (abs(x - XC) - HW)/0.6)
    return 0.015 + (H - 0.015)*min(1.0, max(0.0, t))

for x0, x1 in ((-HALF, XC - HW - 0.6), (XC + HW + 0.6, HALF)):
    m.box(x0, x1, ROAD, ROAD+CURB, 0, H, "M_Road_Curb", col=True)
    m.box(x0, x1, ROAD+CURB, HALF, 0, H-0.004, "M_Road_Paving", col=True)
xs = [XC - HW - 0.6, XC - HW, XC + HW, XC + HW + 0.6]
ds = [ROAD, ROAD+CURB, 4.9, HALF]
for j in range(3):
    for i in range(3):
        mat = "M_Road_Curb" if j == 0 else "M_Road_Paving"
        quad = [(xs[i], ds[j]), (xs[i+1], ds[j]), (xs[i+1], ds[j+1]), (xs[i], ds[j+1])]
        for tri in ((0, 1, 2), (0, 2, 3)):
            m.face([(quad[k][0], quad[k][1], low(*quad[k])) for k in tri], mat, (0, 0, 1))
        m.col.append([(x, d, z) for x, d in quad for z in (-0.05, low(x, d))])
for i in range(3):
    a, b = xs[i], xs[i+1]
    m.face([(a, ROAD, 0), (b, ROAD, 0), (b, ROAD, low(b, ROAD)), (a, ROAD, low(a, ROAD))], "M_Road_Curb", (0, -1, 0))

random.seed(21)
G = 0.15
PX, PY = 11.0, 5.5
X0, X1, Y0, Y1 = -6.0, 7.0, -2.6, 4.2
T = 0.3
FLOOR = G + 0.6
CX = 0.5
DOORW, DOORH = 1.5, 2.7

building = Mod("SM_Edif_Edificio")
b = building

def side_frame(side):
    if side == "front":
        return lambda u, d, z: (X0 + u, Y0 + d, z), X1 - X0, (0, -1, 0)
    if side == "back":
        return lambda u, d, z: (X1 - u, Y1 - d, z), X1 - X0, (0, 1, 0)
    if side == "right":
        return lambda u, d, z: (X1 - d, Y0 + u, z), Y1 - Y0, (1, 0, 0)
    return lambda u, d, z: (X0 + d, Y1 - u, z), Y1 - Y0, (-1, 0, 0)

def ubox(F, u0, u1, d0, d1, z0, z1, mat, col=False, mod=None):
    mod = mod or b
    p, q = F(u0, d0, z0), F(u1, d1, z1)
    mod.box(min(p[0], q[0]), max(p[0], q[0]), min(p[1], q[1]), max(p[1], q[1]), z0, z1, mat, col=col)

def wall(side, openings, top):
    F, W, n = side_frame(side)
    lo, hi = (0, W) if side in ("front", "back") else (T, W - T)
    us = sorted({0, W, lo, hi} | {v for o in openings for v in (o[0], o[1])})
    zs = sorted({G, top, FLOOR} | {v for o in openings for v in (o[2], o[3])})
    def hole(u, z):
        return any(o[0] < u < o[1] and o[2] < z < o[3] for o in openings)
    for u0, u1 in zip(us, us[1:]):
        for z0, z1 in zip(zs, zs[1:]):
            if hole((u0+u1)/2, (z0+z1)/2):
                continue
            b.face([F(u0, 0, z0), F(u1, 0, z0), F(u1, 0, z1), F(u0, 0, z1)], "Brick", n)
            if lo <= u0 and u1 <= hi:
                b.face([F(u0, T, z0), F(u1, T, z0), F(u1, T, z1), F(u0, T, z1)], "Plaster", (-n[0], -n[1], 0))
    for u0, u1, z0, z1, _ in openings:
        um, zm = (u0+u1)/2, (z0+z1)/2
        for pts, look in (([(u0, z0), (u0, z1)], (um, zm)), ([(u1, z0), (u1, z1)], (um, zm)),
                          ([(u0, z0), (u1, z0)], (um, zm)), ([(u0, z1), (u1, z1)], (um, zm))):
            (a, za), (c, zc) = pts
            q = [F(a, 0, za), F(c, 0, zc), F(c, T, zc), F(a, T, za)]
            mid = Vector(F((a+c)/2, T/2, (za+zc)/2))
            b.face(q, "Carved", Vector(F(look[0], T/2, look[1])) - mid)
    if any(o[4] == "main" for o in openings):
        o = next(o for o in openings if o[4] == "main")
        b.col.append(boxpts(F, 0, o[0], G, top))
        b.col.append(boxpts(F, o[1], W, G, top))
        b.col.append(boxpts(F, o[0], o[1], o[3], top))
    else:
        b.col.append(boxpts(F, 0, W, G, top))
    for u0, u1, z0, z1, kind in openings:
        if kind == "main":
            continue
        if kind == "back":
            ubox(F, u0, u1, 0.14, 0.2, z0, z1, "Frame")
            ubox(F, u0+0.15, u1-0.15, 0.12, 0.14, z0+1.4, z1-0.2, "Glass")
            ubox(F, u1-0.18, u1-0.1, 0.09, 0.14, z0+1.0, z0+1.08, "Metal")
        else:
            window(F, n, u0, u1, z0, z1, kind == "bars")
        lintel(F, u0, u1, z1)

def boxpts(F, u0, u1, z0, z1):
    return [F(u, d, z) for u in (u0, u1) for d in (0, T) for z in (z0, z1)]

def lintel(F, u0, u1, z):
    um = (u0+u1)/2
    ubox(F, u0-0.14, u1+0.14, -0.05, 0.02, z, z+0.22, "Carved")
    ubox(F, um-0.1, um+0.1, -0.09, 0.02, z-0.02, z+0.3, "Carved")

def window(F, n, u0, u1, z0, z1, bars):
    d = 0.14
    b.face([F(u0, d, z0), F(u1, d, z0), F(u1, d, z1), F(u0, d, z1)], "Glass", n)
    b.face([F(u0, d+0.02, z0), F(u1, d+0.02, z0), F(u1, d+0.02, z1), F(u0, d+0.02, z1)], "Plaster", (-n[0], -n[1], 0))
    for a, c in ((u0, u0+0.07), (u1-0.07, u1), ((u0+u1)/2-0.025, (u0+u1)/2+0.025)):
        ubox(F, a, c, 0.09, d, z0, z1, "Frame")
    for a, c in ((z0, z0+0.08), (z1-0.08, z1), (z0+(z1-z0)*0.52, z0+(z1-z0)*0.52+0.07)):
        ubox(F, u0, u1, 0.1, d, a, c, "Frame")
    ubox(F, u0-0.1, u1+0.1, -0.09, 0.14, z0-0.11, z0, "Carved")
    if bars:
        for i in range(1, 7):
            u = u0 + (u1-u0)*i/7
            b.tube(F(u, 0.03, z0), F(u, 0.03, z1), 0.012, 0.012, "Iron", 4, caps="")
        for z in (z0+0.15, z1-0.15):
            b.tube(F(u0, 0.03, z), F(u1, 0.03, z), 0.014, 0.014, "Iron", 4, caps="")

ROWS = [(G+1.35, G+2.9, "bars"), (G+4.25, G+6.0, "win"), (G+7.25, G+9.0, "win")]
TOPW = G + 10.0
def cols(centres, rows=ROWS, w=0.95):
    return [(c - w/2, c + w/2, z0, z1, k) for c in centres for z0, z1, k in rows]

W = X1 - X0
mid = CX - X0
front = cols([1.25, 2.85, W-2.85, W-1.25]) + cols([mid], ROWS[1:])
front.append((mid - DOORW/2, mid + DOORW/2, FLOOR, FLOOR + DOORH, "main"))
wall("front", front, TOPW)
def u_back(x):
    return X1 - x
rear = cols([u_back(5.4), u_back(2.2), u_back(-4.6)], ROWS[1:]) + cols([u_back(-0.9)], ROWS[1:])
rear += cols([u_back(5.4), u_back(0.9)], [ROWS[0]], 0.85)
for x in (3.3, -1.4):
    rear.append((u_back(x)-0.55, u_back(x)+0.55, FLOOR, FLOOR+2.2, "back"))
wall("back", rear, TOPW)
for s in ("right", "left"):
    wall(s, cols([1.5, 3.4, 5.3], w=0.85), TOPW)

# suelo interior, cubierta y remates
b.box(X0+T, X1-T, Y0+T, Y1-T, G, FLOOR, "Plaster", col=True)
b.face([(X0+T, Y0+T, TOPW-0.3), (X1-T, Y0+T, TOPW-0.3), (X1-T, Y1-T, TOPW-0.3), (X0+T, Y1-T, TOPW-0.3)], "Plaster", (0, 0, -1))
b.face([(X0, Y0, TOPW), (X1, Y0, TOPW), (X1, Y1, TOPW), (X0, Y1, TOPW)], "Roof", (0, 0, 1))
for side in ("front", "back", "right", "left"):
    F, width, n = side_frame(side)
    ubox(F, 0, width, 0.0, 0.22, TOPW, TOPW+0.45, "Brick")
    ubox(F, -0.04, width+0.04, -0.06, 0.28, TOPW+0.45, TOPW+0.55, "Carved")
    ubox(F, -0.05, width+0.05, -0.05, 0.02, G, G+0.55, "Stone")
    if side in ("front", "back"):
        ubox(F, 0, 0.9, -0.04, 0.02, G+0.18, G+0.42, "Glass")
    ubox(F, -0.08, width+0.08, -0.09, 0.02, G+3.35, G+3.55, "Carved")
    if side in ("front", "back"):
        ubox(F, -0.12, width+0.12, -0.14, 0.02, TOPW-0.55, TOPW-0.38, "Carved")
        ubox(F, -0.24, width+0.24, -0.28, 0.02, TOPW-0.18, TOPW, "Carved")
        for i in range(int(width/0.42)):
            u = 0.12 + i*0.42
            ubox(F, u, u+0.16, -0.2, 0.0, TOPW-0.38, TOPW-0.18, "Carved")
F, width, n = side_frame("front")
for u in (0, width - 0.42):
    z = G + 0.55
    i = 0
    while z < TOPW - 0.65:
        w = 0.42 if i % 2 == 0 else 0.3
        ubox(F, u if u == 0 else width - w, w if u == 0 else width, -0.06, 0.0, z, z+0.3, "Carved")
        z += 0.34
        i += 1
for u in (mid - 1.9, mid + 1.62):
    ubox(F, u, u+0.28, -0.1, 0.0, G+0.55, TOPW-0.55, "Brick")
    ubox(F, u-0.04, u+0.32, -0.13, 0.0, TOPW-0.75, TOPW-0.55, "Carved")
ubox(F, mid-1.75, mid+1.75, -0.02, 0.22, TOPW+0.55, TOPW+0.85, "Brick")
ubox(F, mid-1.83, mid+1.83, -0.08, 0.28, TOPW+0.85, TOPW+0.95, "Carved")
# chimenea y trastos de la cubierta
b.box(5.6, 6.3, 3.0, 3.6, TOPW, TOPW+1.35, "Brick")
b.box(5.52, 6.38, 2.92, 3.68, TOPW+1.35, TOPW+1.45, "Carved")
for x in (5.78, 6.12):
    b.tube((x, 3.3, TOPW+1.45), (x, 3.3, TOPW+1.75), 0.11, 0.09, "Terracotta", 8)
b.box(-4.6, -3.4, 0.6, 1.8, TOPW, TOPW+0.45, "Metal")
b.tube((-4.0, 1.2, TOPW+0.45), (-4.0, 1.2, TOPW+0.55), 0.4, 0.4, "Iron", 12)
b.box(3.0, 3.8, 1.2, 2.0, TOPW, TOPW+0.35, "Metal")
# portada
for u in (mid - 1.15, mid + 0.87):
    ubox(F, u, u+0.28, -0.14, 0.0, FLOOR, FLOOR+DOORH+0.05, "Carved")
    ubox(F, u-0.05, u+0.33, -0.18, 0.0, FLOOR, FLOOR+0.25, "Carved")
ubox(F, mid-1.25, mid+1.25, -0.22, 0.0, FLOOR+DOORH+0.05, FLOOR+DOORH+0.35, "Carved")
ubox(F, mid-1.4, mid+1.4, -0.34, 0.0, FLOOR+DOORH+0.35, FLOOR+DOORH+0.47, "Carved")
for s in (-1, 1):
    x = CX + s*1.55
    b.box(x-0.09, x+0.09, Y0-0.22, Y0-0.04, G+2.2, G+2.55, "Lamp")
    b.box(x-0.12, x+0.12, Y0-0.25, Y0-0.01, G+2.55, G+2.62, "Iron")
    b.box(x-0.04, x+0.04, Y0-0.14, Y0, G+2.12, G+2.2, "Iron")
for i in range(4):
    z = G + (i+1)*0.15
    y0 = Y0 - 1.4 + i*0.3
    b.box(CX-1.1, CX+1.1, y0, Y0, z-0.15, z, "Carved", col=True)
for s in (-1, 1):
    x = CX + s*1.1
    b.tube((x, Y0-1.3, G+1.0), (x, Y0-0.1, G+1.55), 0.025, 0.025, "Iron", 6)
    for y, z in ((Y0-1.3, G+0.15), (Y0-0.7, G+0.45), (Y0-0.1, G+0.6)):
        b.tube((x, y, z), (x, y, z + (0.85 if y < Y0-1 else 0.95)), 0.02, 0.02, "Iron", 5)
# escalones traseros, contadores y bajante
for x in (3.3, -1.4):
    for i in range(4):
        z = G + (i+1)*0.15
        b.box(x-0.7, x+0.7, Y1, Y1 + 1.0 - i*0.22, z-0.15, z, "Carved", col=True)
    b.box(x-0.12, x+0.12, Y1, Y1+0.14, G+3.0, G+3.18, "Lamp")
for x, y, w, h in ((-3.6, 0, 0.5, 0.7), (-4.3, 0, 0.5, 0.7), (-5.4, 0, 0.35, 0.45)):
    b.box(x-w/2, x+w/2, Y1, Y1+0.22, G+0.6, G+0.6+h, "Metal")
b.tube((-5.6, Y1+0.08, G), (-5.6, Y1+0.08, TOPW-0.6), 0.055, 0.055, "Metal", 8)
# escalera de incendios
def platform(z):
    x0, x1, y1 = -2.3, 1.3, Y1 + 0.85
    for i in range(10):
        y = Y1 + 0.04 + i*0.085
        b.box(x0, x1, y, y+0.045, z, z+0.035, "Iron")
    for x in (x0, -0.5, x1-0.05):
        b.box(x, x+0.05, Y1, y1, z-0.05, z, "Iron")
        b.tube((x+0.02, Y1, z-0.7), (x+0.02, y1-0.1, z-0.05), 0.02, 0.02, "Iron", 4)
    for y in (y1,):
        b.tube((x0, y, z+1.0), (x1, y, z+1.0), 0.025, 0.025, "Iron", 6)
        for i in range(19):
            x = x0 + i*0.2
            b.tube((x, y, z), (x, y, z+1.0), 0.012, 0.012, "Iron", 4, caps="")
    for x in (x0, x1):
        b.tube((x, Y1, z+1.0), (x, y1, z+1.0), 0.025, 0.025, "Iron", 6)
        b.tube((x, Y1+0.42, z), (x, Y1+0.42, z+1.0), 0.012, 0.012, "Iron", 4, caps="")
za, zb = G+3.7, G+6.7
platform(za); platform(zb)
for y in (Y1+0.2, Y1+0.75):
    b.tube((-2.0, y, za+0.04), (0.9, y, zb+0.02), 0.03, 0.03, "Iron", 6)
for i in range(1, 13):
    t = i/13
    x, z = -2.0 + 2.9*t, za + (zb-za)*t
    b.box(x-0.12, x+0.12, Y1+0.2, Y1+0.75, z, z+0.03, "Iron")
for x in (0.6, 1.05):
    b.tube((x, Y1+0.8, G+2.4), (x, Y1+0.8, za), 0.02, 0.02, "Iron", 5)
for i in range(5):
    b.tube((0.6, Y1+0.8, G+2.5+i*0.27), (1.05, Y1+0.8, G+2.5+i*0.27), 0.015, 0.015, "Iron", 4)

# ---------------- puerta (pivote en la bisagra) ----------------
HINGE = (CX - DOORW/2, Y0 + 0.16, FLOOR)
door = Mod("SM_Edif_Puerta")
door.box(0, DOORW, 0, 0.07, 0, 2.15, "Wood")
for x0, x1 in ((0.14, 0.68), (0.82, 1.36)):
    for z0, z1 in ((0.2, 0.9), (1.05, 1.95)):
        door.box(x0, x1, -0.025, 0.0, z0, z1, "Wood")
door.box(1.26, 1.34, -0.07, -0.02, 1.0, 1.08, "Metal")
door.box(0, DOORW, -0.01, 0.08, 2.15, 2.23, "Frame")
door.box(0.04, DOORW-0.04, 0.02, 0.05, 2.23, DOORH-0.04, "Glass")
door.box(0, DOORW, -0.01, 0.08, DOORH-0.05, DOORH, "Frame")
door.col.append([(x, y, z) for x in (0, DOORW) for y in (-0.01, 0.08) for z in (0, DOORH)])

# ---------------- parcela ----------------
plot = Mod("SM_Edif_Parcela")
p = plot
p.face([(-PX, -PY, G), (PX, -PY, G), (PX, PY, G), (-PX, PY, G)], "Grass", (0, 0, 1))
ring = [(-PX, -PY), (PX, -PY), (PX, PY), (-PX, PY)]
for i in range(4):
    a, c = ring[i], ring[(i+1) % 4]
    p.face([(*a, -0.25), (*c, -0.25), (*c, G), (*a, G)], "Stone")
p.col.append([(x, y, z) for x in (-PX, PX) for y in (-PY, PY) for z in (-0.25, G)])

def pave(x0, x1, y0, y1, z=0.004):
    p.face([(x0, y0, G+z), (x1, y0, G+z), (x1, y1, G+z), (x0, y1, G+z)], "Paving", (0, 0, 1))

pave(-10.6, X0 - 0.25, -PY, 1.6)
pave(CX - 1.2, CX + 1.2, -PY, Y0 - 1.3, 0.006)
pave(X0 - 0.25, CX - 1.2, -3.55, Y0, 0.005)
pave(CX + 1.2, 10.6, -4.1, Y0, 0.005)
pave(X1, 10.6, Y0, 4.9, 0.007)
for x0, x1, y0, y1 in ((X0-0.25, CX-1.25, -3.68, -3.55), (CX+1.25, 9.0, -4.23, -4.1)):
    p.box(x0, x1, y0, y1, G, G+0.1, "Carved", col=True)

def bush(x, y, s=1.0):
    for dx, dy, dz, r, mat in ((0, 0, 0.26, 0.34, "Leaf"), (0.28, 0.06, 0.2, 0.25, "LeafDark"), (-0.26, -0.08, 0.18, 0.23, "Leaf")):
        p.blob((x + dx*s, y + dy*s, G + dz*s), r*s, mat, 0.18)

for x in (-5.4, -4.5, -3.6, -2.7):
    bush(x, -4.45, 1.0)
for x in (3.0, 4.0, 7.4, 8.4, 9.4):
    bush(x, -4.75, 0.85)
for x, y, s in ((-10.1, 3.2, 1.2), (-6.9, 4.5, 0.9), (-4.0, 4.75, 0.8), (6.2, 4.75, 0.9), (10.1, 1.6, 1.1), (10.1, -1.4, 0.9), (10.0, 4.4, 1.3)):
    bush(x, y, s)

def pot(x, y):
    p.tube((x, y, G), (x, y, G+0.5), 0.2, 0.3, "Terracotta", 10)
    p.tube((x, y, G+0.45), (x, y, G+1.5), 0.27, 0.03, "LeafDark", 10, caps="a")
    p.col.append([(x+i, y+j, z) for i in (-0.3, 0.3) for j in (-0.3, 0.3) for z in (G, G+0.6)])

pot(CX - 1.7, -3.15); pot(CX + 1.7, -3.15)
tx, ty = -9.2, 3.8
p.tube((tx, ty, G), (tx, ty, G+2.2), 0.2, 0.12, "Bark", 9)
for dx, dy, dz, r, mat in ((0, 0, 3.3, 1.15, "Leaf"), (0.75, 0.1, 2.9, 0.75, "LeafDark"), (-0.7, -0.2, 2.95, 0.75, "Leaf"), (0.05, 0.1, 4.1, 0.75, "Leaf")):
    p.blob((tx+dx, ty+dy, G+dz), r, mat, 0.16)
p.col.append([(tx+i, ty+j, z) for i in (-0.2, 0.2) for j in (-0.2, 0.2) for z in (G, G+2.2)])
for i in range(4):
    x = 9.75 + i*0.12
    p.box(x, x+0.1, -0.6, 1.2, G+0.43, G+0.47, "Wood")
p.box(10.25, 10.3, -0.6, 1.2, G+0.55, G+0.92, "Wood")
for y in (-0.5, 1.05):
    p.box(9.8, 10.2, y, y+0.06, G, G+0.43, "Iron")
    p.box(10.22, 10.27, y, y+0.06, G, G+0.6, "Iron")
p.col.append([(x, y, z) for x in (9.75, 10.3) for y in (-0.6, 1.2) for z in (G, G+0.47)])
p.box(8.4, 9.3, 4.2, 4.85, G, G+0.9, "Metal", col=True)

# ---------------- valla y verja abierta ----------------
fence = Mod("SM_Edif_Valla")
f = fence
FX, FY = 10.75, 5.25

def pillar(x, y):
    f.box(x-0.25, x+0.25, y-0.25, y+0.25, G, G+2.0, "Brick", col=True)
    f.box(x-0.31, x+0.31, y-0.31, y+0.31, G+2.0, G+2.12, "Carved")
    f.tube((x, y, G+2.12), (x, y, G+2.24), 0.3, 0.06, "Carved", 4, caps="b")

def span(a, c):
    (ax, ay), (cx, cy) = a, c
    along_x = abs(cx - ax) > abs(cy - ay)
    lo, hi = sorted((ax, cx) if along_x else (ay, cy))
    lo, hi = lo + 0.25, hi - 0.25
    fixed = ay if along_x else ax
    def box(half, z0, z1, mat, col=False):
        if along_x:
            f.box(lo, hi, fixed-half, fixed+half, z0, z1, mat, col=col)
        else:
            f.box(fixed-half, fixed+half, lo, hi, z0, z1, mat, col=col)
    box(0.14, G, G+0.6, "Brick")
    box(0.18, G+0.6, G+0.68, "Carved")
    box(0.015, G+0.85, G+0.9, "Iron")
    box(0.015, G+1.65, G+1.7, "Iron")
    n = max(1, int((hi-lo)/0.17))
    for i in range(n):
        u = lo + (i+0.5)*(hi-lo)/n
        x, y = (u, fixed) if along_x else (fixed, u)
        f.tube((x, y, G+0.66), (x, y, G+1.88), 0.014, 0.014, "Iron", 4, caps="")
        f.tube((x, y, G+1.88), (x, y, G+2.0), 0.032, 0.001, "Iron", 4, caps="a")
    pts = [(lo, hi), (fixed-0.16, fixed+0.16)]
    f.col.append([((u, v, z) if along_x else (v, u, z)) for u in pts[0] for v in pts[1] for z in (G, G+1.9)])

GATE0, GATE1 = -10.75, -6.35
runs = [
    [(x, -FY) for x in (-6.35, -3.575, -0.8)],
    [(x, -FY) for x in (1.8, 4.783, 7.766, 10.75)],
    [(FX, y) for y in (-5.25, -1.75, 1.75, 5.25)],
    [(x, FY) for x in (10.75, 7.167, 3.583, 0.0, -3.583, -7.167, -10.75)],
    [(-FX, y) for y in (5.25, 1.75, -1.75, -5.25)],
]
posts = {pt for run in runs for pt in run}
for pt in posts:
    pillar(*pt)
for run in runs:
    for a, c in zip(run, run[1:]):
        span(a, c)

LEAF = 1.85
for hx, inward in ((GATE0 + 0.29, 1), (GATE1 - 0.29, -1)):
    y0 = -FY + 0.05
    n = 12
    tops = []
    for i in range(n):
        t = i/(n-1)
        y = y0 + t*LEAF
        h = G + 1.75 + 0.3*math.sin(t*math.pi/2)
        f.tube((hx, y, G+0.08), (hx, y, h), 0.016, 0.016, "Iron", 5, caps="")
        f.tube((hx, y, h), (hx, y, h+0.12), 0.034, 0.001, "Iron", 4, caps="a")
        tops.append((hx, y, h-0.12))
    for a, c in zip(tops, tops[1:]):
        f.tube(a, c, 0.022, 0.022, "Iron", 5)
    for z in (G+0.2, G+1.05):
        f.tube((hx, y0, z), (hx, y0+LEAF, z), 0.024, 0.024, "Iron", 6)
    for y in (y0, y0+LEAF):
        f.tube((hx, y, G+0.08), (hx, y, G+1.8), 0.028, 0.028, "Iron", 6)
    f.col.append([(x, y, z) for x in (hx-0.04, hx+0.04) for y in (y0, y0+LEAF) for z in (G, G+1.9)])

# ---------------- completo ----------------
def merge(dst, src, off=(0, 0, 0)):
    o = Vector(off)
    base = len(dst.v)
    dst.v += [v + o for v in src.v]
    dst.f += [[i + base for i in face] for face in src.f]
    dst.m += src.m
    dst.uv += src.uv
    dst.col += [[Vector(q) + o for q in pts] for pts in src.col]

whole = Mod("SM_Edif_Completo")
for src in (plot, building, fence):
    merge(whole, src)
merge(whole, door, HINGE)

built = {mod.name: (mod.build(), mod) for mod in Mod.all}
report = []
for name, ((ob, cols_), mod) in built.items():
    report.append((name, sum(len(q.vertices) - 2 for q in ob.data.polygons), len(cols_)))
    bpy.ops.object.select_all(action="DESELECT")
    for o in [ob] + cols_:
        o.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.export_scene.fbx(filepath=os.path.join(FBX, name + ".fbx"), use_selection=True,
                             object_types={"MESH"}, mesh_smooth_type="FACE",
                             apply_unit_scale=True, path_mode="RELATIVE", add_leaf_bones=False,
                             bake_anim=False)

with open(os.path.join(ROOT, "medidas.txt"), "w", encoding="utf-8") as fh:
    fh.write("pieza;triangulos;colisiones\n")
    for r in report:
        fh.write("%s;%d;%d\n" % r)
with open(os.path.join(ROOT, "materiales.txt"), "w", encoding="utf-8") as fh:
    fh.write("nombre;r;g;b;metalico;rugosidad;emision;textura\n")
    for name, (hexa, metal, rough, emit, tex, _) in MATERIALS.items():
        if not name.startswith("M_Road_"):
            fh.write("%s;%.4f;%.4f;%.4f;%s;%s;%s;%s\n" % (full(name), *lin(hexa), metal, rough, emit, tex))
for r in report:
    print("PIEZA", *r)
print("PUERTA", HINGE)

for (ob, cols_), _ in built.values():
    ob.hide_render = True
    for c in cols_:
        c.hide_set(True)

def instance(mesh, loc, rot=0):
    o = bpy.data.objects.new("i", mesh)
    o.location = loc
    o.rotation_euler = (0, 0, math.radians(rot))
    scene.collection.objects.link(o)
    return o

scene.render.engine = "BLENDER_EEVEE"
world = bpy.data.worlds.new("w"); scene.world = world; world.use_nodes = True
bg = world.node_tree.nodes["Background"]
bg.inputs["Color"].default_value = (0.75, 0.8, 0.9, 1)
bg.inputs["Strength"].default_value = 0.7
sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
sun.data.energy = 2.4; sun.rotation_euler = (math.radians(48), 0, math.radians(28))
scene.collection.objects.link(sun)
scene.view_settings.view_transform = "Standard"
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
scene.collection.objects.link(cam); scene.camera = cam

def shot(name, loc, target, ortho=None, lens=45, res=(1800, 1100)):
    cam.location = loc
    cam.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    cam.data.type = "ORTHO" if ortho else "PERSP"
    if ortho:
        cam.data.ortho_scale = ortho
    cam.data.lens = lens
    scene.render.resolution_x, scene.render.resolution_y = res
    scene.render.filepath = os.path.join(REN, name + ".png")
    bpy.ops.render.render(write_still=True)

with bpy.data.libraries.load(os.path.join(ROOT, "..", "Carretera", "Carretera.blend")) as (src_, dst_):
    dst_.meshes = ["SM_Road_Straight"]
instance(built["SM_Edif_Completo"][0][0].data, (0, 0, 0))
instance(built["SM_Road_Vado"][0][0].data, (-5.5, -11, 0))
instance(dst_.meshes[0], (5.5, -11, 0))

shot("01_perspectiva", (-20, -30, 17), (0, -2, 3), lens=48)
shot("02_frontal", (0, -60, 5.5), (0, 0, 5.5), ortho=25)
shot("03_trasera", (13, 27, 13), (0, 1, 3.5), lens=48)
shot("04_planta", (0, -4, 60), (0, -4, 0), ortho=26, res=(1600, 1400))
shot("05_entrada_moto", (-10.2, -14.5, 2.0), (-7.0, 0, 1.4), lens=30)
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(ROOT, "Edificio.blend"))
print("FIN")
