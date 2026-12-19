import bpy, bmesh, math, os
from mathutils import Vector, Matrix

ROOT = os.path.dirname(os.path.abspath(__file__))
FBX = os.path.join(ROOT, "FBX")
TEX = os.path.join(ROOT, "Textures")
REN = os.path.join(ROOT, "Renders")
for d in (FBX, REN):
    os.makedirs(d, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene


# nombre: (color, metalico, rugosidad, emision, textura)
MATERIALS = {
    "SideR": ("FFFFFF", 0.1, 0.55, 0, "T_Van_SideR"),
    "SideL": ("FFFFFF", 0.1, 0.55, 0, "T_Van_SideL"),
    "Front": ("FFFFFF", 0.1, 0.55, 0, "T_Van_Front"),
    "Rear": ("FFFFFF", 0.1, 0.55, 0, "T_Van_Rear"),
    "Roof": ("FFFFFF", 0.1, 0.6, 0, "T_Van_Roof"),
    "Metal": ("FFFFFF", 0.75, 0.4, 0, "T_Van_Metal"),
    "Plate": ("FFFFFF", 0.0, 0.5, 0, "T_Van_Plate"),
    "Sticker": ("FFFFFF", 0.0, 0.6, 0, "T_Van_Sticker"),
    "Glass": ("33424A", 0.6, 0.07, 0, ""),
    "Black": ("141416", 0.2, 0.55, 0, ""),
    "Rubber": ("1D1D1E", 0.0, 0.88, 0, ""),
    "Iron": ("6E7176", 0.85, 0.5, 0, ""),
    "Rust": ("6E4428", 0.5, 0.75, 0, ""),
    "Cream": ("D6C8A6", 0.1, 0.6, 0, ""),
    "Lens": ("E8E4D0", 0.2, 0.1, 0.4, ""),
    "Amber": ("D8861C", 0.0, 0.25, 0.25, ""),
    "TailRed": ("A8201A", 0.0, 0.2, 0.3, ""),
    "TailOld": ("B4563C", 0.0, 0.4, 0.15, ""),
}
def lin(h):
    c = [int(h[i:i+2], 16)/255 for i in (0, 2, 4)]
    return [v/12.92 if v <= 0.04045 else ((v+0.055)/1.055)**2.4 for v in c]

MATS = {}
for name, (hexa, metal, rough, emit, tex) in MATERIALS.items():
    m = bpy.data.materials.new("M_Van_" + name)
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
        node = m.node_tree.nodes.new("ShaderNodeTexImage")
        node.image = bpy.data.images.load(os.path.join(TEX, tex + ".png"))
        node.extension = "EXTEND"
        m.node_tree.links.new(node.outputs["Color"], bsdf.inputs["Base Color"])
    MATS[name] = m

class Mod:
    all = []
    def __init__(self, name, origin=(0, 0, 0)):
        self.name, self.origin = name, Vector(origin)
        self.v, self.f, self.m, self.uv, self.col = [], [], [], [], []
        Mod.all.append(self)

    def face(self, pts, mat, uvs=None):
        base = len(self.v)
        self.v += [Vector(p) for p in pts]
        self.f.append(list(range(base, base + len(pts))))
        self.m.append(mat)
        self.uv.append(uvs or [(0, 0)]*len(pts))

    def strip(self, A, B, mat, closed=True):
        n = len(A)
        for i in range(n if closed else n-1):
            j = (i+1) % n
            self.face([A[i], A[j], B[j], B[i]], mat)

    def tube(self, a, b, r0, mat, r1=None, seg=10, caps="ab"):
        a, b = Vector(a), Vector(b)
        r1 = r0 if r1 is None else r1
        d = (b - a).normalized()
        u = d.orthogonal().normalized()
        w = d.cross(u)
        ring = lambda c, r: [c + (u*math.cos(2*math.pi*i/seg) + w*math.sin(2*math.pi*i/seg))*r for i in range(seg)]
        A, B = ring(a, r0), ring(b, r1)
        self.strip(A, B, mat)
        if "b" in caps:
            self.face(B, mat)
        if "a" in caps:
            self.face(A[::-1], mat)

    def path(self, pts, r, mat, seg=8, steps=5, caps="ab"):
        P = [Vector(p) for p in pts]
        P = [P[0]*2 - P[1]] + P + [P[-1]*2 - P[-2]]
        line = []
        for i in range(1, len(P)-2):
            p0, p1, p2, p3 = P[i-1:i+3]
            for k in range(steps):
                t = k/steps
                line.append(0.5*((2*p1) + (-p0+p2)*t + (2*p0-5*p1+4*p2-p3)*t*t + (-p0+3*p1-3*p2+p3)*t*t*t))
        line.append(P[-2])
        rings, u = [], None
        for i, c in enumerate(line):
            d = (line[min(i+1, len(line)-1)] - line[max(i-1, 0)]).normalized()
            u = d.orthogonal().normalized() if u is None else (u - d*u.dot(d)).normalized()
            w = d.cross(u)
            rings.append([c + (u*math.cos(2*math.pi*k/seg) + w*math.sin(2*math.pi*k/seg))*r for k in range(seg)])
        for A, B in zip(rings, rings[1:]):
            self.strip(A, B, mat)
        if "a" in caps:
            self.face(rings[0][::-1], mat)
        if "b" in caps:
            self.face(rings[-1], mat)

    def revolve(self, profile, c, mat, seg=32, axis=(0, 1, 0)):
        c, a = Vector(c), Vector(axis).normalized()
        u = a.orthogonal().normalized()
        w = a.cross(u)
        rings = [[c + a*h + (u*math.cos(2*math.pi*i/seg) + w*math.sin(2*math.pi*i/seg))*r for i in range(seg)]
                 for r, h in profile]
        for A, B in zip(rings, rings[1:]):
            self.strip(A, B, mat)

    def puck(self, c, axis, r, h, mat, bevel=0.012, seg=18):
        a = Vector(axis).normalized()
        c = Vector(c)
        prof = [(0.001, -h/2), (r-bevel, -h/2), (r, -h/2+bevel), (r, h/2-bevel), (r-bevel, h/2), (0.001, h/2)]
        self.revolve(prof, c, mat, seg, a)

    def box(self, c, size, mat, rot=None, bevel=0.0, skip=""):
        c = Vector(c)
        R = rot or Matrix.Identity(3)
        hx, hy, hz = (s/2 for s in size)
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0)
        for v in bm.verts:
            v.co = Vector((v.co.x*size[0], v.co.y*size[1], v.co.z*size[2]))
        if bevel:
            bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=1, affect="EDGES", profile=0.5)
        bm.normal_update()
        tags = {"b": (2, -1), "t": (2, 1), "f": (1, -1), "k": (1, 1), "l": (0, -1), "r": (0, 1)}
        for f in bm.faces:
            if any(f.normal[tags[k][0]]*tags[k][1] > 0.99 for k in skip):
                continue
            self.face([c + R @ v.co for v in f.verts], mat)
        bm.free()

    def ball(self, c, r, mat):
        c = Vector(c)
        v = [Vector(p)*r for p in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))]
        for i, j, k in ((0, 2, 4), (2, 1, 4), (1, 3, 4), (3, 0, 4), (2, 0, 5), (1, 2, 5), (3, 1, 5), (0, 3, 5)):
            self.face([c+v[i], c+v[j], c+v[k]], mat)

    def panel(self, center, u, v, mat):
        c, u, v = Vector(center), Vector(u)/2, Vector(v)/2
        self.face([c-u-v, c+u-v, c+u+v, c-u+v], mat, [(0, 0), (1, 0), (1, 1), (0, 1)])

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
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0003)
        bm.to_mesh(me); bm.free()
        me.validate()
        for p in me.polygons:
            p.use_smooth = True
        me.set_sharp_from_angle(angle=math.radians(38))
        ob = bpy.data.objects.new(self.name, me)
        ob.location = self.origin
        scene.collection.objects.link(ob)
        cols = []
        for i, (x0, x1, y0, y1, z0, z1) in enumerate(self.col, 1):
            cm = bpy.data.meshes.new("c")
            bm = bmesh.new()
            bmesh.ops.create_cube(bm, size=1.0)
            for v in bm.verts:
                v.co = Vector(((x0+x1)/2 + v.co.x*(x1-x0), (y0+y1)/2 + v.co.y*(y1-y0), (z0+z1)/2 + v.co.z*(z1-z0))) - self.origin
            bm.to_mesh(cm); bm.free()
            co = bpy.data.objects.new("UCX_%s_%02d" % (self.name, i), cm)
            co.location = self.origin
            co.hide_render = True
            scene.collection.objects.link(co)
            cols.append(co)
        return ob, cols


