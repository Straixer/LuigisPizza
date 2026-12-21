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
    "Asphalt": ("FFFFFF", 0.0, 0.9, 0, "T_Park_Asphalt", 5.5),
    "Paving": ("FFFFFF", 0.0, 0.85, 0, "T_Park_Paving", 2.0),
    "Curb": ("FFFFFF", 0.0, 0.8, 0, "T_Park_Curb", 1.1),
    "Brick": ("FFFFFF", 0.0, 0.85, 0, "T_Park_Brick", 1.2),
    "Wood": ("FFFFFF", 0.0, 0.6, 0, "T_Park_Wood", 1.2),
    "Grass": ("FFFFFF", 0.0, 0.95, 0, "T_Park_Grass", 2.4),
    "Arch": ("FFFFFF", 0.0, 0.6, 0.12, "T_Park_Arch", 1),
    "Logo": ("FFFFFF", 0.0, 0.6, 0.12, "T_Park_Logo", 1),
    "Sign": ("FFFFFF", 0.0, 0.6, 0, "T_Park_Sign", 1),
    "Board": ("FFFFFF", 0.0, 0.6, 0, "T_Park_Board", 1),
    "White": ("E8E8E2", 0.0, 0.7, 0, "", 1),
    "Yellow": ("E2B02C", 0.0, 0.6, 0, "", 1),
    "Blue": ("2C5C9C", 0.0, 0.6, 0, "", 1),
    "Stone": ("C8BC9C", 0.0, 0.8, 0, "", 1),
    "Iron": ("26282A", 0.8, 0.45, 0, "", 1),
    "DarkGreen": ("2F5A40", 0.3, 0.55, 0, "", 1),
    "Black": ("141416", 0.1, 0.7, 0, "", 1),
    "Soil": ("5C4430", 0.0, 1.0, 0, "", 1),
    "Bark": ("6A4A30", 0.0, 0.95, 0, "", 1),
    "Leaf": ("6E9440", 0.0, 0.85, 0, "", 1),
    "LeafDark": ("4C762E", 0.0, 0.85, 0, "", 1),
    "Lamp": ("FFE2A0", 0.0, 0.3, 2.0, "", 1),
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
    return name if name.startswith("M_Road_") else "M_Park_" + name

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
        if emit:
            m.node_tree.links.new(node.outputs["Color"], bsdf.inputs["Emission Color"])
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

def vado(name, XC, HW, FL):
    m = Mod(name)
    road_base(m)
    edge_lines(m, straight_line, 1)
    dashes(m, straight_line)
    sidewalk(m, straight_line, 1, -1)

    def low(x, d):
        t = max((d - ROAD)/1.4, (abs(x - XC) - HW)/0.6)
        return 0.015 + (H - 0.015)*min(1.0, max(0.0, t))

    for x0, x1 in ((-HALF, XC - HW - FL), (XC + HW + FL, HALF)):
        m.box(x0, x1, ROAD, ROAD+CURB, 0, H, "M_Road_Curb", col=True)
        m.box(x0, x1, ROAD+CURB, HALF, 0, H-0.004, "M_Road_Paving", col=True)
    xs = [XC - HW - FL, XC - HW, XC + HW, XC + HW + FL]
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

vado("SM_Road_VadoAncho", 0.0, 3.0, 0.6)
vado("SM_Road_VadoLateral", -3.5, 1.4, 0.5)

random.seed(31)
G = 0.15
PX, PY = 16.5, 11.0
TAU = 2*math.pi

def flat(mod, pts, mat, z=0.004, uv=None):
    mod.face([(x, y, G+z) for x, y in pts], mat, (0, 0, 1), uv)

def rect(mod, x0, x1, y0, y1, mat, z=0.006):
    flat(mod, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], mat, z)

def line(mod, a, b, w=0.1, mat="White", z=0.008):
    a, b = Vector((*a, 0)), Vector((*b, 0))
    d = (b - a).normalized()
    s = Vector((-d.y, d.x, 0))*w/2
    flat(mod, [((a+s).x, (a+s).y), ((a-s).x, (a-s).y), ((b-s).x, (b-s).y), ((b+s).x, (b+s).y)], mat, z)

