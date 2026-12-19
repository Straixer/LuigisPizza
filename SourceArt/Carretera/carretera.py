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
    "Asphalt": ("FFFFFF", 0.0, 0.9, 0, "T_Road_Asphalt", 5.5),
    "Paving": ("FFFFFF", 0.0, 0.85, 0, "T_Road_Paving", 2.0),
    "Curb": ("FFFFFF", 0.0, 0.8, 0, "T_Road_Curb", 1.1),
    "Grass": ("FFFFFF", 0.0, 0.95, 0, "T_Road_Grass", 2.2),
    "Tactile": ("FFFFFF", 0.0, 0.7, 0, "T_Road_Tactile", 0.5),
    "White": ("E4E4DE", 0.0, 0.7, 0, "", 1),
    "Concrete": ("8E8B84", 0.0, 0.9, 0, "", 1),
    "Soil": ("5C4430", 0.0, 1.0, 0, "", 1),
    "Iron": ("3A3D40", 0.8, 0.45, 0, "", 1),
    "Hole": ("0C0C0C", 0.0, 1.0, 0, "", 1),
    "Wood": ("8A5A30", 0.0, 0.65, 0, "", 1),
    "Bark": ("6A4A30", 0.0, 0.95, 0, "", 1),
    "Leaf": ("6E9440", 0.0, 0.85, 0, "", 1),
    "LeafDark": ("527A32", 0.0, 0.85, 0, "", 1),
    "Lamp": ("FFE2A0", 0.0, 0.3, 2.0, "", 1),
}

def lin(h):
    c = [int(h[i:i+2], 16)/255 for i in (0, 2, 4)]
    return [v/12.92 if v <= 0.04045 else ((v+0.055)/1.055)**2.4 for v in c]

MATS = {}
for name, (hexa, metal, rough, emit, tex, _) in MATERIALS.items():
    m = bpy.data.materials.new("M_Road_" + name)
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
    mod.face([(-HALF, -HALF, 0), (HALF, -HALF, 0), (HALF, HALF, 0), (-HALF, HALF, 0)], "Asphalt", (0, 0, 1))
    for p, q, n in (((-HALF, -HALF), (HALF, -HALF), (0, -1, 0)), ((HALF, -HALF), (HALF, HALF), (1, 0, 0)),
                    ((HALF, HALF), (-HALF, HALF), (0, 1, 0)), ((-HALF, HALF), (-HALF, -HALF), (-1, 0, 0))):
        mod.face([(*p, BASE), (*q, BASE), (*q, 0), (*p, 0)], "Concrete", n)
    mod.col.append([(x, y, z) for x in (-HALF, HALF) for y in (-HALF, HALF) for z in (BASE, 0)])

def sidewalk(mod, line, n, sign, curve=False, pave=True):
    d = lambda v: sign*v
    sweep(mod, line, n, d(ROAD), d(ROAD+CURB), 0, H, "Curb", col=True)
    if pave:
        sweep(mod, line, n, d(ROAD+CURB), d(HALF), 0, H - 0.004, "Paving", "Concrete", col=True)

def dashes(mod, line, n_total=4, length=1.5, arc=False, skip=()):
    total = (math.pi/2*HALF) if arc else 2*HALF
    for i in range(n_total):
        if i in skip:
            continue
        c = (i+0.5)/n_total
        h = length/2/total
        flat(mod, line, 3 if arc else 1, -0.06, 0.06, 0.006, "White", c-h, c+h)

def edge_lines(mod, line, n, sides=(-1, 1), s0=0.0, s1=1.0):
    for s in sides:
        flat(mod, line, n, s*3.2, s*3.08, 0.006, "White", s0, s1)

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
    mod.box(x-0.45, x+0.45, y0, y1, H-0.004, H+0.012, "Concrete")
    mod.box(x-0.38, x+0.38, *sorted((sign*3.57, sign*3.83)), H+0.012, H+0.018, "Iron")
    face = sign*3.495
    mod.face([(x-0.35, face, 0.02), (x+0.35, face, 0.02), (x+0.35, face, 0.10), (x-0.35, face, 0.10)], "Hole", (0, -sign, 0))

