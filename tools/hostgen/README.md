# hostgen: procedural MakeHuman hosts → .glb

Builds the three bodies in `app/src/main/assets/models/` and their portraits. Everything runs
headless in Python with Blender's `bpy` module.

```bash
pip install bpy==5.3.1 numpy scipy opencv-python-headless pillow
# MakeHuman data (CC0): base mesh, targets, rig, eyes
git clone --depth 1 --filter=blob:none --sparse https://github.com/makehumancommunity/makehuman.git /tmp/mh
git -C /tmp/mh sparse-checkout set makehuman/data/3dobjs makehuman/data/rigs makehuman/data/eyes \
    makehuman/data/targets/macrodetails
# a studio HDRI for the preview renders (any equirect .hdr), e.g. the one in the app's assets
mkdir -p /tmp/work && cp ../../app/src/main/assets/environments/studio/studio.hdr /tmp/work/monochrome_studio_02_1k.hdr

python3 -I build.py -- host_02 out/host_02.glb --render out/h02   # -I: isolated mode, needed for bpy
```

`--render` also writes `*_full.png`, `*_threequarter.png` and the square `*_portrait.png` used in
the HUD (convert it to `portraits/host_0N.webp`).

| File | What it does |
|---|---|
| `configs.py` | Per-host art direction: MakeHuman sliders, skin, hair style/colour, garments |
| `mh.py` | Loads the base mesh, applies macro targets (MakeHuman's own weighting), computes joints, fits proxies |
| `paint.py` | UV-space rasteriser + procedural skin / fabric / hair textures, garment and hair region selection |
| `build.py` | Assembles the armature, body, garments (draped shells), hair, eyes; exports the glTF |
| `haircards.py` | Grows alpha-masked hair cards over the scalp |
| `idle.py` | Authors the looping `Idle` action |
| `preview.py` | Cycles preview / portrait renders |

To make a new body, add an entry to `configs.py`. For example, `gender` 0…1, `age_years`,
`muscle` / `weight` / `height` / `proportions` 0…1, and an ethnic blend. Then add it to `HostRoster.kt`.
