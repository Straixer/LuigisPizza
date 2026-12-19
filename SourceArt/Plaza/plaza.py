import bpy, bmesh, math, os, random
from mathutils import Vector

ROOT = os.path.dirname(os.path.abspath(__file__))
FBX = os.path.join(ROOT, "FBX")
TEX = os.path.join(ROOT, "Textures")
REN = os.path.join(ROOT, "Renders")
for d in (FBX, REN):
    os.makedirs(d, exist_ok=True)
random.seed(9)

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

# nombre: (color, metalico, rugosidad, emision, textura, metros por textura, opacidad)
MATERIALS = {
    "Cobble": ("FFFFFF", 0.0, 0.85, 0, "T_Plaza_Cobble", 1.4, 1),
    "Stone": ("FFFFFF", 0.0, 0.85, 0, "T_Plaza_Stone", 1.2, 1),
    "Carved": ("FFFFFF", 0.0, 0.75, 0, "T_Plaza_Carved", 1.5, 1),
    "Gravel": ("FFFFFF", 0.0, 0.95, 0, "T_Plaza_Gravel", 2.0, 1),
    "Grass": ("FFFFFF", 0.0, 0.95, 0, "T_Plaza_Grass", 2.4, 1),
    "Wood": ("FFFFFF", 0.0, 0.6, 0, "T_Plaza_Wood", 1.2, 1),
    "Iron": ("25292C", 0.8, 0.45, 0, "", 1, 1),
    "Soil": ("5C4430", 0.0, 1.0, 0, "", 1, 1),
    "Bark": ("6A4A30", 0.0, 0.95, 0, "", 1, 1),
    "Leaf": ("6E9440", 0.0, 0.85, 0, "", 1, 1),
    "LeafDark": ("4C762E", 0.0, 0.85, 0, "", 1, 1),
    "LeafLight": ("8AAA4E", 0.0, 0.85, 0, "", 1, 1),
    "Pink": ("D8628C", 0.0, 0.8, 0, "", 1, 1),
    "Yellow": ("E8BC38", 0.0, 0.8, 0, "", 1, 1),
    "Violet": ("8A64B8", 0.0, 0.8, 0, "", 1, 1),
    "Roof": ("8C4A30", 0.0, 0.8, 0, "", 1, 1),
    "Lamp": ("FFE2A0", 0.0, 0.3, 2.0, "", 1, 1),
    "Water": ("5CA8C8", 0.0, 0.08, 0, "", 1, 0.6),
    "Spray": ("D8F0FA", 0.0, 0.2, 0.35, "", 1, 0.55),
}

def lin(h):
    c = [int(h[i:i+2], 16)/255 for i in (0, 2, 4)]
    return [v/12.92 if v <= 0.04045 else ((v+0.055)/1.055)**2.4 for v in c]

MATS = {}
for name, (hexa, metal, rough, emit, tex, _, alpha) in MATERIALS.items():
    m = bpy.data.materials.new("M_Plaza_" + name)
    m.use_nodes = True
    m.use_backface_culling = alpha == 1
    bsdf = m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*lin(hexa), 1)
    bsdf.inputs["Metallic"].default_value = metal
    bsdf.inputs["Roughness"].default_value = rough
    if alpha < 1:
        bsdf.inputs["Alpha"].default_value = alpha
        m.surface_render_method = "BLENDED"
    if emit:
        bsdf.inputs["Emission Color"].default_value = (*lin(hexa), 1)
        bsdf.inputs["Emission Strength"].default_value = emit
    if tex:
        node = m.node_tree.nodes.new("ShaderNodeTexImage")
        node.image = bpy.data.images.load(os.path.join(TEX, tex + ".png"))
        m.node_tree.links.new(node.outputs["Color"], bsdf.inputs["Base Color"])
    MATS[name] = m

V = Vector

