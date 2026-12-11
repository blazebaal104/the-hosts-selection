"""Assemble MetaHuman parts exported from Unreal (glTF) into one mobile-ready .glb.

    python3 -I mh_assemble.py -- <export_dir> <host_id> <out.glb> [--render prefix]

- face / body / outfit share Unreal's body skeleton names; facial joints are folded into `head`
- the skeleton is reduced to ~60 core joints (Filament: <=256, and cheaper skinning)
- hair / eyebrow cards get a colour+alpha texture synthesised from the cards attribute atlas
- an original procedural `Idle` loop is authored on the core joints
"""
import sys, os, math, glob
import numpy as np
import bpy
from mathutils import Vector, Matrix

HOSTS = {
    # hair melanin colour (linear-ish sRGB), shirt tint, shorts tint
    "Host01": dict(spread=0.15, fore=0.10, hair=(0.055, 0.040, 0.032), shirt=(0.16, 0.17, 0.18), shorts=(0.07, 0.07, 0.075), brow=(0.06, 0.045, 0.035)),
    "Host02": dict(spread=0.25, fore=0.18, hair=(0.23, 0.12, 0.06), shirt=None, shorts=(0.16, 0.165, 0.17), brow=(0.12, 0.07, 0.045)),
    "Host03": dict(spread=0.31, fore=0.20, hair=(0.62, 0.61, 0.60), shirt=(0.22, 0.29, 0.27), shorts=(0.13, 0.12, 0.11), brow=(0.30, 0.27, 0.24)),
}

CORE = {
    "root", "pelvis", "spine_01", "spine_02", "spine_03", "spine_04", "spine_05",
    "neck_01", "neck_02", "head",
    "clavicle_l", "upperarm_l", "lowerarm_l", "hand_l",
    "clavicle_r", "upperarm_r", "lowerarm_r", "hand_r",
    "thigh_l", "calf_l", "foot_l", "ball_l", "thigh_r", "calf_r", "foot_r", "ball_r",
}
for s in ("l", "r"):
    for f in ("thumb", "index", "middle", "ring", "pinky"):
        for i in (1, 2, 3):
            CORE.add(f"{f}_0{i}_{s}")


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = 30


def imp(path):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path, bone_heuristic="TEMPERANCE")
    return [o for o in bpy.data.objects if o not in before]


def arm_of(objs):
    a = [o for o in objs if o.type == "ARMATURE"]
    return a[0] if a else None


def core_target(bone, core):
    """Name-prefix rule for UE helper joints (upperarm_twistCor_01_l -> upperarm_l), else nearest core ancestor."""
    n = bone.name
    side = n[-2:] if n[-2:] in ("_l", "_r") else ""
    for pre in ("upperarm", "lowerarm", "thigh", "calf", "clavicle", "hand", "foot"):
        if n.startswith(pre + "_") and side and (pre + side) in core:
            return pre + side
    b = bone
    while b is not None:
        n = b.name
        if n in core:
            return n
        if n.lower() == "root" and "root" in core:
            return "root"
        b = b.parent
    return "root"


def remap_groups(mesh_ob, src_arm, core):
    """Fold every vertex group into its nearest core ancestor (summing weights)."""
    me = mesh_ob.data
    names = {vg.index: vg.name for vg in mesh_ob.vertex_groups}
    target_of = {}
    for idx, n in names.items():
        b = src_arm.data.bones.get(n)
        if b is None:
            # facial joints of the face skeleton that don't exist on the body skeleton
            t = "head" if ("FACIAL" in n.upper() or n.lower().startswith("eye")) else ("root" if n.lower() == "root" else "head")
        else:
            t = core_target(b, core)
        target_of[idx] = t
    acc = [dict() for _ in me.vertices]
    for v in me.vertices:
        for g in v.groups:
            t = target_of.get(g.group, "head")
            acc[v.index][t] = acc[v.index].get(t, 0.0) + g.weight
    for vg in list(mesh_ob.vertex_groups):
        mesh_ob.vertex_groups.remove(vg)
    groups = {}
    for vi, d in enumerate(acc):
        items = sorted(d.items(), key=lambda x: -x[1])[:4]
        tot = sum(w for _, w in items) or 1.0
        for n, w in items:
            g = groups.get(n) or mesh_ob.vertex_groups.new(name=n)
            groups[n] = g
            g.add([vi], w / tot, "REPLACE")


