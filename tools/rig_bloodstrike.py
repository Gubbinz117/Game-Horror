"""Rig + animate Bloodstrike (headless Blender).

Imports the cleaned static FBX, builds an armature that matches his anatomy (two head chains,
two crossing legs, curled arm, blob foot), skins the mesh with automatic weights, keyframes
Idle / Walk / Run / Attack / Roar / Hit / Death and exports an animated FBX for Unity.

  blender -b -P tools/rig_bloodstrike.py -- --in Assets/Art/Models/bloodstrike/bloodstrike.fbx \
          --out Assets/Art/Models/bloodstrike/bloodstrike_rigged.fbx

Joint coords below are in the *original GLB* frame (height 1, centre 0); C() maps them to the FBX frame.
"""
import bpy, sys, math, random, bmesh
from mathutils import Vector, Euler, Matrix

argv = sys.argv[sys.argv.index("--") + 1:]
src = argv[argv.index("--in") + 1]; dst = argv[argv.index("--out") + 1]
FPS = 30

def C(x, z, y=-0.02):                      # GLB (x, z up, y depth) -> cleaned-FBX frame
    return Vector((2 * x, 2 * (y - 0.019), 2 * (z + 0.5)))

# name: (parent, head(x,z,y), tail(x,z,y))
BONES = {
    "Root":    (None,      (0, -0.50, 0.0),   (0, -0.44, 0.0)),
    "Pelvis":  ("Root",    (0, -0.02, -0.02), (0, 0.05, -0.02)),
    "NeckL1":  ("Pelvis",  (0, -0.02, -0.02), (-0.10, 0.12, -0.04)),
    "NeckL2":  ("NeckL1",  (-0.10, 0.12, -0.04), (-0.20, 0.27, -0.10)),
    "HeadL":   ("NeckL2",  (-0.20, 0.27, -0.10), (-0.22, 0.46, -0.15)),
    "NeckR1":  ("Pelvis",  (0, -0.02, -0.02), (0.06, 0.13, -0.04)),
    "NeckR2":  ("NeckR1",  (0.06, 0.13, -0.04), (0.13, 0.27, -0.10)),
    "HeadR":   ("NeckR2",  (0.13, 0.27, -0.10), (0.15, 0.46, -0.15)),
    "ThighA":  ("Pelvis",  (0, -0.02, -0.02), (0.18, -0.22, -0.02)),
    "ShinA":   ("ThighA",  (0.18, -0.22, -0.02), (0.24, -0.30, -0.02)),
    "PasternA":("ShinA",   (0.24, -0.30, -0.02), (0.30, -0.38, -0.02)),
    "FootA":   ("PasternA",(0.30, -0.38, -0.02), (0.38, -0.47, -0.04)),
    "ToeA":    ("FootA",   (0.38, -0.47, -0.04), (0.41, -0.485, -0.09)),
    "ThighB":  ("Pelvis",  (0, -0.02, -0.02), (-0.17, -0.22, -0.02)),
    "ShinB":   ("ThighB",  (-0.17, -0.22, -0.02), (-0.25, -0.30, -0.02)),
    "PasternB":("ShinB",   (-0.25, -0.30, -0.02), (-0.31, -0.38, -0.02)),
    "FootB":   ("PasternB",(-0.31, -0.38, -0.02), (-0.40, -0.47, -0.04)),
    "ToeB":    ("FootB",   (-0.40, -0.47, -0.04), (-0.43, -0.485, -0.09)),
    "Arm1":    ("NeckR1",  (0.08, 0.06, -0.02), (0.24, 0.15, -0.02)),
    "Hand":    ("Arm1",    (0.24, 0.15, -0.02), (0.38, 0.10, -0.02)),
    "Blob":    ("Root",    (0, -0.36, -0.05), (0, -0.47, -0.05)),
    "Puddle":  (None,      (0, -0.499, 0.019), (0, -0.45, 0.019)),     # un-parented: scaled 0 <-> 1 by Death / Spawn
}

# --- blood helper bones (un-parented): 6 stacked slabs of the standing blood blob, and thin streaks that run down his body
GOO_H, GOO_N = 2.6, 6
for _i in range(GOO_N):
    _hg = _i * GOO_H / (GOO_N - 1) / 2 - 0.5
    BONES["Goo%d" % _i] = (None, (0, _hg, 0.019), (0, _hg + 0.04, 0.019))
DRIPS = []        # (x, y, z_top) in metres; angle around the body, start frame
for _k, (_a, _zt, _f0) in enumerate([]):          # (rigid streak meshes removed: blood drips are now a particle system in Unity)
    _r = 0.34 + 0.1 * math.sin(_k * 2.1)
    DRIPS.append((_r * math.cos(_a), _r * math.sin(_a), _zt, _f0))
    BONES["Drip%d" % _k] = (None, (_r * math.cos(_a) / 2, _zt / 2 - 0.5, _r * math.sin(_a) / 2 + 0.019), (_r * math.cos(_a) / 2, _zt / 2 - 0.48, _r * math.sin(_a) / 2 + 0.019))
HELP = [n for n in BONES if n == "Puddle" or n.startswith("Goo") or n.startswith("Drip")]

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=src)
mesh = [o for o in bpy.context.scene.objects if o.type == "MESH"][0]
bpy.context.scene.render.fps = FPS

