"""Procedural hair cards: alpha-masked ribbons grown over the scalp along a crown-radial flow."""
import math
import numpy as np
from scipy.spatial import cKDTree
import paint

STYLES = {
    # length (m) as a function of where the root sits: top / sides / back, fringe allowance at the front
    "crop":   dict(top=0.040, side=0.020, back=0.022, fringe=0.004, width=0.005, count=2600, lift=0.004, droop=0.25),
    "pixie":  dict(top=0.085, side=0.040, back=0.045, fringe=0.022, width=0.008, count=1800, lift=0.006, droop=0.55),
    "crop_f": dict(top=0.060, side=0.030, back=0.032, fringe=0.012, width=0.0075, count=1700, lift=0.005, droop=0.4),
}


def strand_texture(color, gray, seed, res=512):
    """Card texture: ~36 tapered strands across U, length along V. RGB + alpha mask."""
    rng = np.random.default_rng(seed)
    H = W = res
    u = (np.arange(W) + 0.5) / W
    v = (np.arange(H) + 0.5) / H
    U, Vv = np.meshgrid(u, v)            # V=0 root (top row) … 1 tip
    alpha = np.zeros((H, W), np.float32)
    shade = np.zeros((H, W), np.float32)
    grayness = np.zeros((H, W), np.float32)
    n = 36
    for i in range(n):
        x0 = rng.uniform(0.04, 0.96)
        wob = rng.uniform(-0.04, 0.04)
        x = x0 + wob * Vv + 0.01 * np.sin(Vv * rng.uniform(4, 9) + rng.uniform(0, 6))
        w = rng.uniform(0.010, 0.022) * (1 - 0.75 * Vv)          # taper to the tip
        end = rng.uniform(0.7, 1.0)
        s = np.clip(1 - np.abs(U - x) / w, 0, 1) * (Vv < end)
        alpha = np.maximum(alpha, s)
        shade = np.maximum(shade, s * rng.uniform(0.7, 1.15))
        if gray > 0 and rng.uniform() < gray:
            grayness = np.maximum(grayness, s)
    a = (alpha > 0.35).astype(np.float32)
    base = np.array(color, np.float32)
    col = base * (0.55 + 0.55 * shade[..., None]) * (1 - 0.35 * Vv[..., None] * 0)  # tips slightly lighter below
    col = col * (0.85 + 0.3 * Vv[..., None])
    if gray > 0:
        g = np.array([0.80, 0.79, 0.77], np.float32) * (0.7 + 0.4 * shade[..., None])
        col = col * (1 - grayness[..., None]) + g * grayness[..., None]
    col = paint.dilate(np.clip(col, 0, 1), a > 0, iters=6)
    rough = np.full((H, W), 0.45, np.float32)
    return col, a, rough


def grow(h, body, face, hair_faces, style, seed):
    st = STYLES[style]
    rng = np.random.default_rng(seed)
    V, N = body.verts, body.normals
    fv = np.array([body.faces[fi] for fi in hair_faces if len(body.faces[fi]) == 4])
    scalp_ids = np.unique(fv)
    tree = cKDTree(V[scalp_ids])
    # sample roots uniformly-ish over the scalp quads
    q = V[fv]                                  # F,4,3
    area = np.linalg.norm(np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]), axis=1) + \
        np.linalg.norm(np.cross(q[:, 2] - q[:, 0], q[:, 3] - q[:, 0]), axis=1)
    pick = rng.choice(len(fv), size=st["count"], p=area / area.sum())
    a, b = rng.uniform(size=(2, st["count"]))
    roots = (q[pick, 0] * (1 - a)[:, None] * (1 - b)[:, None] + q[pick, 1] * a[:, None] * (1 - b)[:, None]
             + q[pick, 2] * a[:, None] * b[:, None] + q[pick, 3] * (1 - a)[:, None] * b[:, None])
    crown = np.array([face.C[0], face.C[1] + 0.025, face.top])
    prof = paint.HAIR_PROFILES[style]
    angs = [p[0] for p in prof]; lvls = [p[1] for p in prof]

    def surf(p):
        _, i = tree.query(p)
        vid = scalp_ids[i]
        return V[vid], N[vid]

    verts, faces, uvs = [], [], []
    segs = 5
    for r in roots:
        d0 = r - face.C
        ang = math.degrees(math.atan2(abs(d0[0]), -d0[1]))
        up = np.clip((r[2] - face.E[2] - 0.0) / (face.top - face.E[2]), 0, 1)
        side_w = np.clip((ang - 45) / 60, 0, 1)
        back_w = np.clip((ang - 110) / 60, 0, 1)
        L = st["top"] * up + (st["side"] * (1 - back_w) + st["back"] * back_w) * (1 - up) * side_w + st["top"] * (1 - up) * (1 - side_w) * 0.7
        L *= rng.uniform(0.75, 1.15)
        width = st["width"] * rng.uniform(0.8, 1.25)
        pts, nrms = [], []
        p = r.copy()
        for k in range(segs + 1):
            sp, sn = surf(p)
            t = k / segs
            off = 0.0015 + st["lift"] * math.sin(min(1.0, t * 1.6) * math.pi / 2) + 0.004 * up * t
            pos = sp + sn * off
            # stop above the hairline (+ fringe allowance at the front)
            dd = pos - face.C
            aa = math.degrees(math.atan2(abs(dd[0]), -dd[1]))
            lim = np.interp(aa, angs, lvls) - (st["fringe"] if aa < 40 else 0.006)
            if k > 1 and pos[2] - face.E[2] < lim:
                break
            pts.append(pos); nrms.append(sn)
            # flow: radial from the crown, tangent to the scalp, drooping with gravity
            flow = p - crown
            flow = flow - np.dot(flow, sn) * sn
            grav = np.array([0, 0, -1.0]); grav = grav - np.dot(grav, sn) * sn
            dirv = flow / (np.linalg.norm(flow) + 1e-9) * (1 - st["droop"] * t) + grav * st["droop"] * t
            dirv += rng.normal(0, 0.12, 3); dirv -= np.dot(dirv, sn) * sn
            dirv /= np.linalg.norm(dirv) + 1e-9
            p = p + dirv * (L / segs)
        if len(pts) < 3:
            continue
        base = len(verts)
        n_pts = len(pts)
        for k, (pp, nn) in enumerate(zip(pts, nrms)):
            if k < n_pts - 1:
                tdir = pts[k + 1] - pp
            else:
                tdir = pp - pts[k - 1]
            side = np.cross(tdir, nn); side /= np.linalg.norm(side) + 1e-9
            w = width * (1 - 0.35 * k / (n_pts - 1))
            verts.append(pp - side * w / 2); verts.append(pp + side * w / 2)
            v = k / (n_pts - 1) * (n_pts - 1) / segs
            uvs.append((0.0, 1 - v)); uvs.append((1.0, 1 - v))
        for k in range(n_pts - 1):
            i0 = base + 2 * k
            faces.append([i0, i0 + 1, i0 + 3, i0 + 2])
    # flatten per-loop uvs
    loop_uvs = [uvs[i] for f in faces for i in f]
    return np.array(verts), faces, loop_uvs