class Mod:
    all = []
    def __init__(self, name):
        self.name = name
        self.v, self.f, self.m, self.uv, self.col = [], [], [], [], []
        Mod.all.append(self)

    def face(self, pts, mat, up=None, uv=None):
        pts = [V(p) for p in pts]
        n = V((0, 0, 0))
        for i in range(len(pts)):
            n += pts[i].cross(pts[(i+1) % len(pts)])
        if up is not None and n.dot(V(up)) < 0:
            pts.reverse()
            n = -n
            uv = uv[::-1] if uv else None
        s = MATERIALS[mat][5]
        ax = max(range(3), key=lambda i: abs(n[i]))
        if ax == 2:
            uvs = [(p.x/s, p.y/s) for p in pts]
        elif ax == 1:
            uvs = [(p.x/s, p.z/s) for p in pts]
        else:
            uvs = [(p.y/s, p.z/s) for p in pts]
        if uv:
            uvs = uv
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

TAU = 2*math.pi
TOP = 0.15
BASE = -0.25
HALF = 11.0

def pol(r, a, z=None):
    p = (r*math.cos(a), r*math.sin(a))
    return p if z is None else (p[0], p[1], z)

def revolve(m, prof, mat, seg=32, c=(0, 0), flute=0.0, lobes=16, uvr=None):
    def pt(i, k):
        r, z = prof[k][0], prof[k][1]
        f = prof[k][2] if len(prof[k]) > 2 else 0
        a = TAU*i/seg
        r *= 1 + f*flute*abs(math.cos(a*lobes/2))
        return (c[0] + r*math.cos(a), c[1] + r*math.sin(a), z)
    for k in range(len(prof) - 1):
        for i in range(seg):
            quad = [pt(i, k), pt(i+1, k), pt(i+1, k+1), pt(i, k+1)]
            if prof[k][0] < 1e-4:
                quad = [quad[0], quad[2], quad[3]]
            elif prof[k+1][0] < 1e-4:
                quad = quad[:3]
            m.face(quad, mat)

def disc(m, r, z, mat, seg=32):
    m.face([pol(r, TAU*i/seg, z) for i in range(seg)], mat, (0, 0, 1))

def cyl_col(m, r, z0, z1, c=(0, 0), seg=8):
    m.col.append([(c[0] + r*math.cos(TAU*i/seg), c[1] + r*math.sin(TAU*i/seg), z) for i in range(seg) for z in (z0, z1)])

# ---------------- suelo ----------------
m = Mod("SM_Plaza_Base")
m.face([(-HALF, -HALF, TOP), (HALF, -HALF, TOP), (HALF, HALF, TOP), (-HALF, HALF, TOP)], "Grass", (0, 0, 1))
corners = [(-HALF, -HALF), (HALF, -HALF), (HALF, HALF), (-HALF, HALF)]
for i in range(4):
    p, q = corners[i], corners[(i+1) % 4]
    m.face([(*p, BASE), (*q, BASE), (*q, TOP), (*p, TOP)], "Stone")
m.col.append([(x, y, z) for x in (-HALF, HALF) for y in (-HALF, HALF) for z in (BASE, TOP)])

RING, OUT, W = 4.8, 8.6, 1.5
def flat(pts, z, mat):
    m.face([(x, y, z) for x, y in pts], mat, (0, 0, 1))

N = 12
for q in range(4):
    start = q*math.pi/2
    a0, a1 = math.asin(W/RING), math.pi/2 - math.asin(W/RING)
    b0, b1 = math.asin(W/OUT), math.pi/2 - math.asin(W/OUT)
    for i in range(N):
        t, u = i/N, (i+1)/N
        flat([pol(RING, start + a0 + (a1-a0)*t), pol(OUT, start + b0 + (b1-b0)*t),
              pol(OUT, start + b0 + (b1-b0)*u), pol(RING, start + a0 + (a1-a0)*u)], TOP + 0.004, "Gravel")
        c0, c1 = b0 + (b1-b0)*t, b0 + (b1-b0)*u
        m.prism([pol(OUT, start+c0), pol(OUT+0.18, start+c0), pol(OUT+0.18, start+c1), pol(OUT, start+c1)], TOP, TOP + 0.09, "Carved")

def turn(p, k):
    x, y = p
    for _ in range(k % 4):
        x, y = -y, x
    return (x, y)

