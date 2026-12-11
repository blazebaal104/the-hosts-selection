"""Retarget Mixamo FBX clips (exported "Without Skin") onto the 56-joint host skeleton.

Method: the host skeleton is first posed so every mapped bone points the way the Mixamo bone points
in Mixamo's T-pose. Each frame then applies the Mixamo bone's world-space rotation *relative to its
own rest* on top of that aligned pose, so T-pose vs A-pose rests and different bone rolls cancel out.
Pelvis translation is scaled by the ratio of hip heights.
"""
import bpy
from mathutils import Matrix, Vector, Quaternion

MAP = {
    "Hips": "pelvis", "Spine": "spine_01", "Spine1": "spine_03", "Spine2": "spine_05",
    "Neck": "neck_01", "Head": "head",
}
for side, s in (("Left", "l"), ("Right", "r")):
    MAP.update({
        f"{side}Shoulder": f"clavicle_{s}", f"{side}Arm": f"upperarm_{s}", f"{side}ForeArm": f"lowerarm_{s}",
        f"{side}Hand": f"hand_{s}", f"{side}UpLeg": f"thigh_{s}", f"{side}Leg": f"calf_{s}",
        f"{side}Foot": f"foot_{s}", f"{side}ToeBase": f"ball_{s}",
    })
    for f, ue in (("Thumb", "thumb"), ("Index", "index"), ("Middle", "middle"), ("Ring", "ring"), ("Pinky", "pinky")):
        for i in (1, 2, 3):
            MAP[f"{side}Hand{f}{i}"] = f"{ue}_0{i}_{s}"

# bones whose direction is aligned to the Mixamo T-pose (chains with a well-defined child)
ALIGN_CHILD = {}
for side, s in (("Left", "l"), ("Right", "r")):
    ALIGN_CHILD.update({
        f"upperarm_{s}": f"lowerarm_{s}", f"lowerarm_{s}": f"hand_{s}",
        f"thigh_{s}": f"calf_{s}", f"calf_{s}": f"foot_{s}",
    })
    for ue in ("index", "middle", "ring", "pinky", "thumb"):
        ALIGN_CHILD[f"{ue}_01_{s}"] = f"{ue}_02_{s}"
        ALIGN_CHILD[f"{ue}_02_{s}"] = f"{ue}_03_{s}"


def _strip(n):
    return n.split(":")[-1]


def import_clip(path):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=path, automatic_bone_orientation=False)
    objs = [o for o in bpy.data.objects if o not in before]
    arm = next(o for o in objs if o.type == "ARMATURE")
    return arm, objs


def retarget(dst, fbx_path, clip_name, step=1):
    src, objs = import_clip(fbx_path)
    sc = bpy.context.scene
    act = src.animation_data.action
    f0, f1 = (int(x) for x in act.frame_range)
    smw = src.matrix_world
    sb = {_strip(b.name): b for b in src.data.bones}
    pairs = {MAP[k]: k for k in MAP if k in sb and MAP[k] in dst.data.bones}

    dbones = dst.data.bones
    dmw = dst.matrix_world
    drest = {b.name: b.matrix_local.copy() for b in dbones}       # armature space
    order = []
    def walk(b):
        order.append(b.name)
        for c in b.children: walk(c)
    for b in dbones:
        if b.parent is None: walk(b)
    dmw3 = dmw.to_3x3().normalized()
    to_arm = dmw3.inverted()

    # src rest world rotations / directions
    s_rest_rot = {}
    s_rest_dir = {}
    for d, s in pairs.items():
        bm = smw @ sb[s].matrix_local
        s_rest_rot[d] = bm.to_quaternion()
        s_rest_dir[d] = (smw.to_3x3() @ (sb[s].tail_local - sb[s].head_local)).normalized()

    # 1) T-align the destination rest (armature space matrices)
    aligned = {}
    for name in order:
        b = dbones[name]
        cur = aligned[b.parent.name] @ drest[b.parent.name].inverted() @ drest[name] if b.parent else drest[name].copy()
        if name in ALIGN_CHILD and name in pairs and ALIGN_CHILD[name] in drest:
            child = ALIGN_CHILD[name]
            h = cur.translation.copy()
            ch = (cur @ (drest[name].inverted() @ drest[child].translation.to_4d())).to_3d()
            want = (to_arm @ s_rest_dir[name]).normalized()
            q = (ch - h).normalized().rotation_difference(want)
            cur = Matrix.Translation(h) @ q.to_matrix().to_4x4() @ Matrix.Translation(-h) @ cur
        aligned[name] = cur
    d_al_rot = {n: (dmw3 @ aligned[n].to_3x3().normalized()).to_quaternion() for n in pairs}

    s_hips = sb[pairs["pelvis"]]
    s_hip_h = (smw @ s_hips.head_local).z
    d_hip_h = (dmw @ drest["pelvis"].translation).z
    k = d_hip_h / max(s_hip_h, 1e-4)
    s_hip_rest = (smw @ s_hips.head_local)

    dst.animation_data_create()
    new = bpy.data.actions.new(clip_name)
    dst.animation_data.action = new
    for pb in dst.pose.bones:
        pb.rotation_mode = "QUATERNION"
    src_pb = {_strip(p.name): p for p in src.pose.bones}

    for out_f, f in enumerate(range(f0, f1 + 1, step)):
        sc.frame_set(f)
        posed = {}
        for name in order:
            b = dbones[name]
            cur = posed[b.parent.name] @ drest[b.parent.name].inverted() @ drest[name] if b.parent else drest[name].copy()
            new_m = cur
            if name in pairs:
                spb = src_pb[pairs[name]]
                s_now = (smw @ spb.matrix).to_quaternion()
                delta = s_now @ s_rest_rot[name].inverted()
                want_world = delta @ d_al_rot[name]
                want_arm = (to_arm @ want_world.to_matrix()).to_quaternion()
                h = cur.translation.copy()
                if name == "pelvis":
                    s_hip_now = smw @ spb.head
                    off = to_arm @ ((s_hip_now - s_hip_rest) * k)
                    h = h + off
                sc_m = Matrix.Diagonal(cur.to_scale()).to_4x4()
                new_m = Matrix.Translation(h) @ want_arm.to_matrix().to_4x4() @ sc_m
            posed[name] = new_m
            pb = dst.pose.bones[name]
            basis = cur.inverted() @ new_m
            loc, rot, _ = basis.decompose()
            pb.rotation_quaternion = rot
            pb.keyframe_insert("rotation_quaternion", frame=out_f)
            if name == "pelvis":
                pb.location = loc
                pb.keyframe_insert("location", frame=out_f)
    new.use_fake_user = True
    dst.animation_data.action = None
    for o in objs:
        bpy.data.objects.remove(o, do_unlink=True)
    if act.users == 0 or act.name.startswith("Armature|"):
        bpy.data.actions.remove(act)          # Mixamo's own clip targets mixamorig bones: drop it
    return new, (f1 - f0) // step
