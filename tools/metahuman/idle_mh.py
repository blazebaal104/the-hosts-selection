"""Original procedural idle for the Unreal/MetaHuman core skeleton (6 s loop @ 30 fps).
Rotations are authored around world-derived axes (up / forward / side), so bone rolls don't matter."""
import math
import bpy
from mathutils import Matrix, Vector


NECK_TILT = 8.0


def author_idle(arm, frames=180, seed=0):
    bones = arm.data.bones
    rest = {b.name: b.matrix_local.copy() for b in bones}
    head = {b.name: b.head_local.copy() for b in bones}
    order = []
    def walk(b):
        order.append(b.name)
        for c in b.children: walk(c)
    for b in bones:
        if b.parent is None: walk(b)
    up = Vector((0, 0, 1))
    fwd = (head["ball_l"] - head["foot_l"]); fwd.z = 0; fwd.normalize()
    left = (head["clavicle_l"] - head["spine_05"]); left.z = 0; left.normalize()
    phase = seed * 0.9

    def rot(axis, deg):
        return Matrix.Rotation(math.radians(deg), 4, axis.normalized())

    arm.animation_data_create(); arm.animation_data.action = None
    for pb in arm.pose.bones: pb.rotation_mode = "QUATERNION"
    child_of = {"upperarm": "lowerarm", "lowerarm": "hand"}
    for f in range(frames + 1):
        t = f / frames
        breath = math.sin(2 * math.pi * 2 * t)
        sway = math.sin(2 * math.pi * t + phase)
        look = math.sin(2 * math.pi * t + 1.3 + phase)
        posed = {}
        for name in order:
            b = bones[name]
            cur = posed[b.parent.name] @ rest[b.parent.name].inverted() @ rest[name] if b.parent else rest[name]
            h = cur.translation.copy()
            side = left if name.endswith("_l") else (-left if name.endswith("_r") else None)
            R = Matrix.Identity(4)
            if name == "spine_01":
                R = rot(fwd, 0.8 * sway)
            elif name in ("spine_03", "spine_04"):
                R = rot(left, -0.45 * breath)
            elif name == "spine_05":
                R = rot(fwd, -0.5 * sway)
            elif name == "neck_01":
                R = rot(left, NECK_TILT)
            elif name == "head":
                R = rot(up, 2.0 * look) @ rot(left, 0.7 * math.sin(2 * math.pi * 2 * t + 0.6) - 1.0)
            elif name.startswith("clavicle"):
                R = rot(fwd, (1 if name.endswith("_l") else -1) * 0.8 * (breath * 0.5 + 0.5))
            elif name.startswith(("upperarm", "lowerarm")) and name[-2:] in ("_l", "_r"):
                kind = name.split("_")[0]
                child = child_of[kind] + name[-2:]
                cur_dir = (cur @ (rest[name].inverted() @ head[child].to_4d())).to_3d() - h
                if kind == "upperarm":
                    target = (-up + side * 0.16 + fwd * 0.05).normalized()
                else:
                    target = (-up + side * 0.07 + fwd * 0.32).normalized()
                R = cur_dir.normalized().rotation_difference(target).to_matrix().to_4x4()
                if kind == "upperarm":
                    R = rot(side.cross(up), 1.0 * sway) @ R
            elif name.startswith(("index", "middle", "ring", "pinky", "thumb")):
                d = (cur.to_3x3() @ Vector((0, 1, 0))).normalized()
                axis = d.cross(-side if side is not None else left)
                if axis.length > 1e-4:
                    deg = 6 if name.startswith("thumb") else (10 if "_01_" in name else 16)
                    R = Matrix.Rotation(math.radians(deg), 4, axis.normalized())
            new = Matrix.Translation(h) @ R @ Matrix.Translation(-h) @ cur
            posed[name] = new
            pb = arm.pose.bones[name]
            pb.rotation_quaternion = (cur.inverted() @ new).to_quaternion()
            pb.keyframe_insert("rotation_quaternion", frame=f)
    arm.animation_data.action.name = "Idle"
    sc = bpy.context.scene; sc.frame_start, sc.frame_end = 0, frames