V = Vector
R_W = 0.35
XF, XR = 1.55, -1.30

def interp(x, table):
    if x <= table[0][0]:
        return table[0][1]
    for (a, va), (b, vb) in zip(table, table[1:]):
        if x <= b:
            return va + (vb-va)*(x-a)/(b-a)
    return table[-1][1]

TOP = [(-2.22, 1.74), (-2.15, 1.84), (-2.0, 1.91), (-1.2, 1.955), (0.6, 1.965), (1.19, 1.94), (1.41, 1.885),
       (1.99, 1.38), (2.10, 1.35), (2.31, 1.27), (2.35, 1.21)]

def ztop(x):
    return interp(x, TOP)

def zbot(x):
    z = 0.43
    for c in (XF, XR):
        d = abs(x - c)
        if d < 0.46:
            z = max(z, R_W + math.sqrt(0.46**2 - d*d))
    return z

def yside(z):
    return 1.0 - max(0.0, z - 1.33)*0.19

def width(x):
    return 1.0 - max(0.0, x - 1.95)*0.14 - max(0.0, -2.0 - x)*0.12

def section(x):
    zt, zb, w = ztop(x), zbot(x), width(x)
    z2 = max(zb + 0.07, min(1.02, zt - 0.22))
    z3 = max(z2 + 0.02, min(1.33, zt - 0.15))
    z4 = max(z3 + 0.01, zt - 0.10)
    half = [(0.955, zb), (1.0, zb + 0.045), (yside(z2), z2), (yside(z3), z3), (yside(z4), z4),
            (yside(z4) - 0.045, zt - 0.03), (yside(z4) - 0.17, zt)]
    right = [V((x, -y*w, z)) for y, z in half]
    left = [V((x, y*w, z)) for y, z in half][::-1]
    return right + [V((x, 0, zt + 0.018))] + left