for k, end in ((0, 10.3), (1, HALF), (2, HALF), (3, HALF)):
    flat([turn(p, k) for p in ((3.9, -W), (end, -W), (end, W), (3.9, W))], TOP + 0.008, "Cobble")
    for s in (-1, 1):
        y0, y1 = sorted((s*W, s*(W + 0.14)))
        x0 = math.sqrt(OUT**2 - (W+0.14)**2) + 0.1
        m.prism([turn(p, k) for p in ((x0, y0), (10.45, y0), (10.45, y1), (x0, y1))], TOP, TOP + 0.09, "Carved")

SEG = 48
for r0, r1, mat, z in ((2.3, 4.55, "Cobble", 0.012), (4.55, 4.85, "Stone", 0.016), (2.25, 2.6, "Stone", 0.016)):
    for i in range(SEG):
        a, b = TAU*i/SEG, TAU*(i+1)/SEG
        pts = [pol(r0, a, TOP+z), pol(r1, a, TOP+z), pol(r1, b, TOP+z), pol(r0, b, TOP+z)]
        s = MATERIALS[mat][5]
        uvs = [(a*3.6/s, r0/s), (a*3.6/s, r1/s), (b*3.6/s, r1/s), (b*3.6/s, r0/s)]
        m.face(pts, mat, (0, 0, 1), uvs)
disc(m, 2.3, TOP + 0.004, "Stone")

# ---------------- fuente ----------------
m = Mod("SM_Plaza_Fountain")
revolve(m, [(2.25, 0), (2.25, 0.12), (2.14, 0.16), (2.14, 0.4), (2.27, 0.46), (2.27, 0.56), (2.2, 0.6),
            (1.95, 0.6), (1.88, 0.54), (1.88, 0.08), (0.001, 0.08)], "Carved", 40)
disc(m, 1.885, 0.44, "Water", 40)
revolve(m, [(0.62, 0.08), (0.62, 0.3), (0.48, 0.4), (0.4, 0.55, 1), (0.27, 0.75), (0.25, 1.0, 1), (0.36, 1.25, 1),
            (0.27, 1.38), (0.34, 1.45), (0.34, 1.5)], "Carved", 32, flute=0.12, lobes=12)
def bowl(z, R, inner):
    revolve(m, [(0.3, z), (R*0.45, z+0.04, 1), (R*0.82, z+0.14, 1), (R*0.96, z+0.24), (R, z+0.27), (R, z+0.33),
                (R*0.93, z+0.35), (R*0.88, z+0.29), (inner, z+0.19), (0.001, z+0.19)], "Carved", 32, flute=0.1, lobes=20)
    disc(m, R*0.89, z+0.29, "Water", 32)
bowl(1.46, 1.2, 0.3)
revolve(m, [(0.26, 1.65), (0.3, 1.82), (0.19, 1.95), (0.15, 2.15, 1), (0.24, 2.36, 1), (0.17, 2.46), (0.21, 2.52)], "Carved", 24, flute=0.14, lobes=12)
bowl(2.5, 0.72, 0.2)
revolve(m, [(0.17, 2.69), (0.2, 2.82), (0.09, 2.92), (0.07, 3.05), (0.15, 3.16, 1), (0.13, 3.3, 1), (0.04, 3.4), (0.06, 3.46), (0.001, 3.55)], "Carved", 20, flute=0.18, lobes=10)

def jet(a, r0, z0, r1, z1, up, thick):
    pts = []
    for i in range(8):
        t = i/7
        r = r0 + (r1-r0)*t
        z = z0 + (z1-z0)*t + 4*up*t*(1-t)
        pts.append(Vector(pol(r, a, z)))
    for i in range(7):
        m.tube(pts[i], pts[i+1], thick*(1 - i*0.04), thick*(1 - (i+1)*0.04), "Spray", 5, caps="")

for i in range(10):
    jet(TAU*(i+0.5)/10, 1.19, 1.8, 1.55, 0.44, 0.12, 0.022)
for i in range(8):
    jet(TAU*i/8, 0.71, 2.83, 0.95, 1.76, 0.1, 0.017)
for i in range(6):
    jet(TAU*i/6, 0.03, 3.52, 0.34, 2.82, 0.42, 0.012)
