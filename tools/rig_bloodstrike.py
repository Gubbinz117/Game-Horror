"""Rig + animate Bloodstrike (headless Blender).

Imports the cleaned static FBX, builds an armature that matches his anatomy (two head chains,
two crossing legs, curled arm, blob foot), skins the mesh with automatic weights, keyframes
Idle / Walk / Run / Attack / Roar / Hit / Death and exports an animated FBX for Unity.

  blender -b -P tools/rig_bloodstrike.py -- --in Assets/Art/Models/bloodstrike/bloodstrike.fbx \
          --out Assets/Art/Models/bloodstrike/bloodstrike_rigged.fbx

Joint coords below are in the *original GLB* frame (height 1, centre 0); C() maps them to the FBX frame.
"""
import bpy, sys, math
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
    "ShinA":   ("ThighA",  (0.18, -0.22, -0.02), (0.30, -0.38, -0.02)),
    "FootA":   ("ShinA",   (0.30, -0.38, -0.02), (0.38, -0.47, -0.04)),
    "ThighB":  ("Pelvis",  (0, -0.02, -0.02), (-0.17, -0.22, -0.02)),
    "ShinB":   ("ThighB",  (-0.17, -0.22, -0.02), (-0.31, -0.38, -0.02)),
    "FootB":   ("ShinB",   (-0.31, -0.38, -0.02), (-0.40, -0.47, -0.04)),
    "Arm1":    ("NeckR1",  (0.08, 0.06, -0.02), (0.24, 0.15, -0.02)),
    "Hand":    ("Arm1",    (0.24, 0.15, -0.02), (0.38, 0.10, -0.02)),
    "Blob":    ("Root",    (0, -0.36, -0.05), (0, -0.47, -0.05)),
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
vg = {v.name for v in mesh.vertex_groups}
empty = [n for n in BONES if n not in vg]
print("weighted groups:", len(vg), "unweighted bones:", empty)
unw = sum(1 for v in mesh.data.vertices if not any(g.weight > 0.001 for g in v.groups))
print("vertices with no weight:", unw, "of", len(mesh.data.vertices))

# ---------- animation helpers
bpy.context.view_layer.objects.active = rig
bpy.ops.object.mode_set(mode="POSE")
pb = rig.pose.bones
for p in pb: p.rotation_mode = "QUATERNION"
RB = {n: rig.data.bones[n].matrix_local.to_3x3() for n in BONES}      # rest orientation (armature space)

def key(frame, rots=None, locs=None):
    """rots: {bone: (rx,ry,rz) degrees about WORLD axes}; locs: {bone: (dx,dy,dz) metres, world axes}."""
    rots, locs = rots or {}, locs or {}
    for n, p in pb.items():
        r = rots.get(n, (0, 0, 0)); l = locs.get(n, (0, 0, 0))
        Rw = Euler([math.radians(a) for a in r], "XYZ").to_matrix()
        p.rotation_quaternion = (RB[n].inverted() @ Rw @ RB[n]).to_quaternion()
        p.location = RB[n].inverted() @ Vector(l)
        p.keyframe_insert("rotation_quaternion", frame=frame)
        p.keyframe_insert("location", frame=frame)

def new_action(name):
    for p in pb: p.rotation_quaternion = (1, 0, 0, 0); p.location = (0, 0, 0)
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
loop("Walk", 36, gait(28, 8, 0.03, 15), step=3)
loop("Run", 24, gait(45, 22, 0.07, 30), step=2)

# ---- one-shot helper
def shot(name, pose_list, last_hold=0):
    new_action(name)
    for f, rots, locs in pose_list: key(f, rots, locs)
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

# ---- Death: topple backwards and go limp
shot("Death", [(1, *rest),
               (10, {"Pelvis": (-10, 0, 0), "HeadL": (-30, 0, 10), "HeadR": (-30, 0, -10)}, {"Pelvis": (0, 0.08, 0)}),
               (30, {"Root": (-60, 0, 0), "Pelvis": (-10, 0, 8), "NeckL1": (-10, 0, 0), "NeckR1": (-10, 0, 0),
                     "HeadL": (-25, 0, 25), "HeadR": (-20, 0, -30), "ThighA": (20, 0, 10), "ThighB": (-15, 0, -12),
                     "Arm1": (0, 0, 60), "Hand": (0, 0, 40)}, {"Root": (0, 0, 0.18)}),
               (55, {"Root": (-88, 0, 0), "Pelvis": (-6, 0, 10), "HeadL": (-18, 0, 35), "HeadR": (-10, 0, -40),
                     "ThighA": (25, 0, 14), "ThighB": (-20, 0, -16), "ShinA": (18, 0, 0), "ShinB": (14, 0, 0),
                     "Arm1": (0, 0, 70), "Hand": (0, 0, 50)}, {"Root": (0, 0, 0.42)}),
               (75, {"Root": (-90, 0, 0), "Pelvis": (-5, 0, 10), "HeadL": (-15, 0, 38), "HeadR": (-8, 0, -42),
                     "ThighA": (26, 0, 14), "ThighB": (-21, 0, -16), "ShinA": (18, 0, 0), "ShinB": (14, 0, 0),
                     "Arm1": (0, 0, 72), "Hand": (0, 0, 52)}, {"Root": (0, 0, 0.42)})])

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
