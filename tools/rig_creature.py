"""Config-driven creature rig + animation (headless Blender). One script for any legged/serpentine monster.

  /opt/blender/blender -b -P tools/rig_creature.py -- --cfg design/rigs/hookcoil.json --in <mesh.fbx|glb> --out <rigged.fbx> [--analyze scratch/dir]

The config (see design/rigs/*.json) lists bones in the NORMALISED frame: floor at z=0, creature centred on x/y, facing -Y,
real-world metres. --analyze only normalises the mesh, prints its extents/slices and renders ortho views so bones can be placed.
Clips (same names/params as Bloodstrike so Animator controller + MonsterAI are reusable): Idle Walk Run WalkBack TurnL TurnR
Attack Roar Hit Death Spawn.  Rotations are in WORLD axes (rx pitches forward-pointing parts down, ry rolls, rz yaws).
"""
import bpy, sys, os, json, math, bmesh
from mathutils import Vector, Euler, Matrix

argv = sys.argv[sys.argv.index("--") + 1:]
def arg(n, d=None): return argv[argv.index(n) + 1] if n in argv else d
cfg = json.load(open(arg("--cfg"))); src = arg("--in"); dst = arg("--out"); ana = arg("--analyze")
FPS = 30; S = math.sin; Cs = math.cos; PI = math.pi

bpy.ops.wm.read_factory_settings(use_empty=True)
if src.lower().endswith((".glb", ".gltf")): bpy.ops.import_scene.gltf(filepath=src)
else: bpy.ops.import_scene.fbx(filepath=src)
meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
for o in bpy.context.scene.objects: o.select_set(o.type == "MESH")
bpy.context.view_layer.objects.active = meshes[0]
if len(meshes) > 1: bpy.ops.object.join()
mesh = bpy.context.view_layer.objects.active
mesh.parent = None; bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

# ---------- normalise: GLB is Y-up -> Z-up already handled by the importers; rotate about Z to face -Y, scale to height, floor at z=0
mesh.rotation_euler = (0, 0, math.radians(cfg.get("yaw", 0))); bpy.ops.object.transform_apply(rotation=True)
if cfg.get("up_axis") == "y": mesh.rotation_euler = (math.radians(90), 0, 0); bpy.ops.object.transform_apply(rotation=True)
vs = [mesh.matrix_world @ v.co for v in mesh.data.vertices]
mn = Vector((min(v.x for v in vs), min(v.y for v in vs), min(v.z for v in vs))); mx = Vector((max(v.x for v in vs), max(v.y for v in vs), max(v.z for v in vs)))
k = cfg["height"] / (mx.z - mn.z) if cfg.get("fit", "height") == "height" else cfg["length"] / (mx.y - mn.y)
mesh.scale = (k, k, k); bpy.ops.object.transform_apply(scale=True)
vs = [v.co.copy() for v in mesh.data.vertices]
mn = Vector((min(v.x for v in vs), min(v.y for v in vs), min(v.z for v in vs))); mx = Vector((max(v.x for v in vs), max(v.y for v in vs), max(v.z for v in vs)))
mesh.location = Vector((-(mn.x + mx.x) / 2, -(mn.y + mx.y) / 2, -mn.z)); bpy.ops.object.transform_apply(location=True)
vs = [v.co.copy() for v in mesh.data.vertices]
print("normalised extents x[%.2f,%.2f] y[%.2f,%.2f] z[%.2f,%.2f] verts=%d" % (min(v.x for v in vs), max(v.x for v in vs), min(v.y for v in vs), max(v.y for v in vs), min(v.z for v in vs), max(v.z for v in vs), len(vs)))