def paint(mod, pts):
    n = V((0, 0, 0))
    for i in range(len(pts)):
        n += pts[i].cross(pts[(i+1) % len(pts)])
    n.normalize()
    if n.z < -0.7:
        mod.face(pts, "Black")
    elif abs(n.y) >= abs(n.x) and abs(n.y) >= abs(n.z)*0.9:
        if n.y < 0:
            mod.face(pts, "SideR", [((p.x+2.4)/4.8, p.z/2.1) for p in pts])
        else:
            mod.face(pts, "SideL", [((2.4-p.x)/4.8, p.z/2.1) for p in pts])
    elif abs(n.x) > abs(n.z):
        if n.x > 0:
            mod.face(pts, "Front", [((p.y+1.05)/2.1, p.z/2.1) for p in pts])
        else:
            mod.face(pts, "Rear", [((1.05-p.y)/2.1, p.z/2.1) for p in pts])
    else:
        mod.face(pts, "Roof", [((p.x+2.4)/4.8, (p.y+1.05)/2.1) for p in pts])

body = Mod("SM_Van_Body")
stations = {x for x, _ in TOP} | {-1.85, -0.5, 0.1, 0.65, 0.9, 1.7, 1.85}
for c in (XF, XR):
    for a in range(0, 181, 15):
        stations.add(round(c + 0.46*math.cos(math.radians(a)), 3))
    stations |= {c - 0.475, c + 0.475}
stations = sorted(s for s in stations if -2.22 <= s <= 2.35)
rings = [section(x) for x in stations]
for A, B in zip(rings, rings[1:]):
    n = len(A)
    for i in range(n):
        j = (i+1) % n
        paint(body, [A[i], B[i], B[j], A[j]])
paint(body, rings[-1][::-1])
paint(body, rings[0])

def on_side(x, z, s, off=0.007):
    return V((x, s*(yside(z)*width(x) + off), z))

def plate(mod, pts, mat, outward, uvs=None):
    pts = [V(p) for p in pts]
    n = (pts[1]-pts[0]).cross(pts[2]-pts[0])
    if n.dot(V(outward)) < 0:
        pts.reverse()
        uvs = uvs[::-1] if uvs else None
    mod.face(pts, mat, uvs)

def frame(mod, pts, r, mat):
    for a, b in zip(pts, pts[1:] + pts[:1]):
        mod.tube(a, b, r, mat, seg=6)