# ---------- armature
arm_data = bpy.data.armatures.new("BloodstrikeRig")
rig = bpy.data.objects.new("Armature", arm_data)
bpy.context.scene.collection.objects.link(rig)
bpy.context.view_layer.objects.active = rig; rig.select_set(True)
bpy.ops.object.mode_set(mode="EDIT")
eb = {}
for name, (par, h, t) in BONES.items():
    b = arm_data.edit_bones.new(name)
    b.head, b.tail = C(h[0], h[1], h[2]), C(t[0], t[1], t[2])
    b.roll = 0
    eb[name] = b
for name, (par, h, t) in BONES.items():
    if par: eb[name].parent = eb[par]; eb[name].use_connect = False
bpy.ops.object.mode_set(mode="OBJECT")

# ---------- skin
bpy.ops.object.select_all(action="DESELECT")
mesh.select_set(True); rig.select_set(True); bpy.context.view_layer.objects.active = rig
for _n in HELP: rig.data.bones[_n].use_deform = False      # keep helper bones out of the body's auto-weights
bpy.ops.object.parent_set(type="ARMATURE_AUTO")
for _n in HELP: rig.data.bones[_n].use_deform = True
# the Puddle / Goo bones must only ever drive their own meshes: strip their share from the body and re-normalise
for gname in HELP:
    pg = mesh.vertex_groups.get(gname)
    if pg:
        pi = pg.index
        leak = sum(1 for v in mesh.data.vertices if any(g.group == pi and g.weight > 0.02 for g in v.groups))
        print("body vertices that had", gname, "weight (removed):", leak)
        mesh.vertex_groups.remove(pg)
bpy.ops.object.select_all(action="DESELECT"); mesh.select_set(True); bpy.context.view_layer.objects.active = mesh
bpy.ops.object.vertex_group_normalize_all(group_select_mode="ALL", lock_active=False)
bpy.context.view_layer.objects.active = rig
vg = {v.name for v in mesh.vertex_groups}
empty = [n for n in BONES if n not in vg and n not in HELP]
print("weighted groups:", len(vg), "unweighted bones:", empty)
unw = sum(1 for v in mesh.data.vertices if not any(g.weight > 0.001 for g in v.groups))
print("vertices with no weight:", unw, "of", len(mesh.data.vertices))

# ---------- head appendages: the thin hanging drips AND the curled tendrils around the heads are meant to be blood, not solid
# shapes. They are found by THICKNESS (a ray cast inward through the surface: head/neck are thick, tendrils and drips are thin)
# and collapsed into the skin underneath. Their old positions go to scratch/head_appendages.json so flowing blood can start there.
import os, json, bmesh as _bm
from mathutils.bvhtree import BVHTree
from mathutils import kdtree
def head_appendages(apply, thin=0.11, near_r=(1.05, 2.3)):
    bm = _bm.new(); bm.from_mesh(mesh.data); bm.verts.ensure_lookup_table(); bm.normal_update(); dl = bm.verts.layers.deform.verify()
    tree = BVHTree.FromBMesh(bm)
    heads = {}
    for head in ("HeadL", "HeadR"):
        gi = mesh.vertex_groups[head].index
        hv = [v for v in bm.verts if v[dl].get(gi, 0) > 0.5]
        xs = sorted(v.co.x for v in hv); ys = sorted(v.co.y for v in hv); zs = sorted(v.co.z for v in hv)
        c = Vector((xs[len(xs) // 2], ys[len(ys) // 2], zs[len(zs) // 2]))
        d = sorted((v.co - c).length for v in hv); heads[head] = (c, d[int(len(d) * 0.8)])
    def thickness(v):
        n = v.normal
        if n.length < 1e-6: return 9.0
        hit = tree.ray_cast(v.co - n * 1e-3, -n, 0.5)
        return hit[3] if hit[0] is not None else 9.0
    owner = {}
    for v in bm.verts:                                            # which head a vertex belongs to (nearest in head radii), if within range
        best = min(heads.items(), key=lambda kv: (v.co - kv[1][0]).length / kv[1][1])
        rr = (v.co - best[1][0]).length / best[1][1]
        if near_r[0] < rr < near_r[1]: owner[v] = best[0]
    thin_set = {v for v in owner if thickness(v) < thin}
    seen, comps = set(), []
    for v in thin_set:
        if v in seen: continue
        comp = []; stack = [v]; seen.add(v)
        while stack:
            u = stack.pop(); comp.append(u)
            for e in u.link_edges:
                w = e.other_vert(u)
                if w in thin_set and w not in seen: seen.add(w); stack.append(w)
        comps.append(comp)
    comps = [c_ for c_ in comps if len(c_) >= 6]
    comps.sort(key=len, reverse=True)
    report = []
    print("  thin (< %.0f cm) clusters near the heads: %d" % (thin * 100, len(comps)))
    for comp in comps:
        head = owner[comp[0]]; c, R = heads[head]
        reach = max((v.co - c).length for v in comp) / R
        tip = max(comp, key=lambda v: (v.co - c).length).co; lowest = min(comp, key=lambda v: v.co.z).co
        print("     %s cluster verts=%4d reach=%.2f x R  tipDrop=%.2f x R" % (head, len(comp), reach, (c.z - lowest.z) / R))
        report.append({"head": head, "verts": len(comp), "reach": round(reach, 2), "tip": [round(x, 3) for x in tip], "lowest": [round(x, 3) for x in lowest],
                       "centre": [round(x, 3) for x in c], "radius": round(R, 3)})
    total = 0
    if apply and comps:
        kd = kdtree.KDTree(len(bm.verts)); allthin = {v for comp in comps for v in comp}
        for v in bm.verts:
            if v not in allthin: kd.insert(v.co, v.index)
        kd.balance()
        for v in allthin:
            co, idx, dist = kd.find(v.co); v.co = co.copy(); total += 1      # collapse onto the nearest solid skin
        bm.to_mesh(mesh.data); mesh.data.update()
    bm.free(); print("  appendages: %d clusters, collapsed verts: %d" % (len(report), total))
    out = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(dst)), "..", "..", "..", "..", "scratch"))
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, "head_appendages.json"), "w") as f: json.dump(report, f, indent=1)
print("head appendage analysis:")
head_appendages(os.environ.get("STRANDS", "apply") == "apply")