def bake_rest(o):
    """UE's mesh positions are in bind space; bake the armature's rest deformation into the mesh."""
    bpy.context.view_layer.objects.active = o
    for m in list(o.modifiers):
        if m.type == "ARMATURE":
            bpy.ops.object.modifier_apply(modifier=m.name)
    mw = o.matrix_world.copy(); o.parent = None; o.matrix_world = mw


def transfer_weights(src, dst, mapping="POLYINTERP_NEAREST"):
    for vg in list(dst.vertex_groups): dst.vertex_groups.remove(vg)
    for vg in src.vertex_groups: dst.vertex_groups.new(name=vg.name)
    m = dst.modifiers.new("WT", "DATA_TRANSFER")
    m.object = src; m.use_vert_data = True; m.data_types_verts = {"VGROUP_WEIGHTS"}
    m.vert_mapping = mapping; m.layers_vgroup_select_src = "ALL"; m.layers_vgroup_select_dst = "NAME"
    for mm in list(dst.modifiers):
        if mm.type == "ARMATURE": dst.modifiers.remove(mm)
    bpy.context.view_layer.objects.active = dst
    bpy.ops.object.modifier_apply(modifier="WT")
    # remap_groups() keeps the top 4 influences and normalises


def strip_armature(arm, core):
    bpy.context.view_layer.objects.active = arm
    for o in bpy.context.selected_objects: o.select_set(False)
    arm.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    eb = arm.data.edit_bones
    # make sure every core joint keeps a core parent
    for b in list(eb):
        if b.name not in core and b.name.lower() != "root":
            eb.remove(b)
    bpy.ops.object.mode_set(mode="OBJECT")


def bind(mesh_ob, arm):
    for m in list(mesh_ob.modifiers):
        if m.type == "ARMATURE":
            mesh_ob.modifiers.remove(m)
    mw = mesh_ob.matrix_world.copy()
    mesh_ob.parent = arm
    mesh_ob.matrix_world = mw
    mod = mesh_ob.modifiers.new("Armature", "ARMATURE")
    mod.object = arm


def tint_texture(mat, rgb):
    """Multiply a material's base-colour by rgb (bakes a new image)."""
    if mat is None or not mat.use_nodes: return
    nt = mat.node_tree
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is None: return
    link = next((l for l in nt.links if l.to_socket == bsdf.inputs["Base Color"]), None)
    if link and link.from_node.type == "TEX_IMAGE" and link.from_node.image:
        img = link.from_node.image
        w, h = img.size
        px = np.empty(w * h * 4, np.float32); img.pixels.foreach_get(px); px = px.reshape(h, w, 4)
        lum = px[..., :3].mean(axis=2, keepdims=True)
        px[..., :3] = np.clip(lum / max(lum.mean(), 1e-3) * 0.85, 0, 1.4) * np.array(rgb, np.float32)
        new = bpy.data.images.new(img.name + "_tint", w, h, alpha=False)
        new.pixels.foreach_set(np.clip(px, 0, 1).ravel()); new.file_format = "JPEG"; new.pack()
        link.from_node.image = new
    else:
        bsdf.inputs["Base Color"].default_value = (*rgb, 1)


