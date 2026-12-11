"""Original procedural idle: relaxed stance, breathing, slow weight shift, small head drift.

Rotations are authored in armature space (world axes, z up, -y front) and converted to each
bone's local basis, so they don't depend on bone rolls.
"""
import math
from mathutils import Matrix, Vector, Quaternion


def _rot(axis, deg):
    return Matrix.Rotation(math.radians(deg), 4, Vector(axis).normalized())


def author_idle(arm, cfg, frames=180):
    bones = arm.data.bones
    order = []
    def walk(b):
        order.append(b.name)
        for c in b.children: walk(c)
    for b in bones:
        if b.parent is None: walk(b)
    rest = {b.name: b.matrix_local.copy() for b in bones}
    heads = {b.name: b.head_local.copy() for b in bones}
    male = cfg["human"]["gender"] > 0.5
    phase = cfg["hair"]["seed"] * 0.37

    def about(head, R):
        return Matrix.Translation(head) @ R @ Matrix.Translation(-head)

    act = arm.animation_data_create()
    arm.animation_data.action = None
    for pb in arm.pose.bones:
        pb.rotation_mode = "QUATERNION"

    for f in range(frames + 1):
        t = f / frames                      # 0..1 over the loop
        breath = math.sin(2 * math.pi * 2 * t)          # two breaths per loop
        sway = math.sin(2 * math.pi * t + phase)
        look = math.sin(2 * math.pi * t + 1.3 + phase)
        posed = {}
        for name in order:
            b = bones[name]
            if b.parent:
                pn = b.parent.name
                cur = posed[pn] @ rest[pn].inverted() @ rest[name]
            else:
                cur = rest[name]
            head = cur.translation.copy()
            R = Matrix.Identity(4)
            side = 1 if name.endswith(".L") else -1 if name.endswith(".R") else 0

            if name == "spine05":
                R = _rot((0, 1, 0), 0.9 * sway) @ _rot((1, 0, 0), -0.5)
            elif name in ("spine03", "spine02"):
                R = _rot((1, 0, 0), -0.55 * breath)
            elif name == "spine01":
                R = _rot((0, 1, 0), -0.6 * sway)
            elif name.startswith("neck02"):
                R = _rot((1, 0, 0), 2.0) @ _rot((0, 1, 0), -0.35 * sway)
            elif name == "head":
                R = _rot((0, 0, 1), 2.2 * look) @ _rot((1, 0, 0), 0.8 * math.sin(2 * math.pi * t * 2 + 0.6) - 1.0)
            elif name.startswith("clavicle"):
                R = _rot((0, 1, 0), side * 0.9 * (breath * 0.5 + 0.5))
            elif name.startswith("upperarm01"):
                # hang the arm: aim upper arm (shoulder → elbow) down, slightly out and forward
                elbow = heads["lowerarm01" + name[-2:]]
                cur_dir = (cur @ (rest[name].inverted() @ elbow.to_4d())).to_3d() - head
                target = Vector((side * (0.17 if male else 0.13), -0.05, -1.0)).normalized()
                R = cur_dir.normalized().rotation_difference(target).to_matrix().to_4x4()
                R = _rot((1, 0, 0), side * 0.0 + 1.2 * sway * side) @ R
            elif name.startswith("lowerarm01"):
                wrist = heads["wrist" + name[-2:]]
                cur_dir = (cur @ (rest[name].inverted() @ wrist.to_4d())).to_3d() - head
                target = Vector((side * 0.06, -0.30, -1.0)).normalized()
                R = cur_dir.normalized().rotation_difference(target).to_matrix().to_4x4()
            elif name.startswith("wrist"):
                R = _rot((0, 1, 0), side * -6)
            elif name.startswith("finger"):
                tail_dir = (cur.to_3x3() @ Vector((0, 1, 0))).normalized()
                palm = Vector((-side, 0, 0))
                axis = tail_dir.cross(palm)
                if axis.length > 1e-4:
                    deg = 8 if name.startswith("finger1") else (14 if name.endswith(("1.L", "1.R")) else 18)
                    R = Matrix.Rotation(math.radians(deg), 4, axis.normalized())
            elif name.startswith("upperleg01"):
                R = _rot((0, 1, 0), side * 1.0)
            new = about(head, R) @ cur
            posed[name] = new
            pb = arm.pose.bones[name]
            basis = cur.inverted() @ new if not b.parent else (posed[b.parent.name] @ rest[b.parent.name].inverted() @ rest[name]).inverted() @ new
            pb.rotation_quaternion = basis.to_quaternion()
            pb.keyframe_insert("rotation_quaternion", frame=f)
    act = arm.animation_data.action
    act.name = "Idle"
    try:
        for fc in act.fcurves:
            for k in fc.keyframe_points: k.interpolation = "LINEAR"
    except Exception:
        pass
    import bpy
    sc = bpy.context.scene
    sc.frame_start, sc.frame_end = 0, frames
