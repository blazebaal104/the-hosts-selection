"""Procedural texturing + region selection for the MakeHuman hosts.

Textures are painted in UV space: every texel knows its rest-pose 3D position and normal
(rasterised once per resolution), so features are authored in 3D ("2 cm above the eye") and
land correctly on MakeHuman's UV layout.
"""
import math
import numpy as np
import cv2

HEADISH = ("head", "jaw", "oris", "oculi", "orbicularis", "levator", "risorius", "temporalis",
           "special", "eye.", "tongue")

_raster_cache = {}


# ── noise ───────────────────────────────────────────────────────────────────────────────
def _hash(ix, iy, iz, seed):
    h = (ix * 73856093) ^ (iy * 19349663) ^ (iz * 83492791) ^ (seed * 2654435761)
    h = (h ^ (h >> 13)) * 1274126177
    h = h ^ (h >> 16)
    return (h & 0xFFFF).astype(np.float32) / 65535.0


def value_noise(P, freq, seed=0):
    p = P * freq
    i = np.floor(p).astype(np.int64)
    f = p - i
    f = f * f * (3 - 2 * f)
    out = 0.0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                w = (f[..., 0] if dx else 1 - f[..., 0]) * (f[..., 1] if dy else 1 - f[..., 1]) * (f[..., 2] if dz else 1 - f[..., 2])
                out = out + w * _hash(i[..., 0] + dx, i[..., 1] + dy, i[..., 2] + dz, seed)
    return out


def fbm(P, freq, octaves=4, seed=0, gain=0.5):
    amp, tot, s = 1.0, 0.0, 0.0
    for o in range(octaves):
        s = s + amp * value_noise(P, freq * (2 ** o), seed + o * 101)
        tot += amp
        amp *= gain
    return s / tot


def smoothstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


# ── UV rasteriser ────────────────────────────────────────────────────────────────────────
def raster(body, res, face_ids=None):
    key = (id(body), res, None if face_ids is None else hash(tuple(face_ids)))
    if key in _raster_cache:
        return _raster_cache[key]
    H = W = res
    tri_v = np.full((H, W, 3), -1, np.int64)
    bary = np.zeros((H, W, 3), np.float32)
    fids = range(len(body.faces)) if face_ids is None else face_ids
    for fi in fids:
        f = body.faces[fi]; uv = body.face_uv[fi]
        tris = [(0, 1, 2)] if len(f) == 3 else [(0, 1, 2), (0, 2, 3)]
        for a, b, c in tris:
            A = np.array([uv[a][0] * W, (1 - uv[a][1]) * H])
            B = np.array([uv[b][0] * W, (1 - uv[b][1]) * H])
            C = np.array([uv[c][0] * W, (1 - uv[c][1]) * H])
            x0 = int(max(0, math.floor(min(A[0], B[0], C[0])))); x1 = int(min(W - 1, math.ceil(max(A[0], B[0], C[0]))))
            y0 = int(max(0, math.floor(min(A[1], B[1], C[1])))); y1 = int(min(H - 1, math.ceil(max(A[1], B[1], C[1]))))
            if x1 < x0 or y1 < y0: continue
            xs, ys = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
            v0 = B - A; v1 = C - A
            den = v0[0] * v1[1] - v1[0] * v0[1]
            if abs(den) < 1e-12: continue
            px = xs - A[0]; py = ys - A[1]
            l1 = (px * v1[1] - v1[0] * py) / den
            l2 = (v0[0] * py - px * v0[1]) / den
            l0 = 1 - l1 - l2
            inside = (l0 >= -1e-4) & (l1 >= -1e-4) & (l2 >= -1e-4)
            if not inside.any(): continue
            yy = ys[inside].astype(int); xx = xs[inside].astype(int)
            tri_v[yy, xx] = (f[a], f[b], f[c])
            bary[yy, xx, 0] = l0[inside]; bary[yy, xx, 1] = l1[inside]; bary[yy, xx, 2] = l2[inside]
    mask = tri_v[..., 0] >= 0
    tv = np.where(mask[..., None], tri_v, 0)

    def interp(attr):
        a = attr[tv]                              # H,W,3,C
        return (a * bary[..., :, None]).sum(axis=2)

    pos = interp(body.verts)
    nrm = interp(body.normals)
    nrm /= np.linalg.norm(nrm, axis=-1, keepdims=True) + 1e-9
    r = dict(mask=mask, pos=pos, nrm=nrm, tv=tv, bary=bary, interp=interp, res=res)
    _raster_cache[key] = r
    return r