def cards_material(name, atlas_path, rgb, size=2048, boost=True):
    from PIL import Image
    a = np.asarray(Image.open(atlas_path).convert("RGBA").resize((size, size), Image.LANCZOS)).astype(np.float32) / 255
    import cv2
    cov, g, b = a[..., 0], a[..., 1], a[..., 2]
    # thicken strands so they survive mipmapping on a phone (alpha-tested cards thin out with distance)
    if boost:
        cov = np.maximum(cov, cv2.dilate(cov, np.ones((3, 3), np.uint8)) * 0.85)
    base = np.array(rgb, np.float32)
    shade = 0.70 + 0.45 * b[..., None] - 0.15 * g[..., None]        # per-strand variation
    col = np.clip(base * shade, 0, 1)
    rgba = np.concatenate([col, np.clip(cov * (2.2 if boost else 1.0), 0, 1)[..., None]], axis=2)
    img = bpy.data.images.new(name + "_atlas", size, size, alpha=True)
    img.pixels.foreach_set(rgba[::-1].ravel()); img.file_format = "PNG"; img.pack()
    m = bpy.data.materials.new(name); m.use_nodes = True; m.use_backface_culling = False
    nt = m.node_tree; bsdf = nt.nodes["Principled BSDF"]
    t = nt.nodes.new("ShaderNodeTexImage"); t.image = img
    nt.links.new(t.outputs["Color"], bsdf.inputs["Base Color"])
    rnd = nt.nodes.new("ShaderNodeMath"); rnd.operation = "ROUND"
    nt.links.new(t.outputs["Alpha"], rnd.inputs[0]); nt.links.new(rnd.outputs[0], bsdf.inputs["Alpha"])
    bsdf.inputs["Roughness"].default_value = 0.55
    bsdf.inputs["Specular IOR Level"].default_value = 0.35
    return m


def load_img(path, name, noncolor=False, flip_g=False, size=None, scalp=None):
    from PIL import Image
    im = Image.open(path).convert("RGB")
    if size and im.width > size: im = im.resize((size, size), Image.LANCZOS)
    a = np.asarray(im).astype(np.float32) / 255
    lod5 = os.path.join(os.path.dirname(path), "T_Head_LOD5to7_BC_VT.png")
    if scalp is not None and os.path.exists(lod5):
        # MetaHuman's far-LOD head texture has eyebrows (and stubble) painted in. Carry over only
        # where it is darker than the near-LOD texture, as a ratio, so skin detail stays 2K-sharp.
        import cv2
        lo = np.asarray(Image.open(lod5).convert("RGB")).astype(np.float32) / 255
        hi_small = cv2.resize(a, (lo.shape[1], lo.shape[0]), interpolation=cv2.INTER_AREA)
        ratio = (lo + 0.02) / (hi_small + 0.02)
        # stubble & other darker painted detail: darken-only, and only where clearly darker
        rm = ratio.mean(axis=2, keepdims=True)
        dark = 1 + (np.minimum(ratio, 1) - 1) * np.clip((0.90 - rm) / 0.08, 0, 1)
        # eyebrows: inside the brow band, any clear difference (dark or grey brows) becomes brow colour
        H, W = lo.shape[:2]
        band = np.zeros((H, W, 1), np.float32)
        band[int(H * 0.27):int(H * 0.34), int(W * 0.28):int(W * 0.72)] = 1
        band = cv2.GaussianBlur(band, (0, 0), H * 0.006)[..., None] if band.ndim == 2 else cv2.GaussianBlur(band[..., 0], (0, 0), H * 0.006)[..., None]
        diff = np.abs(lo.mean(axis=2, keepdims=True) - hi_small.mean(axis=2, keepdims=True))
        bm = np.clip((diff - 0.03) / 0.06, 0, 1) * band
        bm = cv2.GaussianBlur(bm[..., 0], (0, 0), 0.8)[..., None]
        up = lambda x: cv2.resize(x, (a.shape[1], a.shape[0]), interpolation=cv2.INTER_CUBIC).reshape(a.shape[0], a.shape[1], -1)
        a = np.clip(a * up(cv2.GaussianBlur(dark, (0, 0), 1.0)), 0, 1)
        bm = np.clip(up(bm), 0, 1) * 0.9
        browc = np.array(HOSTS[os.path.basename(os.path.dirname(path))]["brow"], np.float32)
        a = a * (1 - bm) + (a * 0.35 + browc * 0.65) * bm
    if scalp is not None:
        # MetaHuman paints a flat placeholder colour (or bare skin) under the hair: tint it to the hair colour
        mp = os.path.join(os.path.dirname(os.path.abspath(__file__)), "scalp_mask.png")
        mk = np.asarray(Image.open(mp).convert("L").resize((a.shape[1], a.shape[0]))).astype(np.float32)[..., None] / 255
        lum = a.mean(axis=2, keepdims=True)
        hair = np.clip(np.array(scalp, np.float32) * (0.75 + 0.5 * (lum - lum.mean())), 0, 1)
        a = a * (1 - mk * 0.92) + hair * mk * 0.92
    if flip_g: a[..., 1] = 1 - a[..., 1]
    h, w = a.shape[:2]
    rgba = np.concatenate([a, np.ones((h, w, 1), np.float32)], 2)[::-1]
    img = bpy.data.images.new(name, w, h, alpha=False)
    img.pixels.foreach_set(rgba.ravel()); img.file_format = "JPEG"; img.pack()
    if noncolor: img.colorspace_settings.name = "Non-Color"
    return img


