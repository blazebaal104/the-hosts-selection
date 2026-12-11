"""Build one rigged, dressed, textured, animated host body with Blender (bpy) and export .glb.

    python3 -I build.py <config-name> <out.glb> [--render prefix]
"""
import sys, os, math, json
import numpy as np
import bpy, bmesh
from mathutils import Vector, Matrix, Quaternion

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mh
import paint
from configs import CONFIGS

# ─────────────────────────────────────────────────────────────────────────────────────────
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.fps = 30
    return sc


def build_armature(h, name="Rig"):
    arm_data = bpy.data.armatures.new(name)
    arm = bpy.data.objects.new(name, arm_data)
    bpy.context.scene.collection.objects.link(arm)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode="EDIT")
    eb = arm_data.edit_bones
    bones = h.skel["bones"]
    for n in bones:
        hd, tl, _ = h.bone(n)
        b = eb.new(n)
        b.head = Vector(hd); b.tail = Vector(tl)
        if (b.tail - b.head).length < 1e-4:
            b.tail = b.head + Vector((0, 0, 0.01))
    for n, b in bones.items():
        if b["parent"]:
            eb[n].parent = eb[b["parent"]]
    # Rolls from MakeHuman's rotation planes (bone Z axis = plane normal) for clean twist axes.
    for n, b in bones.items():
        pl = h.skel["planes"].get(b.get("rotation_plane") or "", None)
        if not pl: continue
        p0, p1, p2 = (Vector(h.joint[j]) for j in pl)
        normal = (p1 - p0).cross(p2 - p1)
        if normal.length > 1e-6:
            eb[n].align_roll(normal.normalized())
    bpy.ops.object.mode_set(mode="OBJECT")
    return arm


def make_mesh(name, verts, faces, uvs=None, smooth=True):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in verts], [], [tuple(f) for f in faces])
    if uvs is not None:
        uvl = me.uv_layers.new(name="UVMap")
        k = 0
        for poly in me.polygons:
            for li in poly.loop_indices:
                uvl.data[li].uv = uvs[k]; k += 1
    me.update()
    if smooth:
        me.shade_smooth()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def skin(ob, arm, vgroups):
    """vgroups: dict bone -> list[(local_vertex_index, weight)]"""
    for bone, lst in vgroups.items():
        if not lst: continue
        vg = ob.vertex_groups.get(bone) or ob.vertex_groups.new(name=bone)
        for i, w in lst:
            vg.add([int(i)], float(w), "REPLACE")
    mod = ob.modifiers.new("Armature", "ARMATURE")
    mod.object = arm
    ob.parent = arm


def limit_influences(ob, n=4):
    """glTF/Filament: at most 4 joints per vertex. Keep the strongest, renormalise."""
    me = ob.data
    names = {vg.index: vg.name for vg in ob.vertex_groups}
    for v in me.vertices:
        gs = sorted(((g.group, g.weight) for g in v.groups), key=lambda x: -x[1])
        drop = gs[n:]
        keep = gs[:n]
        tot = sum(w for _, w in keep) or 1.0
        for gi, _ in drop:
            ob.vertex_groups[gi].remove([v.index])
        for gi, w in keep:
            ob.vertex_groups[gi].add([v.index], w / tot, "REPLACE")


# ─────────────────────────────────────────────────────────────────────────────────────────
class BodyData:
    """The body mesh restricted to the 'body' group, plus per-vertex skin weights."""

    def __init__(self, h):
        faces = h.group_faces("body")
        used = sorted({i for vi, _ in faces for i in vi})
        self.remap = {g: l for l, g in enumerate(used)}
        self.gidx = np.array(used)
        self.verts = h.V[used]
        self.faces = [[self.remap[i] for i in vi] for vi, _ in faces]
        self.face_uv = [[h.VT[t] for t in ti] for _, ti in faces]
        # weights
        self.vw = [dict() for _ in used]
        for bone, lst in h.weights.items():
            for gi, w in lst:
                li = self.remap.get(gi)
                if li is not None:
                    self.vw[li][bone] = self.vw[li].get(bone, 0) + w
        self.dominant = [max(d.items(), key=lambda x: x[1])[0] if d else "root" for d in self.vw]
        # normals
        V = self.verts
        N = np.zeros_like(V)
        for f in self.faces:
            p = V[f]
            n = np.cross(p[1] - p[0], p[2] - p[0])
            if len(f) == 4:
                n += np.cross(p[2] - p[0], p[3] - p[0])
            N[f] += n
        self.normals = N / (np.linalg.norm(N, axis=1, keepdims=True) + 1e-12)

    def vgroups(self, local_ids=None, remap=None):
        out = {}
        ids = range(len(self.verts)) if local_ids is None else local_ids
        for new_i, li in enumerate(ids):
            target = new_i if remap is None else remap[li]
            for bone, w in self.vw[li].items():
                out.setdefault(bone, []).append((target, w))
        return out