def dilate(img, mask, iters=12):
    """Push colours across UV seams so mip-maps / bilinear filtering never sample black."""
    img = img.astype(np.float32).copy()
    m = mask.astype(np.float32)
    k = np.ones((3, 3), np.float32)
    for _ in range(iters):
        if img.ndim == 3:
            s = np.stack([cv2.filter2D(img[..., c] * m, -1, k) for c in range(img.shape[2])], -1)
        else:
            s = cv2.filter2D(img * m, -1, k)
        cnt = cv2.filter2D(m, -1, k)
        grow = (m == 0) & (cnt > 0)
        if img.ndim == 3:
            img[grow] = s[grow] / cnt[grow][:, None]
        else:
            img[grow] = s[grow] / cnt[grow]
        m = np.maximum(m, grow.astype(np.float32))
    # anything still empty → mean colour
    if (m == 0).any():
        fill = img[m > 0].mean(axis=0)
        img[m == 0] = fill
    return img


def height_to_normal(hgt, strength):
    """Tangent-space normal map (OpenGL / glTF convention, +Y = +V) from a height image."""
    gx = cv2.Sobel(hgt.astype(np.float32), cv2.CV_32F, 1, 0, ksize=3) * strength
    gy = cv2.Sobel(hgt.astype(np.float32), cv2.CV_32F, 0, 1, ksize=3) * strength
    n = np.stack([-gx, gy, np.ones_like(gx)], -1)   # image rows go down = -V
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    return n * 0.5 + 0.5


# ── landmarks ────────────────────────────────────────────────────────────────────────────
class Face:
    def __init__(self, h, body):
        bL = h.skel["bones"]["eye.L"]; bR = h.skel["bones"]["eye.R"]
        self.eyeL = h.joint[bL["head"]]; self.eyeR = h.joint[bR["head"]]
        self.E = (self.eyeL + self.eyeR) / 2
        V = body.verts
        headish = np.array([d.startswith(HEADISH) for d in body.dominant])
        hv = V[headish & (V[:, 2] > self.E[2] - 0.02)]
        self.C = np.array([0.0, (hv[:, 1].min() + hv[:, 1].max()) / 2, self.E[2] + 0.005])   # skull centre
        self.top = hv[:, 2].max()
        self.headish = headish
        front = V[headish & (np.abs(V[:, 0]) < 0.004)]
        nose_band = front[(front[:, 2] < self.E[2] - 0.01) & (front[:, 2] > self.E[2] - 0.055)]
        self.nose = nose_band[np.argmin(nose_band[:, 1])]
        self.mouth = np.array([0.0, self.nose[1] + 0.012, self.E[2] - 0.062])
        self.chin_z = self.E[2] - 0.115


