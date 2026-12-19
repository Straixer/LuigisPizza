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
    "Chrome": ("D8DADC", 1.0, 0.12, 0, ""),
    "Alu": ("A9ACAF", 1.0, 0.38, 0, ""),
    "Black": ("17181A", 0.4, 0.35, 0, ""),
    "Matte": ("101011", 0.0, 0.7, 0, ""),
    "Rubber": ("1B1B1C", 0.0, 0.85, 0, ""),
    "Red": ("7A1618", 0.35, 0.22, 0, ""),
    "Cream": ("ECE0C2", 0.0, 0.4, 0, ""),
    "Green": ("3E683E", 0.0, 0.4, 0, ""),
    "Leather": ("5E341F", 0.0, 0.6, 0, ""),
    "Orange": ("A8481F", 0.0, 0.75, 0, ""),
    "Carton": ("B28656", 0.0, 0.9, 0, ""),
    "Lens": ("FFF4D8", 0.0, 0.1, 1.5, ""),
    "Tail": ("C01810", 0.0, 0.2, 0.8, ""),
    "Amber": ("E08A18", 0.0, 0.2, 0.3, ""),
    "Tank": ("FFFFFF", 0.3, 0.22, 0, "T_Moto_Tank"),
    "Fender": ("FFFFFF", 0.2, 0.3, 0, "T_Moto_Fender"),
    "Box": ("FFFFFF", 0.0, 0.45, 0, "T_Moto_Box"),
    "Logo": ("FFFFFF", 0.0, 0.45, 0, "T_Moto_Logo"),
    "Print": ("FFFFFF", 0.0, 0.9, 0, "T_Moto_Carton"),
}

def lin(h):
    c = [int(h[i:i+2], 16)/255 for i in (0, 2, 4)]
    return [v/12.92 if v <= 0.04045 else ((v+0.055)/1.055)**2.4 for v in c]

MATS = {}
for name, (hexa, metal, rough, emit, tex) in MATERIALS.items():
    m = bpy.data.materials.new("M_Moto_" + name)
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
FRONT, REAR = V((0.82, 0, 0.35)), V((-0.82, 0, 0.33))