def drape(P, B, N, faces, boundary, tmin, iters, lam=0.5):
    """Laplacian 'drape': fills concavities (cleavage, crotch, spine) like real fabric, while a
    minimum-thickness constraint keeps it outside the body. Boundary loops are only smoothed
    along themselves so hems/necklines lose their stair-steps."""
    import scipy.sparse as sp
    n = len(P)
    rows, cols = [], []
    bset = set(boundary)
    for f in faces:
        for a, b in zip(f, f[1:] + f[:1]):
            if (a in bset) != (b in bset):
                # interior verts may look at boundary verts, not the reverse
                if a in bset: a, b = b, a
                rows.append(a); cols.append(b)
            else:
                rows += [a, b]; cols += [b, a]
    A = sp.csr_matrix((np.ones(len(rows)), (rows, cols)), shape=(n, n))
    A.data[:] = 1.0
    A = A.tocsr(); A.sum_duplicates(); A.data[:] = 1.0
    deg = np.asarray(A.sum(axis=1)).ravel(); deg[deg == 0] = 1
    for it in range(iters):
        # Taubin λ|μ smoothing: alternating shrink/inflate steps → smooths without shrinking
        for k in (lam, -0.53):
            avg = (A @ P) / deg[:, None]
            P = P + k * (avg - P)
        d = ((P - B) * N).sum(1)
        low = d < tmin
        P[low] += (tmin[low] - d[low])[:, None] * N[low]
    return P


def shell(body, face_ids, thickness, boundary_offset, name, extra_offset_fn=None, smooth=0, clip_planes=None):
    """Offset a subset of body faces along normals → a garment/hair shell that inherits skinning."""
    vids = sorted({i for fi in face_ids for i in body.faces[fi]})
    local = {v: k for k, v in enumerate(vids)}
    faces = [[local[i] for i in body.faces[fi]] for fi in face_ids]
    # boundary verts: edges used by exactly one selected face
    edge_count = {}
    for fi in face_ids:
        f = body.faces[fi]
        for a, b in zip(f, f[1:] + f[:1]):
            k = (min(a, b), max(a, b))
            edge_count[k] = edge_count.get(k, 0) + 1
    boundary = {v for (a, b), c in edge_count.items() if c == 1 for v in (a, b)}
    # distance-to-boundary in rings (BFS) so the offset tapers smoothly
    adj = {v: set() for v in vids}
    for (a, b) in edge_count:
        adj[a].add(b); adj[b].add(a)
    ring = {v: 0 for v in boundary}
    frontier = list(boundary)
    while frontier:
        nxt = []
        for v in frontier:
            for u in adj[v]:
                if u not in ring:
                    ring[u] = ring[v] + 1; nxt.append(u)
        frontier = nxt
    P = []
    for v in vids:
        r = ring.get(v, 5)
        t = boundary_offset + (thickness - boundary_offset) * min(1.0, r / 3.0)
        if extra_offset_fn is not None:
            t += extra_offset_fn(body.verts[v], body.normals[v]) * min(1.0, r / 3.0)
        P.append(body.verts[v] + body.normals[v] * t)
    P = np.array(P)
    if smooth:
        B = body.verts[vids]; Nn = body.normals[vids]
        lb = [local[v] for v in boundary]
        # low-pass the body under the garment: small protrusions (nipples, navel, crotch detail)
        # are allowed to sink into the fabric — the body faces underneath are deleted anyway.
        Bs = drape(B.copy(), B, Nn, faces, lb, np.full(len(B), -1.0), smooth)
        feature = np.clip(((B - Bs) * Nn).sum(1), 0, 0.006)
        ttarget = np.array([boundary_offset if v in boundary else boundary_offset + (thickness - boundary_offset) * min(1.0, ring.get(v, 5) / 3.0) for v in vids])
        tmin = ttarget * 0.8 - feature
        P = drape(Bs + Nn * ttarget[:, None], B, Nn, faces, lb, tmin, smooth)
    if clip_planes:
        bl = [local[v] for v in boundary]
        for (pt, nrm, reach) in clip_planes:
            pt = np.asarray(pt); nrm = np.asarray(nrm) / np.linalg.norm(nrm)
            for i in bl:
                d = np.dot(P[i] - pt, nrm)
                if abs(d) < reach:
                    P[i] = P[i] - d * nrm
    uvs = [uv for fi in face_ids for uv in body.face_uv[fi]]
    ob = make_mesh(name, P, faces, uvs)
    return ob, vids, boundary