for i in range(10):
    x, y = pol(1.55, TAU*(i+0.5)/10)
    revolve(m, [(0.1, 0.44), (0.07, 0.48), (0.001, 0.5)], "Spray", 8, (x, y))
    x, y = pol(1.72, TAU*i/10)
    disc_pts = [(x + 0.07*math.cos(TAU*k/8), y + 0.07*math.sin(TAU*k/8), 0.445) for k in range(8)]
    m.face(disc_pts, "Lamp", (0, 0, 1))
for i in range(12):
    a, b = TAU*i/12, TAU*(i+1)/12
    m.col.append([pol(r, t, z) for r in (1.85, 2.27) for t in (a, b) for z in (0, 0.6)])
cyl_col(m, 0.6, 0, 1.5)

# ---------------- valla y pilares ----------------
def fence(name, length):
    m = Mod(name)
    L = length/2
    m.box(-L, L, -0.17, 0.17, 0, 0.5, "Stone")
    m.box(-L, L, -0.21, 0.21, 0.5, 0.58, "Carved")
    for z in (0.7, 1.38):
        m.box(-L, L, -0.015, 0.015, z, z+0.045, "Iron")
    n = int(length/0.17)
    for i in range(n):
        x = -L + (i+0.5)*length/n
        h = 1.62 if i % 2 == 0 else 1.54
        m.tube((x, 0, 0.56), (x, 0, h), 0.014, 0.014, "Iron", 4, caps="")
        m.tube((x, 0, h), (x, 0, h+0.11), 0.032, 0.001, "Iron", 4, caps="a")
    m.col.append([(x, y, z) for x in (-L, L) for y in (-0.21, 0.21) for z in (0, 1.6)])

fence("SM_Plaza_Fence", 8.2)
fence("SM_Plaza_FenceShort", 3.1)

def pillar(name, lamp):
    m = Mod(name)
    m.box(-0.36, 0.36, -0.36, 0.36, 0, 0.22, "Carved")
    m.box(-0.3, 0.3, -0.3, 0.3, 0.22, 1.82, "Stone")
    m.box(-0.38, 0.38, -0.38, 0.38, 1.82, 1.94, "Carved")
    m.tube((0, 0, 1.94), (0, 0, 2.04), 0.4, 0.14, "Carved", 4, caps="b")
    if lamp:
        m.tube((0, 0, 2.02), (0, 0, 2.2), 0.05, 0.035, "Iron", 8)
        m.tube((0, 0, 2.2), (0, 0, 2.55), 0.11, 0.18, "Lamp", 6, caps="a")
        for i in range(6):
            a = TAU*i/6
            m.tube(pol(0.11, a, 2.2), pol(0.185, a, 2.55), 0.012, 0.012, "Iron", 4, caps="")
        m.tube((0, 0, 2.55), (0, 0, 2.72), 0.24, 0.06, "Iron", 8)
        m.tube((0, 0, 2.72), (0, 0, 2.84), 0.03, 0.005, "Iron", 6)
    m.col.append([(x, y, z) for x in (-0.36, 0.36) for y in (-0.36, 0.36) for z in (0, 2.0)])

pillar("SM_Plaza_Pillar", False)
pillar("SM_Plaza_PillarLamp", True)

# ---------------- mobiliario ----------------
m = Mod("SM_Plaza_Bench")
for i in range(4):
    y = -0.26 + i*0.125
    m.box(-0.95, 0.95, y, y+0.105, 0.43, 0.47, "Wood")
for i, z in enumerate((0.55, 0.68, 0.81)):
    m.box(-0.95, 0.95, 0.19 + i*0.025, 0.225 + i*0.025, z, z+0.1, "Wood")
for x in (-0.88, 0.88):
    for pts in ([(-0.3, 0.0), (-0.24, 0.2), (-0.25, 0.43)], [(0.34, 0.0), (0.22, 0.25), (0.22, 0.45), (0.31, 0.95)],
                [(-0.24, 0.43), (0.22, 0.45)], [(-0.27, 0.45), (-0.3, 0.6), (-0.18, 0.67), (0.02, 0.63), (0.23, 0.65)]):
        for (y0, z0), (y1, z1) in zip(pts, pts[1:]):
            m.tube((x, y0, z0), (x, y1, z1), 0.028, 0.028, "Iron", 6)