if ana:
    os.makedirs(ana, exist_ok=True)
    # horizontal slices: for each height band, the y-range and x-range occupied
    zmax = max(v.z for v in vs); n = 12
    for i in range(n):
        z0, z1 = zmax * i / n, zmax * (i + 1) / n; band = [v for v in vs if z0 <= v.z < z1]
        if band: print("  z %.2f-%.2f  y[%.2f,%.2f] x[%.2f,%.2f]  n=%d" % (z0, z1, min(v.y for v in band), max(v.y for v in band), min(v.x for v in band), max(v.x for v in band), len(band)))
    # foot clusters: k-means on (x,y) of the lowest vertices -> where the feet are (cfg "feet_k", "foot_z")
    import random; random.seed(1); K = cfg.get("feet_k", 4); fz = cfg.get("foot_z", 0.12 * zmax); low = [(v.x, v.y, v.z) for v in vs if v.z < fz]
    if len(low) >= K:
        cs = random.sample(low, K)
        for _ in range(30):
            grp = [[] for _ in cs]
            for p_ in low: grp[min(range(K), key=lambda i: (p_[0]-cs[i][0])**2 + (p_[1]-cs[i][1])**2)].append(p_)
            cs = [(sum(q[0] for q in g)/len(g), sum(q[1] for q in g)/len(g), sum(q[2] for q in g)/len(g)) if g else cs[i] for i, g in enumerate(grp)]
        for c_, g in sorted(zip(cs, grp), key=lambda t: (t[0][1], t[0][0])): print("  foot cluster x=%.2f y=%.2f zmean=%.2f n=%d" % (c_[0], c_[1], c_[2], len(g)))
    # ortho renders with a metre grid drawn as thin cylinders is overkill: render plain views, axes are printed above
    sc = bpy.context.scene; sc.render.engine = "BLENDER_WORKBENCH"; sc.render.resolution_x = 900; sc.render.resolution_y = 600
    sc.display.shading.light = "STUDIO"; sc.display.shading.color_type = "TEXTURE"
    ctr = Vector(((min(v.x for v in vs) + max(v.x for v in vs)) / 2, (min(v.y for v in vs) + max(v.y for v in vs)) / 2, zmax / 2))
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam; cam.data.type = "ORTHO"
    ext = max(max(v.x for v in vs) - min(v.x for v in vs), max(v.y for v in vs) - min(v.y for v in vs), zmax) * 1.15; cam.data.ortho_scale = ext
    for name, loc, rot in (("side", (20, 0, 0), (90, 0, 90)), ("front", (0, -20, 0), (90, 0, 0)), ("top", (0, 0, 20), (0, 0, 0))):
        cam.location = ctr + Vector(loc) if name != "top" else Vector((ctr.x, ctr.y, 20)); cam.rotation_euler = [math.radians(a) for a in rot]
        sc.render.filepath = os.path.join(ana, name + ".png"); bpy.ops.render.render(write_still=True)
    print("rendered views to", ana); sys.exit(0)

# ---------- armature
BONES = {n: (v[0], Vector(v[1]), Vector(v[2])) for n, v in cfg["bones"].items()}
arm_data = bpy.data.armatures.new("Rig"); rig = bpy.data.objects.new("Armature", arm_data); bpy.context.scene.collection.objects.link(rig)
bpy.context.view_layer.objects.active = rig; rig.select_set(True); bpy.ops.object.mode_set(mode="EDIT"); eb = {}
for n, (p, h, t) in BONES.items():
    b = arm_data.edit_bones.new(n); b.head, b.tail = h, t; eb[n] = b
for n, (p, h, t) in BONES.items():
    if p: eb[n].parent = eb[p]; eb[n].use_connect = False
bpy.ops.object.mode_set(mode="OBJECT")
bpy.ops.object.select_all(action="DESELECT"); mesh.select_set(True); rig.select_set(True); bpy.context.view_layer.objects.active = rig
bpy.ops.object.parent_set(type="ARMATURE_AUTO")
unw = sum(1 for v in mesh.data.vertices if not any(g.weight > 0.001 for g in v.groups))
print("vertices with no weight:", unw, "of", len(mesh.data.vertices))

bpy.context.view_layer.objects.active = rig; bpy.ops.object.mode_set(mode="POSE")
pb = rig.pose.bones
for p in pb: p.rotation_mode = "QUATERNION"
RB = {n: rig.data.bones[n].matrix_local.to_3x3() for n in BONES}