# ---------------- recta ----------------
def straight(name):
    m = Mod(name)
    road_base(m)
    edge_lines(m, straight_line, 1)
    dashes(m, straight_line)
    return m

m = straight("SM_Road_Straight")
for s in (1, -1):
    sidewalk(m, straight_line, 1, s)
inlet(m, 2.2, 1); drain(m, 2.2, 1); drain(m, -2.6, -1)

# ---------------- recta con jardineras ----------------
m = straight("SM_Road_Green")
sidewalk(m, straight_line, 1, 1)
sidewalk(m, straight_line, 1, -1, pave=False)
drain(m, -1.9, 1); drain(m, 0.0, -1)
beds = [(-4.9, -0.7), (0.7, 4.9)]
def paving(mod, x0, x1, d0, d1, sign):
    mod.box(x0, x1, *sorted((sign*d0, sign*d1)), 0, H-0.004, "Paving", col=True)
cur = -HALF
for x0, x1 in beds:
    paving(m, cur, x0, ROAD+CURB, HALF, -1)
    paving(m, x0, x1, ROAD+CURB, 3.95, -1)
    paving(m, x0, x1, 5.3, HALF, -1)
    for a, b, c, d in ((x0, x1, 3.95, 4.05), (x0, x1, 5.2, 5.3), (x0, x0+0.1, 4.05, 5.2), (x1-0.1, x1, 4.05, 5.2)):
        m.box(a, b, -d, -c, 0, H+0.03, "Curb", col=True)
    m.box(x0+0.1, x1-0.1, -5.2, -4.05, 0, H-0.02, "Grass", col=True)
    for i in range(70):
        x, y = random.uniform(x0+0.2, x1-0.2), random.uniform(-5.1, -4.15)
        a = random.uniform(0, math.pi)
        dx, dy = 0.05*math.cos(a), 0.05*math.sin(a)
        tip = (x + random.uniform(-0.03, 0.03), y, H + random.uniform(0.04, 0.1))
        m.face([(x-dx, y-dy, H-0.02), (x+dx, y+dy, H-0.02), tip], "LeafDark")
        m.face([(x+dx, y+dy, H-0.02), (x-dx, y-dy, H-0.02), tip], "LeafDark")
    cur = x1
paving(m, cur, HALF, ROAD+CURB, HALF, -1)

# ---------------- paso de peatones ----------------
def ramp_z(x, d):
    t = max((d - ROAD)/1.4, (abs(x) - 1.2)/0.8)
    return 0.015 + (H - 0.015)*min(1.0, max(0.0, t))

def ramp_sidewalk(mod, sign):
    for x0, x1 in ((-HALF, -2.0), (2.0, HALF)):
        mod.box(x0, x1, *sorted((sign*ROAD, sign*(ROAD+CURB))), 0, H, "Curb", col=True)
        mod.box(x0, x1, *sorted((sign*(ROAD+CURB), sign*HALF)), 0, H-0.004, "Paving", col=True)
    xs = [-2.0, -1.2, 1.2, 2.0]
    ds = [ROAD, ROAD+CURB, 4.9, HALF]
    for j in range(3):
        for i in range(3):
            mat = "Curb" if j == 0 else "Paving"
            quad = [(xs[i], ds[j]), (xs[i+1], ds[j]), (xs[i+1], ds[j+1]), (xs[i], ds[j+1])]
            for tri in ((0, 1, 2), (0, 2, 3)):
                mod.face([(quad[k][0], sign*quad[k][1], ramp_z(*quad[k])) for k in tri], mat, (0, 0, 1))
            mod.col.append([(x, sign*d, z) for x, d in quad for z in (0.0, ramp_z(x, d))])
        for x in (-2.0, 2.0):
            a, b = ds[j], ds[j+1]
            mod.face([(x, sign*a, 0), (x, sign*b, 0), (x, sign*b, ramp_z(x, b)), (x, sign*a, ramp_z(x, a))], "Concrete", (-x, 0, 0))
    for i in range(3):
        a, b = xs[i], xs[i+1]
        mod.face([(a, sign*ROAD, 0), (b, sign*ROAD, 0), (b, sign*ROAD, ramp_z(b, ROAD)), (a, sign*ROAD, ramp_z(a, ROAD))], "Curb", (0, -sign, 0))
        mod.face([(a, sign*HALF, 0), (b, sign*HALF, 0), (b, sign*HALF, ramp_z(b, HALF)), (a, sign*HALF, ramp_z(a, HALF))], "Concrete", (0, sign, 0))
    for x0, x1, d0, d1 in ((-1.2, 1.2, 3.75, 4.35), (-0.3, 0.3, 4.35, 4.9), (-0.3, 0.3, 4.9, 5.5)):
        mod.face([(x, sign*d, ramp_z(x, d) + 0.006) for x, d in ((x0, d0), (x1, d0), (x1, d1), (x0, d1))], "Tactile", (0, 0, 1))