glass = Mod("SM_Van_Glass")
for s in (-1, 1):
    for quad in ([(1.90, 1.40), (1.37, 1.86), (1.24, 1.86), (1.55, 1.40)], [(1.50, 1.40), (1.19, 1.86), (0.73, 1.86), (0.73, 1.40)]):
        pts = [on_side(x, z, s) for x, z in quad]
        plate(glass, pts, "Glass", (0, s, 0))
        frame(body, pts, 0.016, "Black")

def screen(y, z, off=0.026):
    t = (z - 1.38)/(1.885 - 1.38)
    x = 1.99 + (1.41 - 1.99)*t
    n = V((0.505, 0, 0.58)).normalized()
    return V((x, y, z)) + n*off

ys = [-0.84, -0.42, 0, 0.42, 0.84]
for a, b in zip(ys, ys[1:]):
    plate(glass, [screen(a*1.0, 1.43), screen(b*1.0, 1.43), screen(b*0.93, 1.84), screen(a*0.93, 1.84)], "Glass", (1, 0, 1))
frame(body, [screen(-0.84, 1.43, 0.02), screen(0.84, 1.43, 0.02), screen(0.782, 1.84, 0.02), screen(-0.782, 1.84, 0.02)], 0.022, "Black")
for y0 in (-0.55, 0.20):
    body.tube(screen(y0, 1.42, 0.042), screen(y0 + 0.50, 1.55, 0.042), 0.008, "Black", seg=6)
    body.tube(screen(y0 + 0.22, 1.476, 0.042), screen(y0 + 0.25, 1.39, 0.035), 0.008, "Black", seg=6)
    body.tube(screen(y0 + 0.02, 1.405, 0.052), screen(y0 + 0.52, 1.535, 0.052), 0.012, "Rubber", seg=4)
body.box((2.04, 0, 1.374), (0.06, 1.5, 0.012), "Black")
for i in range(22):
    body.box((2.045, -0.70 + i*0.066, 1.384), (0.05, 0.03, 0.008), "Iron")

for s in (-1, 1):
    pts = [V((-2.228, s*a, z)) for a, z in ((0.12, 1.40), (0.74, 1.40), (0.72, 1.74), (0.12, 1.74))]
    plate(glass, pts, "Glass", (-1, 0, 0))
    frame(body, pts, 0.018, "Black")
    for i in range(1, 7):
        y = s*(0.12 + i*0.088)
        body.tube((-2.236, y, 1.41), (-2.236, y, 1.73), 0.003, "Iron", seg=3, caps="")
    for k in range(1, 4):
        z = 1.40 + k*0.085
        body.tube((-2.236, s*0.13, z), (-2.236, s*0.73, z), 0.003, "Iron", seg=3, caps="")

# ---------------- frontal ----------------
body.box((2.358, 0, 0.885), (0.02, 1.30, 0.30), "Black")
for i in range(7):
    body.box((2.372, 0, 0.765 + i*0.04), (0.012, 1.28, 0.012), "Metal")
for i in range(13):
    body.box((2.374, -0.60 + i*0.10, 0.885), (0.01, 0.012, 0.29), "Iron")
for z in (0.73, 1.045):
    body.box((2.37, 0, z), (0.035, 1.34, 0.025), "Metal", bevel=0.006)
body.puck((2.385, 0, 0.885), (1, 0, 0), 0.055, 0.015, "Metal", 0.004, 6)
for s in (-1, 1):
    y = s*0.77
    body.box((2.36, y, 0.90), (0.04, 0.25, 0.22), "Metal", bevel=0.012)
    body.box((2.382, y, 0.90), (0.012, 0.18, 0.13), "Lens", bevel=0.004)
    body.box((2.37, s*0.79, 0.73), (0.02, 0.16, 0.06), "Amber", bevel=0.006)
    body.box((2.36, s*0.67, 1.045), (0.04, 0.04, 0.02), "Metal")