m.col.append([(x, y, z) for x in (-0.95, 0.95) for y in (-0.3, 0.27) for z in (0, 0.47)])
m.col.append([(x, y, z) for x in (-0.95, 0.95) for y in (0.19, 0.31) for z in (0.47, 0.92)])

m = Mod("SM_Plaza_Trash")
revolve(m, [(0.001, 0.02), (0.22, 0.02), (0.22, 0.08), (0.26, 0.82), (0.29, 0.84), (0.29, 0.9), (0.23, 0.9), (0.2, 0.3), (0.001, 0.3)], "Iron", 12)
for i in range(16):
    a = TAU*i/16
    m.tube(pol(0.235, a, 0.1), pol(0.272, a, 0.8), 0.016, 0.016, "Wood", 4, caps="")
cyl_col(m, 0.29, 0, 0.9)

m = Mod("SM_Plaza_BikeRack")
prev = None
for i in range(73):
    t = i/72
    p = Vector((-1.2 + 2.4*t, 0.22*math.sin(t*TAU*6), 0.42 - 0.34*math.cos(t*TAU*6)))
    if prev is not None:
        m.tube(prev, p, 0.022, 0.022, "Iron", 5, caps="")
    prev = p
for x in (-1.2, 1.2):
    m.box(x-0.09, x+0.09, -0.09, 0.09, 0, 0.03, "Iron")
    m.tube((x, 0, 0), (x, 0, 0.1), 0.025, 0.025, "Iron", 6)
m.col.append([(x, y, z) for x in (-1.22, 1.22) for y in (-0.24, 0.24) for z in (0, 0.75)])

m = Mod("SM_Plaza_DrinkingFountain")
m.box(-0.36, 0.36, -0.36, 0.36, 0, 0.1, "Stone")
m.box(-0.19, 0.19, -0.19, 0.19, 0.1, 0.8, "Carved")
revolve(m, [(0.15, 0.78), (0.34, 0.9), (0.36, 0.97), (0.3, 0.98), (0.26, 0.92), (0.001, 0.9)], "Carved", 20)
disc(m, 0.28, 0.94, "Water", 20)
m.box(-0.11, 0.11, 0.08, 0.24, 0.9, 1.32, "Carved")
m.box(-0.15, 0.15, 0.05, 0.27, 1.32, 1.4, "Carved")
m.tube((0, 0.09, 1.14), (0, -0.04, 1.16), 0.022, 0.018, "Iron", 8)
m.tube((0, -0.04, 1.16), (0, -0.1, 0.94), 0.01, 0.008, "Spray", 5, caps="")
m.col.append([(x, y, z) for x in (-0.36, 0.36) for y in (-0.36, 0.36) for z in (0, 1.0)])

# ---------------- vegetacion ----------------
def leaves(m, center, r, n, size):
    for _ in range(n):
        d = Vector((random.gauss(0, 1), random.gauss(0, 1), random.gauss(0, 1))).normalized()
        p = Vector(center) + d*r*random.uniform(0.95, 1.1)
        u = d.orthogonal().normalized()*size
        w = d.cross(u).normalized()*size*0.55
        q = [p - u, p + w + d*size*0.4, p + u, p - w + d*size*0.4]
        mat = random.choice(("Leaf", "LeafDark", "LeafLight"))
        m.face(q, mat)
        m.face(q[::-1], mat)

m = Mod("SM_Plaza_Tree")
m.tube((0, 0, 0), (0.04, 0.02, 2.1), 0.22, 0.13, "Bark", 9)
for end in ((0.9, 0.2, 3.4), (-0.8, -0.35, 3.3), (0.1, 0.8, 3.7), (-0.15, -0.6, 3.9), (0.1, 0.0, 4.2)):
    m.tube((0.03, 0, 1.85), end, 0.09, 0.03, "Bark", 6)