def paint(mod, body, c, size, mat="White", rot=0.0, z=0.009):
    cu = bpy.data.curves.new("t", "FONT")
    cu.body = body
    cu.size = size
    cu.align_x = cu.align_y = "CENTER"
    cu.resolution_u = 3
    cu.font = bpy.data.fonts.load("C:/Windows/Fonts/arialbd.ttf", check_existing=True)
    ob = bpy.data.objects.new("t", cu)
    scene.collection.objects.link(ob)
    me = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    r = math.radians(rot)
    for f in me.polygons:
        pts = []
        for i in f.vertices:
            v = me.vertices[i].co
            pts.append((c[0] + v.x*math.cos(r) - v.y*math.sin(r), c[1] + v.x*math.sin(r) + v.y*math.cos(r)))
        flat(mod, pts, mat, z)
    bpy.data.objects.remove(ob)

def arrow(mod, c, rot, s=1.0):
    r = math.radians(rot)
    def t(x, y):
        return (c[0] + s*(x*math.cos(r) - y*math.sin(r)), c[1] + s*(x*math.sin(r) + y*math.cos(r)))
    flat(mod, [t(-0.9, -0.1), t(0.3, -0.1), t(0.3, 0.1), t(-0.9, 0.1)], "White", 0.008)
    flat(mod, [t(0.3, -0.38), t(0.95, 0), t(0.3, 0.38)], "White", 0.008)

def arc_arrow(mod, c, r, a0, a1):
    pts = [(c[0] + r*math.cos(math.radians(a0 + (a1-a0)*i/10)), c[1] + r*math.sin(math.radians(a0 + (a1-a0)*i/10))) for i in range(11)]
    for p, q in zip(pts, pts[1:]):
        line(mod, p, q, 0.14)
    d = (Vector((*pts[-1], 0)) - Vector((*pts[-2], 0))).normalized()
    n = Vector((-d.y, d.x, 0))
    p = Vector((*pts[-1], 0))
    flat(mod, [((p+n*0.3).x, (p+n*0.3).y), ((p-n*0.3).x, (p-n*0.3).y), ((p+d*0.55).x, (p+d*0.55).y)], "White", 0.008)

# ---------------- suelo ----------------
floor = Mod("SM_Parking_Suelo")
s = floor
PZ = (-PX, 3.1, 1.0, PY)
rect(s, -PX, PX, -PY, PZ[2], "Asphalt", 0.0)
rect(s, PZ[1], PX, PZ[2], PY, "Asphalt", 0.0)
rect(s, PZ[0], PZ[1], PZ[2], PY, "Paving", -0.01)
ring = [(-PX, -PY), (PX, -PY), (PX, PY), (-PX, PY)]
for i in range(4):
    a, c = ring[i], ring[(i+1) % 4]
    s.face([(*a, -0.25), (*c, -0.25), (*c, G), (*a, G)], "Curb")
s.col.append([(x, y, z) for x in (-PX, PX) for y in (-PY, PY) for z in (-0.25, G)])

def planter(poly, bushes=()):
    s.prism(poly, G, G+0.14, "Curb", col=True)
    cx = sum(p[0] for p in poly)/len(poly)
    cy = sum(p[1] for p in poly)/len(poly)
    inner = []
    for x, y in poly:
        d = Vector((cx - x, cy - y, 0))
        k = min(0.45, 0.22/max(0.01, d.length)*1.4)
        inner.append((x + d.x*k, y + d.y*k))
    flat(s, inner, "Grass", 0.145)
    for x, y, size in bushes:
        for dx, dy, dz, r, mat in ((0, 0, 0.26, 0.34, "Leaf"), (0.26, 0.05, 0.2, 0.25, "LeafDark"), (-0.24, -0.06, 0.18, 0.23, "Leaf")):
            s.blob((x + dx*size, y + dy*size, G + 0.14 + dz*size), r*size, mat, 0.18)