# ─────────────────────────────────────────────────────────────────────────────────────────
def material(name, base_img=None, base_color=(0.8, 0.8, 0.8), rough_img=None, roughness=0.5,
             sheen=0.0, specular=0.5, double_sided=False, normal_img=None, normal_strength=1.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.use_backface_culling = not double_sided
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    if base_img is not None:
        t = nt.nodes.new("ShaderNodeTexImage"); t.image = base_img
        nt.links.new(t.outputs["Color"], bsdf.inputs["Base Color"])
        if base_img.alpha_mode != "NONE" and base_img.name.startswith("hair"):
            # glTF alphaMode MASK: the exporter recognises Alpha fed through a ROUND node (cutoff 0.5)
            rnd = nt.nodes.new("ShaderNodeMath"); rnd.operation = "ROUND"
            nt.links.new(t.outputs["Alpha"], rnd.inputs[0])
            nt.links.new(rnd.outputs[0], bsdf.inputs["Alpha"])
    else:
        bsdf.inputs["Base Color"].default_value = (*base_color, 1)
    if rough_img is not None:
        t = nt.nodes.new("ShaderNodeTexImage"); t.image = rough_img
        t.image.colorspace_settings.name = "Non-Color"
        nt.links.new(t.outputs["Color"], bsdf.inputs["Roughness"])
    else:
        bsdf.inputs["Roughness"].default_value = roughness
    if normal_img is not None:
        t = nt.nodes.new("ShaderNodeTexImage"); t.image = normal_img
        t.image.colorspace_settings.name = "Non-Color"
        nm = nt.nodes.new("ShaderNodeNormalMap"); nm.inputs["Strength"].default_value = normal_strength
        nt.links.new(t.outputs["Color"], nm.inputs["Color"])
        nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Specular IOR Level"].default_value = specular
    if sheen > 0:
        bsdf.inputs["Sheen Weight"].default_value = sheen
        bsdf.inputs["Sheen Roughness"].default_value = 0.6
    return m


def np_image(name, arr, srgb=True, alpha=None):
    """arr: HxWx3 or HxW float 0..1 → packed Blender image (PNG/JPEG on export)."""
    if arr.ndim == 2:
        arr = np.repeat(arr[..., None], 3, axis=2)
    h, w, _ = arr.shape
    img = bpy.data.images.new(name, w, h, alpha=alpha is not None)
    if not srgb:
        img.colorspace_settings.name = "Non-Color"   # before writing pixels
    rgba = np.ones((h, w, 4), np.float32)
    arr = np.clip(arr, 0, 1)
    rgba[..., :3] = arr
    if alpha is not None:
        rgba[..., 3] = np.clip(alpha, 0, 1)
    img.pixels.foreach_set(rgba[::-1].ravel())   # Blender images are bottom-up
    img.file_format = "JPEG" if (srgb and alpha is None) else "PNG"
    img.pack()
    return img


# ─────────────────────────────────────────────────────────────────────────────────────────
def build(cfg_name, out_path, render_prefix=None):
    cfg = CONFIGS[cfg_name]
    sc = reset()
    h = mh.Human(**cfg["human"])
    body = BodyData(h)
    arm = build_armature(h)

    # garment / hair face selections (by dominant bone + height) ────────────────────────
    sel = paint.select_regions(h, body, cfg)

    # skin texture (procedural, painted in UV space from 3D landmarks)
    skin_rgb, skin_rough = paint.skin_textures(h, body, cfg)
    skin_mat = material("Skin", np_image("skin_basecolor", skin_rgb),
                        rough_img=np_image("skin_roughness", skin_rough, srgb=False), specular=0.5)

    # body: drop faces fully hidden under clothes (saves fill-rate, prevents poke-through)
    hidden = set(sel["hidden"])
    keep_faces = [i for i in range(len(body.faces)) if i not in hidden]
    kv = sorted({v for fi in keep_faces for v in body.faces[fi]})
    kmap = {v: k for k, v in enumerate(kv)}
    body_ob = make_mesh("Body", body.verts[kv], [[kmap[v] for v in body.faces[fi]] for fi in keep_faces],
                        [uv for fi in keep_faces for uv in body.face_uv[fi]])
    body_ob.data.materials.append(skin_mat)
    skin(body_ob, arm, body.vgroups(kv))

    # garments
    for g in cfg["garments"]:
        ob, vids, _ = shell(body, sel[g["region"]], g["thickness"], g.get("boundary", 0.0015), g["name"],
                            extra_offset_fn=paint.garment_offset_fn(h, g), smooth=g.get("drape", 0),
                            clip_planes=paint.clip_planes(h, g, cfg))
        col, rough, nrm = paint.fabric_textures(h, body, g, sel[g["region"]])
        ob.data.materials.append(material(g["name"], np_image(g["name"] + "_basecolor", col),
                                          rough_img=np_image(g["name"] + "_roughness", rough, srgb=False),
                                          normal_img=np_image(g["name"] + "_normal", nrm, srgb=False),
                                          sheen=g.get("sheen", 0.0), specular=0.35, double_sided=True))
        skin(ob, arm, body.vgroups(vids))

    # hair: thin opaque scalp layer (so no skin shows through) + alpha-masked strand cards
    hcfg = cfg["hair"]
    ob, vids, _ = shell(body, sel["hair"], 0.0025, 0.0008, "HairScalp", smooth=6)
    hcol, hrough, hnrm, halpha = paint.hair_textures(h, body, dict(hcfg, thickness=0.0025), sel["hair"])
    ob.data.materials.append(material("HairScalp", np_image("hair_basecolor", hcol * 0.7, alpha=halpha),
                                      rough_img=np_image("hair_roughness", hrough, srgb=False),
                                      specular=0.4, double_sided=True))
    skin(ob, arm, body.vgroups(vids))
    import haircards
    cv, cf, cuv = haircards.grow(h, body, sel["face"], sel["hair"], hcfg["style"], hcfg["seed"])
    cards = make_mesh("HairCards", cv, cf, cuv, smooth=True)
    tcol, talpha, trough = haircards.strand_texture(hcfg["color"], hcfg["gray"], hcfg["seed"])
    cards.data.materials.append(material("HairCards", np_image("haircards_basecolor", tcol, alpha=talpha),
                                         roughness=0.68, specular=0.3, double_sided=True))
    skin(cards, arm, {"head": [(i, 1.0) for i in range(len(cv))]})
    print("hair cards", len(cf))

    # eyes (MakeHuman high-poly eye proxy), rigid on the head
    P, obj_path = mh.fit_proxy(h, os.path.join(mh.MH, "eyes/high-poly/high-poly.mhclo"))
    _, EVT, efaces = mh.load_obj(obj_path)
    # drop the cornea shell: in MakeHuman it maps to the fully transparent blue disc (u, v > ~0.86 / < ~0.14)
    efaces = [f for f in efaces if not (np.mean([EVT[t][0] for t in f[2]]) > 0.85 and np.mean([EVT[t][1] for t in f[2]]) < 0.15)]
    eye_ob = make_mesh("Eyes", P, [vi for _, vi, _ in efaces], [EVT[t] for _, _, ti in efaces for t in ti])
    eye_img = bpy.data.images.load(os.path.join(mh.MH, "eyes/materials/brown_eye.png"))
    eye_img.pack()
    em = material("Eyes", eye_img, roughness=0.08, specular=0.6)
    eye_ob.data.materials.append(em)
    skin(eye_ob, arm, {"head": [(i, 1.0) for i in range(len(P))]})

    for ob in [o for o in sc.objects if o.type == "MESH"]:
        limit_influences(ob, 4)

    # idle animation ────────────────────────────────────────────────────────────────────
    import idle
    idle.author_idle(arm, cfg, frames=180)

    if render_prefix:
        import preview
        preview.render(sc, arm, render_prefix, cfg)

    # export ────────────────────────────────────────────────────────────────────────────
    bpy.ops.object.select_all(action="DESELECT")
    bpy.ops.export_scene.gltf(
        filepath=out_path, export_format="GLB", export_yup=True,
        export_animation_mode="ACTIONS", export_force_sampling=True,
        export_image_format="AUTO", export_jpeg_quality=88,
        export_skins=True, export_all_influences=False, export_def_bones=False,
        export_apply=False,
    )
    print("EXPORTED", out_path)


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    render = None
    if "--render" in args:
        i = args.index("--render"); render = args[i + 1]; args = args[:i] + args[i + 2:]
    build(args[0], args[1], render)