for p, r, mat in (((0, 0, 3.9), 1.25, "Leaf"), ((1.0, 0.2, 3.45), 0.9, "LeafDark"), ((-0.95, -0.35, 3.4), 0.95, "Leaf"),
                  ((0.1, 0.95, 3.6), 0.85, "LeafDark"), ((-0.15, -0.85, 3.8), 0.85, "LeafLight"), ((0.2, 0.1, 4.75), 0.85, "LeafLight")):
    m.blob(p, r, mat, 0.14)
    leaves(m, p, r, int(r*42), 0.14)
cyl_col(m, 0.2, 0, 2.4)

m = Mod("SM_Plaza_Bush")
for p, r, mat in (((0, 0, 0.3), 0.42, "Leaf"), ((0.34, 0.08, 0.24), 0.3, "LeafDark"), ((-0.32, -0.1, 0.22), 0.28, "LeafLight")):
    m.blob(p, r, mat, 0.15)
    leaves(m, p, r, 22, 0.07)

m = Mod("SM_Plaza_Hedge")
for i in range(4):
    x = -0.75 + i*0.5
    m.blob((x, random.uniform(-0.04, 0.04), 0.34), 0.4, "LeafDark" if i % 2 else "Leaf", 0.16)
    leaves(m, (x, 0, 0.36), 0.4, 14, 0.07)
m.col.append([(x, y, z) for x in (-1.0, 1.0) for y in (-0.36, 0.36) for z in (0, 0.65)])

m = Mod("SM_Plaza_Flowers")
m.prism([(1.05*math.cos(TAU*i/14), 0.65*math.sin(TAU*i/14)) for i in range(14)], 0, 0.05, "Soil")
for i in range(46):
    a, r = random.uniform(0, TAU), math.sqrt(random.random())*0.9
    x, y, h = r*math.cos(a), 0.55*r*math.sin(a), random.uniform(0.14, 0.3)
    m.tube((x, y, 0.04), (x, y, h), 0.007, 0.007, "LeafDark", 3, caps="")
    bloom = random.choice(("Pink", "Pink", "Yellow", "Violet"))
    m.tube((x, y, h), (x, y, h+0.04), 0.012, 0.05, bloom, 5, caps="b")
for i in range(10):
    a = TAU*i/10
    m.blob((0.82*math.cos(a), 0.46*math.sin(a), 0.1), 0.13, "Leaf", 0.3, 1)

# ---------------- pergola y cenador ----------------
m = Mod("SM_Plaza_Pergola")
for x in (-1.8, 1.8):
    for y in (-1.3, 1.3):
        m.box(x-0.1, x+0.1, y-0.1, y+0.1, 0, 0.1, "Stone")
        m.box(x-0.07, x+0.07, y-0.07, y+0.07, 0.1, 2.5, "Wood")
        m.col.append([(x+i, y+j, z) for i in (-0.08, 0.08) for j in (-0.08, 0.08) for z in (0, 2.5)])
for y in (-1.3, 1.3):
    m.box(-2.15, 2.15, y-0.05, y+0.05, 2.5, 2.66, "Wood")
for i in range(11):
    x = -1.9 + i*0.38
    m.box(x-0.035, x+0.035, -1.65, 1.65, 2.66, 2.78, "Wood")
for i in range(16):
    x = random.choice((-1.8, -1.3, 1.3, 1.8, -0.4, 0.6))
    y = random.choice((-1.3, 1.3, -0.9, 0.9))
    p = (x + random.uniform(-0.2, 0.2), y, 2.76)
    r = random.uniform(0.14, 0.26)
    m.blob(p, r, "LeafDark", 0.25, 1)
    leaves(m, p, r, 12, 0.08)
for x, y in ((-1.8, 1.3), (1.8, 1.3)):
    for i in range(9):
        p = (x + random.uniform(-0.08, 0.08), y + 0.08, 0.35 + i*0.26)
        leaves(m, p, 0.1, 9, 0.07)