X0, STEP, SLANT, Y0, Y1 = -14.2, 2.35, 2.1, -9.2, -4.2
planter([(-16.5, -11), (-8.8, -11), (-8.8, -9.45), (-16.5, -9.45)], [(x, -10.0, 0.9) for x in (-14.6, -12.9, -11.2, -9.6)])
planter([(-8.8, -11), (8.0, -11), (8.0, -9.45), (-8.8, -9.45)], [(x, -10.0, 0.9) for x in (-7.6, -5.9, -4.2, -2.5, -0.8, 0.9, 2.6, 4.3, 6.0)])
planter([(-16.5, -9.45), (-14.45, -9.45), (-12.35, -4.6), (-14.0, -4.0), (-15.2, -4.1), (-15.2, -8.5), (-16.5, -8.5)], [(-14.9, -6.0, 1.2), (-13.6, -4.9, 0.8)])
planter([(4.8, -9.45), (8.0, -9.45), (8.0, -5.2), (7.0, -4.2)], [(7.2, -6.0, 1.0), (7.3, -7.6, 0.8)])
planter([(14.0, -11), (16.5, -11), (16.5, -10.55), (14.0, -10.55)])

for i in range(9):
    x = X0 + STEP*i
    line(s, (x, Y0), (x + SLANT, Y1))
for i in range(8):
    x = X0 + STEP*(i + 0.5)
    paint(s, str(i+1), (x + SLANT*0.88, Y1 - 0.65), 0.75)

stop = Mod("SM_Parking_Tope")
stop.prism([(-0.8, -0.14), (0.8, -0.14), (0.8, 0.14), (-0.8, 0.14)], 0, 0.05, "Yellow")
stop.face([(-0.8, -0.14, 0.05), (0.8, -0.14, 0.05), (0.8, -0.07, 0.13), (-0.8, -0.07, 0.13)], "Yellow", (0, -1, 1))
stop.face([(-0.8, 0.07, 0.13), (0.8, 0.07, 0.13), (0.8, 0.14, 0.05), (-0.8, 0.14, 0.05)], "Yellow", (0, 1, 1))
stop.face([(-0.8, -0.07, 0.13), (0.8, -0.07, 0.13), (0.8, 0.07, 0.13), (-0.8, 0.07, 0.13)], "Yellow", (0, 0, 1))
for x in (-0.8, 0.8):
    stop.face([(x, -0.14, 0.05), (x, -0.07, 0.13), (x, 0.07, 0.13), (x, 0.14, 0.05)], "Yellow", (x, 0, 0))
stop.col.append([(x, y, z) for x in (-0.8, 0.8) for y in (-0.14, 0.14) for z in (0, 0.13)])

# minusvalidos y furgonetas
rect(s, 3.5, 6.6, 9.75, 10.0, "Blue", 0.008)
rect(s, 7.0, 7.45, 9.75, 10.0, "Yellow", 0.008)
for x in (3.4, 6.6, 7.7, 10.45, 13.2):
    line(s, (x, 5.0), (x, 10.4))
for i in range(7):
    y = 5.2 + i*0.7
    line(s, (6.65, y), (7.65, y + 0.7), 0.09)
def wheelchair(cx, cy):
    ring_ = [(cx + 0.55*math.cos(math.radians(a)), cy - 0.25 + 0.55*math.sin(math.radians(a))) for a in range(100, 401, 20)]
    for p, q in zip(ring_, ring_[1:]):
        line(s, p, q, 0.13)
    for p, q in (((cx - 0.05, cy + 0.65), (cx + 0.05, cy - 0.15)), ((cx + 0.05, cy - 0.15), (cx + 0.6, cy - 0.15)),
                 ((cx + 0.6, cy - 0.15), (cx + 0.85, cy - 0.7)), ((cx, cy + 0.3), (cx + 0.45, cy + 0.3))):
        line(s, p, q, 0.13)
    flat(s, [(cx - 0.08 + 0.19*math.cos(TAU*i/10), cy + 0.98 + 0.19*math.sin(TAU*i/10)) for i in range(10)], "White", 0.009)
wheelchair(5.0, 7.3)
for x in (13.3, 16.2):
    line(s, (x, 6.3), (x, 10.6))