def zebra_x(mod, xc, width=2.4):
    y = -2.85
    while y < 2.9:
        mod.face([(xc-width/2, y, 0.006), (xc+width/2, y, 0.006), (xc+width/2, y+0.45, 0.006), (xc-width/2, y+0.45, 0.006)], "White", (0, 0, 1))
        y += 0.9

m = Mod("SM_Road_Crosswalk")
road_base(m)
for s0, s1 in ((0.0, 0.34), (0.66, 1.0)):
    edge_lines(m, straight_line, 1, s0=s0, s1=s1)
dashes(m, straight_line, skip=(1, 2))
zebra_x(m, 0.0)
for x in (-1.9, 1.9):
    m.face([(x-0.15, -3.2, 0.006), (x+0.15, -3.2, 0.006), (x+0.15, 3.2, 0.006), (x-0.15, 3.2, 0.006)], "White", (0, 0, 1))
for s in (1, -1):
    ramp_sidewalk(m, s)

# ---------------- curva ----------------
m = Mod("SM_Road_Curve")
road_base(m)
N = 16
sweep(m, arc_line, N, ROAD, ROAD+CURB, 0, H, "Curb", col=True)
sweep(m, arc_line, N, ROAD+CURB, HALF, 0, H-0.004, "Paving", "Concrete", col=True)
sweep(m, arc_line, 8, -ROAD-CURB, -ROAD, 0, H, "Curb", col=True)
sweep(m, arc_line, 8, -HALF, -ROAD-CURB, 0, H-0.004, "Paving", "Concrete", col=True)
for i in range(N):
    m.prism([arc_line(i/N, HALF), arc_line((i+1)/N, HALF), (HALF, HALF)], 0, H-0.004, "Paving", "Concrete", col=True)
edge_lines(m, arc_line, N)
dashes(m, arc_line, n_total=3, arc=True)

# ---------------- cruces ----------------
def turn(p, k):
    x, y = p
    for _ in range(k % 4):
        x, y = -y, x
    return (x, y)

def corner(mod, k):
    R = 1.5
    c = ROAD + R
    arc = [(c + R*math.cos(math.radians(a)), c + R*math.sin(math.radians(a))) for a in range(270, 179, -15)]
    inner = [(c + (R-CURB)*math.cos(math.radians(a)), c + (R-CURB)*math.sin(math.radians(a))) for a in range(270, 179, -15)]
    outer_curb = [(HALF, ROAD)] + arc + [(ROAD, HALF)]
    inner_curb = [(HALF, ROAD+CURB)] + inner + [(ROAD+CURB, HALF)]
    for i in range(len(outer_curb) - 1):
        quad = [outer_curb[i], outer_curb[i+1], inner_curb[i+1], inner_curb[i]]
        mod.prism([turn(p, k) for p in quad], 0, H, "Curb", col=True)
        tri = [inner_curb[i], inner_curb[i+1], (HALF, HALF)]
        mod.prism([turn(p, k) for p in tri], 0, H-0.004, "Paving", "Concrete", col=True)

