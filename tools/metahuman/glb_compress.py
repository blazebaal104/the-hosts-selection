"""Re-encode a glb's textures for mobile: opaque PNG -> JPEG, size caps by role."""
import sys, io, pygltflib
from PIL import Image


def cap_for(name):
    n = name.lower()
    if n.startswith("eyebrows"): return 1024
    if "head_" in n or "body_bc" in n or "body_n" in n or "_atlas" in n: return 2048
    if "eye" in n or "teeth" in n: return 1024
    if "specular" in n or "occlusion" in n or "srmf" in n: return 512
    return 1024


def tune_materials(g):
    """Filament has no SSS/hair shading: calmer specular reads far better on a phone."""
    for m in g.materials:
        n = m.name or ""; p = m.pbrMetallicRoughness; ext = dict(m.extensions or {})
        if n.endswith(("_Skin", "_Body")):
            ext["KHR_materials_specular"] = {"specularFactor": 0.5}
            # soft reddish sheen: a cheap stand-in for light scattering at the skin's edges
            ext["KHR_materials_sheen"] = {"sheenColorFactor": [0.32, 0.11, 0.07], "sheenRoughnessFactor": 0.5}
        elif n.endswith("_Lashes"):
            m.alphaMode = "MASK"; m.alphaCutoff = 0.4; m.doubleSided = True
        elif n.startswith(("Hair", "Eyebrows")):
            ext["KHR_materials_specular"] = {"specularFactor": 0.25}
            p.roughnessFactor = 0.8; m.alphaMode = "MASK"
            m.alphaCutoff = 0.2 if n.startswith("Eyebrows") else 0.33
        elif "Garment" in n:
            ext["KHR_materials_specular"] = {"specularFactor": 0.3}
        m.extensions = ext


def add_orm(g, blob, ao_prefix, extra):
    """ORM = (baked AO, roughness, 0): glTF occlusion + metallicRoughness share one texture."""
    import os
    import numpy as np
    for m in g.materials:
        f = f"{ao_prefix}_{m.name}.png"
        if not os.path.exists(f): continue
        ao = Image.open(f).convert("L")
        S = ao.size[0]
        p = m.pbrMetallicRoughness
        rough = np.full((S, S), int(255 * (p.roughnessFactor if p.roughnessFactor is not None else 1.0)), np.uint8)
        if p.metallicRoughnessTexture is not None:
            src = g.images[g.textures[p.metallicRoughnessTexture.index].source]
            bv = g.bufferViews[src.bufferView]
            im = Image.open(io.BytesIO(blob[bv.byteOffset or 0:(bv.byteOffset or 0) + bv.byteLength])).convert("RGB").resize((S, S))
            rough = np.asarray(im)[..., 1]
            p.roughnessFactor = 1.0
        a = np.asarray(ao).astype(np.float32)
        a = np.clip((a / 255) ** 1.3 * 255, 0, 255).astype(np.uint8)       # a touch more contact shadow
        orm = Image.fromarray(np.stack([a, rough, np.zeros_like(a)], 2))
        buf = io.BytesIO(); orm.save(buf, "JPEG", quality=90)
        g.bufferViews.append(pygltflib.BufferView(buffer=0, byteOffset=0, byteLength=len(buf.getvalue())))
        extra[len(g.bufferViews) - 1] = buf.getvalue()
        g.images.append(pygltflib.Image(name=m.name + "_orm", mimeType="image/jpeg", bufferView=len(g.bufferViews) - 1))
        g.textures.append(pygltflib.Texture(source=len(g.images) - 1, sampler=0 if g.samplers else None))
        ti = len(g.textures) - 1
        p.metallicRoughnessTexture = pygltflib.TextureInfo(index=ti); p.metallicFactor = 0.0
        m.occlusionTexture = pygltflib.OcclusionTextureInfo(index=ti, strength=1.0)


def compress(path, out, ao_prefix=None):
    g = pygltflib.GLTF2().load(path)
    tune_materials(g)
    blob = g.binary_blob()
    extra = {}
    if ao_prefix: add_orm(g, blob, ao_prefix, extra)
    chunks = []   # rebuild buffer: bufferViews in order
    new_blob = bytearray()
    img_views = {im.bufferView: im for im in g.images}
    for i, bv in enumerate(g.bufferViews):
        data = extra[i] if i in extra else blob[bv.byteOffset or 0:(bv.byteOffset or 0) + bv.byteLength]
        if i in img_views and i not in extra:
            im = img_views[i]
            pil = Image.open(io.BytesIO(data)); pil.load()
            c = cap_for(im.name or "")
            if pil.width > c: pil = pil.resize((c, int(pil.height * c / pil.width)), Image.LANCZOS)
            buf = io.BytesIO()
            has_alpha = pil.mode in ("RGBA", "LA") and pil.getchannel("A").getextrema()[0] < 250
            if has_alpha:
                pil.save(buf, "PNG", compress_level=9); im.mimeType = "image/png"
            else:
                pil.convert("RGB").save(buf, "JPEG", quality=85, optimize=True); im.mimeType = "image/jpeg"
            data = buf.getvalue()
        while len(new_blob) % 4: new_blob.append(0)
        bv.byteOffset = len(new_blob); bv.byteLength = len(data)
        new_blob += data
    used = set(g.extensionsUsed or [])
    for m in g.materials: used |= set((m.extensions or {}).keys())
    g.extensionsUsed = sorted(used)
    g.buffers[0].byteLength = len(new_blob)
    g.set_binary_blob(bytes(new_blob))
    g.save_binary(out)


if __name__ == "__main__":
    compress(sys.argv[1], sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else None)