paint(s, "REPARTO\nMOTOS", (14.75, 5.6), 0.55)
paint(s, "ZONA DE\nREPARTO", (5.6, -0.9), 0.75)
paint(s, "PLAZAS CLIENTES", (-4.4, -2.6), 0.85)

# recogida, coche y moto del lado este
for p, q in (((11.4, 1.7), (16.1, 1.7)), ((16.1, 1.7), (16.1, 4.3)), ((16.1, 4.3), (11.4, 4.3)), ((11.4, 4.3), (11.4, 1.7))):
    line(s, p, q, 0.14, "Yellow")
for i in range(6):
    x = 11.5 + i*0.66
    line(s, (x, 1.8), (min(x + 2.4, 16.0), 1.8 + min(2.4, 16.0 - x)), 0.14, "Yellow")
for y in (1.4, -1.3, -3.9):
    line(s, (11.4, y), (16.2, y))

arrow(s, (-14.6, -1.1), 180, 1.1)
arrow(s, (-14.6, -2.9), 0, 1.1)
arrow(s, (9.6, -8.4), 270, 1.1)
arrow(s, (12.4, -8.4), 90, 1.1)
arc_arrow(s, (6.8, -4.2), 3.6, 0, 75)

# ---------------- muros y valla ----------------
walls = Mod("SM_Parking_Muros")
w = walls

def wall(x0, x1, y0, y1):
    w.box(x0, x1, y0, y1, G, G+2.2, "Brick", col=True)
    w.box(x0-0.05, x1+0.05, y0-0.05, y1+0.05, G+2.2, G+2.32, "Stone")

wall(3.2, 16.5, 10.7, 10.95)
wall(16.25, 16.5, -10.55, 10.7)

def leaves(mod, center, r, n, size):
    for _ in range(n):
        d = Vector((random.gauss(0, 1), random.gauss(0, 1), random.gauss(0, 1))).normalized()
        p = Vector(center) + Vector((d.x*r[0], d.y*r[1], d.z*r[2]))
        u = d.orthogonal().normalized()*size
        v = d.cross(u).normalized()*size*0.6
        q = [p - u, p + v, p + u, p - v]
        mat = random.choice(("Leaf", "LeafDark"))
        mod.face(q, mat)
        mod.face(q[::-1], mat)

for x in (4.6, 9.0, 12.6):
    leaves(w, (x, 10.64, G+2.05), (1.0, 0.08, 0.35), 90, 0.11)
    leaves(w, (x+0.4, 10.64, G+1.55), (0.45, 0.06, 0.4), 30, 0.1)
for y in (8.0, 2.8, -3.0):
    leaves(w, (16.19, y, G+2.05), (0.08, 1.0, 0.35), 90, 0.11)
    leaves(w, (16.19, y-0.4, G+1.55), (0.06, 0.45, 0.4), 30, 0.1)

def pillar(x, y):
    w.box(x-0.28, x+0.28, y-0.28, y+0.28, G, G+1.75, "Brick", col=True)
    w.box(x-0.34, x+0.34, y-0.34, y+0.34, G+1.75, G+1.88, "Stone")
    w.tube((x, y, G+1.88), (x, y, G+1.98), 0.3, 0.06, "Stone", 4, caps="b")

def railing(a, c):
    a, c = Vector((*a, 0)), Vector((*c, 0))
    d = (c - a).normalized()
    a, c = a + d*0.28, c - d*0.28
    for z in (G+0.45, G+1.35):
        w.tube(a + Vector((0, 0, z)), c + Vector((0, 0, z)), 0.022, 0.022, "Iron", 4, caps="")
    n = max(1, int((c - a).length/0.17))
    for i in range(n):
        p = a.lerp(c, (i + 0.5)/n)
        w.tube(p + Vector((0, 0, G+0.14)), p + Vector((0, 0, G+1.52)), 0.013, 0.013, "Iron", 4, caps="")
        w.tube(p + Vector((0, 0, G+1.52)), p + Vector((0, 0, G+1.63)), 0.03, 0.001, "Iron", 4, caps="a")
    off = Vector((-d.y, d.x, 0))*0.09
    w.col.append([tuple(p + off*k + Vector((0, 0, z))) for p in (a, c) for k in (-1, 1) for z in (G, G+1.55)])