def arm(mod, k, zebra=True):
    def quad(x0, x1, y0, y1, mat="White"):
        mod.face([(*turn(p, k), 0.006) for p in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))], mat, (0, 0, 1))
    if zebra:
        y = -2.85
        while y < 2.9:
            quad(3.75, 5.15, y, y+0.45)
            y += 0.9
        quad(5.32, 5.5, -3.2, 0.0)

def side(mod, k):
    for a, b, mat in ((ROAD, ROAD+CURB, "Curb"), (ROAD+CURB, HALF, "Paving")):
        mod.prism([turn(p, k) for p in ((-HALF, a), (HALF, a), (HALF, b), (-HALF, b))], 0, H if mat == "Curb" else H-0.004, mat, "Concrete" if mat == "Paving" else None, True)

m = Mod("SM_Road_Cross")
road_base(m)
for k in range(4):
    corner(m, k)
    arm(m, k)

m = Mod("SM_Road_T")
road_base(m)
side(m, 0)
for k in (2, 3):
    corner(m, k)
for k in (0, 2, 3):
    arm(m, k)
m.face([(-3.5, 3.08, 0.006), (3.5, 3.08, 0.006), (3.5, 3.2, 0.006), (-3.5, 3.2, 0.006)], "White", (0, 0, 1))

m = Mod("SM_Road_End")
road_base(m)
for a, b, mat in ((ROAD, ROAD+CURB, "Curb"), (ROAD+CURB, HALF, "Paving")):
    z = H if mat == "Curb" else H-0.004
    for s in (1, -1):
        m.box(-HALF, ROAD, *sorted((s*a, s*b)), 0, z, mat, col=True)
m.box(ROAD, ROAD+CURB, -ROAD-CURB, ROAD+CURB, 0, H, "Curb", col=True)
m.box(ROAD+CURB, HALF, -ROAD-CURB, ROAD+CURB, 0, H-0.004, "Paving", col=True)
for s in (1, -1):
    m.box(ROAD, ROAD+CURB, *sorted((s*(ROAD+CURB), s*HALF)), 0, H-0.004, "Paving", col=True)
    m.box(ROAD+CURB, HALF, *sorted((s*(ROAD+CURB), s*HALF)), 0, H-0.004, "Paving", col=True)
for s in (1, -1):
    m.face([(-HALF, s*3.2, 0.006), (3.2, s*3.2, 0.006), (3.2, s*3.08, 0.006), (-HALF, s*3.08, 0.006)], "White", (0, 0, 1))
m.face([(3.08, -3.08, 0.006), (3.2, -3.08, 0.006), (3.2, 3.08, 0.006), (3.08, 3.08, 0.006)], "White", (0, 0, 1))
dashes(m, straight_line, skip=(3,))

# ---------------- mobiliario ----------------
m = Mod("SM_Road_Lamp")
m.tube((0, 0, 0), (0, 0, 0.12), 0.19, 0.19, "Iron", 12)
m.tube((0, 0, 0.12), (0, 0, 0.55), 0.14, 0.09, "Iron", 12)
m.tube((0, 0, 0.55), (0, 0, 3.35), 0.065, 0.045, "Iron", 10)
m.tube((0, 0, 3.35), (0, 0, 3.45), 0.1, 0.1, "Iron", 10)
m.tube((0, 0, 3.45), (0, 0, 3.85), 0.11, 0.19, "Lamp", 8, caps="")
for i in range(8):
    a = 2*math.pi*i/8
    m.tube((0.11*math.cos(a), 0.11*math.sin(a), 3.45), (0.19*math.cos(a), 0.19*math.sin(a), 3.85), 0.012, 0.012, "Iron", 4, caps="")