# ── region selection ────────────────────────────────────────────────────────────────────
def select_regions(h, body, cfg):
    jz = lambda bone, end="head": h.joint[h.skel["bones"][bone][end]][2]
    hem = jz("root") - 0.005
    waist = jz("root") + 0.10
    n0 = h.joint[h.skel["bones"]["neck01"]["head"]]
    arm_axis = {}
    for sd in ("L", "R"):
        a0 = h.joint[h.skel["bones"]["upperarm01." + sd]["head"]]
        a1 = h.joint[h.skel["bones"]["lowerarm01." + sd]["head"]]
        arm_axis[sd] = (a0, a1 - a0)
    ankle = jz("foot.L") + 0.035
    face = Face(h, body)
    V = body.verts
    long_sleeve = cfg.get("sleeve") == "long"

    def fverts(fi): return body.faces[fi]

    def dom_all(fi, pred):
        return all(pred(body.dominant[v], V[v]) for v in fverts(fi))

    torso = ("spine", "breast", "clavicle", "shoulder01", "root", "pelvis")
    sleeve = ("upperarm01", "upperarm02", "lowerarm01", "lowerarm02") if long_sleeve else ("upperarm01",)
    shirt, pants, shoes, hair = [], [], [], []
    hair_line = hairline_fn(face, cfg["hair"]["style"])
    for fi, f in enumerate(body.faces):
        c = V[f].mean(axis=0)
        doms = [body.dominant[v] for v in f]
        if all(d.startswith(torso + sleeve + ("neck01",)) for d in doms) and min(V[v][2] for v in f) > hem \
                and all(_below_neckline(V[v], n0) for v in f) and all(_in_sleeve(V[v], d, arm_axis, long_sleeve) for v, d in zip(f, doms)):
            if long_sleeve and any(d.startswith("lowerarm02") for d in doms):
                # stop the long sleeve ~4 cm before the wrist
                wr = h.joint[h.skel["bones"]["wrist." + doms[0][-1]]["head"]] if doms[0][-2:] in (".L", ".R") else None
                if wr is not None and np.linalg.norm(c - wr) < 0.045:
                    continue
            shirt.append(fi)
        if all(d.startswith(("root", "pelvis", "upperleg", "lowerleg", "spine05", "spine04")) for d in doms) and ankle < c[2] < waist:
            pants.append(fi)
        if all(d.startswith(("foot", "toe", "lowerleg02")) for d in doms) and c[2] < ankle + 0.005:
            shoes.append(fi)
        if all(face.headish[v] or d.startswith("neck03") for v, d in zip(f, doms)):
            if all(hair_line(V[v]) for v in f):
                hair.append(fi)
    # body faces safely hidden under clothes: interior faces of each garment
    hidden = []
    for region in (shirt, pants, shoes):
        rs = set(region)
        edge_c = {}
        for fi in region:
            ff = body.faces[fi]
            for a, b in zip(ff, ff[1:] + ff[:1]):
                k = (min(a, b), max(a, b)); edge_c[k] = edge_c.get(k, 0) + 1
        bverts = {v for (a, b), n in edge_c.items() if n == 1 for v in (a, b)}
        # two rings in from the boundary
        ring = set(bverts)
        for _ in range(2):
            ring |= {v for fi in region if any(x in ring for x in body.faces[fi]) for v in body.faces[fi]}
        hidden += [fi for fi in region if not any(v in ring for v in body.faces[fi])]
    return dict(shirt=shirt, pants=pants, shoes=shoes, hair=hair, hidden=sorted(set(hidden)), face=face)


def _below_neckline(p, n0):
    """Crew neck: ~3 cm below the neck base at the front, at the base at the back."""
    d = p - n0
    ang = math.degrees(math.atan2(abs(d[0]), -d[1]))
    lvl = np.interp(ang, [0, 50, 100, 180], [-0.040, -0.030, -0.012, 0.006])
    return d[2] < lvl


def _in_sleeve(p, dom, arm_axis, long_sleeve):
    if not dom.startswith(("upperarm", "lowerarm")):
        return True
    a0, ax = arm_axis["L" if p[0] > 0 else "R"]
    t = np.dot(p - a0, ax) / np.dot(ax, ax)
    return True if long_sleeve else t < 0.42


HAIR_PROFILES = {
    "crop":   [(0, 0.052), (40, 0.047), (62, 0.026), (90, 0.020), (125, -0.022), (180, -0.052)],
    "pixie":  [(0, 0.040), (35, 0.038), (60, 0.016), (85, 0.006), (120, -0.038), (180, -0.064)],
    "crop_f": [(0, 0.048), (40, 0.043), (62, 0.022), (90, 0.014), (125, -0.030), (180, -0.058)],
}


def hairline_fn(face, style):
    """Returns pred(vertex) → is this scalp vertex covered by hair."""
    # (angle from front in degrees, hairline height relative to eye level, metres)
    profiles = [(a, l - 0.012) for a, l in HAIR_PROFILES[style]]
    angs = np.array([a for a, _ in profiles], np.float64)
    lvls = np.array([l for _, l in profiles], np.float64)
    C, E = face.C, face.E

    def pred(p):
        d = p - C
        ang = math.degrees(math.atan2(abs(d[0]), -d[1]))     # 0 = straight ahead (-y)
        lvl = np.interp(ang, angs, lvls)
        if p[2] - E[2] < lvl: return False
        # keep the ears out for short styles
        return True
    return pred


def clip_planes(h, g, cfg):
    """Planes that boundary loops are flattened onto: straight hems, cuffs and waistbands."""
    J = lambda b, e="head": h.joint[h.skel["bones"][b][e]]
    out = []
    if g["region"] == "shirt":
        if cfg.get("sleeve") != "long":
            for sd in ("L", "R"):
                a0, a1 = J("upperarm01." + sd), J("lowerarm01." + sd)
                out.append((a0 + (a1 - a0) * 0.42, a1 - a0, 0.05))
        else:
            for sd in ("L", "R"):
                w = J("wrist." + sd); e = J("lowerarm01." + sd)
                out.append((w + (e - w) / np.linalg.norm(e - w) * 0.045, w - e, 0.05))
    elif g["region"] == "pants":
        out.append((J("root") + np.array([0, 0, 0.10]), (0, 0, 1), 0.05))
        for sd in ("L", "R"):
            out.append((J("foot." + sd) + np.array([0, 0, 0.035]), (0, 0, 1), 0.04))
    elif g["region"] == "shoes":
        for sd in ("L", "R"):
            out.append((J("foot." + sd) + np.array([0, 0, 0.035]), (0, 0, 1), 0.03))
    return out