# ---------------- ruedas ----------------
def wheel(name, c, R, w, disc_r):
    m = Mod(name, c)
    hw = w/2
    tyre = [(R-0.085, -hw*0.62), (R-0.055, -hw*0.95), (R-0.028, -hw), (R-0.008, -hw*0.72), (R, -hw*0.25),
            (R, hw*0.25), (R-0.008, hw*0.72), (R-0.028, hw), (R-0.055, hw*0.95), (R-0.085, hw*0.62)]
    m.revolve(tyre, c, "Rubber", 36)
    for i in range(36):
        a = 2*math.pi*(i+0.5)/36
        for s in (-1, 1):
            d = V((math.cos(a), 0, math.sin(a)))
            m.tube(c + d*(R-0.004) + V((0, s*hw*0.12, 0)), c + V((math.cos(a+0.09), 0, math.sin(a+0.09)))*(R-0.014) + V((0, s*hw*0.8, 0)),
                   0.0035, "Matte", seg=3, caps="")
    rim = R - 0.085
    m.revolve([(rim-0.04, -hw*0.55), (rim+0.004, -hw*0.68), (rim+0.004, hw*0.68), (rim-0.04, hw*0.55), (rim-0.04, -hw*0.55)], c, "Chrome", 36)
    m.puck(c, (0, 1, 0), 0.052, w*0.95, "Chrome", 0.012, 16)
    m.puck(c, (0, 1, 0), 0.022, w+0.07, "Alu", 0.006, 12)
    for i in range(40):
        a = 2*math.pi*i/40
        b = a + (0.55 if (i//2) % 2 else -0.55)
        s = 1 if i % 2 else -1
        m.tube(c + V((0.05*math.cos(b), s*w*0.38, 0.05*math.sin(b))), c + V(((rim-0.036)*math.cos(a), s*0.012, (rim-0.036)*math.sin(a))),
               0.0028, "Chrome", seg=3, caps="")
    y = -(w*0.38+0.022)
    ring = [(0.075, 0), (disc_r, 0), (disc_r, 0.007), (0.075, 0.007), (0.075, 0)]
    m.revolve(ring, c + V((0, y, 0)), "Alu", 32)
    for i in range(16):
        a = 2*math.pi*i/16
        for r, off in ((disc_r-0.022, 0), (disc_r-0.045, 0.18)):
            p = c + V((r*math.cos(a+off), y-0.0008, r*math.sin(a+off)))
            m.face([p + V((0.008*math.cos(t), 0, 0.008*math.sin(t))) for t in (0, 1.57, 3.14, 4.71)], "Matte")
    for i in range(6):
        a = 2*math.pi*i/6
        m.tube(c + V((0, y+0.003, 0)), c + V((0.08*math.cos(a), y+0.003, 0.08*math.sin(a))), 0.01, "Alu", seg=4)
    m.col.append((c.x-R, c.x+R, -hw, hw, c.z-R, c.z+R))
    return m

wheel("SM_Moto_WheelRear", REAR, 0.33, 0.15, 0.15)
wheel("SM_Moto_WheelFront", FRONT, 0.35, 0.10, 0.16)

# ---------------- chasis ----------------
ch = Mod("SM_Moto_Chassis")
HEAD_LOW, HEAD_TOP = V((0.45, 0, 0.78)), V((0.34, 0, 0.93))
ch.tube(HEAD_LOW, HEAD_TOP, 0.035, "Black", seg=12)
for s in (-1, 1):
    y = s*0.085
    ch.path([(0.36, 0, 0.90), (0.14, y*0.4, 0.80), (-0.16, y*0.8, 0.64), (-0.40, y, 0.55), (-0.58, y*1.25, 0.46), (-0.82, y*1.35, 0.33)], 0.022, "Black")
    ch.path([(0.43, 0, 0.79), (0.33, y*0.8, 0.48), (0.24, y, 0.18), (0.12, y, 0.12), (-0.30, y, 0.12), (-0.45, y, 0.20), (-0.82, y*1.35, 0.33)], 0.022, "Black")
    ch.path([(-0.34, y, 0.55), (-0.36, y, 0.34), (-0.35, y, 0.12)], 0.018, "Black", steps=2)
    ch.puck((-0.82, y*1.35, 0.33), (0, 1, 0), 0.042, 0.03, "Black")
ch.tube((-0.35, -0.09, 0.14), (-0.35, 0.09, 0.14), 0.016, "Black")
ch.tube((0.24, -0.09, 0.18), (0.24, 0.09, 0.18), 0.016, "Black")
ch.tube((-0.82, -0.14, 0.33), (-0.82, 0.14, 0.33), 0.014, "Chrome")
ch.box((-0.74, -0.105, 0.36), (0.09, 0.05, 0.1), "Black", bevel=0.015)
for s in (-1, 1):
    ch.tube((0.19, s*0.09, 0.19), (0.19, s*0.23, 0.19), 0.012, "Chrome")
    ch.tube((0.19, s*0.20, 0.19), (0.19, s*0.31, 0.19), 0.024, "Rubber")
    ch.tube((0.19, s*0.31, 0.19), (0.19, s*0.325, 0.19), 0.027, "Chrome")
ch.path([(0.12, -0.13, 0.17), (0.23, -0.15, 0.27), (0.33, -0.17, 0.33)], 0.012, "Chrome")
ch.tube((0.33, -0.15, 0.33), (0.33, -0.23, 0.33), 0.015, "Rubber")
ch.col += [(-0.45, 0.30, -0.14, 0.14, 0.10, 0.45)]

kick = Mod("SM_Moto_Kickstand", (0.08, -0.11, 0.15))
kick.tube((0.08, -0.11, 0.15), (0.22, -0.26, 0.015), 0.014, "Chrome")
kick.box((0.23, -0.265, 0.012), (0.09, 0.05, 0.018), "Chrome", bevel=0.006)
kick.tube((0.08, -0.08, 0.15), (0.08, -0.14, 0.15), 0.022, "Black")

# ---------------- motor y escapes ----------------
en = Mod("SM_Moto_Engine")
CRANK = V((-0.02, 0, 0.29))
en.puck(CRANK, (0, 1, 0), 0.135, 0.19, "Alu", 0.03, 24)
en.puck(CRANK + V((0.01, -0.105, -0.01)), (0, 1, 0), 0.098, 0.04, "Chrome", 0.016, 24)
en.puck(CRANK + V((0.01, -0.13, -0.01)), (0, 1, 0), 0.052, 0.02, "Chrome", 0.008, 18)
for i in range(6):
    a = 2*math.pi*i/6
    en.ball(CRANK + V((0.01+0.078*math.cos(a), -0.127, -0.01+0.078*math.sin(a))), 0.008, "Chrome")
en.puck((-0.12, 0.115, 0.27), (0, 1, 0), 0.12, 0.06, "Chrome", 0.022, 20)
en.puck((-0.36, 0.115, 0.30), (0, 1, 0), 0.085, 0.06, "Chrome", 0.022, 16)
en.box((-0.24, 0.115, 0.285), (0.24, 0.06, 0.17), "Chrome", bevel=0.02)
for s, tilt in ((-1, -27), (1, 27)):
    d = V((math.sin(math.radians(tilt)), 0, math.cos(math.radians(tilt))))
    base = CRANK + d*0.09
    en.tube(base, base + d*0.20, 0.052, "Black", seg=12)
    for i in range(10):
        p = base + d*(0.012 + i*0.019)
        r = 0.088 + 0.014*math.sin(math.pi*i/9)
        en.puck(p, d, r, 0.008, "Black" if i < 7 else "Alu", 0.002, 14)
    head = base + d*0.215
    R = Matrix.Rotation(math.radians(tilt), 3, "Y")
    en.box(head, (0.17, 0.15, 0.045), "Alu", rot=R, bevel=0.012)
    en.box(head + d*0.05, (0.15, 0.13, 0.055), "Chrome", rot=R, bevel=0.022)
    en.box(head + d*0.09, (0.11, 0.10, 0.03), "Chrome", rot=R, bevel=0.012)
    for k in (-0.035, 0.035):
        en.tube(CRANK + V((s*0.035+k*0.4, -0.095, 0.07)), head + V((k, -0.082, -0.005)), 0.012, "Chrome", seg=8)
        en.tube(CRANK + V((s*0.035+k*0.4, -0.095, 0.07)), CRANK + V((s*0.035+k*0.4, -0.095, 0.07)) + (head + V((k, -0.082, 0)) - CRANK)*0.22, 0.018, "Alu", seg=8)
AIR = V((-0.03, -0.14, 0.54))
en.puck(AIR, (0, 1, 0), 0.105, 0.075, "Chrome", 0.028, 28)
en.puck(AIR + V((0, -0.045, 0)), (0, 1, 0), 0.05, 0.02, "Alu", 0.008, 20)
en.puck(AIR + V((0, -0.058, 0)), (0, 1, 0), 0.016, 0.012, "Chrome", 0.004, 10)
for a in (0.6, 2.5, 4.6):
    en.ball(AIR + V((0.072*math.cos(a), -0.04, 0.072*math.sin(a))), 0.008, "Chrome")
en.tube((-0.03, -0.11, 0.53), (-0.03, -0.02, 0.50), 0.045, "Alu")
en.box((-0.30, -0.02, 0.23), (0.19, 0.17, 0.11), "Alu", bevel=0.025)
en.box((-0.30, -0.11, 0.25), (0.13, 0.03, 0.05), "Chrome", bevel=0.012)
en.puck((-0.42, -0.10, 0.31), (0, 1, 0), 0.035, 0.05, "Chrome")
en.box((-0.385, -0.02, 0.455), (0.19, 0.17, 0.175), "Chrome", bevel=0.035)
en.puck((-0.37, -0.075, 0.565), (0, 0, 1), 0.028, 0.05, "Chrome", 0.008, 14)
for i in range(7):
    en.box((0.245, 0, 0.19+i*0.012), (0.075, 0.13, 0.005), "Black")
for pts in ([(0.075, -0.09, 0.52), (0.15, -0.17, 0.49), (0.11, -0.185, 0.38), (0.0, -0.19, 0.24), (-0.10, -0.19, 0.20), (-0.35, -0.19, 0.20), (-0.68, -0.19, 0.20)],
            [(-0.135, -0.09, 0.48), (-0.20, -0.16, 0.45), (-0.215, -0.18, 0.37), (-0.20, -0.185, 0.30), (-0.28, -0.19, 0.275), (-0.45, -0.19, 0.275), (-0.68, -0.19, 0.275)]):
    en.path(pts, 0.031, "Chrome", seg=12, steps=5, caps="a")
    end = V(pts[-1])
    en.revolve([(0.031, 0), (0.033, 0.015), (0.023, 0.015), (0.021, -0.06), (0.001, -0.06)], end, "Matte", 12, (-1, 0, 0))
    en.revolve([(0.0311, -0.002), (0.0335, 0.0), (0.0335, 0.016), (0.0235, 0.016)], end, "Chrome", 12, (-1, 0, 0))
en.path([(-0.01, -0.10, 0.60), (-0.12, -0.11, 0.66), (-0.26, -0.09, 0.56), (-0.36, -0.09, 0.53)], 0.008, "Matte", seg=6)

# ---------------- deposito, asiento, guardabarros ----------------
body = Mod("SM_Moto_Body")
SECT = [(-0.20, 0.715, 0.028, 0.028), (-0.16, 0.730, 0.072, 0.055), (-0.07, 0.765, 0.118, 0.092), (0.05, 0.805, 0.150, 0.118),
        (0.17, 0.840, 0.157, 0.128), (0.26, 0.855, 0.132, 0.112), (0.31, 0.855, 0.082, 0.075), (0.33, 0.855, 0.030, 0.030)]

def tank_at(x):
    for a, b in zip(SECT, SECT[1:]):
        if a[0] <= x <= b[0]:
            t = (x-a[0])/(b[0]-a[0])
            return [a[i]+(b[i]-a[i])*t for i in (1, 2, 3)]
    return list(SECT[0 if x < 0 else -1][1:])

rings = [[V((x, ry*math.cos(2*math.pi*i/20), z + rz*math.sin(2*math.pi*i/20))) for i in range(20)] for x, z, ry, rz in SECT]
for A, B in zip(rings, rings[1:]):
    body.strip(A, B, "Red")
body.face(rings[0][::-1], "Red")
body.face(rings[-1], "Red")
for s in (-1, 1):
    NU, NR = 20, 5
    def pt(r, t):
        u, v = r*math.cos(t), r*math.sin(t)
        x = 0.055 + 0.205*u
        a = 0.05 + 0.82*v
        z, ry, rz = tank_at(x)
        p = V((x, s*(ry*math.cos(a)+0.0045), z + (rz+0.002)*math.sin(a)))
        return p, (0.5 - s*u*0.5, 0.5 + v*0.5)
    for k in range(NR):
        for i in range(NU):
            t0, t1 = 2*math.pi*i/NU, 2*math.pi*(i+1)/NU
            q = [pt(k/NR, t0), pt((k+1)/NR, t0), pt((k+1)/NR, t1), pt(k/NR, t1)]
            if k == 0:
                q = q[:3]
            if s > 0:
                q = q[::-1]
            body.face([p for p, _ in q], "Tank", [uv for _, uv in q])
body.puck((0.08, 0, 0.93), (0, 0, 1), 0.04, 0.035, "Chrome", 0.01, 18)

SEAT = [(-0.60, 0.665, 0.050, 0.020), (-0.55, 0.650, 0.105, 0.035), (-0.45, 0.625, 0.135, 0.042), (-0.35, 0.615, 0.120, 0.038),
        (-0.26, 0.640, 0.085, 0.034), (-0.19, 0.690, 0.055, 0.028), (-0.15, 0.715, 0.035, 0.018)]
rings = []
for x, z, ry, rz in SEAT:
    ring = []
    for i in range(16):
        a = 2*math.pi*i/16
        c, s_ = math.cos(a), math.sin(a)
        ring.append(V((x, ry*math.copysign(abs(c)**0.7, c), z + rz*math.copysign(abs(s_)**0.7, s_))))
    rings.append(ring)
for A, B in zip(rings, rings[1:]):
    body.strip(A, B, "Leather")
body.face(rings[0][::-1], "Leather")
body.face(rings[-1], "Leather")
for i in (2, 6):
    body.path([r[i] + V((0, 0, 0.002)) for r in rings], 0.004, "Orange", seg=4, steps=2)

def arc(c, r, a, y):
    return V((c.x + r*math.cos(a), y, c.z + r*math.sin(a)))

def fender(mod, c, R, a0, a1, hw, steps=18):
    prof = [(-hw, -0.045), (-hw*0.85, -0.01), (-hw*0.45, 0.006), (0, 0.01), (hw*0.45, 0.006), (hw*0.85, -0.01), (hw, -0.045)]
    rows = []
    for i in range(steps+1):
        a = a0 + (a1-a0)*i/steps
        rows.append([arc(c, R+dr, a, y) for y, dr in prof])
    for A, B in zip(rows, rows[1:]):
        mod.strip(A, B, "Red", closed=False)
        mod.strip([p - (p-V((c.x, p.y, c.z))).normalized()*0.008 for p in B], [p - (p-V((c.x, p.y, c.z))).normalized()*0.008 for p in A], "Black", closed=False)
    for row in (rows[0], rows[-1]):
        mod.path(row, 0.007, "Red", seg=6, steps=1)
    for k in (0, -1):
        mod.path([r[k] for r in rows], 0.006, "Chrome", seg=6, steps=1)

a0, a1 = math.radians(22), math.radians(172)
fender(body, REAR, 0.378, a0, a1, 0.095)
b0, b1 = math.radians(48), math.radians(150)
for s in (-1, 1):
    y = s*0.102
    for i in range(20):
        t0, t1 = i/20, (i+1)/20
        aa, ab = b0 + (b1-b0)*t0, b0 + (b1-b0)*t1
        u0, u1 = (1-t0, 1-t1) if s < 0 else (t0, t1)
        q = [arc(REAR, 0.338, aa, y), arc(REAR, 0.338, ab, y), arc(REAR, 0.405, ab, y*0.985), arc(REAR, 0.405, aa, y*0.985)]
        uv = [(u0, 0), (u1, 0), (u1, 1), (u0, 1)]
        if s < 0:
            q, uv = q[::-1], uv[::-1]
        body.face(q, "Fender", uv)
    for aa in (b0, b1):
        body.ball(arc(REAR, 0.37, aa, s*0.108), 0.012, "Chrome")
body.box((-1.215, 0, 0.40), (0.035, 0.09, 0.05), "Black", bevel=0.01)
body.box((-1.237, 0, 0.40), (0.012, 0.07, 0.035), "Tail", bevel=0.006)
body.tube((-1.19, 0, 0.40), (-1.13, 0, 0.40), 0.012, "Black")
for s in (-1, 1):
    body.tube((-1.16, s*0.02, 0.41), (-1.16, s*0.15, 0.41), 0.008, "Black")
    body.puck((-1.16, s*0.17, 0.41), (1, 0, 0), 0.025, 0.05, "Amber", 0.01, 12)
    y = s*0.15
    body.path([(-0.82, y, 0.34), (-0.93, y, 0.55), (-1.01, s*0.17, 0.745)], 0.012, "Chrome", steps=3)
    body.path([(-0.52, s*0.11, 0.58), (-0.57, s*0.15, 0.68), (-0.62, s*0.17, 0.745)], 0.012, "Chrome", steps=3)
    body.tube((-1.07, s*0.17, 0.747), (-0.55, s*0.17, 0.747), 0.012, "Chrome")
for x in (-1.07, -0.93, -0.80, -0.67, -0.55):
    body.tube((x, -0.17, 0.747), (x, 0.17, 0.747), 0.01, "Chrome")

# ---------------- horquilla, manillar y faro ----------------
fork = Mod("SM_Moto_Fork", (0.395, 0, 0.855))
TOP = V((0.335, 0, 0.99))
axis = (TOP - FRONT).normalized()
for s in (-1, 1):
    off = V((0, s*0.092, 0))
    low = FRONT + off
    mid = low + axis*0.34
    top = TOP + off
    fork.tube(low - axis*0.035, mid, 0.031, "Chrome", seg=14)
    fork.tube(mid, mid + axis*0.04, 0.036, "Black", seg=14)
    fork.tube(mid + axis*0.04, top, 0.022, "Chrome", seg=12)
    fork.tube(top, top + axis*0.03, 0.028, "Chrome", seg=12)
    fork.puck(low, (0, 1, 0), 0.04, 0.045, "Chrome", 0.012, 14)
for d, t in ((0.60, 0.04), (0.82, 0.035)):
    p = FRONT + (TOP-FRONT)*d
    fork.box(p, (0.085, 0.235, t), "Chrome", rot=axis.to_track_quat("Z", "Y").to_matrix(), bevel=0.012)
fork.tube(TOP + V((0, -0.11, 0)), TOP + V((0, 0.11, 0)), 0.014, "Chrome")
for s in (-1, 1):
    fork.path([(0.33, s*0.05, 1.0), (0.29, s*0.055, 1.08), (0.17, s*0.11, 1.24), (0.13, s*0.16, 1.31), (0.07, s*0.21, 1.30),
               (-0.01, s*0.29, 1.265), (-0.11, s*0.36, 1.25)], 0.0155, "Chrome", seg=10)
    fork.tube((-0.055, s*0.325, 1.257), (-0.185, s*0.405, 1.247), 0.022, "Leather", seg=12)
    fork.tube((-0.185, s*0.405, 1.247), (-0.20, s*0.414, 1.246), 0.026, "Chrome", seg=12)
    fork.box((-0.035, s*0.305, 1.262), (0.05, 0.05, 0.05), "Black", bevel=0.012)
    fork.path([(-0.02, s*0.30, 1.29), (-0.07, s*0.35, 1.285), (-0.11, s*0.40, 1.27)], 0.008, "Chrome", seg=6)
    fork.path([(0.02, s*0.27, 1.28), (0.0, s*0.27, 1.37), (-0.04, s*0.29, 1.42)], 0.008, "Chrome", seg=6)
    n = V((-1, -s*0.15, 0.12)).normalized()
    m = V((-0.045, s*0.30, 1.445))
    fork.puck(m, n, 0.055, 0.03, "Chrome", 0.012, 20)
    fork.puck(m + n*0.016, n, 0.043, 0.002, "Black", 0.0005, 20)
    fork.path([(-0.03, s*0.31, 1.26), (0.14, s*0.20, 1.20), (0.36, s*0.09, 1.10), (0.40, s*0.05, 0.95), (0.55, s*0.11, 0.72)], 0.005, "Matte", seg=5)
LAMP = V((0.49, 0, 0.955))
fork.revolve([(0.001, -0.075), (0.045, -0.068), (0.075, -0.04), (0.090, 0.0), (0.094, 0.035)], LAMP, "Chrome", 28, (1, 0, 0))
fork.revolve([(0.094, 0.035), (0.098, 0.045), (0.082, 0.052), (0.080, 0.042)], LAMP, "Chrome", 28, (1, 0, 0))
fork.revolve([(0.080, 0.042), (0.055, 0.058), (0.028, 0.067), (0.001, 0.07)], LAMP, "Lens", 28, (1, 0, 0))
fork.tube((0.40, 0, 0.94), (0.43, 0, 0.952), 0.025, "Chrome")
fork.box((0.80, -0.072, 0.47), (0.07, 0.04, 0.11), "Black", rot=Matrix.Rotation(math.radians(-25), 3, "Y"), bevel=0.014)

# ---------------- cesta ----------------
CX, BZ = -0.81, 0.76
L, W, H, LH, T = 0.50, 0.46, 0.29, 0.07, 0.014
LZ = BZ + H

def shell(mod, z0, z1, floor):
    zf = z0 if floor else z1 - T
    mod.box((CX, 0, zf + T/2), (L, W, T), "Red", bevel=0.004)
    za, zb = (z0 + T, z1) if floor else (z0, z1 - T)
    zm, h = (za+zb)/2, zb-za
    for s in (-1, 1):
        mod.box((CX, s*(W/2 - T/2), zm), (L, T, h), "Red")
        mod.box((CX + s*(L/2 - T/2), 0, zm), (T, W - 2*T, h), "Red")
    inset = W/2 - T - 0.001
    for s in (-1, 1):
        mod.panel((CX, s*inset, zm), (s*(L - 2*T), 0, 0), (0, 0, h), "Cream")
        mod.panel((CX + s*(L/2 - T - 0.001), 0, zm), (0, -s*(W - 2*T), 0), (0, 0, h), "Cream")
    mod.panel((CX, 0, zf + (T + 0.001 if floor else -0.001)), (L - 2*T, 0, 0), (0, (1 if floor else -1)*(W - 2*T), 0), "Alu")

def rivets(mod, z, step=0.062):
    for s in (-1, 1):
        for i in range(int(L/step)):
            mod.ball((CX - L/2 + 0.04 + i*step, s*(W/2 + 0.002), z), 0.006, "Alu")
        for i in range(int(W/step)):
            mod.ball((CX + s*(L/2 + 0.002), -W/2 + 0.045 + i*step, z), 0.006, "Alu")

def corners(mod, z0, z1):
    for sx in (-1, 1):
        for sy in (-1, 1):
            x, y = CX + sx*L/2, sy*W/2
            mod.box((x - sx*0.012, y - sy*0.012, (z0+z1)/2), (0.028, 0.028, z1-z0), "Leather", bevel=0.004)
            for z in (z0, z1):
                zc = z + (0.022 if z == z0 else -0.022)
                mod.box((x - sx*0.022, y - sy*0.001, zc), (0.048, 0.008, 0.048), "Alu", bevel=0.002)
                mod.box((x - sx*0.001, y - sy*0.022, zc), (0.008, 0.048, 0.048), "Alu", bevel=0.002)

tb = Mod("SM_Moto_Trunk_Body", (CX, 0, BZ))
shell(tb, BZ, LZ, True)
for s in (-1, 1):
    tb.panel((CX, s*(W/2 + 0.001), (BZ+LZ)/2), (-s*L, 0, 0), (0, 0, H), "Box")
    tb.panel((CX + s*(L/2 + 0.001), 0, (BZ+LZ)/2), (0, s*W, 0), (0, 0, H), "Logo")
corners(tb, BZ, LZ)
rivets(tb, BZ + 0.012)
rivets(tb, LZ - 0.012)
for x in (CX - 0.175, CX + 0.175):
    for s in (-1, 1):
        tb.box((x, s*(W/2 + 0.006), (BZ+LZ)/2), (0.032, 0.008, H), "Leather", bevel=0.002)
        tb.box((x, s*(W/2 + 0.012), LZ - 0.055), (0.042, 0.006, 0.038), "Alu", bevel=0.002)
tb.box((CX, -W/2 - 0.008, LZ - 0.035), (0.045, 0.01, 0.045), "Chrome", bevel=0.003)
tb.col.append((CX - L/2, CX + L/2, -W/2, W/2, BZ, BZ + T))
for s in (-1, 1):
    tb.col.append((CX - L/2, CX + L/2, *sorted((s*W/2, s*(W/2 - T))), BZ + T, LZ))
    tb.col.append((*sorted((CX + s*L/2, CX + s*(L/2 - T))), -W/2 + T, W/2 - T, BZ + T, LZ))

lid = Mod("SM_Moto_Trunk_Lid", (CX, W/2, LZ))
shell(lid, LZ + 0.002, LZ + LH, False)
for s in (-1, 1):
    lid.panel((CX, s*(W/2 + 0.001), LZ + LH/2 + 0.001), (-s*L, 0, 0), (0, 0, LH - 0.002), "Red")
    lid.box((CX, s*(W/2 + 0.002), LZ + 0.022), (L, 0.003, 0.008), "Cream")
    lid.box((CX + s*(L/2 + 0.002), 0, LZ + 0.022), (0.003, W, 0.008), "Cream")
corners(lid, LZ + 0.002, LZ + LH)
rivets(lid, LZ + LH - 0.012)
for x in (CX - 0.175, CX + 0.175):
    for s in (-1, 1):
        lid.box((x, s*(W/2 + 0.006), LZ + LH/2), (0.032, 0.008, LH), "Leather", bevel=0.002)
    lid.box((x, 0, LZ + LH + 0.004), (0.032, W + 0.016, 0.008), "Leather", bevel=0.002)
for x in (CX - 0.12, CX + 0.12):
    lid.tube((x - 0.035, W/2 + 0.004, LZ), (x + 0.035, W/2 + 0.004, LZ), 0.008, "Alu")
lid.box((CX, -W/2 - 0.012, LZ + 0.018), (0.035, 0.014, 0.075), "Chrome", bevel=0.005)
lid.box((CX, -W/2 - 0.022, LZ - 0.012), (0.05, 0.008, 0.012), "Chrome", bevel=0.003)
top = LZ + LH + 0.008
lid.box((CX, 0, top + 0.028), (0.44, 0.40, 0.055), "Orange", bevel=0.022)
for x in (CX - 0.13, CX + 0.13):
    lid.box((x, 0, top + 0.029), (0.028, 0.408, 0.06), "Matte", bevel=0.022)
lid.box((CX + 0.035, -0.035, top + 0.078), (0.30, 0.30, 0.04), "Carton", bevel=0.003)
lid.panel((CX + 0.035, -0.035, top + 0.0985), (0.27, 0, 0), (0, 0.27, 0), "Print")
lid.col.append((CX - L/2, CX + L/2, -W/2, W/2, LZ + LH - T, LZ + LH))

# ---------------- caja de pizza ----------------
PX = 0.36
pz = Mod("SM_PizzaBox", (CX, 0, BZ + T))
pz.box((CX, 0, BZ + T + 0.022), (PX, PX, 0.044), "Carton", bevel=0.003)
pz.panel((CX, 0, BZ + T + 0.0445), (PX - 0.03, 0, 0), (0, PX - 0.03, 0), "Print")
pz.box((CX, 0, BZ + T + 0.03), (PX + 0.004, PX + 0.004, 0.003), "Leather")
pz.col.append((CX - PX/2, CX + PX/2, -PX/2, PX/2, BZ + T, BZ + T + 0.045))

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
        fh.write("M_Moto_%s;%.4f;%.4f;%.4f;%s;%s;%s;%s\n" % (name, *lin(hexa), metal, rough, emit, tex))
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

def shot(name, loc, target, lens=55, res=(1600, 1000)):
    cam.location = loc
    cam.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens
    scene.render.resolution_x, scene.render.resolution_y = res
    scene.render.filepath = os.path.join(REN, name + ".png")
    bpy.ops.render.render(write_still=True)

pizza = built["SM_PizzaBox"][0][0]
pizza.hide_render = True
shot("01_como_la_foto", (1.9, -3.3, 1.05), (-0.12, 0, 0.66))
shot("02_lateral", (0, -5.0, 0.75), (-0.1, 0, 0.7), lens=75)
shot("03_izquierda", (-1.6, 3.2, 1.6), (-0.15, 0, 0.62))
shot("04_motor", (0.45, -1.45, 0.7), (-0.08, 0, 0.42), lens=50)
lid_ob = built["SM_Moto_Trunk_Lid"][0][0]
lid_ob.rotation_euler = (math.radians(-105), 0, 0)
pizza.hide_render = False
shot("05_cesta_abierta", (-0.35, -1.25, 2.0), (-0.8, 0.05, 1.0), lens=45)
lid_ob.rotation_euler = (0, 0, 0)

bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(ROOT, "Moto.blend"))
print("FIN")