m = Mod("SM_Plaza_Gazebo")
revolve(m, [(2.2, 0), (2.2, 0.16), (0.001, 0.16)], "Wood", 8)
for i in range(8):
    a = TAU*i/8
    x, y = pol(1.95, a)
    m.tube((x, y, 0.16), (x, y, 2.6), 0.075, 0.075, "Wood", 6)
    cyl_col(m, 0.09, 0, 2.6, (x, y))
    b = TAU*(i+1)/8
    for z in (0.95, 2.45):
        m.tube(pol(1.95, a, z), pol(1.95, b, z), 0.045, 0.045, "Wood", 4)
    if i != 5:
        for k in range(1, 5):
            p = Vector(pol(1.95, a, 0.16)).lerp(Vector(pol(1.95, b, 0.16)), k/5)
            m.tube(p, p + Vector((0, 0, 0.79)), 0.025, 0.025, "Wood", 4, caps="")
    m.face([pol(2.45, a, 2.6), pol(2.45, b, 2.6), (0, 0, 3.75)], "Roof", (math.cos((a+b)/2), math.sin((a+b)/2), 1))
    m.face([pol(2.45, a, 2.6), pol(2.45, b, 2.6), (0, 0, 2.62)], "Wood", (0, 0, -1))
    m.tube(pol(2.47, a, 2.6), (0, 0, 3.77), 0.04, 0.03, "Wood", 4, caps="")
m.tube((0, 0, 3.7), (0, 0, 4.1), 0.06, 0.008, "Iron", 8)
cyl_col(m, 2.2, 0, 0.16, seg=8)

# ---------------- montaje ----------------
LAYOUT = []
def put(name, x, y, rot=0, z=TOP, scale=1.0):
    LAYOUT.append((name, round(x, 3), round(y, 3), z, rot % 360, scale))

put("SM_Plaza_Base", 0, 0, z=0)
put("SM_Plaza_Fountain", 0, 0, z=TOP + 0.004)
F = 10.65
for y in (-F, F):
    for x in (-6.25, 6.25):
        put("SM_Plaza_Fence", x, y)
for x in (-F, F):
    for y in (-6.25, 6.25):
        put("SM_Plaza_Fence", x, y, 90)
put("SM_Plaza_FenceShort", F, 0, 90)
for x in (-F, F):
    for y in (-F, F):
        put("SM_Plaza_Pillar", x, y)
for s in (-1.85, 1.85):
    put("SM_Plaza_PillarLamp", s, -F)
    put("SM_Plaza_PillarLamp", s, F)
    put("SM_Plaza_PillarLamp", -F, s)
    put("SM_Plaza_Pillar", F, s)
for a, r in ((118, 6.7), (152, 6.7), (208, 6.7), (242, 6.7), (302, 6.7), (14, 7.0), (45, 7.3), (76, 7.0)):
    x, y = pol(r, math.radians(a))
    if a in (14, 76):
        continue
    put("SM_Plaza_Bench", x, y, a - 90, TOP + (0.004 if a != 45 else 0.004))
put("SM_Plaza_Pergola", *pol(6.9, math.radians(45)), 135)
x, y = pol(7.4, math.radians(332))
put("SM_Plaza_BikeRack", x, y, 332 - 90)
for x, y, r in ((2.15, 7.2, 0), (-2.15, -7.2, 0), (7.4, -2.15, 0), (-7.4, 2.15, 0)):
    put("SM_Plaza_Trash", x, y, r)
put("SM_Plaza_DrinkingFountain", 9.75, 0, -90, TOP + 0.008)
for x, y, r in ((-8.8, -8.8, 0), (8.8, -8.8, 130), (8.8, 8.8, 250), (-8.8, 8.8, 70)):
    put("SM_Plaza_Tree", x, y, r)
for x, y, r in ((-4.4, 9.0, 40), (4.4, 9.0, 200)):
    put("SM_Plaza_Tree", x, y, r, scale=0.7)
for y in (-9.95, 9.95):
    for x in (-7.2, -5.2, -3.2, 3.2, 5.2, 7.2):
        put("SM_Plaza_Hedge", x, y)
for x in (-9.95, 9.95):
    for y in (-6.6, -4.6, -2.6, 2.6, 4.6, 6.6):
        put("SM_Plaza_Hedge", x, y, 90)
for x, y, r in ((-8.6, -5.0, 90), (-5.4, -8.5, 20), (4.2, -8.8, 0), (-8.7, 4.6, 90), (8.7, 4.6, 90)):
    put("SM_Plaza_Flowers", x, y, r)