def key(frame, rots=None, locs=None):
    rots, locs = rots or {}, locs or {}
    for n, p in pb.items():
        r = rots.get(n, (0, 0, 0)); l = locs.get(n, (0, 0, 0))
        Rw = Euler([math.radians(a) for a in r], "XYZ").to_matrix()
        p.rotation_quaternion = (RB[n].inverted() @ Rw @ RB[n]).to_quaternion()
        p.location = RB[n].inverted() @ Vector(l)
        p.keyframe_insert("rotation_quaternion", frame=frame); p.keyframe_insert("location", frame=frame)

def new_action(name):
    for p in pb: p.rotation_quaternion = (1, 0, 0, 0); p.location = (0, 0, 0)
    act = bpy.data.actions.new(name); act.use_fake_user = True; rig.animation_data_create().action = act; return act

def add(d, bone, r):                                    # accumulate a rotation on a bone if it exists
    if bone in BONES:
        o = d.get(bone, (0, 0, 0)); d[bone] = (o[0] + r[0], o[1] + r[1], o[2] + r[2])

G = cfg["gait"]; LEGS = cfg["legs"]; SPINE = cfg.get("spine", []); TAIL = cfg.get("tail", []); NECK = cfg.get("neck", []); HEAD = cfg.get("head"); JAW = cfg.get("jaw")
ROOT = cfg.get("root", "Root"); HIPH = G.get("hip_drop_ref", 0.4)

def leg_pose(rots, leg, ph, amp, lift, duty=0.6, side_bias=0.0):
    """FK step cycle: hip swings back during the stance (foot on the floor), forward + knee folded during the swing."""
    phi = (ph + leg.get("phase", 0.0)) % 1.0; b = leg["bones"]
    if phi < duty: u = phi / duty; sw = amp * (1 - 2 * u); fold = 0.0          # stance: foot travels back at constant speed
    else: u = (phi - duty) / (1 - duty); e = u * u * (3 - 2 * u); sw = amp * (-1 + 2 * e); fold = math.sin(PI * u)   # swing: carry forward, knee up
    hip = -sw                                                                    # negative rx = foot forward
    add(rots, b[0], (hip, side_bias * leg.get("side", 1), 0))
    if len(b) > 1: add(rots, b[1], (lift * fold + 0.35 * amp * (1 + S(PI * phi)) * 0.0 + (0.25 * abs(sw)), 0, 0))
    if len(b) > 2: add(rots, b[2], (-(hip + lift * fold) * 0.7, 0, 0))
    if len(b) > 3: add(rots, b[3], (12 * (1 if phi > duty * 0.8 else 0) * -1 + 10 * fold, 0, 0))

def wave(rots, chain, t, amp, lag, axis=2, pitch=0.0):
    for i, b in enumerate(chain):
        a = amp * S(t - i * lag) * (0.5 + i / max(1, len(chain)))
        r = [0, 0, 0]; r[axis] = a; r[0] += pitch; add(rots, b, tuple(r))

def locomotion(t, speed_key, reverse=False, turn=0.0):
    c = G[speed_key]; T = c["T"]; lift = c["lift"]
    amp = c["amp"] if "amp" in c else math.degrees(math.asin(min(0.95, c["mps"] * T * 0.6 / (2 * G["leg_len"]))))   # stance sweep = ground speed (no foot slide)
    ph = (t / (2 * PI)) % 1.0
    rots, locs = {}, {}
    for leg in LEGS: leg_pose(rots, leg, (1 - ph) if reverse else ph, amp * (0.5 if turn else 1.0), lift)
    if turn:                                                                      # on-the-spot shuffle: legs alternate, spine curls into the turn
        for leg in LEGS: add(rots, leg["bones"][0], (0, 0, 0))
        wave(rots, SPINE, 0, 0, 0)
        for b in SPINE: add(rots, b, (0, 0, turn * 4))
    else:
        wave(rots, SPINE, t, c.get("spine_wave", 6), c.get("spine_lag", 0.7), 2, c.get("lean", 0))
    wave(rots, TAIL, t, c.get("tail_wave", 14), 0.8, 2)
    for i, b in enumerate(NECK): add(rots, b, (c.get("lean", 0) * -0.5 + 3 * S(2 * t + i), 0, 5 * S(t + i)))
    if HEAD: add(rots, HEAD, (3 * S(2 * t), 0, 6 * S(t + 1)))
    locs[ROOT] = (0, 0, c.get("bob", 0.02) * Cs(4 * PI * ph))
    return rots, locs