def garment_offset_fn(h, g):
    return None


def hair_volume_fn(h, hcfg):
    top = hcfg.get("top_volume", 0.0)
    if top <= 0: return None
    zt = None

    def fn(p, n):
        # more volume on the crown, less at the edges: weight by how upward-facing the normal is
        return top * max(0.0, n[2]) ** 1.5
    return fn


# ── skin ────────────────────────────────────────────────────────────────────────────────
def skin_textures(h, body, cfg, res=2048):
    s = cfg["skin"]; hc = cfg["hair"]
    r = raster(body, res)
    P, N, M = r["pos"], r["nrm"], r["mask"]
    face = Face(h, body)
    seed = s["seed"]
    tone = np.array(s["tone"], np.float32)

    # base tone with low-frequency mottling and fine variation
    col = np.broadcast_to(tone, P.shape).astype(np.float32).copy()
    mott = fbm(P, 9.0, 4, seed) - 0.5
    fine = fbm(P, 140.0, 2, seed + 7) - 0.5
    col *= (1 + mott[..., None] * 0.10 + fine[..., None] * 0.05)

    rel = P - face.E
    x, y, z = rel[..., 0], rel[..., 1], rel[..., 2]
    ax = np.abs(x)
    front = smoothstep(-0.1, -0.5, N[..., 1])        # faces the camera (-y)
    head_zone = smoothstep(-0.16, -0.12, z)

    # redness: cheeks, nose, ears, lips surroundings
    red = np.array([0.72, 0.30, 0.28], np.float32)
    cheeks = np.exp(-(((ax - 0.040) / 0.018) ** 2 + ((z + 0.032) / 0.018) ** 2)) * front
    nose = np.exp(-((x / 0.012) ** 2 + ((z + 0.035) / 0.02) ** 2)) * front
    ears = np.exp(-(((ax - 0.075) / 0.012) ** 2 + ((z + 0.01) / 0.03) ** 2)) * head_zone
    redness = (cheeks * 0.8 + nose * 0.6 + ears * 0.5) * s["redness"] * 2.2
    col = col * (1 - redness[..., None]) + red * redness[..., None] * 0.9 + col * redness[..., None] * 0.1

    # lips
    m = face.mouth - face.E
    lip_d = ((x / 0.024) ** 2 + ((z - m[2]) / 0.0105) ** 2)
    lips = smoothstep(1.15, 0.75, lip_d) * smoothstep(0.0, -0.4, N[..., 1]) * smoothstep(face.nose[1] - face.E[1] + 0.035, face.nose[1] - face.E[1] + 0.005, y)
    lipc = np.array(s["lips"], np.float32)
    col = col * (1 - lips[..., None] * 0.8) + lipc * lips[..., None] * 0.8
    # lip line
    line = np.exp(-((z - m[2]) / 0.0015) ** 2) * smoothstep(1.0, 0.6, lip_d) * front
    col *= (1 - line[..., None] * 0.35)

    # eye sockets / lid margins (reads as lashes + shading), stronger with age
    for eye in (face.eyeL, face.eyeR):
        d = P - eye
        dist = np.sqrt((d[..., 0] / 1.0) ** 2 + (d[..., 2] / 0.8) ** 2)
        margin = np.exp(-((dist - 0.0125) / 0.0022) ** 2) * front * smoothstep(0.03, 0.0, np.abs(d[..., 1]))
        upper = margin * (d[..., 2] > -0.002)
        col *= (1 - upper[..., None] * 0.75 - (margin - upper)[..., None] * 0.25)
        socket = np.exp(-((dist - 0.018) / 0.009) ** 2) * front
        col *= (1 - socket[..., None] * (0.06 + 0.10 * s["age"]))

    # eyebrows: arch above each eye, strand-noise broken up
    bc = np.array(s["brow"], np.float32)
    strands = fbm(P * np.array([1, 1, 3.0]), 900.0, 2, seed + 3)
    brows = 0
    for sign in (1, -1):
        bx = (x * sign - 0.010) / 0.042                 # 0 at inner end → 1 at outer end
        arch = 0.0205 + 0.0055 * np.sin(np.clip(bx, 0, 1) * math.pi * 0.85) - 0.003 * np.clip(bx - 0.7, 0, 1)
        thick = (0.0055 - 0.0025 * np.clip(bx, 0, 1)) * s["brow_thickness"]
        b = smoothstep(0.0, 0.08, bx) * smoothstep(1.05, 0.85, bx) * np.exp(-((z - arch) / thick) ** 2 * 1.5)
        brows = brows + b * front * (x * sign > 0)
    brows = np.clip(brows * (0.65 + 0.6 * strands), 0, 1)
    col = col * (1 - brows[..., None] * 0.85) + bc * brows[..., None] * 0.85

    # stubble
    if s["stubble"] > 0:
        st_region = smoothstep(-0.028, -0.048, z - 0.006 * (ax / 0.05)) * smoothstep(-0.135, -0.105, z) \
            * smoothstep(0.075, 0.05, ax) * smoothstep(0.06, 0.02, y - (face.C[1] - face.E[1]))
        st_region *= (1 - lips) * (1 - nose)
        dots = fbm(P, 2600.0, 1, seed + 9)
        stub = st_region * s["stubble"] * (0.55 + 0.45 * dots)
        col *= (1 - stub[..., None] * np.array([0.42, 0.40, 0.36], np.float32))

    # age: forehead lines, crow's feet, nasolabial folds, spots
    if s["age"] > 0:
        a = s["age"]
        forehead = smoothstep(0.03, 0.04, z) * smoothstep(0.075, 0.06, z) * smoothstep(0.05, 0.03, ax) * front
        lines = (np.sin(z * 2 * math.pi / 0.0075) * 0.5 + 0.5) ** 6 * forehead
        crow = 0
        for eye in (face.eyeL, face.eyeR):
            d = P - eye
            crow = crow + np.exp(-((np.abs(d[..., 0]) - 0.025) / 0.006) ** 2 - (d[..., 2] / 0.012) ** 2) * \
                (np.sin(np.arctan2(d[..., 2], np.abs(d[..., 0])) * 18) * 0.5 + 0.5) ** 4
        fold = 0
        for sign in (1, -1):
            # nose wing → mouth corner
            t = np.clip((-(z + 0.03)) / 0.04, 0, 1)
            fx = 0.018 + 0.012 * t
            fold = fold + np.exp(-((x * sign - fx) / 0.0025) ** 2) * smoothstep(-0.02, -0.03, z) * smoothstep(-0.085, -0.07, z) * front
        spots = smoothstep(0.72, 0.8, fbm(P, 60.0, 2, seed + 11)) * 0.5
        wr = (lines * 0.25 + crow * 0.2 + fold * 0.3) * a
        col *= (1 - wr[..., None])
        col = col * (1 - spots[..., None] * a * 0.25) + np.array([0.45, 0.30, 0.22], np.float32) * spots[..., None] * a * 0.25
        col = col * (1 - 0.06 * a) + np.mean(col, axis=-1, keepdims=True) * 0.06 * a   # slightly less saturated

    # scalp under the hair: tint to hair colour so any gaps read as hair
    hair_line = hairline_fn(face, hc["style"])
    # vectorised hairline test (same profile as hairline_fn)
    d = P - face.C
    ang = np.degrees(np.arctan2(np.abs(d[..., 0]), -d[..., 1]))
    prof = HAIR_PROFILES[hc["style"]]
    lvl = np.interp(ang, [a for a, _ in prof], [l for _, l in prof])
    headish_px = r["interp"](face.headish.astype(np.float32)[:, None])[..., 0]
    scalp = smoothstep(-0.004, 0.004, (P[..., 2] - face.E[2]) - lvl) * (headish_px > 0.5)
    hcol = np.array(hc["color"], np.float32) * 0.8
    col = col * (1 - scalp[..., None]) + hcol * scalp[..., None]

    col = np.clip(col, 0, 1)
    # roughness
    rough = 0.52 + (fbm(P, 220.0, 2, seed + 5) - 0.5) * 0.12
    rough = rough - lips * 0.17 - nose * 0.08 + cheeks * 0.04 + brows * 0.15
    if s["stubble"] > 0: rough = rough + stub * 0.1
    rough = np.clip(rough, 0.25, 0.85)

    col = dilate(col, M)
    rough = dilate(rough, M)
    return col ** (1 / 1.0), rough