def bumper(x, dent, facing):
    pts = [(x - facing*0.20, -1.03), (x - facing*0.03, -0.93), (x, -0.55), (x - facing*dent, -0.28), (x, 0.0), (x, 0.55), (x - facing*0.03, 0.93), (x - facing*0.20, 1.03)]
    prof = [(-0.05, -0.085), (0.02, -0.075), (0.045, -0.03), (0.045, 0.03), (0.02, 0.075), (-0.05, 0.085)]
    rows = [[V((px + facing*dx, py, 0.53 + dz + (0.012 if i == 3 else 0))) for dx, dz in prof] for i, (px, py) in enumerate(pts)]
    for A, B in zip(rows, rows[1:]):
        for i in range(len(prof)):
            j = (i+1) % len(prof)
            q = [A[i], B[i], B[j], A[j]] if facing > 0 else [A[i], A[j], B[j], B[i]]
            body.face(q, "Metal", [(p.y*0.48 + 0.5, p.z) for p in q])
    for row, s in ((rows[0], -1), (rows[-1], 1)):
        cap = row if s*facing < 0 else row[::-1]
        body.face(cap, "Metal")

bumper(2.40, 0.035, 1)
bumper(-2.34, 0.02, -1)

def label(x, y0, y1, z0, z1, mat, facing):
    pts = [(x, y0, z0), (x, y1, z0), (x, y1, z1), (x, y0, z1)]
    uv = [(0, 0), (1, 0), (1, 1), (0, 1)]
    if facing < 0:
        pts = [(x, y1, z0), (x, y0, z0), (x, y0, z1), (x, y1, z1)]
    body.face(pts, mat, uv)

label(2.452, -0.17, 0.17, 0.46, 0.60, "Plate", 1)
label(-2.393, -0.90, -0.48, 0.49, 0.59, "Sticker", -1)
body.box((-2.232, 0.40, 0.80), (0.02, 0.42, 0.19), "Cream", bevel=0.01)
label(-2.244, 0.23, 0.57, 0.715, 0.885, "Plate", -1)
for s, mat in ((-1, "TailRed"), (1, "TailOld")):
    body.box((-2.235, s*0.87, 0.98), (0.04, 0.15, 0.27), "Metal", bevel=0.01)
    body.box((-2.258, s*0.87, 1.01), (0.02, 0.11, 0.17), mat, bevel=0.008)
    body.box((-2.258, s*0.87, 0.885), (0.018, 0.11, 0.05), "Lens", bevel=0.005)

# ---------------- laterales ----------------
for s in (-1, 1):
    y = s*1.0
    for c in (XF, XR):
        arc = [V((c + 0.465*math.cos(math.radians(a)), y*width(c)*1.006, R_W + 0.465*math.sin(math.radians(a)))) for a in range(12, 169, 13)]
        body.path(arc, 0.016, "Rust" if (c == XF) == (s < 0) else "Iron", seg=6, steps=1)
    body.path([(1.72, y*1.0, 1.36), (1.80, s*1.13, 1.36), (1.78, s*1.17, 1.42)], 0.016, "Black", seg=6, steps=2)
    body.path([(1.80, y*0.99, 1.52), (1.78, s*1.16, 1.50)], 0.013, "Black", seg=6, steps=1)
    body.box((1.75, s*1.20, 1.48), (0.07, 0.13, 0.20), "Metal", bevel=0.025)
    body.box((1.712, s*1.20, 1.48), (0.008, 0.10, 0.16), "Glass")
    body.box((2.14, s*(width(2.14) + 0.004), 0.98), (0.10, 0.012, 0.055), "Amber", bevel=0.004)
    body.box((0.0, s*0.955, 0.40), (1.9, 0.07, 0.07), "Black", bevel=0.015)
body.box((-1.95, -1.004, 1.0), (0.11, 0.012, 0.06), "TailOld", bevel=0.004)

# ---------------- techo, escalera y bajos ----------------
for y in (-0.55, -0.27, 0.0, 0.27, 0.55):
    body.path([(x, y, ztop(x) + 0.012 - abs(y)*0.014) for x in (-1.9, -1.2, -0.4, 0.5, 0.95)], 0.012, "Cream", seg=5, steps=2)
for s in (-1, 1):
    y = s*0.73
    body.path([(-1.95, y, 1.94), (-1.85, y, 2.05), (-1.2, y, 2.065), (-0.4, y, 2.065), (-0.28, y, 1.975)], 0.022, "Iron", seg=8, steps=2)
    for x in (-1.45, -0.85):
        body.tube((x, y, 1.95), (x, y, 2.06), 0.016, "Iron", seg=6)