def loop(name, frames, fn, step=2):
    new_action(name)
    for f in range(0, frames + 1, step):
        r, l = fn(2 * PI * f / frames); key(f + 1, r, l)
    bpy.context.scene.frame_start, bpy.context.scene.frame_end = 1, frames + 1

def idle(t):
    rots, locs = {}, {}
    wave(rots, SPINE, t, 2.5, 0.6, 2, 1.2 * S(t)); wave(rots, TAIL, t, 7, 0.9, 2)
    for i, b in enumerate(NECK): add(rots, b, (3 * S(t + i), 0, 6 * S(t * 1 + i * 0.8)))
    if HEAD: add(rots, HEAD, (4 * S(t + 2), 0, 10 * S(t + 0.5)))
    if JAW: add(rots, JAW, (3 + 3 * S(2 * t), 0, 0))
    for leg in LEGS: add(rots, leg["bones"][0], (0.8 * S(t + leg.get("phase", 0) * 6), 0, 0))
    locs[ROOT] = (0, 0, 0.012 * S(t)); return rots, locs

loop("Idle", 90, idle, 3)
for nm, key_, rev in (("Walk", "walk", False), ("Run", "run", False), ("WalkBack", "walk", True)):
    loop(nm, int(round(G[key_]["T"] * FPS)), lambda t, k_=key_, r_=rev: locomotion(t, k_, r_), 2)
loop("TurnR", 24, lambda t: locomotion(t, "walk", False, +1.0), 2)
loop("TurnL", 24, lambda t: locomotion(t, "walk", False, -1.0), 2)

# ---------- one-shots (frame-timed poses, smoothly interpolated)
def interp(poses, f):
    ks = sorted(poses); 
    if f <= ks[0]: return poses[ks[0]]
    if f >= ks[-1]: return poses[ks[-1]]
    for a, b in zip(ks, ks[1:]):
        if a <= f <= b:
            u = (f - a) / (b - a); u = u * u * (3 - 2 * u); pa, pb_ = poses[a], poses[b]
            rots = {n: tuple(x + (y - x) * u for x, y in zip(pa[0].get(n, (0, 0, 0)), pb_[0].get(n, (0, 0, 0)))) for n in set(pa[0]) | set(pb_[0])}
            locs = {n: tuple(x + (y - x) * u for x, y in zip(pa[1].get(n, (0, 0, 0)), pb_[1].get(n, (0, 0, 0)))) for n in set(pa[1]) | set(pb_[1])}
            return rots, locs

def rear(amount, head_back, jaw):
    r, l = {}, {}
    for b in SPINE: add(r, b, (-amount * 0.35, 0, 0))
    for i, b in enumerate(NECK): add(r, b, (-head_back * 0.5, 0, 0))
    if HEAD: add(r, HEAD, (-head_back * 0.4, 0, 0))
    if JAW: add(r, JAW, (-jaw, 0, 0))
    for leg in LEGS: add(r, leg["bones"][0], (0, 0, 0))
    return r, l

def strike():
    r, l = {}, {}
    for b in SPINE: add(r, b, (14, 0, 0))
    for b in NECK: add(r, b, (20, 0, 0))
    if HEAD: add(r, HEAD, (15, 0, 0))
    if JAW: add(r, JAW, (-35, 0, 0))
    l[ROOT] = (0, -G.get("lunge", 0.5), -0.06)
    for leg in LEGS: add(r, leg["bones"][0], (-18 if leg.get("front") else 12, 0, 0))
    return r, l