runs = [[(x, -10.68) for x in (-16.2, -12.2, -8.2, -4.15, -0.1, 3.95, 7.72)],
        [(14.28, -10.68), (16.22, -10.68)],
        [(-16.2, -10.68), (-16.2, -7.45), (-16.2, -4.2)]]
for pt in {pt for run in runs for pt in run} | {(-16.2, 0.2)}:
    pillar(*pt)
for run in runs:
    for a, c in zip(run, run[1:]):
        railing(a, c)

# ---------------- arco de entrada ----------------
arch = Mod("SM_Parking_Arco")
a = arch
for x in (-3.0, 3.0):
    a.box(x-0.2, x+0.2, -0.2, 0.2, 0, 0.3, "Stone", col=True)
    for dx in (-0.11, 0.11):
        a.tube((x+dx, 0, 0.3), (x+dx, 0, 4.55), 0.04, 0.04, "Iron", 8)
    for i in range(8):
        z = 0.35 + i*0.52
        a.tube((x-0.11, 0, z), (x+0.11, 0, z+0.5), 0.016, 0.016, "Iron", 4)
    a.col.append([(x+i, j, z) for i in (-0.15, 0.15) for j in (-0.08, 0.08) for z in (0, 4.5)])
a.box(-2.89, 2.89, -0.05, 0.05, 3.35, 3.42, "Iron")
a.box(-2.7, 2.7, -0.07, 0.07, 3.45, 4.62, "Iron")
for side, y in ((-1, -0.076), (1, 0.076)):
    pts = [(2.68*side, y, 3.47), (-2.68*side, y, 3.47), (-2.68*side, y, 4.60), (2.68*side, y, 4.60)]
    a.face(pts, "Arch", (0, side, 0), [(0, 0), (1, 0), (1, 1), (0, 1)])
    half = [(1.0*math.cos(math.radians(t)), 4.62 + 1.0*math.sin(math.radians(t))) for t in range(0, 181, 12)]
    order = half if side > 0 else half[::-1]
    if side < 0:
        order = half
    pts = [(x, y, z) for x, z in order]
    uvs = [(0.5 - side*(x/2.0)*0.96, 0.5 + ((z - 4.62)/2.0)*0.96) for x, z in order]
    a.face(pts, "Logo", (0, side, 0), uvs)
a.path_ = None
for t0, t1 in zip(range(0, 180, 12), range(12, 181, 12)):
    p = (1.02*math.cos(math.radians(t0)), 0, 4.62 + 1.02*math.sin(math.radians(t0)))
    q = (1.02*math.cos(math.radians(t1)), 0, 4.62 + 1.02*math.sin(math.radians(t1)))
    a.tube(p, q, 0.09, 0.09, "Iron", 8, caps="")

# ---------------- cobertizo de motos ----------------
shed = Mod("SM_Parking_Cobertizo")
c = shed
for x in (-1.4, 0.0, 1.4):
    for y in (-1.6, 1.6):
        top = 2.45 if y < 0 else 2.25
        c.box(x-0.07, x+0.07, y-0.07, y+0.07, 0, top, "Wood")
        c.col.append([(x+i, y+j, z) for i in (-0.08, 0.08) for j in (-0.08, 0.08) for z in (0, top)])
    for y, z, dy in ((-1.6, 2.45, 0.5), (1.6, 2.25, -0.5)):
        c.tube((x, y, z-0.55), (x, y+dy, z-0.03), 0.05, 0.05, "Wood", 4)
    c.tube((x, -2.0, 2.56), (x, 2.0, 2.3), 0.07, 0.07, "Wood", 4)
for y, z in ((-1.6, 2.4), (1.6, 2.2)):
    c.box(-1.55, 1.55, y-0.06, y+0.06, z, z+0.13, "Wood")
