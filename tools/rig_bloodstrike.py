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
bpy.ops.object.parent_set(type="ARMATURE_AUTO")
# the Puddle bone must only ever drive the puddle mesh: strip its share from the body and re-normalise
pg = mesh.vertex_groups.get("Puddle")
if pg:
    pi = pg.index
    leak = sum(1 for v in mesh.data.vertices if any(g.group == pi and g.weight > 0.02 for g in v.groups))
    print("body vertices that had Puddle-bone weight (removed):", leak)
    mesh.vertex_groups.remove(pg)
    bpy.ops.object.select_all(action="DESELECT"); mesh.select_set(True); bpy.context.view_layer.objects.active = mesh
    bpy.ops.object.vertex_group_normalize_all(group_select_mode="ALL", lock_active=False)
    bpy.context.view_layer.objects.active = rig
vg = {v.name for v in mesh.vertex_groups}
empty = [n for n in BONES if n not in vg and n != "Puddle"]
print("weighted groups:", len(vg), "unweighted bones:", empty)
unw = sum(1 for v in mesh.data.vertices if not any(g.weight > 0.001 for g in v.groups))
print("vertices with no weight:", unw, "of", len(mesh.data.vertices))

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
        r = rots.get(n, (0, 0, 0)); l = locs.get(n, (0, 0.0, 0) if n == "Puddle" else (0, 0, 0))
        sw = scales.get(n, (0.001, 0.001, 0.001) if n == "Puddle" else (1, 1, 1))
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

def walk(t):
    """Planted-foot walk. Each ankle is placed on the floor and slides back at exactly the ground speed (no scuffing);
    a 2-bone IK (thigh + lower leg) finds the hip/knee angles; the hips dip on foot-strike and rise over the planted leg."""
    ph = t / (2 * PI)
    L1, L2, AH, HIP0 = 0.40, 0.32, 0.165, 0.96          # thigh, lower leg, ankle height on the floor, rest hip height (m)
    STR, LIFT, DUTY = 0.30, 0.17, 0.55                  # half stride, foot lift, stance fraction
    smooth = lambda u: u * u * (3 - 2 * u)
    def leg(phi):                                       # -> ankle (z, y) relative to ground/hip-origin, lift 0..1, push-off 0..1
        phi %= 1.0
        sw = 1 - DUTY
        if phi < sw:                                    # swing: peel off, rise, carry forward, set down
            u = phi / sw; return (-STR + 2 * STR * smooth(u), AH + LIFT * math.sin(PI * u)), math.sin(PI * u), 0.0
        u = (phi - sw) / DUTY                           # stance: foot glued to floor, travelling back with the ground
        return (STR - 2 * STR * u, AH), 0.0, max(0.0, (u - 0.75) / 0.25)
    bob = 0.04 * Cs(4 * PI * (ph - 0.225))             # peaks over each planted leg, lowest at foot-strike
    hip = 0.80 + bob
    def solve(pre, phi):
        (z, y), l, po = leg(phi)
        dy = y - hip; d = min(math.hypot(z, dy), (L1 + L2) * 0.985)
        k = math.acos(max(-1, min(1, (d * d - L1 * L1 - L2 * L2) / (2 * L1 * L2))))          # knee fold
        a1 = math.atan2(z, -dy) + math.atan2(L2 * math.sin(k), L1 + L2 * math.cos(k))        # hip swing
        a1d, kd = math.degrees(a1), math.degrees(k)
        return {"Thigh" + pre: (-a1d, 0, 0),
                "Shin" + pre: (1.3 * kd, 0, 0), "Pastern" + pre: (-0.3 * kd, 0, 0),         # zig-zag lower leg
                "Foot" + pre: (a1d - kd + 18 * po - 10 * l, 0, 0),                           # keeps the sole flat on the floor
                "Toe" + pre: (24 * po, 0, 0)}
    rots = {"Pelvis": (0, 1.5 * S(2 * t), 2.5 * Cs(2 * t + 1)),
            "NeckL1": (10, 0, 2), "NeckR1": (10, 0, -2),
            "HeadL": (4 * S(t + 1), 0, 8 * S(t + 0.5)), "HeadR": (4 * S(t + 3), 0, 8 * S(t + 2.9)),
            "Arm1": (0, 0, 5 * S(t)), "Hand": (0, 0, 8 * S(t + 1)), "Blob": (0, 0, 3 * S(2 * t))}
    rots.update(solve("A", ph)); rots.update(solve("B", ph + 0.5))
    return rots, {"Pelvis": (0.035 * S(2 * PI * (ph - 0.475)), 0, hip - HIP0)}
loop("Walk", 72, walk, step=2)
loop("Run", 24, gait(45, 22, 0.07, 30), step=2)

# ---- one-shot helper
def shot(name, pose_list, last_hold=0):
    new_action(name)
    for it in pose_list: key(it[0], it[1], it[2], it[3] if len(it) > 3 else None)
    bpy.context.scene.frame_start = 1; bpy.context.scene.frame_end = pose_list[-1][0]

rest = ({}, {})
# ---- Attack: wind up, lunge, double-headed bite, swipe, recover
shot("Attack", [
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
    (48, *rest)])

# ---- Roar: rear back, both heads thrown up and shaking
def roar_pose(shake):
    return {"Pelvis": (-16, 0, 0), "NeckL1": (-16, 0, 0), "NeckR1": (-16, 0, 0), "NeckL2": (-10, 0, 0), "NeckR2": (-10, 0, 0),
            "HeadL": (-38, 0, 12 * shake), "HeadR": (-38, 0, -12 * shake), "Arm1": (0, 0, 55), "Hand": (0, 0, 35 * shake),
            "ThighA": (-6, 0, 0), "ThighB": (6, 0, 0)}
shot("Roar", [(1, *rest), (12, roar_pose(0), {"Pelvis": (0, 0.05, 0.04)})] +
     [(12 + 4 * i, roar_pose(1 if i % 2 else -1), {"Pelvis": (0, 0.05, 0.04)}) for i in range(1, 9)] +
     [(54, roar_pose(0), {"Pelvis": (0, 0.05, 0.04)}), (70, *rest)])

# ---- Hit reaction
shot("Hit", [(1, *rest),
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

# ---- Spawn: the puddle bulges, then he forms straight up out of it, limbs pushing him clear
S_EMPTY = Sq(1.7, 0.001, **P(1.15))
shot("Spawn", [
    (1, slump(1.0), {}, S_EMPTY),
    (16, slump(1.0), {}, dict(Sq(1.7, 0.03), **P(1.15))),
    (36, slump(0.95), {}, dict(Sq(1.55, 0.22), **P(1.12))),
    (58, dict(slump(0.8), Arm1=(0, 0, -70), Hand=(0, 0, -50)), {}, dict(Sq(1.35, 0.5), **P(1.05))),
    (80, dict(slump(0.45), Arm1=(0, 0, -20), Hand=(0, 0, -15)), {}, dict(Sq(1.14, 0.78), **P(0.85))),
    (98, slump(0.18), {}, dict(Sq(1.03, 1.04), **P(0.55))),
    (112, slump(0.05), {}, dict(Sq(1.0, 0.99), **P(0.25))),
    (126, {}, {}, P(0.06)),
    (134, {}, {}, None)])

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