# ── fabric ──────────────────────────────────────────────────────────────────────────────
def fabric_textures(h, body, g, face_ids, res=1024):
    r = raster(body, res, face_ids)
    P, M = r["pos"], r["mask"]
    seed = g["seed"]
    base = np.array(g["color"], np.float32)
    # weave: two crossing fine sine sets in world space (≈ 1.2 mm pitch) + yarn noise
    k = 2 * math.pi / 0.0016
    weave = (np.sin(P[..., 0] * k + P[..., 2] * k * 0.2) * np.sin(P[..., 2] * k)) * 0.5 + 0.5
    yarn = fbm(P, 400.0, 2, seed)
    mott = fbm(P, 12.0, 3, seed + 1) - 0.5
    # soft folds: anisotropic low-freq noise stretched along the limb (z)
    folds = fbm(P * np.array([1.0, 1.0, 0.25]), 30.0, 3, seed + 2)
    col = base * (1 + mott[..., None] * 0.08 + (yarn[..., None] - 0.5) * 0.06 * g["weave"]) \
        * (0.92 + 0.12 * folds[..., None])
    rough = np.clip(g.get("rough", 0.85) + (yarn - 0.5) * 0.08, 0.2, 1.0)
    height = folds * 1.0 + (yarn - 0.5) * 0.15 * g["weave"]
    height = cv2.GaussianBlur(height.astype(np.float32), (0, 0), 1.0)
    nrm = height_to_normal(height, 0.35)
    col = dilate(np.clip(col, 0, 1), M)
    rough = dilate(rough, M)
    nrm = dilate(nrm, M)
    return col, rough, nrm