quad = [(-1.6, -2.1, 2.66), (1.6, -2.1, 2.66), (1.6, 2.1, 2.39), (-1.6, 2.1, 2.39)]
c.face(quad, "Wood", (0, 0, 1))
c.face([(x, y, z-0.03) for x, y, z in quad], "Wood", (0, 0, -1))
for i in range(4):
    p, q = quad[i], quad[(i+1) % 4]
    c.face([p, q, (q[0], q[1], q[2]-0.03), (p[0], p[1], p[2]-0.03)], "Wood")
for z in (0.45, 1.0):
    c.box(-1.4, 1.4, 1.57, 1.63, z, z+0.07, "Wood")
for i in range(17):
    x = -1.28 + i*0.16
    c.box(x-0.02, x+0.02, 1.58, 1.62, 0.45, 1.0, "Wood")
c.col.append([(x, y, z) for x in (-1.45, 1.45) for y in (1.55, 1.65) for z in (0, 1.07)])

# ---------------- farola, contenedores y carteles ----------------
lamp = Mod("SM_Parking_Farola")
l = lamp
l.tube((0, 0, 0), (0, 0, 0.14), 0.2, 0.2, "DarkGreen", 10)
l.tube((0, 0, 0.14), (0, 0, 0.6), 0.14, 0.085, "DarkGreen", 10)
l.tube((0, 0, 0.6), (0, 0, 3.4), 0.065, 0.045, "DarkGreen", 8)
l.tube((0, 0, 3.4), (0, 0, 3.5), 0.1, 0.1, "DarkGreen", 8)
l.tube((0, 0, 3.5), (0, 0, 3.92), 0.12, 0.21, "Lamp", 6, caps="a")
for i in range(6):
    t = TAU*i/6
    l.tube((0.12*math.cos(t), 0.12*math.sin(t), 3.5), (0.215*math.cos(t), 0.215*math.sin(t), 3.92), 0.013, 0.013, "DarkGreen", 4, caps="")
l.tube((0, 0, 3.92), (0, 0, 4.12), 0.28, 0.06, "DarkGreen", 8)
l.tube((0, 0, 4.12), (0, 0, 4.24), 0.035, 0.008, "DarkGreen", 6)
l.col.append([(x, y, z) for x in (-0.14, 0.14) for y in (-0.14, 0.14) for z in (0, 3.6)])

bins = Mod("SM_Parking_Contenedores")
b = bins
for x, wdt, hgt, mat in ((-0.45, 1.1, 1.15, "DarkGreen"), (0.6, 0.72, 1.3, "Blue")):
    b.box(x-wdt/2, x+wdt/2, -0.4, 0.4, 0.12, hgt-0.1, mat)
    b.box(x-wdt/2-0.04, x+wdt/2+0.04, -0.45, 0.45, hgt-0.1, hgt, "Black")
    for dx in (-wdt/2+0.1, wdt/2-0.1):
        for y in (-0.3, 0.3):
            b.tube((x+dx-0.04, y, 0.08), (x+dx+0.04, y, 0.08), 0.08, 0.08, "Black", 8)
    b.box(x-0.16, x+0.16, -0.415, -0.4, hgt*0.5, hgt*0.5+0.25, "White")
    b.col.append([(x+i, y, z) for i in (-wdt/2, wdt/2) for y in (-0.45, 0.45) for z in (0, hgt)])

def signpost(name, mat, w_, h, z, posts):
    m = Mod(name)
    for x in posts:
        m.tube((x, 0.03, 0), (x, 0.03, z+h+0.08), 0.045, 0.045, "Wood", 8)
        m.col.append([(x+i, 0.03+j, k) for i in (-0.05, 0.05) for j in (-0.05, 0.05) for k in (0, z+h)])
    m.box(-w_/2, w_/2, -0.04, -0.015, z, z+h, "Wood")
    m.face([(-w_/2+0.02, -0.042, z+0.02), (w_/2-0.02, -0.042, z+0.02), (w_/2-0.02, -0.042, z+h-0.02), (-w_/2+0.02, -0.042, z+h-0.02)],
           mat, (0, -1, 0), [(0, 0), (1, 0), (1, 1), (0, 1)])
    return m

signpost("SM_Parking_Senal", "Sign", 0.8, 1.0, 1.2, (0.0,))
signpost("SM_Parking_Cartel", "Board", 1.28, 0.8, 0.55, (-0.55, 0.55))