def pbr_mat(name, bc, nrm=None, rough=0.5, rough_img=None, spec=0.5):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    t = nt.nodes.new("ShaderNodeTexImage"); t.image = bc; nt.links.new(t.outputs[0], b.inputs["Base Color"])
    if nrm is not None:
        tn = nt.nodes.new("ShaderNodeTexImage"); tn.image = nrm
        nm = nt.nodes.new("ShaderNodeNormalMap"); nt.links.new(tn.outputs[0], nm.inputs["Color"]); nt.links.new(nm.outputs[0], b.inputs["Normal"])
    if rough_img is not None:
        tr = nt.nodes.new("ShaderNodeTexImage"); tr.image = rough_img
        sp = nt.nodes.new("ShaderNodeSeparateColor"); nt.links.new(tr.outputs[0], sp.inputs[0])
        nt.links.new(sp.outputs[1], b.inputs["Roughness"])
    else:
        b.inputs["Roughness"].default_value = rough
    b.inputs["Specular IOR Level"].default_value = spec
    return m


def lash_material(host):
    S = 256
    yy, xx = np.mgrid[0:S, 0:S]
    rng = np.random.default_rng(1)
    phase = rng.random(64) * 6.28
    strands = (np.sin(xx / S * 64 * 6.28 + phase[(yy * 64 // S) % 64]) > 0.6).astype(np.float32)
    a = strands * np.clip(1.0 - yy / S * 1.7, 0, 1)
    rgba = np.stack([np.full_like(a, 0.025), np.full_like(a, 0.02), np.full_like(a, 0.018), a], 2).astype(np.float32)
    img = bpy.data.images.new(host + "_lash", S, S, alpha=True)
    img.pixels.foreach_set(rgba[::-1].ravel()); img.file_format = "PNG"; img.pack()
    m = bpy.data.materials.new(host + "_Lashes"); m.use_nodes = True; m.use_backface_culling = False
    nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    t = nt.nodes.new("ShaderNodeTexImage"); t.image = img
    nt.links.new(t.outputs["Color"], b.inputs["Base Color"])
    rnd = nt.nodes.new("ShaderNodeMath"); rnd.operation = "ROUND"
    nt.links.new(t.outputs["Alpha"], rnd.inputs[0]); nt.links.new(rnd.outputs[0], b.inputs["Alpha"])
    b.inputs["Roughness"].default_value = 0.6
    return m


def eye_image(tex, side, name):
    """Sclera with the iris composited into the centre (the UE eye shader does this at runtime)."""
    from PIL import Image
    S = 1024
    sc = np.asarray(Image.open(f"{tex}/T_EyeSclera{side}_BC_s.png").convert("RGB").resize((S, S))).astype(np.float32)
    ir = np.asarray(Image.open(f"{tex}/T_EyeIris{side}_BC_s.png").convert("RGB").resize((S, S))).astype(np.float32)
    yy, xx = np.mgrid[0:S, 0:S]; r = np.hypot(xx - S / 2, yy - S / 2) / S
    R = IRIS_R
    # iris image is mapped so that its frame radius 0.5 -> R/IRIS_FILL
    u = (xx - S / 2) * (0.5 * IRIS_FILL / R) + S / 2; v = (yy - S / 2) * (0.5 * IRIS_FILL / R) + S / 2
    import cv2
    irs = cv2.remap(ir, u.astype(np.float32), v.astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    k = np.clip((R - r) / 0.012, 0, 1)[..., None]
    out = sc * (1 - k) + irs * k
    # what Unreal's eye-occlusion layer does: soft shadow from the lids, darker towards the eyeball's edge
    shade = 0.86 - 0.30 * np.clip((r - R * 1.15) / 0.25, 0, 1)
    out = out * np.where(r > R, shade, 1.0)[..., None]
    out = np.clip(out, 0, 255).astype(np.uint8)
    p = f"/tmp/{name}.png"; Image.fromarray(out).save(p)
    return load_img(p, name)


IRIS_R = 0.155
IRIS_FILL = 1.0


def rebuild_materials(meshes, tex, host):
    for o in meshes:
        me = o.data
        names = [m.name if m else "" for m in me.materials]
        if any("Face" in n or "Teeth" in n for n in names):
            # material slots are shifted in the UE export; identify sections by slot order (UE face section order)
            skin = pbr_mat(host + "_Skin", load_img(f"{tex}/T_Head_LOD1_BC_VT_s.png", host + "_head_bc", scalp=HOSTS[host]["hair"]),
                           load_img(f"{tex}/T_Head_LOD1_N_VT_s.png", host + "_head_n", True, True, 2048),
                           rough_img=load_img(f"{tex}/T_Head_LOD1_SRMF_VT_s.png", host + "_head_srmf", True, size=512), spec=0.45)
            teeth = pbr_mat(host + "_Teeth", load_img(f"{tex}/T_Teeth_BC_s.png", host + "_teeth_bc", size=512), rough=0.35)
            mi = np.zeros(len(me.polygons), int); me.polygons.foreach_get("material_index", mi)
            cen = np.array([sum((me.vertices[v].co for v in p.vertices), Vector()) / len(p.vertices) for p in me.polygons])
            keep = {0: skin, 1: teeth}
            # slot 6 = eyelashes: dark strand material (UE's lash texture isn't exported)
            keep[6] = lash_material(host)
            # eyes: slots 3 and 4; left eye = +x in UE-space import -> decide by centroid
            for k in (3, 4):
                x = cen[mi == k][:, 0].mean()
                side = "L" if x > 0 else "R"
                keep[k] = pbr_mat(f"{host}_Eye{side}", eye_image(tex, side, f"{host}_eye{side}"), rough=0.08, spec=0.6)
            # delete faces of other slots (saliva, eye shell, lashes, lacrimal)
            import bmesh
            bm = bmesh.new(); bm.from_mesh(me)
            bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index not in keep], context="FACES")
            bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
            _ = 0
            bm.to_mesh(me); bm.free()
            for k, m in keep.items(): me.materials[k] = m
            # keep only the upper lashes: the lower row reads as smudged eyeliner without UE's lash shader
            eye_z = float(np.mean([cen[mi == k][:, 2].mean() for k in (3, 4)]))
            bm2 = bmesh.new(); bm2.from_mesh(me)
            lash_slot = 6
            low = [f for f in bm2.faces if f.material_index == lash_slot and f.calc_center_median().z < eye_z]
            bmesh.ops.delete(bm2, geom=low, context="FACES")
            bmesh.ops.delete(bm2, geom=[v for v in bm2.verts if not v.link_faces], context="VERTS")
            bm2.to_mesh(me); bm2.free()
        elif any("Body" in n for n in names):
            uv = me.uv_layers[0].data
            arr = np.zeros(len(uv) * 2); uv.foreach_get("uv", arr); arr[0::2] -= np.floor(arr[0::2]); uv.foreach_set("uv", arr)
            body = pbr_mat(host + "_Body", load_img(f"{tex}/T_Body_BC_VT_s.png", host + "_body_bc"),
                           load_img(f"{tex}/T_Body_N_VT_s.png", host + "_body_n", True, True, 2048),
                           rough_img=load_img(f"{tex}/T_Body_SRMF_VT_s.png", host + "_body_srmf", True, size=512), spec=0.45)
            me.materials.clear(); me.materials.append(body)


def bake_ao(meshes, prefix, size=1024, samples=24):
    """Bake ambient occlusion (rest pose, hair excluded) for skin, body and garments.
    Written as <prefix>_<material>.png; glb_compress packs it into the ORM texture's R channel."""
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = samples
    sc.render.bake.margin = 8
    hidden = [o for o in sc.objects if o.type == "MESH" and o not in meshes and not o.hide_render]
    for o in hidden: o.hide_render = True          # hair cards would black out the scalp
    targets = {}
    for o in meshes:
        for m in o.data.materials:
            if m is None or not m.use_nodes: continue
            nt = m.node_tree
            img = targets.get(m.name)
            if img is None:
                want = any(k in m.name for k in ("_Skin", "_Body", "Garment"))
                img = bpy.data.images.new(m.name + "_AO", size if want else 8, size if want else 8, alpha=False)
                img.colorspace_settings.name = "Non-Color"
                targets[m.name] = img
            node = nt.nodes.new("ShaderNodeTexImage"); node.image = img; node.name = "AO_BAKE"
            nt.nodes.active = node
    for o in meshes:
        bpy.ops.object.select_all(action="DESELECT")
        o.select_set(True); bpy.context.view_layer.objects.active = o
        bpy.ops.object.bake(type="AO", use_clear=False)
    for name, img in targets.items():
        if img.size[0] > 8:
            img.filepath_raw = f"{prefix}_{name}.png"; img.file_format = "PNG"; img.save()
    for o in meshes:
        for m in o.data.materials:
            if m and m.use_nodes:
                for n in [n for n in m.node_tree.nodes if n.name.startswith("AO_BAKE")]:
                    m.node_tree.nodes.remove(n)
    for img in targets.values(): bpy.data.images.remove(img)
    for o in hidden: o.hide_render = False


def jpegify_images():
    for img in bpy.data.images:
        if img.size[0] == 0: continue
        if img.name.endswith("_atlas"): continue
        if img.file_format != "JPEG" and not (img.alpha_mode != "NONE" and img.depth == 32 and "atlas" in img.name):
            img.file_format = "JPEG"


def downsize(max_px):
    for img in bpy.data.images:
        w, h = img.size
        if w > max_px:
            img.scale(max_px, int(h * max_px / w))


def build(export_dir, host, out, render_prefix=None, tex=None, idle=True):
    cfg = HOSTS[host]
    reset()
    parts = {}
    for name in ("body", "face", "outfit"):
        fn = os.path.join(export_dir, name + ".glb")
        if name == "body" and os.path.exists(os.path.join(export_dir, "body_lod0.glb")):
            fn = os.path.join(export_dir, "body_lod0.glb")   # UE's LOD1 export has corrupt joint indices
        parts[name] = imp(fn)
        for o in parts[name]:
            if o.type == "MESH": bake_rest(o)
    base_arm = arm_of(parts["body"])
    base_arm.name = "Rig"
    # the outfit's glTF skin weights are corrupt (UE section bone maps) -> copy them from the FBX export
    fbx = os.path.join(export_dir, "outfit.fbx")
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=fbx)
    fobjs = [o for o in bpy.data.objects if o not in before]
    fmesh = next(o for o in fobjs if o.type == "MESH")
    for m in list(fmesh.modifiers): fmesh.modifiers.remove(m)
    for o in parts["outfit"]:
        if o.type == "MESH":
            transfer_weights(fmesh, o, "NEAREST")
    for o in fobjs: bpy.data.objects.remove(o, do_unlink=True)
    meshes = []
    for name in ("body", "face", "outfit"):
        a = arm_of(parts[name])
        for o in parts[name]:
            if o.type == "MESH":
                if not o.vertex_groups or not o.data.materials:
                    print("drop stray", o.name); bpy.data.objects.remove(o, do_unlink=True); continue
                remap_groups(o, a, CORE)
                meshes.append(o)
    # hair / brow cards (static meshes → rigid on the head)
    cards = []
    for f in sorted(glob.glob(os.path.join(export_dir, "cards_*.glb"))):
        kind = os.path.basename(f)[6:-4]
        if kind.startswith("Eyebrows"):
            continue        # eyebrows are painted into the skin texture (alpha-tested cards clump on phones)
        objs = imp(f)
        atlas = os.path.join(export_dir, kind + "_CardsAtlas_Attribute.png")
        rgb = cfg["brow"] if kind.startswith("Eyebrows") else cfg["hair"]
        if not os.path.exists(atlas) and kind.startswith("Eyebrows"):
            # some eyebrow grooms ship without a cards atlas: borrow a generic eyebrow strand atlas
            atlas = os.path.join(os.path.dirname(os.path.abspath(__file__)), "eyebrow_atlas.png")
        borrowed = atlas.endswith("eyebrow_atlas.png")
        mat = cards_material(kind, atlas, rgb, boost=not borrowed) if os.path.exists(atlas) else None
        for o in objs:
            if o.type == "MESH":
                if mat:
                    o.data.materials.clear(); o.data.materials.append(mat)
                vg = o.vertex_groups.new(name="head"); vg.add(list(range(len(o.data.vertices))), 1.0, "REPLACE")
                cards.append(o)
    for o in list(bpy.data.objects):
        if o.type == "MESH" and o not in meshes and o not in cards:
            print("drop stray", o.name); bpy.data.objects.remove(o, do_unlink=True)
    # one skeleton
    strip_armature(base_arm, CORE)
    for o in meshes + cards:
        bind(o, base_arm)
    for o in list(bpy.data.objects):
        if o.type == "ARMATURE" and o != base_arm:
            bpy.data.objects.remove(o, do_unlink=True)
        elif o.type == "EMPTY" and not o.children:
            bpy.data.objects.remove(o, do_unlink=True)
    # colours
    for o in meshes:
        for m in o.data.materials:
            if m is None: continue
            n = m.name.lower()
            if "shirt" in n and cfg["shirt"]:
                tint_texture(m, cfg["shirt"])
            elif "short" in n and cfg["shorts"]:
                tint_texture(m, cfg["shorts"])
    if tex: rebuild_materials(meshes, tex, host)
    if not os.environ.get("NO_AO"): bake_ao(meshes, os.path.splitext(out)[0] + "_ao")
    downsize(2048)
    jpegify_images()
    if idle:
        import idle_mh
        idle_mh.author_idle(base_arm, seed=int(host[-1]), spread=cfg['spread'], fore=cfg['fore'])
    clips = [c.split("=", 1) for c in (os.environ.get("MIXAMO") or "").split(",") if "=" in c]
    if clips:
        import retarget_mixamo
        own = base_arm.animation_data.action if base_arm.animation_data else None
        if own is not None:
            own.name = "IdleOriginal"; own.use_fake_user = True
            base_arm.animation_data.action = None
        for name, path in clips:
            act, n = retarget_mixamo.retarget(base_arm, path, name)
            print("RETARGET", name, n, "frames")
        base_arm.animation_data.action = bpy.data.actions.get("Idle")
        sc = bpy.context.scene; sc.frame_start = 0; sc.frame_end = int(bpy.data.actions["Idle"].frame_range[1])
    if render_prefix:
        import preview_mh
        preview_mh.render(bpy.context.scene, base_arm, render_prefix)
    bpy.ops.object.select_all(action="DESELECT")
    bpy.ops.export_scene.gltf(filepath=out, export_format="GLB", export_yup=True,
                              export_animation_mode="ACTIONS", export_force_sampling=True,
                              export_image_format="AUTO", export_jpeg_quality=85,
                              export_skins=True, export_all_influences=False, export_apply=False,
                              export_morph=False)
    tris = sum(len(o.data.loop_triangles) if (o.data.calc_loop_triangles() or True) else 0 for o in bpy.data.objects if o.type == "MESH")
    print("EXPORTED", out, "bones", len(base_arm.data.bones), "tris", tris)


if __name__ == "__main__":
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    args = sys.argv[sys.argv.index("--") + 1:]
    rp = None
    if "--render" in args:
        i = args.index("--render"); rp = args[i + 1]; args = args[:i] + args[i + 2:]
    tex = None
    if "--tex" in args:
        i = args.index("--tex"); tex = args[i + 1]; args = args[:i] + args[i + 2:]
    idle = "--noidle" not in args
    args = [a for a in args if a != "--noidle"]
    build(args[0], args[1], args[2], rp, tex, idle)