body.box((-1.05, 0, 1.985), (0.42, 0.42, 0.05), "Cream", bevel=0.02)
body.box((-1.05, 0, 2.022), (0.27, 0.27, 0.035), "Cream", bevel=0.017)
for y in (-0.60, -0.26):
    body.path([(-2.29, y, 0.62), (-2.29, y, 1.80), (-2.24, y, 1.94), (-2.08, y, 1.985), (-1.98, y, 1.93)], 0.017, "Iron", seg=8, steps=3)
    for z in (0.66, 1.72):
        body.tube((-2.29, y, z), (-2.21, y, z), 0.012, "Iron", seg=6)
for i in range(6):
    body.tube((-2.29, -0.60, 0.74 + i*0.20), (-2.29, -0.26, 0.74 + i*0.20), 0.014, "Iron", seg=6)
for x in (XF, XR):
    body.tube((x, -0.80, R_W), (x, 0.80, R_W), 0.04, "Black", seg=8)
    for s in (-1, 1):
        body.box((x, s*0.55, 0.43), (0.55, 0.06, 0.05), "Black")
body.puck((XR, 0, R_W), (1, 0, 0), 0.13, 0.2, "Black", 0.05, 12)
body.tube((-1.3, 0, 0.36), (1.4, 0, 0.42), 0.035, "Black")
body.box((0.0, 0, 0.40), (1.0, 0.8, 0.12), "Black", bevel=0.03)
body.path([(0.4, -0.5, 0.36), (-1.0, -0.55, 0.40), (-1.75, -0.6, 0.36), (-2.33, -0.62, 0.34)], 0.038, "Rust", seg=8, steps=3)
body.col += [(-2.40, 2.45, -1.0, 1.0, 0.43, 1.35), (-2.2, 1.45, -0.9, 0.9, 1.35, 1.96)]

# ---------------- ruedas ----------------
def wheel(name, x, s, rim_mat):
    c = V((x, s*0.85, R_W))
    m = Mod(name, c)
    hw = 0.12
    tyre = [(R_W-0.12, -hw*0.75), (R_W-0.07, -hw), (R_W-0.025, -hw*0.95), (R_W, -hw*0.7), (R_W, hw*0.7),
            (R_W-0.025, hw*0.95), (R_W-0.07, hw), (R_W-0.12, hw*0.75)]
    m.revolve(tyre, c, "Rubber", 28)
    for k in (-0.045, 0.0, 0.045):
        m.revolve([(R_W+0.0015, k-0.008), (R_W+0.0015, k+0.008)], c, "Black", 28)
    a = (0, s, 0)
    m.revolve([(R_W-0.12, hw*0.75), (R_W-0.135, hw*0.55), (0.17, hw*0.30), (0.13, hw*0.55), (0.085, hw*0.62), (0.001, hw*0.62)], c, rim_mat, 28, a)
    m.revolve([(0.001, -hw*0.5), (R_W-0.12, -hw*0.75)], c, "Black", 28, a)
    m.puck(c + V((0, s*hw*0.72, 0)), a, 0.065, 0.06, rim_mat, 0.02, 14)
    for i in range(8):
        t = 2*math.pi*i/8
        m.puck(c + V((0.175*math.cos(t), s*hw*0.36, 0.175*math.sin(t))), a, 0.028, 0.012, "Black", 0.003, 8)
    for i in range(5):
        t = 2*math.pi*(i+0.5)/5
        m.puck(c + V((0.095*math.cos(t), s*hw*0.68, 0.095*math.sin(t))), a, 0.014, 0.025, "Iron", 0.004, 6)
    m.col.append((c.x-R_W, c.x+R_W, c.y-hw, c.y+hw, 0, 2*R_W))

wheel("SM_Van_Wheel_FR", XF, -1, "Rust")
wheel("SM_Van_Wheel_FL", XF, 1, "Iron")
wheel("SM_Van_Wheel_RR", XR, -1, "Iron")
wheel("SM_Van_Wheel_RL", XR, 1, "Rust")
# ---------------- exportar ----------------
built = {m.name: (m.build(), m) for m in Mod.all}

