"""MakeHuman (CC0) base mesh + macro targets + default rig, in plain numpy.

Coordinates returned in metres, Blender axes (x right, -y front, z up).
"""
import json, os, re
import numpy as np

MH = "/tmp/mh/makehuman/data"


def load_obj(path):
    V, VT, faces = [], [], []   # faces: (group, [vi..], [ti..])
    group = None
    with open(path) as f:
        for line in f:
            if line.startswith("v "):
                V.append([float(x) for x in line.split()[1:4]])
            elif line.startswith("vt "):
                VT.append([float(x) for x in line.split()[1:3]])
            elif line.startswith("g "):
                group = line.split()[1]
            elif line.startswith("f "):
                vi, ti = [], []
                for tok in line.split()[1:]:
                    p = tok.split("/")
                    vi.append(int(p[0]) - 1)
                    ti.append(int(p[1]) - 1 if len(p) > 1 and p[1] else -1)
                faces.append((group, vi, ti))
    return np.array(V, np.float64), np.array(VT, np.float64), faces


_target_cache = {}


def load_target(rel):
    path = os.path.join(MH, "targets", rel)
    if path in _target_cache:
        return _target_cache[path]
    idx, d = [], []
    with open(path) as f:
        for line in f:
            if not line.strip() or line.startswith("#"):
                continue
            p = line.split()
            idx.append(int(p[0])); d.append([float(p[1]), float(p[2]), float(p[3])])
    t = (np.array(idx, np.int64), np.array(d, np.float64).reshape(-1, 3))
    _target_cache[path] = t
    return t


def tri(v):
    """min / average / max weights for a 0..1 slider (MakeHuman convention)."""
    mx = max(0.0, v * 2 - 1)
    mn = max(0.0, 1 - v * 2)
    return {"min": mn, "average": 1 - (mx + mn), "max": mx}


def age_vals(a):
    if a < 0.5:
        young = max(0.0, (a - 0.1875) * 3.2)
        baby = max(0.0, 1 - a * 5.333)
        child = max(0.0, min(1.0, 5.333 * a) - young)
        return {"baby": baby, "child": child, "young": young, "old": 0.0}
    old = max(0.0, a * 2 - 1)
    return {"baby": 0.0, "child": 0.0, "young": 1 - old, "old": old}


def age_from_years(y):
    if y < 1: return 0.0
    if y < 11: return (y - 1) / 10 * 0.1875
    if y < 25: return 0.1875 + (y - 11) / 14 * 0.3125
    return min(1.0, 0.5 + (y - 25) / 65 * 0.5)


def macro_targets(gender, age_years, muscle, weight, height, proportions, ethnic):
    """Yield (relative target path, weight)."""
    g = {"female": 1 - gender, "male": gender}
    a = age_vals(age_from_years(age_years))
    m = tri(muscle); w = tri(weight)
    hv = tri(height)
    pv = {"uncommon": max(0.0, 1 - proportions * 2), "ideal": max(0.0, proportions * 2 - 1)}
    out = []
    tot = sum(ethnic.values())
    for gn, gw in g.items():
        if gw <= 0: continue
        for an, aw in a.items():
            if aw <= 0: continue
            for eth, ew in ethnic.items():
                out.append((f"macrodetails/{eth}-{gn}-{an}.target", gw * aw * ew / tot))
            for mn, mw in m.items():
                if mw <= 0: continue
                for wn, ww in w.items():
                    if ww <= 0: continue
                    base = gw * aw * mw * ww
                    out.append((f"macrodetails/universal-{gn}-{an}-{mn}muscle-{wn}weight.target", base))
                    for hn in ("min", "max"):
                        if hv[hn] > 0:
                            out.append((f"macrodetails/height/{gn}-{an}-{mn}muscle-{wn}weight-{hn}height.target", base * hv[hn]))
                    for pn, pw in pv.items():
                        if pw > 0:
                            out.append((f"macrodetails/proportions/{gn}-{an}-{mn}muscle-{wn}weight-{pn}proportions.target", base * pw))
    return [(p, wt) for p, wt in out if wt > 1e-6]


def mh_to_blender(P):
    """MakeHuman: y up, +z front, decimetres → Blender: z up, -y front, metres."""
    P = np.asarray(P)
    return np.stack([P[..., 0], -P[..., 2], P[..., 1]], axis=-1) * 0.1


class Human:
    def __init__(self, **params):
        self.V0, self.VT, self.faces = load_obj(os.path.join(MH, "3dobjs/base.obj"))
        V = self.V0.copy()
        for rel, wt in macro_targets(**params):
            if not os.path.exists(os.path.join(MH, "targets", rel)):
                print("  missing target", rel)
                continue
            idx, d = load_target(rel)
            V[idx] += d * wt
        self.Vmh = V
        self.V = mh_to_blender(V)
        sk = json.load(open(os.path.join(MH, "rigs/default.mhskel")))
        self.skel = sk
        self.joint = {k: self.V[v].mean(axis=0) for k, v in sk["joints"].items()}
        self.weights = json.load(open(os.path.join(MH, "rigs/default_weights.mhw")))["weights"]
        # feet on the floor
        body_idx = sorted({i for g, vi, _ in self.faces if g == "body" for i in vi})
        zmin = self.V[body_idx][:, 2].min()
        self.V[:, 2] -= zmin
        self.zshift = zmin
        for k in self.joint: self.joint[k] = self.joint[k] - np.array([0, 0, zmin])

    def group_faces(self, name):
        return [(vi, ti) for g, vi, ti in self.faces if g == name]

    def bone(self, name):
        b = self.skel["bones"][name]
        return self.joint[b["head"]], self.joint[b["tail"]], b["parent"]


def fit_proxy(human, mhclo_path):
    """Fit a MakeHuman proxy (.mhclo) to the morphed human. Returns (verts_blender, obj_path)."""
    lines = open(mhclo_path).read().splitlines()
    scales = {}
    refs = []
    obj = None
    in_verts = False
    for ln in lines:
        s = ln.strip()
        if not s or s.startswith("#"): continue
        p = s.split()
        if p[0] == "obj_file": obj = p[1]
        elif p[0] in ("x_scale", "y_scale", "z_scale"):
            scales[p[0][0]] = (int(p[1]), int(p[2]), float(p[3]))
        elif p[0] == "verts": in_verts = True; continue
        elif in_verts:
            if not re.match(r"^-?\d", p[0]): in_verts = False; continue
            if len(p) == 1: refs.append(([int(p[0])], [1.0], [0, 0, 0]))
            elif len(p) >= 9:
                refs.append(([int(p[0]), int(p[1]), int(p[2])], [float(p[3]), float(p[4]), float(p[5])],
                             [float(p[6]), float(p[7]), float(p[8])]))
    V = human.Vmh
    sc = []
    for ax, i in (("x", 0), ("y", 1), ("z", 2)):
        a, b, ref = scales[ax]
        sc.append(abs(V[a][i] - V[b][i]) / ref)
    sc = np.array(sc)
    out = []
    for idx, w, off in refs:
        pt = sum(V[i] * wi for i, wi in zip(idx, w)) + np.array(off) * sc
        out.append(pt)
    P = mh_to_blender(np.array(out))
    P[:, 2] -= human.zshift
    return P, os.path.join(os.path.dirname(mhclo_path), obj)