def shot(name, poses, frames):
    new_action(name)
    for f in range(0, frames + 1, 2):
        r, l = interp(poses, f); key(f + 1, r, l)
    bpy.context.scene.frame_start, bpy.context.scene.frame_end = 1, frames + 1

shot("Attack", {0: ({}, {}), 10: rear(18, 14, 25), 17: strike(), 24: strike(), 44: ({}, {})}, 44)

def roar_pose(shake):
    r, l = rear(26, 38, 45)
    for b in SPINE + TAIL: add(r, b, (0, 0, shake * 3))
    if HEAD: add(r, HEAD, (0, 0, shake * 5))
    l[ROOT] = (shake * 0.01, 0, 0.05); return r, l
shot("Roar", {0: ({}, {}), 14: roar_pose(0), 24: roar_pose(1), 30: roar_pose(-1), 36: roar_pose(1), 42: roar_pose(-1), 48: roar_pose(1), 54: roar_pose(0), 76: ({}, {})}, 76)

def hit_pose(a):
    r, l = {}, {}
    for b in SPINE: add(r, b, (-6 * a, 0, 5 * a))
    for b in NECK: add(r, b, (-10 * a, 0, 9 * a))
    if HEAD: add(r, HEAD, (-8 * a, 0, 14 * a))
    l[ROOT] = (0, 0.12 * a, -0.03 * a); return r, l
shot("Hit", {0: ({}, {}), 5: hit_pose(1), 10: hit_pose(0.4), 24: ({}, {})}, 24)

def collapse(u):                                           # u 0 = standing, 1 = dead on the floor
    r, l = {}, {}
    for leg in LEGS:
        b = leg["bones"]; sd = leg.get("side", 1)
        add(r, b[0], (30 * u, 40 * u * sd, 0))
        if len(b) > 1: add(r, b[1], (-35 * u, 0, 0))
        if len(b) > 2: add(r, b[2], (20 * u, 0, 0))
    for b in SPINE: add(r, b, (6 * u, 0, 10 * u))
    for b in NECK: add(r, b, (24 * u, 0, 14 * u))
    if HEAD: add(r, HEAD, (20 * u, 0, 10 * u))
    if JAW: add(r, JAW, (-30 * u, 0, 0))
    for i, b in enumerate(TAIL): add(r, b, (0, 0, 22 * u * (1 if i % 2 else -1)))
    l[ROOT] = (0, 0, -G.get("hip_drop", 0.35) * u); return r, l

new_action("Death")
for f in range(0, 91, 2): u = min(1, f / 70.0); u = 1 - (1 - u) ** 2; key(f + 1, *collapse(u))
bpy.context.scene.frame_start, bpy.context.scene.frame_end = 1, 91
new_action("Spawn")                                        # rises out of the collapse: the Death clip in reverse, slower, with a shudder
for f in range(0, 121, 2):
    u = 1 - min(1, f / 100.0); u = u * u * (3 - 2 * u); r, l = collapse(u)
    for b in SPINE: add(r, b, (0, 0, 3 * S(f * 0.5) * u))
    key(f + 1, r, l)
bpy.context.scene.frame_start, bpy.context.scene.frame_end = 1, 121

bpy.ops.object.mode_set(mode="OBJECT")
print("actions:", [a.name for a in bpy.data.actions])
rig.animation_data.action = bpy.data.actions["Idle"]; bpy.context.scene.frame_start, bpy.context.scene.frame_end = 1, 91
bpy.ops.object.select_all(action="SELECT")
bpy.ops.export_scene.fbx(filepath=dst, use_selection=True, add_leaf_bones=False, path_mode="COPY", embed_textures=True,
                         axis_forward="-Z", axis_up="Y", bake_anim=True, bake_anim_use_all_actions=True, bake_anim_use_nla_strips=False,
                         bake_anim_use_all_bones=True, bake_anim_force_startend_keying=True, bake_anim_simplify_factor=0.0, object_types={"ARMATURE", "MESH"})
print("exported", dst)