for x, y, s in ((-9.1, -3.0, 1.0), (-3.0, -8.9, 0.9), (-7.6, -6.9, 1.2), (2.7, -9.2, 1.0), (6.6, -8.0, 0.9), (9.0, -4.2, 1.1),
                (9.1, 2.9, 1.0), (-9.0, 7.0, 1.0), (-6.7, 8.2, 1.2), (2.7, 9.2, 0.9)):
    put("SM_Plaza_Bush", x, y, int(x*37) % 360, scale=s)

parts = {mod.name: mod for mod in Mod.all}
full = Mod("SM_Plaza_Completa")
for name, x, y, z, rot, scale in LAYOUT:
    src = parts[name]
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    def tr(p):
        return Vector((x + scale*(p[0]*c - p[1]*s), y + scale*(p[0]*s + p[1]*c), z + scale*p[2]))
    base = len(full.v)
    full.v += [tr(p) for p in src.v]
    full.f += [[i + base for i in f] for f in src.f]
    full.m += src.m
    full.uv += src.uv
    full.col += [[tr(p) for p in pts] for pts in src.col]

# ---------------- exportar ----------------
built = {mod.name: (mod.build(), mod) for mod in Mod.all}
report = []
for name, ((ob, cols), mod) in built.items():
    report.append((name, sum(len(p.vertices) - 2 for p in ob.data.polygons), len(cols)))
    bpy.ops.object.select_all(action="DESELECT")
    for o in [ob] + cols:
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
    fh.write("nombre;r;g;b;metalico;rugosidad;emision;textura;opacidad\n")
    for name, (hexa, metal, rough, emit, tex, _, alpha) in MATERIALS.items():
        fh.write("M_Plaza_%s;%.4f;%.4f;%.4f;%s;%s;%s;%s;%s\n" % (name, *lin(hexa), metal, rough, emit, tex, alpha))
with open(os.path.join(ROOT, "montaje.txt"), "w", encoding="utf-8") as fh:
    fh.write("pieza;x_m;y_m;z_m;giro;escala\n")
    for r in LAYOUT:
        fh.write("%s;%s;%s;%.3f;%d;%s\n" % r)
for r in report:
    print("PIEZA", *r)

# ---------------- renders ----------------
for (ob, cols), _ in built.values():
    ob.hide_render = True
    for c in cols:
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
sun.data.energy = 2.4; sun.rotation_euler = (math.radians(45), 0, math.radians(35))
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

with bpy.data.libraries.load(os.path.join(ROOT, "..", "Carretera", "Carretera.blend")) as (src, dst):
    dst.meshes = [n for n in ("SM_Road_Straight", "SM_Road_Curve") if n in src.meshes]
road = {m_.name: m_ for m_ in dst.meshes}
instance(built["SM_Plaza_Completa"][0][0].data, (0, 0, 0))
for i in (-16.5, -5.5, 5.5, 16.5):
    for j in (-16.5, -5.5, 5.5, 16.5):
        if abs(i) < 11 and abs(j) < 11:
            continue
        if abs(i) > 11 and abs(j) > 11:
            rot = {(-1, -1): 180, (1, -1): 270, (1, 1): 0, (-1, 1): 90}[(1 if i > 0 else -1, 1 if j > 0 else -1)]
            instance(road["SM_Road_Curve"], (i, j, 0), rot)
        else:
            instance(road["SM_Road_Straight"], (i, j, 0), 0 if abs(j) > 11 else 90)

shot("01_planta", (0, 0, 90), (0, 0, 0), ortho=45, res=(1400, 1400))
shot("02_perspectiva", (24, -30, 22), (0, -0.5, 0), lens=48)
shot("03_desde_la_calle", (0, -19.5, 2.4), (0, 0, 1.7), lens=30)
shot("04_fuente", (5.6, -6.4, 3.0), (0, 0, 1.6), lens=45, res=(1400, 1200))
shot("05_interior", (-5.5, -3.0, 1.75), (5.0, 3.5, 1.2), lens=24)
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(ROOT, "Plaza.blend"))
print("FIN")