# ── hair ────────────────────────────────────────────────────────────────────────────────
def hair_textures(h, body, hc, face_ids, res=1024, coverage=None, layer=0):
    r = raster(body, res, face_ids)
    P, M = r["pos"], r["mask"]
    face = Face(h, body)
    seed = hc["seed"]
    crown = np.array([face.C[0], face.C[1] + 0.02, face.top])
    d = P - crown
    # strands radiate from the crown: stripe coordinate = azimuth around the crown axis,
    # warped by noise so they wave a little
    az = np.arctan2(d[..., 0], d[..., 1])
    rad = np.sqrt(d[..., 0] ** 2 + d[..., 1] ** 2)
    warp = (fbm(P, 25.0, 3, seed) - 0.5) * 0.9
    coord = (az + warp) * 260.0
    strands = (fbm(np.stack([coord, rad * 40, np.zeros_like(coord)], -1), 1.0, 3, seed + 1))
    fine = (np.sin(coord * 3.1) * 0.5 + 0.5)
    base = np.array(hc["color"], np.float32)
    clump = fbm(P, 45.0, 2, seed + 4)
    v = 0.62 + 0.5 * strands + 0.12 * fine - 0.12 * (1 - clump) + 0.08 * layer
    col = base * v[..., None]
    if hc["gray"] > 0:
        gr = smoothstep(0.35, 0.65, fbm(np.stack([coord * 2.0, rad * 30, np.ones_like(coord)], -1), 1.0, 2, seed + 7))
        mix = gr * hc["gray"]
        col = col * (1 - mix[..., None]) + np.array([0.78, 0.77, 0.75], np.float32) * mix[..., None] * v[..., None]
    rough = np.clip(0.42 + (1 - strands) * 0.2, 0.3, 0.8)
    height = strands * 1.0
    nrm = height_to_normal(cv2.GaussianBlur(height.astype(np.float32), (0, 0), 1.2), 0.25)
    dd = P - face.C
    ang = np.degrees(np.arctan2(np.abs(dd[..., 0]), -dd[..., 1]))
    prof = HAIR_PROFILES[hc["style"]]
    lvl = np.interp(ang, [a for a, _ in prof], [l for _, l in prof])
    above = (P[..., 2] - face.E[2]) - lvl
    tips = fbm(np.stack([coord * 1.0, np.zeros_like(coord), np.zeros_like(coord)], -1), 1.0, 2, seed + 9)
    alpha = (above > 0.003 + tips * 0.014).astype(np.float32)
    if coverage is not None:
        sparse = fbm(np.stack([coord * 1.7, rad * 18, np.full_like(coord, 3.0)], -1), 1.0, 2, seed + 13)
        alpha *= (sparse > 1 - coverage).astype(np.float32)
    col = dilate(np.clip(col, 0, 1), M); rough = dilate(rough, M); nrm = dilate(nrm, M)
    alpha = np.where(M, alpha, 0.0)
    return col, rough, nrm, alpha