# ---------------- montaje ----------------
parts = {mod.name: mod for mod in Mod.all}
whole = Mod("SM_Parking_Completo")

def place(name, x=0.0, y=0.0, z=0.0, rot=0.0):
    src = parts[name]
    cs, sn = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    def tr(p):
        return Vector((x + p[0]*cs - p[1]*sn, y + p[0]*sn + p[1]*cs, z + p[2]))
    base = len(whole.v)
    whole.v += [tr(p) for p in src.v]
    whole.f += [[i + base for i in f] for f in src.f]
    whole.m += src.m
    whole.uv += src.uv
    whole.col += [[tr(p) for p in pts] for pts in src.col]

place("SM_Parking_Suelo")
place("SM_Parking_Muros")
place("SM_Parking_Arco", 11.0, -10.68, G)
place("SM_Parking_Cobertizo", 14.75, 8.45, G)
for i in range(8):
    x = X0 + STEP*(i + 0.5)
    place("SM_Parking_Tope", x + SLANT*0.14, Y0 + 0.7, G)
for y in (-2.6, 0.1):
    place("SM_Parking_Tope", 15.7, y, G, 90)
for x, y in ((-12.9, -10.2), (-1.65, -10.2), (7.3, -8.8), (15.7, 5.4)):
    place("SM_Parking_Farola", x, y, G + (0.14 if y < -8 else 0))
place("SM_Parking_Contenedores", 15.45, -9.3, G, -90)
for x0, x1, y0, y1 in ((14.3, 16.2, -7.7, -7.55), (14.3, 14.45, -10.55, -9.9)):
    whole.box(x0, x1, y0, y1, G, G+1.1, "Brick", col=True)
    whole.box(x0-0.04, x1+0.04, y0-0.04, y1+0.04, G+1.1, G+1.2, "Stone")
    walls.box(x0, x1, y0, y1, G, G+1.1, "Brick", col=True)
    walls.box(x0-0.04, x1+0.04, y0-0.04, y1+0.04, G+1.1, G+1.2, "Stone")
place("SM_Parking_Senal", -14.4, -7.4, G + 0.14, -60)
place("SM_Parking_Cartel", 15.25, -10.95, G)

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

for (ob, cols_), _ in built.values():
    ob.hide_render = True
    for c_ in cols_:
        c_.hide_set(True)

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

instance(built["SM_Parking_Completo"][0][0].data, (0, 0, 0))
instance(built["SM_Road_VadoAncho"][0][0].data, (11.0, -16.5, 0))
instance(built["SM_Road_VadoLateral"][0][0].data, (-22.0, -5.5, 0), -90)
with bpy.data.libraries.load(os.path.join(ROOT, "..", "Carretera", "Carretera.blend")) as (src_, dst_):
    dst_.meshes = ["SM_Road_Straight"]
for x in (-11.0, 0.0):
    instance(dst_.meshes[0], (x, -16.5, 0))
instance(dst_.meshes[0], (-22.0, 5.5, 0), 90)
with bpy.data.libraries.load(os.path.join(ROOT, "..", "Pizzeria", "Pizzeria.blend")) as (src_, dst_):
    dst_.objects = [n for n in src_.objects if n.startswith("SM_")]
for o in dst_.objects:
    scene.collection.objects.link(o)
    x, y, z = o.location
    o.location = (-13.9 + y, 6.0 - x, G + z)
    o.rotation_euler = (0, 0, math.radians(-90))

shot("01_perspectiva", (-8, -44, 30), (-1, -4, 0), lens=48)
shot("02_planta", (0, -2.05, 80), (0, -2, 0), ortho=50, res=(1800, 1300))
shot("03_entrada", (11.0, -26, 2.6), (11.0, -6, 2.4), lens=34)
shot("05_lateral", (-27, -12, 7), (-13, -2, 0.5), lens=35)
shot("04_reparto", (-1.0, -7.5, 5.0), (11.5, 6.0, 0.6), lens=30)
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(ROOT, "Parking.blend"))
print("FIN")
