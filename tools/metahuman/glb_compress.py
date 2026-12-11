"""Re-encode a glb's textures for mobile: opaque PNG -> JPEG, size caps by role."""
import sys, io, pygltflib
from PIL import Image


def cap_for(name):
    n = name.lower()
    if "head_bc" in n: return 2048
    if "eye" in n or "teeth" in n or "specular" in n or "occlusion" in n or "srmf" in n: return 512
    return 1024


def compress(path, out):
    g = pygltflib.GLTF2().load(path)
    blob = g.binary_blob()
    chunks = []   # rebuild buffer: bufferViews in order
    new_blob = bytearray()
    img_views = {im.bufferView: im for im in g.images}
    for i, bv in enumerate(g.bufferViews):
        data = blob[bv.byteOffset or 0:(bv.byteOffset or 0) + bv.byteLength]
        if i in img_views:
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
    g.buffers[0].byteLength = len(new_blob)
    g.set_binary_blob(bytes(new_blob))
    g.save_binary(out)


if __name__ == "__main__":
    compress(sys.argv[1], sys.argv[2])