m.tube((0, 0, 3.85), (0, 0, 4.05), 0.25, 0.07, "Iron", 12)
m.tube((0, 0, 4.05), (0, 0, 4.18), 0.035, 0.008, "Iron", 8)
m.col.append([(x, y, z) for x in (-0.14, 0.14) for y in (-0.14, 0.14) for z in (0, 3.5)])

m = Mod("SM_Road_Bench")
for x in (-0.85, 0.85):
    for y in (-0.22, 0.2):
        m.box(x-0.035, x+0.035, y-0.03, y+0.03, 0, 0.44, "Iron")
    m.box(x-0.035, x+0.035, 0.2, 0.27, 0.44, 0.92, "Iron")
    m.box(x-0.04, x+0.04, -0.26, 0.24, 0.6, 0.64, "Iron")
for i in range(4):
    y = -0.25 + i*0.125
    m.box(-0.95, 0.95, y, y+0.1, 0.44, 0.48, "Wood")
for z in (0.56, 0.69, 0.82):
    m.box(-0.95, 0.95, 0.165, 0.2, z, z+0.1, "Wood")
m.col.append([(x, y, z) for x in (-0.95, 0.95) for y in (-0.27, 0.27) for z in (0, 0.48)])

m = Mod("SM_Road_Tree")
m.box(-0.55, 0.55, -0.55, 0.55, 0, 0.012, "Soil")
for i in range(9):
    u = -0.48 + i*0.12
    for a, b, c, d in ((u-0.02, u+0.02, -0.55, -0.25), (u-0.02, u+0.02, 0.25, 0.55)):
        m.box(a, b, c, d, 0.012, 0.022, "Iron")
for s in (-1, 1):
    m.box(*sorted((s*0.55, s*0.62)), -0.62, 0.62, 0, 0.03, "Iron")
    m.box(-0.55, 0.55, *sorted((s*0.55, s*0.62)), 0, 0.03, "Iron")
m.tube((0, 0, 0), (0.02, 0, 1.7), 0.11, 0.075, "Bark", 9)
for end in ((0.45, 0.1, 2.5), (-0.4, -0.2, 2.45), (0.0, 0.35, 2.75)):
    m.tube((0.02, 0, 1.55), end, 0.055, 0.02, "Bark", 6)
for p, r, mat in (((0, 0, 2.95), 0.85, "Leaf"), ((0.55, 0.1, 2.55), 0.55, "LeafDark"), ((-0.5, -0.2, 2.6), 0.6, "Leaf"),
                  ((0.0, 0.45, 2.7), 0.55, "LeafDark"), ((0.1, -0.35, 3.35), 0.55, "Leaf")):
    m.blob(p, r, mat)
m.col.append([(x, y, z) for x in (-0.11, 0.11) for y in (-0.11, 0.11) for z in (0, 2.0)])

m = Mod("SM_Road_Bush")
for p, r, mat in (((0, 0, 0.22), 0.3, "Leaf"), ((0.24, 0.05, 0.18), 0.22, "LeafDark"), ((-0.22, -0.06, 0.16), 0.2, "Leaf")):
    m.blob(p, r, mat, 0.15)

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
    fh.write("nombre;r;g;b;metalico;rugosidad;emision;textura\n")
    for name, (hexa, metal, rough, emit, tex, _) in MATERIALS.items():
        fh.write("M_Road_%s;%.4f;%.4f;%.4f;%s;%s;%s;%s\n" % (name, *lin(hexa), metal, rough, emit, tex))
for r in report:
    print("PIEZA", *r)

# ---------------- mapa de ejemplo ----------------
# casilla x, casilla y, pieza, giro en grados
MAP = [(0, 0, "Curve", 180), (1, 0, "Straight", 0), (2, 0, "T", 180), (3, 0, "Green", 0), (4, 0, "Curve", 270),
       (-1, 1, "End", 180), (0, 1, "Cross", 0), (1, 1, "Crosswalk", 0), (2, 1, "Cross", 0), (3, 1, "Straight", 0), (4, 1, "T", 270),
       (0, 2, "Curve", 90), (1, 2, "Green", 0), (2, 2, "T", 0), (3, 2, "Straight", 0), (4, 2, "Curve", 0)]