# ---------- blood puddle (own bone, hidden unless Death/Spawn scale it up)
def make_puddle():
    random.seed(7); ph = [random.random() * 6.28 for _ in range(4)]
    seg, rings, R0 = 64, 8, 1.5
    bm = bmesh.new(); centre = bm.verts.new((0, 0, 0.02)); rv = []
    for i in range(1, rings + 1):
        row = []
        for k in range(seg):
            th = 2 * math.pi * k / seg
            Rth = R0 * (1 + 0.14 * math.sin(3 * th + ph[0]) + 0.09 * math.sin(5 * th + ph[1]) + 0.05 * math.sin(9 * th + ph[2]))
            r = Rth * i / rings
            row.append(bm.verts.new((r * math.cos(th), r * math.sin(th), 0.002 + 0.016 * (1 - (i / rings) ** 2))))
        rv.append(row)
    for k in range(seg): bm.faces.new((centre, rv[0][k], rv[0][(k + 1) % seg]))
    for i in range(rings - 1):
        for k in range(seg): bm.faces.new((rv[i][k], rv[i + 1][k], rv[i + 1][(k + 1) % seg], rv[i][(k + 1) % seg]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new("PuddleMesh"); bm.to_mesh(me); bm.free()
    uvl = me.uv_layers.new(name="UVMap")
    for l in me.loops:
        v = me.vertices[l.vertex_index].co; uvl.data[l.index].uv = (v.x / 2.6 + 0.5, v.y / 2.6 + 0.5)
    ob = bpy.data.objects.new("PuddleMesh", me); bpy.context.scene.collection.objects.link(ob)
    mat = bpy.data.materials.new("Puddle"); mat.diffuse_color = (0.25, 0, 0, 1); me.materials.append(mat)
    vg = ob.vertex_groups.new(name="Puddle"); vg.add(list(range(len(me.vertices))), 1.0, "REPLACE")
    ob.parent = rig; ob.modifiers.new("Armature", "ARMATURE").object = rig
make_puddle()

def make_goo():
    """A tall lumpy blob of blood about his height: wide trumpet base that melts into the puddle, a narrow rounded top.
    Skinned across 6 stacked slab bones so the blood can drain from the top down instead of just deflating."""
    random.seed(11); ph = [random.random() * 6.28 for _ in range(4)]
    seg, rings, H, R = 48, 40, GOO_H, 1.22
    bm = bmesh.new(); base = bm.verts.new((0, 0, 0.01)); rv = []
    for i in range(0, rings):
        t = (i / rings) ** 1.6; z = 0.01 + (H - 0.01) * t
        col = max(0.0, 1 - (2 * t - 1) ** 2) ** 0.4 * (1 - 0.3 * t ** 1.8)    # rounded, tapering toward the top
        flare = 1.45 * math.exp(-t * 11)
        prof = col + flare
        row = []
        for k in range(seg):
            th = 2 * math.pi * k / seg
            lump = 1 + 0.07 * math.sin(3 * th + ph[0] + 7 * t) + 0.05 * math.sin(5 * th + ph[1] - 11 * t) + 0.03 * math.sin(8 * th + ph[2] + 5 * t)
            if i == 0: lump = 1 + 0.14 * math.sin(3 * th + 1.3) + 0.09 * math.sin(5 * th + 2.1)
            row.append(bm.verts.new((R * prof * lump * math.cos(th), R * prof * lump * math.sin(th), z)))
        rv.append(row)
    top = bm.verts.new((0, 0, H))
    for k in range(seg):
        bm.faces.new((base, rv[0][(k + 1) % seg], rv[0][k])); bm.faces.new((top, rv[-1][k], rv[-1][(k + 1) % seg]))
    for i in range(len(rv) - 1):
        for k in range(seg): bm.faces.new((rv[i][k], rv[i][(k + 1) % seg], rv[i + 1][(k + 1) % seg], rv[i + 1][k]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new("GooMesh"); bm.to_mesh(me); bm.free()
    for poly in me.polygons: poly.use_smooth = True
    uvl = me.uv_layers.new(name="UVMap")
    for l in me.loops:
        v = me.vertices[l.vertex_index].co; uvl.data[l.index].uv = (math.atan2(v.y, v.x) / 6.283 + 0.5, v.z / H)
    ob = bpy.data.objects.new("GooMesh", me); bpy.context.scene.collection.objects.link(ob)
    mat = bpy.data.materials.new("Goo"); mat.diffuse_color = (0.25, 0, 0, 1); me.materials.append(mat)
    groups = [ob.vertex_groups.new(name="Goo%d" % i) for i in range(GOO_N)]
    sl = H / (GOO_N - 1)
    for v in me.vertices:                                   # hat-function weights between neighbouring slab bones
        j = min(int(max(v.co.z, 0) / sl), GOO_N - 2); f = (v.co.z - j * sl) / sl
        groups[j].add([v.index], 1 - f, "REPLACE"); groups[j + 1].add([v.index], f, "REPLACE")
    ob.parent = rig; ob.modifiers.new("Armature", "ARMATURE").object = rig
make_goo()

def make_drips():
    """Thin streaks of blood that run down his body once the blob level has dropped past them. One bone each."""
    bm = bmesh.new(); owner = {}
    for k, (x, y, zt, f0) in enumerate(DRIPS):
        rings, seg, Ld = 10, 8, 0.6; rows = []
        for i in range(rings + 1):
            zl = -Ld * i / rings
            r = 0.04 * (1 + 0.9 * math.exp(-((zl + Ld * 0.92) / 0.07) ** 2)) * (0.45 + 0.55 * min(1, (i / rings) * 4))   # drop at the tip, thin neck above
            rows.append([bm.verts.new((x + r * math.cos(2 * math.pi * j / seg), y + r * math.sin(2 * math.pi * j / seg), zt + zl)) for j in range(seg)])
        cap = bm.verts.new((x, y, zt - Ld - 0.05)); top = bm.verts.new((x, y, zt))
        for j in range(seg):
            bm.faces.new((top, rows[0][j], rows[0][(j + 1) % seg])); bm.faces.new((cap, rows[-1][(j + 1) % seg], rows[-1][j]))
        for i in range(rings):
            for j in range(seg): bm.faces.new((rows[i][j], rows[i + 1][j], rows[i + 1][(j + 1) % seg], rows[i][(j + 1) % seg]))
        for v in [cap, top] + [v for r_ in rows for v in r_]: owner[v] = k
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    idx = {v.index: owner[v] for v in bm.verts}
    me = bpy.data.meshes.new("DripMesh"); bm.to_mesh(me); bm.free()
    for poly in me.polygons: poly.use_smooth = True
    ob = bpy.data.objects.new("DripMesh", me); bpy.context.scene.collection.objects.link(ob)
    me.materials.append(bpy.data.materials.get("Goo"))
    groups = [ob.vertex_groups.new(name="Drip%d" % k) for k in range(len(DRIPS))]
    for vi, k in idx.items(): groups[k].add([vi], 1.0, "REPLACE")
    ob.parent = rig; ob.modifiers.new("Armature", "ARMATURE").object = rig

# ---------- animation helpers
bpy.context.view_layer.objects.active = rig
bpy.ops.object.mode_set(mode="POSE")
pb = rig.pose.bones
for p in pb: p.rotation_mode = "QUATERNION"
RB = {n: rig.data.bones[n].matrix_local.to_3x3() for n in BONES}      # rest orientation (armature space)

def key(frame, rots=None, locs=None, scales=None):
    """rots: {bone: (rx,ry,rz) deg, WORLD axes}; locs: {bone: (dx,dy,dz) m}; scales: {bone: (sx,sy,sz) in rest-frame axes,
    applied before the rotation}. The Puddle bone is hidden (scale ~0) unless a scale is given."""
    rots, locs, scales = rots or {}, locs or {}, scales or {}
    for n, p in pb.items():
        r = rots.get(n, (0, 0, 0)); l = locs.get(n, (0, 0.0, 0) if n in HELP else (0, 0, 0))
        sw = scales.get(n, (0.001, 0.001, 0.001) if n in HELP else (1, 1, 1))
        Rw = Euler([math.radians(a) for a in r], "XYZ").to_matrix()
        p.rotation_quaternion = (RB[n].inverted() @ Rw @ RB[n]).to_quaternion()
        p.location = RB[n].inverted() @ Vector(l)
        M = RB[n].inverted() @ Matrix.Diagonal(Vector(sw)) @ RB[n]
        p.scale = (abs(M[0][0]), abs(M[1][1]), abs(M[2][2]))
        p.keyframe_insert("rotation_quaternion", frame=frame)
        p.keyframe_insert("location", frame=frame)
        p.keyframe_insert("scale", frame=frame)

def new_action(name):
    for p in pb: p.rotation_quaternion = (1, 0, 0, 0); p.location = (0, 0, 0); p.scale = (1, 1, 1)
    act = bpy.data.actions.new(name); act.use_fake_user = True
    rig.animation_data_create().action = act
    return act

S = math.sin; Cs = math.cos; PI = math.pi

def loop(name, frames, fn, step=3):
    new_action(name)
    for f in range(0, frames + 1, step):
        t = 2 * PI * f / frames
        rots, locs = fn(t)
        key(f + 1, rots, locs)
    bpy.context.scene.frame_start, bpy.context.scene.frame_end = 1, frames + 1

# ---- Idle: slow breathing, heads looking around independently
def idle(t):
    return ({"Pelvis": (1.5 * S(t), 0, 1.5 * S(t + 1)),
             "NeckL2": (3 * S(t + 1), 0, 4 * S(t)), "HeadL": (5 * S(t + 2), 0, 8 * S(t + 0.5)),
             "NeckR2": (3 * S(t + 3), 0, -4 * S(t)), "HeadR": (5 * S(t + 4), 0, 8 * S(t + 2.5)),
             "Arm1": (0, 0, 5 * S(t)), "Hand": (0, 0, 10 * S(t + 1)),
             "Blob": (0, 0, 3 * S(2 * t))},
            {"Pelvis": (0, 0, 0.015 * S(t))})
loop("Idle", 90, idle)

# ---- Walk / Run: alternating legs, bob, counter-rolling heads
def gait(amp, lean, bob, arm):
    def fn(t):
        lift_a, lift_b = max(0, -S(t)), max(0, S(t))
        return ({"Pelvis": (lean, 4 * S(t) * amp / 28, 5 * Cs(t) * amp / 28),
                 "ThighA": (amp * S(t), 0, 0), "ShinA": (-amp * 0.9 * lift_a, 0, 0), "FootA": (amp * 0.3 * S(t), 0, 0),
                 "ThighB": (-amp * S(t), 0, 0), "ShinB": (-amp * 0.9 * lift_b, 0, 0), "FootB": (-amp * 0.3 * S(t), 0, 0),
                 "NeckL1": (-lean * 0.6, 0, 0), "NeckR1": (-lean * 0.6, 0, 0),
                 "HeadL": (-lean * 0.4 + 4 * S(2 * t), 0, -8 * S(t)), "HeadR": (-lean * 0.4 + 4 * S(2 * t + 1), 0, 8 * Cs(t)),
                 "Arm1": (0, 0, arm * S(t)), "Hand": (0, 0, arm * 0.8 * S(t + 1)),
                 "Blob": (0, 0, 6 * S(2 * t))},
                {"Pelvis": (0, 0, bob * abs(S(t)) - bob / 2)})
    return fn

def planted(t, cfg, zs=None):
    """Planted-foot walk. Each ankle is placed on the floor and slides back at exactly the ground speed (no scuffing);
    a 2-bone IK (thigh + lower leg) finds the hip/knee angles; the hips dip on foot-strike and rise over the planted leg."""
    ph = t / (2 * PI)
    L1, L2, AH, HIP0 = 0.40, 0.32, 0.24, 0.96     # (the toe bone sits 7.5 cm above the sole, so a flat foot has its ankle at 0.24)          # thigh, lower leg, ankle height on the floor, rest hip height (m)
    Z0, Z1, LIFT, DUTY, LEAN, HIP, BOB, NECK, ARM = cfg      # foot lands AHEAD of the hip and never trails far behind
    ZS = zs or {}
    smooth = lambda u: u * u * (3 - 2 * u)
    def leg(phi, Z0, Z1):                                       # -> ankle (z, y) relative to ground/hip-origin, lift 0..1, push-off 0..1
        phi %= 1.0
        sw = 1 - DUTY
        if phi < sw:                                    # swing: peel off, rise, carry forward, set down
            u = phi / sw; return (Z1 + (Z0 - Z1) * smooth(u), AH + LIFT * math.sin(PI * u)), math.sin(PI * u), 0.0
        u = (phi - sw) / DUTY                           # stance: foot glued to floor, travelling back with the ground
        return (Z0 + (Z1 - Z0) * u, AH), 0.0, max(0.0, (u - 0.75) / 0.25)
    MID = (1 - DUTY + 1) / 2                         # phase of mid-stance for leg A
    bob = BOB * Cs(4 * PI * (ph - (MID - 0.5)))             # peaks over each planted leg, lowest at foot-strike
    hip = HIP + bob
    def solve(pre, phi):
        (z, y), l, po = leg(phi, *ZS.get(pre, (Z0, Z1)))
        dy = y - hip; d = min(math.hypot(z, dy), (L1 + L2) * 0.985)
        k = math.acos(max(-1, min(1, (d * d - L1 * L1 - L2 * L2) / (2 * L1 * L2))))          # knee fold
        a1 = math.atan2(z, -dy) + math.atan2(L2 * math.sin(k), L1 + L2 * math.cos(k))        # hip swing
        a1d, kd = math.degrees(a1), math.degrees(k)
        return {"Thigh" + pre: (-a1d - LEAN, 0, 0),           # pelvis leans forward; thigh counter-rotates so the leg geometry is unchanged
                
                "Shin" + pre: (1.3 * kd, 0, 0), "Pastern" + pre: (-0.3 * kd, 0, 0),         # zig-zag lower leg
                "Foot" + pre: (a1d - kd + 18 * po - 10 * l, 0, 0),                           # keeps the sole flat on the floor
                "Toe" + pre: (24 * po, 0, 0)}
    rots = {"Pelvis": (LEAN, 1.5 * S(2 * t), 2.5 * Cs(2 * t + 1)),
            "NeckL1": (NECK, 0, 2), "NeckR1": (NECK, 0, -2),
            "HeadL": (4 * S(t + 1), 0, 8 * S(t + 0.5)), "HeadR": (4 * S(t + 3), 0, 8 * S(t + 2.9)),
            "Arm1": (0, 0, ARM * S(t)), "Hand": (0, 0, 1.6 * ARM * S(t + 1)), "Blob": (0, 0, 3 * S(2 * t))}
    rots.update(solve("A", ph)); rots.update(solve("B", ph + 0.5))
    return rots, {"Pelvis": (0.035 * S(2 * PI * (ph - (MID - 0.25))), 0, hip - HIP0)}
#            Z0 (ahead)  Z1 (behind)  lift  duty  lean  hip   bob   neck  arm
WALK_CFG = (0.38, -0.12, 0.17, 0.60, 12, 0.835, 0.040, 8, 5)       # 2.0 s cycle -> 0.42 m/s
RUN_CFG = (0.42, -0.25, 0.22, 0.50, 20, 0.775, 0.050, 10, 12)      # 1.0 s cycle, same planted-foot weight -> 1.34 m/s
BACK_CFG = (0.38, -0.12, 0.15, 0.60, 5, 0.835, 0.035, 2, 4)        # the walk played backwards: foot lands behind, slides forward under him
TURN_CFG = (0, 0, 0.11, 0.60, 0, 0.875, 0.02, 0, 2)                # pivot on the spot, 80 deg/s: feet sweep in opposite directions
TURN_R = {"B": (-0.27, 0.27), "A": (0.27, -0.27)}                 # (leg A is his left, leg B his right)
TURN_L = {"A": (-0.27, 0.27), "B": (0.27, -0.27)}
loop("Walk", 60, lambda t: planted(t, WALK_CFG), step=2)
loop("WalkBack", 60, lambda t: planted(2 * PI - t, BACK_CFG), step=2)
loop("TurnR", 24, lambda t: planted(t, TURN_CFG, TURN_R), step=2)
loop("TurnL", 24, lambda t: planted(t, TURN_CFG, TURN_L), step=2)
loop("Run", 30, lambda t: planted(t, RUN_CFG), step=2)

# ---- one-shot helper
def shot(name, pose_list, last_hold=0):
    new_action(name)
    for it in pose_list: key(it[0], it[1], it[2], it[3] if len(it) > 3 else None)
    bpy.context.scene.frame_start = 1; bpy.context.scene.frame_end = pose_list[-1][0]

rest = ({}, {})

def interp_pose(pl, f):
    """Smoothly interpolate the key poses (frame, rots, locs) at frame f."""
    i = len(pl) - 2
    for j in range(len(pl) - 1):
        if pl[j][0] <= f <= pl[j + 1][0]: i = j; break
    f0, f1 = pl[i][0], pl[i + 1][0]; u = min(1.0, max(0.0, (f - f0) / (f1 - f0) if f1 > f0 else 1.0)); u = u * u * (3 - 2 * u)
    out = []
    for k in (1, 2):
        a, b = pl[i][k], pl[i + 1][k]; d = {}
        for n in set(a) | set(b):
            va, vb = a.get(n, (0, 0, 0)), b.get(n, (0, 0, 0)); d[n] = tuple(x + (y - x) * u for x, y in zip(va, vb))
        out.append(d)
    return out

def table(tb, f):
    """(frame, dz, lift) rows -> linearly interpolated (dz, lift) at frame f"""
    if not tb: return 0.0, 0.0
    if f <= tb[0][0]: return tb[0][1], tb[0][2]
    for (f0, z0, l0), (f1, z1, l1) in zip(tb, tb[1:]):
        if f0 <= f <= f1:
            u = (f - f0) / (f1 - f0); u = u * u * (3 - 2 * u); return z0 + (z1 - z0) * u, l0 + (l1 - l0) * u
    return tb[-1][1], tb[-1][2]

def pin_legs(rots, locs, f, steps):
    """Keep both feet planted at their rest spots on the floor (or following the step table) while the pelvis moves/leans."""
    L1, L2, AH0, HIP0 = 0.40, 0.32, 0.24, 0.96
    tilt = rots.get("Pelvis", (0, 0, 0))[0]
    fwd = -locs.get("Pelvis", (0, 0, 0))[1]; vert = min(0.0, locs.get("Pelvis", (0, 0, 0))[2])
    for pre in ("A", "B"):
        dz, lift = table((steps or {}).get(pre), f)
        z = dz - fwd; dy = (AH0 + lift) - (HIP0 + vert)
        d = min(math.hypot(z, dy), (L1 + L2) * 0.985)
        k = math.acos(max(-1, min(1, (d * d - L1 * L1 - L2 * L2) / (2 * L1 * L2))))
        a1 = math.atan2(z, -dy) + math.atan2(L2 * math.sin(k), L1 + L2 * math.cos(k)); a1d, kd = math.degrees(a1), math.degrees(k)
        rots["Thigh" + pre] = (-a1d - tilt, 0, 0); rots["Shin" + pre] = (1.3 * kd, 0, 0); rots["Pastern" + pre] = (-0.3 * kd, 0, 0)
        rots["Foot" + pre] = (a1d - kd - 8 * min(1, lift * 10), 0, 0); rots["Toe" + pre] = (0, 0, 0)

def pinned(name, pose_list, steps=None):
    """Like shot(), but sampled every 2 frames with the feet pinned to the floor."""
    new_action(name); last = pose_list[-1][0]
    for f in list(range(1, last, 2)) + [last]:
        rots, locs = interp_pose(pose_list, f); rots, locs = dict(rots), dict(locs)
        pin_legs(rots, locs, f, steps); key(f, rots, locs)
    bpy.context.scene.frame_start = 1; bpy.context.scene.frame_end = last

# ---- Attack: wind up, lunge, double-headed bite, swipe, recover
pinned("Attack", [
    (1, *rest),
    (10, {"Pelvis": (-12, 0, 0), "NeckL1": (-14, 0, 0), "NeckR1": (-14, 0, 0), "HeadL": (-30, 0, -8), "HeadR": (-30, 0, 8),
          "Arm1": (0, 0, 40), "Hand": (0, 0, 30), "ThighA": (-8, 0, 0), "ThighB": (8, 0, 0)}, {"Pelvis": (0, 0.06, -0.03)}),
    # left head bites first while the right head holds back...
    (16, {"Pelvis": (30, 0, 6), "NeckL1": (34, 0, 0), "NeckL2": (22, 0, 0), "HeadL": (40, 0, 8),
          "NeckR1": (4, 0, 0), "HeadR": (-16, 0, -6), "Arm1": (0, 0, -75), "Hand": (0, 0, -40),
          "ThighA": (20, 0, 0), "ThighB": (-14, 0, 0)}, {"Pelvis": (0, -0.26, -0.06)}),
    # ...then the right head snaps in as the left recoils
    (24, {"Pelvis": (32, 0, -6), "NeckR1": (34, 0, 0), "NeckR2": (22, 0, 0), "HeadR": (40, 0, -8),
          "NeckL1": (6, 0, 0), "HeadL": (-10, 0, 10), "Arm1": (0, 0, -55), "Hand": (0, 0, -25),
          "ThighA": (18, 0, 0), "ThighB": (-12, 0, 0)}, {"Pelvis": (0, -0.30, -0.06)}),
    (32, {"Pelvis": (12, 0, 0), "NeckL1": (-4, 0, 0), "NeckR1": (6, 0, 0), "HeadL": (6, 0, 4), "HeadR": (10, 0, -4)}, {"Pelvis": (0, -0.1, 0)}),
    (48, *rest)],
    steps={"A": [(1, 0, 0), (10, 0, 0), (14, 0.10, 0.10), (18, 0.28, 0.0), (36, 0.28, 0.0), (42, 0.14, 0.08), (48, 0, 0)]})   # left foot steps into the lunge

# ---- Roar: rear back, both heads thrown up and shaking
def roar_pose(shake):
    return {"Pelvis": (-16, 0, 0), "NeckL1": (-16, 0, 0), "NeckR1": (-16, 0, 0), "NeckL2": (-10, 0, 0), "NeckR2": (-10, 0, 0),
            "HeadL": (-38, 0, 12 * shake), "HeadR": (-38, 0, -12 * shake), "Arm1": (0, 0, 55), "Hand": (0, 0, 35 * shake),
            "ThighA": (-6, 0, 0), "ThighB": (6, 0, 0)}
pinned("Roar", [(1, *rest), (12, roar_pose(0), {"Pelvis": (0, 0.05, 0.04)})] +
     [(12 + 4 * i, roar_pose(1 if i % 2 else -1), {"Pelvis": (0, 0.05, 0.04)}) for i in range(1, 9)] +
     [(54, roar_pose(0), {"Pelvis": (0, 0.05, 0.04)}), (70, *rest)])

# ---- Hit reaction
pinned("Hit", [(1, *rest),
             (5, {"Pelvis": (-14, 0, 4), "NeckL1": (-10, 0, 0), "NeckR1": (-10, 0, 0), "HeadL": (-22, 0, 14), "HeadR": (-22, 0, -14),
                  "Arm1": (0, 0, 25)}, {"Pelvis": (0, 0.14, 0)}),
             (12, {"Pelvis": (-6, 0, 2), "HeadL": (-8, 0, 5), "HeadR": (-8, 0, -5)}, {"Pelvis": (0, 0.05, 0)}),
             (20, *rest)])

# ---- Death: stays upright and melts straight down into a spreading puddle of blood
P = lambda v: {"Puddle": (v, v, v)}
Sq = lambda w, h, **kw: dict({"Root": (w, w, h)}, **kw)          # squash: width, height
slump = lambda k: {"NeckL1": (25 * k, 0, 0), "NeckR1": (22 * k, 0, 0), "NeckL2": (20 * k, 0, 0), "NeckR2": (16 * k, 0, 0),
                   "HeadL": (30 * k, 0, 14 * k), "HeadR": (26 * k, 0, -16 * k), "Pelvis": (6 * k, 0, 3 * k),
                   "ThighA": (-8 * k, 0, 0), "ThighB": (8 * k, 0, 0), "ShinA": (14 * k, 0, 0), "ShinB": (12 * k, 0, 0),
                   "Arm1": (0, 0, -30 * k), "Hand": (0, 0, -40 * k)}
shot("Death", [(1, *rest),
    (10, slump(0.3), {"Pelvis": (0, 0, -0.04)}, dict(P(0.25))),
    (30, slump(0.7), {"Pelvis": (0, 0, -0.1)}, dict(Sq(1.04, 0.82), **P(0.55))),
    (46, slump(0.9), {}, dict(Sq(1.14, 0.68), **P(0.75))),
    (62, slump(1.0), {}, dict(Sq(1.32, 0.44), **P(0.95))),
    (80, slump(1.0), {}, dict(Sq(1.5, 0.24), **P(1.1))),
    (96, slump(1.0), {}, dict(Sq(1.62, 0.1), **P(1.14))),
    (110, slump(1.0), {}, dict(Sq(1.7, 0.03), **P(1.15))),
    (122, slump(1.0), {}, dict(Sq(1.7, 0.001), **P(1.15)))])

# ---- Spawn: the puddle swells into a mound that climbs into a tapered blood blob about his height (he is hidden inside);
#      then the level falls, the top thins and runs, the base bulges and pools, streaks run down his body, he is revealed.
SP = [  # frame, rise q, drain p, width w, taper, body shown, puddle size, slump
    (1, 0.03, 0, 0.9, 0.0, 0, 0.05, 0), (14, 0.03, 0, 0.9, 0.0, 0, 0.9, 0), (22, 0.03, 0, 0.9, 0.0, 0, 1.15, 0),
    (38, 0.4, 0, 0.95, 0.4, 0, 1.12, 0), (52, 0.8, 0, 0.92, 0.5, 0, 1.1, 0), (64, 1.02, 0, 0.97, 0.5, 0, 1.08, 0),
    (68, 1.0, 0, 1.0, 0.5, 1, 1.08, 0.35), (80, 1.04, 0, 0.97, 0.5, 1, 1.1, 0.35),
    (98, 1.0, 0.25, 1.0, 0.5, 1, 1.12, 0.3), (116, 1.0, 0.55, 1.05, 0.5, 1, 1.18, 0.15),
    (132, 1.0, 0.85, 1.1, 0.5, 1, 1.2, 0), (142, 1.0, 1.0, 1.13, 0.5, 1, 1.2, 0), (160, 1.0, 1.0, 1.13, 0.5, 1, 0.001, 0)]
def sp_at(f):
    for (f0, *a0), (f1, *a1) in zip(SP, SP[1:]):
        if f0 <= f <= f1:
            u = (f - f0) / (f1 - f0); return [x + (y - x) * u for x, y in zip(a0, a1)]
    return SP[-1][1:]
def goo_pose(f):
    q, p, w, tip, body, pud, sl = sp_at(f)
    hidden = f <= 14 or f >= 144
    sc, lc = {}, {}
    for i in range(GOO_N):
        u = i / (GOO_N - 1); h = i * GOO_H / (GOO_N - 1)
        lf = (1 - p) ** 1.5                                           # the blood level falls fast at first, then slowly (viscous)
        Z = h * q * lf
        s_xy = w * (1 - tip * u * 0.5 * (1 - min(q, 1)) ) * (1 + 0.22 * p * (1 - u)) * max(0.03, 1 - 1.3 * p * u ** 1.3)   # top thins and runs, base bulges
        s_xy *= 1 + 0.03 * math.sin(f * 0.35 + i * 1.7) * (1 - p)                                                          # slosh
        if hidden: s_xy, Z = 0.001, 0.0
        sc["Goo%d" % i] = (s_xy, s_xy, 1.0); lc["Goo%d" % i] = (0, 0, Z - h)
    return sc, lc, body, pud, sl
def drip_pose(f):
    sc, lc = {}, {}
    for k, (x, y, zt, f0) in enumerate(DRIPS):
        tau = (f - f0) / 40.0
        if tau <= 0 or tau >= 1: sc["Drip%d" % k] = (0.001, 0.001, 0.001); continue
        grow = min(1, tau / 0.25); fall = max(0, (tau - 0.25) / 0.65); fall = fall * fall * (3 - 2 * fall)
        sz = grow * (1 - 0.55 * fall); 
        sc["Drip%d" % k] = (1.0, 1.0, max(0.001, sz)) if tau < 0.93 else (0.001, 0.001, 0.001)
        lc["Drip%d" % k] = (0, 0, -(zt - 0.3) * fall)
    return sc, lc
new_action("Spawn")
for f in list(range(1, 160, 2)) + [160]:
    gs, gl, body, pud, sl = goo_pose(f); ds, dl = drip_pose(f)
    sc = {"Root": (max(0.001, body),) * 3, "Puddle": (pud, pud, pud)}; sc.update(gs); sc.update(ds)
    lc = dict(gl); lc.update(dl)
    key(f, slump(sl), lc, sc)
bpy.context.scene.frame_start, bpy.context.scene.frame_end = 1, 160

bpy.ops.object.mode_set(mode="OBJECT")
print("actions:", [a.name for a in bpy.data.actions])
rig.animation_data.action = bpy.data.actions["Idle"]
bpy.context.scene.frame_start, bpy.context.scene.frame_end = 1, 91

bpy.ops.object.select_all(action="SELECT")
bpy.ops.export_scene.fbx(filepath=dst, use_selection=True, add_leaf_bones=False, path_mode="COPY", embed_textures=True,
                         axis_forward="-Z", axis_up="Y", bake_anim=True, bake_anim_use_all_actions=True,
                         bake_anim_use_nla_strips=False, bake_anim_use_all_bones=True, bake_anim_force_startend_keying=True,
                         bake_anim_simplify_factor=0.0, object_types={"ARMATURE", "MESH"})
print("exported", dst)