report = []
for name, ((ob, cols), mod) in built.items():
    tris = sum(len(p.vertices) - 2 for p in ob.data.polygons)
    report.append((name, tris, len(cols), mod.origin))
    bpy.ops.object.select_all(action="DESELECT")
    for o in [ob] + cols:
        o.location = (0, 0, 0)
        o.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.export_scene.fbx(filepath=os.path.join(FBX, name + ".fbx"), use_selection=True,
                             object_types={"MESH"}, mesh_smooth_type="FACE",
                             apply_unit_scale=True, path_mode="RELATIVE", add_leaf_bones=False,
                             bake_anim=False)
    for o in [ob] + cols:
        o.location = mod.origin

with open(os.path.join(ROOT, "medidas.txt"), "w", encoding="utf-8") as fh:
    fh.write("pieza;triangulos;colisiones;pivote_x_m;pivote_y_m;pivote_z_m\n")
    for name, t, c, p in report:
        fh.write("%s;%d;%d;%.3f;%.3f;%.3f\n" % (name, t, c, p.x, p.y, p.z))
    fh.write("TOTAL;%d\n" % sum(r[1] for r in report))
with open(os.path.join(ROOT, "materiales.txt"), "w", encoding="utf-8") as fh:
    fh.write("nombre;r;g;b;metalico;rugosidad;emision;textura\n")
    for name, (hexa, metal, rough, emit, tex) in MATERIALS.items():
        fh.write("M_Van_%s;%.4f;%.4f;%.4f;%s;%s;%s;%s\n" % (name, *lin(hexa), metal, rough, emit, tex))
print("TOTAL_TRIS", sum(r[1] for r in report), "PIEZAS", len(report))
for r in report:
    print("PIEZA", r[0], r[1])

for (_, cols), _m in built.values():
    for c in cols:
        c.hide_set(True)

# ---------------- renders ----------------
scene.render.engine = "BLENDER_EEVEE"
world = bpy.data.worlds.new("w"); scene.world = world; world.use_nodes = True
nt = world.node_tree
bg = nt.nodes["Background"]
coord = nt.nodes.new("ShaderNodeTexCoord")
sep = nt.nodes.new("ShaderNodeSeparateXYZ")
ramp = nt.nodes.new("ShaderNodeValToRGB")
nt.links.new(coord.outputs["Generated"], sep.inputs[0])
nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[0].color = 0.0, (0.12, 0.09, 0.07, 1)
ramp.color_ramp.elements[1].position, ramp.color_ramp.elements[1].color = 0.9, (0.55, 0.65, 0.85, 1)
e = ramp.color_ramp.elements.new(0.12); e.color = (0.9, 0.85, 0.78, 1)
nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])

floor = bpy.data.meshes.new("floor")
floor.from_pydata([(-6, -6, -0.001), (6, -6, -0.001), (6, 6, -0.001), (-6, 6, -0.001)], [], [(0, 1, 2, 3)])
fm = bpy.data.materials.new("floor"); fm.use_nodes = True
fm.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.25, 0.22, 0.19, 1)
floor.materials.append(fm)
scene.collection.objects.link(bpy.data.objects.new("floor", floor))

for rot, energy in (((48, 0, 25), 2.6), ((60, 0, -140), 1.0)):
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sun.data.energy = energy
    sun.data.angle = math.radians(12)
    sun.rotation_euler = [math.radians(a) for a in rot]
    scene.collection.objects.link(sun)
scene.view_settings.view_transform = "AgX"
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
scene.collection.objects.link(cam); scene.camera = cam


def shot(name, loc, target, lens=55, res=(1600, 1000), ortho=None):
    cam.location = loc
    cam.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    cam.data.type = "ORTHO" if ortho else "PERSP"
    if ortho:
        cam.data.ortho_scale = ortho
    cam.data.lens = lens
    scene.render.resolution_x, scene.render.resolution_y = res
    scene.render.filepath = os.path.join(REN, name + ".png")
    bpy.ops.render.render(write_still=True)

shot("01_perspectiva", (6.2, -5.6, 2.7), (0.1, 0, 0.95), lens=62)
shot("02_lateral", (0, -20, 1.05), (0, 0, 1.05), ortho=5.4)
shot("03_frontal", (20, 0, 1.1), (0, 0, 1.1), ortho=3.4, res=(1100, 1000))
shot("04_trasera", (-20, 0, 1.1), (0, 0, 1.1), ortho=3.4, res=(1100, 1000))
shot("05_perspectiva_trasera", (-6.0, 5.6, 3.3), (0, 0, 0.95), lens=60)
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(ROOT, "Furgoneta.blend"))
print("FIN")