OPEN = {"Straight": (0, 180), "Green": (0, 180), "Crosswalk": (0, 180), "Curve": (180, 270),
        "T": (0, 180, 270), "Cross": (0, 90, 180, 270), "End": (180,)}
cells = {(x, y): {(a + r) % 360 for a in OPEN[n]} for x, y, n, r in MAP}
step = {0: (1, 0), 90: (0, 1), 180: (-1, 0), 270: (0, -1)}
for (x, y), sides in cells.items():
    for a in sides:
        other = cells.get((x + step[a][0], y + step[a][1]))
        assert other and (a + 180) % 360 in other, ("no encaja", x, y, a)
print("MAPA encaja")

PROPS = []
def put(name, x, y, rot):
    PROPS.append((name, round(x, 3), round(y, 3), rot % 360))
for x, y, name, rot in MAP:
    if name not in ("Straight", "Green"):
        continue
    def local(prop, lx, ly, r, z=0):
        put(prop, x*11 + lx, y*11 + ly, r)
    local("Lamp", 0.0, 3.95, 0)
    local("Lamp", -5.0, -3.95, 0)
    local("Tree", -3.2, 4.55, 0)
    local("Tree", 3.6, 4.55, 0)
    if name == "Straight":
        local("Bench", 1.4, 5.05, 0)
    else:
        local("Bush", -4.3, -4.62, 0)
        local("Bush", 4.3, -4.62, 0)
with open(os.path.join(ROOT, "mapa_ejemplo.txt"), "w", encoding="utf-8") as fh:
    fh.write("pieza;x_m;y_m;z_m;giro\n")
    for x, y, name, rot in MAP:
        fh.write("SM_Road_%s;%d;%d;0;%d\n" % (name, x*11, y*11, rot))
    for name, x, y, rot in PROPS:
        fh.write("SM_Road_%s;%s;%s;%s;%d\n" % (name, x, y, H, rot))

# ---------------- renders ----------------
for (ob, cols), _ in built.values():
    ob.hide_render = True
    for c in cols:
        c.hide_set(True)

def instance(name, loc, rot):
    o = bpy.data.objects.new("i", built[name][0][0].data)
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
    cam.rotation_euler = (V(target) - V(loc)).to_track_quat("-Z", "Y").to_euler()
    cam.data.type = "ORTHO" if ortho else "PERSP"
    if ortho:
        cam.data.ortho_scale = ortho
    cam.data.lens = lens
    scene.render.resolution_x, scene.render.resolution_y = res
    scene.render.filepath = os.path.join(REN, name + ".png")
    bpy.ops.render.render(write_still=True)

placed = []
for i, name in enumerate(("Straight", "Green", "Crosswalk", "Curve", "T", "Cross", "End")):
    placed.append(instance("SM_Road_" + name, ((i % 4)*13.5, -(i//4)*13.5, 0), 0))
for i, name in enumerate(("Lamp", "Tree", "Bench", "Bush")):
    placed.append(instance("SM_Road_" + name, (37.0 + i*2.2, -13.5, 0), 0))
shot("01_piezas", (20.25, -6.7, 80), (20.25, -6.7, 0), ortho=56)
for o in placed:
    bpy.data.objects.remove(o)

for x, y, name, rot in MAP:
    instance("SM_Road_" + name, (x*11, y*11, 0), rot)
for name, x, y, rot in PROPS:
    instance("SM_Road_" + name, (x, y, H), rot)
shot("02_mapa_planta", (22, 11, 120), (22, 11, 0), ortho=82)
shot("03_mapa_perspectiva", (60, -38, 34), (22, 12, 0), lens=45)
shot("04_nivel_calle", (2.5, -1.8, 1.7), (20, 1.0, 1.0), lens=28)
shot("05_cruce", (30, -13, 9), (44, 11, 0), lens=45)

bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(ROOT, "Carretera.blend"))
print("FIN")
