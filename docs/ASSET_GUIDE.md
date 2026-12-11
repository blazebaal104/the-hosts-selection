# 3D asset & shader integration guide

How to get bodies, lighting and portraits into the app so the stage looks like the reference frame:
a dim charcoal studio, a soft key from camera-left, cool rim light on hair and shoulders, and the
bodies behind the active one dissolving into bokeh.

Everything the code expects:

```
app/src/main/assets/
├── models/
│   ├── host_01.glb        37 · MAN
│   ├── host_02.glb        24 · WOMAN
│   └── host_03.glb        59 · WOMAN
├── environments/studio/
│   └── studio_ibl.ktx     pre-filtered studio IBL (cmgen output)
└── portraits/
    ├── host_01.webp       square head shots, ~512 px
    ├── host_02.webp
    └── host_03.webp
```

The repo ships three procedurally generated MakeHuman bodies (see `tools/hostgen/`), their
portraits, and a studio HDRI (`environments/studio/studio.hdr`, which is pre-filtered at startup).
Replace any of them with your own using the rules below. A missing `.glb` shows a clay mannequin,
a missing studio file falls back to SceneView's neutral IBL, and a missing portrait shows a
silhouette. Paths are set per body in `model/HostRoster.kt`.

---

## 1. The character `.glb` files

### What the stage does with them (so you don't have to)

`HostStage.kt` reads each model's bounding box and **scales it to the body's real height**
(`heightCm` in the roster), **puts the feet on the floor** and **centres it in X/Z**. Export units and
pivot therefore don't matter, as long as:

- **+Y is up and the character faces +Z** (glTF's default; the camera looks down −Z at the body).
- The model is in a **neutral standing pose** whose bounding box is roughly the body (no props
  sticking out far, no stray bones far away, which would shrink it when scaled).

### Animation

- Include one looping **idle** clip (breathing and a small weight shift, 3–6 s). Name it `Idle`.
  The code looks for the name in the roster, then any clip containing "idle", then the first clip.
- Mixamo "Breathing Idle" or "Idle" retargeted onto your rig works well. Bake to the deform
  skeleton, 30 fps, and loop it cleanly (the first and last frames must match).
- If a file has **no** clips, the app applies a subtle procedural breathing sway instead.
- Keep it to **≤ 4 bone influences per vertex** and preferably **≤ 150 joints**. Drop face bones
  you don't animate; they still cost skinning time.

### Mobile budgets (per hero body)

| Item | Target |
|---|---|
| Triangles | 30–60 k (head 10–15 k of that) |
| Materials | 4–6: skin (head), skin (body), eyes, hair, top, bottoms |
| Textures | 2048² face/head, 1024² body/cloth, 1024² hair |
| File size | 8–20 MB with JPEG/PNG; 3–8 MB with KTX2 + Draco |

Three bodies are on screen at once, so these numbers add up three times.

### PBR material recipes (glTF metallic-roughness)

Filament's glTF loader (gltfio) maps standard glTF materials and these extensions:
`KHR_materials_sheen`, `clearcoat`, `transmission`, `volume`, `ior`, `specular`,
`emissive_strength`, `unlit`, `KHR_texture_transform`, `KHR_texture_basisu`, `KHR_draco_mesh_compression`,
`KHR_mesh_quantization`. Avoid `EXT_meshopt_compression` with `-mi`/GPU instancing, and AVIF textures.

**Skin**: this is what makes or breaks the realism.
- Base colour: a clean albedo with **no baked lighting or AO**. Keep it a bit desaturated; the
  PBR Neutral tone mapper shows colours as authored.
- Metallic `0`. Roughness about **0.45–0.55** across the face, lower on the lips and nose tip
  (0.35), higher on the cheeks (0.6). Put that variation in the roughness map; it matters more than
  resolution.
- `KHR_materials_specular`: `specularFactor ≈ 0.5`, which gives skin's ~2.8 % F0 (reflectance 0.35).
- A detailed **normal map** (pores). Use the micro-normal at 2k rather than a 4k albedo.
- **Subsurface scattering:** glTF has no standard SSS extension, so gltfio renders skin with the
  standard lit model. Two ways to get the soft, warm look:
  1. *(Recommended for mobile)* bake a subtle red-shifted SSS into the albedo's shadowed areas
     (ears, nostrils, eyelid creases) and keep roughness ≥ 0.45. With the soft key light in this
     scene, this reads as skin at portrait distance.
  2. *(Advanced)* compile a Filament material with `shadingModel : subsurface` using `matc` from
     **Filament 1.77.x** (it must match the runtime SceneView 4.79 ships). After load, replace the
     skin primitives' material through `ModelNode.renderableNodes[i].setMaterialInstanceAt(...)`
     and copy the base-colour and normal textures across. Budget ~0.5 ms GPU per body.

**Hair**: hair cards with alpha. Use `alphaMode: MASK` (cutoff 0.3–0.5) for the inner layers and
`BLEND` only for a thin outer layer of flyaways. Sorted blended hair on three bodies is the most
expensive thing on screen. Roughness 0.35–0.5, and a slight `KHR_materials_specular` tint
toward the hair colour.

**Cloth** (the T-shirt in the reference): use `KHR_materials_sheen` with `sheenColor` ≈ albedo ×
0.3 and `sheenRoughness` 0.5–0.7. Metallic 0, roughness 0.8–0.9, plus a tiling weave normal at
low strength. Sheen gives cotton that soft rim under the back lights.

**Eyes**: a single sphere with an iris/sclera texture, roughness 0.05–0.1 (sharp catch-light),
and a separate slightly larger cornea shell with `KHR_materials_transmission` if your budget allows.
Add a dark **eye-occlusion** mesh (unlit, multiply) at the lids, or the eyes will look pasted on.

### Exporting

**Blender 4.x → glTF 2.0** (`File ▸ Export ▸ glTF 2.0`):
- Format: **glTF Binary (.glb)**
- Include: *Selected Objects* (armature + meshes), *Custom Properties* off
- Transform: **+Y Up** ✓
- Data ▸ Mesh: *Apply Modifiers* ✓, *UVs* ✓, *Normals* ✓, *Tangents* ✓ (needed for normal maps),
  *Vertex Colors* off unless used
- Data ▸ Material: *Export*; Images: **Automatic** (JPEG for albedo/rough, PNG for normals)
- Data ▸ Shape Keys ✓ if you use blinks/visemes
- Data ▸ Armature: *Use Rest Position* ✓, *Export Deformation Bones Only* ✓
- Data ▸ Skinning ✓, *Include All Bone Influences* **off** (keeps ≤ 4)
- Animation: *Mode = Actions*, *Always Sample Animations* ✓, *Group by NLA Track* ✓. Name the
  action **Idle**.
- Compression: **Draco** level 6 (geometry) is safe; or leave it off and compress afterwards.

Then optionally shrink textures and geometry for mobile:

```bash
npx @gltf-transform/cli optimize host_02.glb host_02.opt.glb \
  --texture-compress ktx2 --compress draco --texture-size 2048
```

(`KHR_texture_basisu` + Draco are both read by gltfio.)

**Character Creator 4 / iClone**: export **FBX (Blender preset, no LOD)** with *Embed Textures*, open
it in Blender with the **CC/iC Blender Tools** add-on so the skin, eye and hair shaders are rebuilt
as Principled BSDF, bake any node-graph effects to textures, then export as above. Use the
*Game Base* / LOD1 topology for mobile budgets.

**MetaHuman**: since MetaHuman left Early Access with UE 5.6 (June 2025), its licence allows using
MetaHuman characters in other engines, under the standard Unreal EULA thresholds. Check the current
terms at metahuman.com/license before shipping. Export from UE as FBX at **LOD 2–3** (LOD 0 is far too
heavy for phones), rebuild the materials in Blender from the exported textures (the UE skin and
eye shaders don't transfer, so use the recipes above), bake grooms to hair cards, then export the
glTF.

**Validate** every file at <https://github.khronos.org/glTF-Validator> or by dropping it on
<https://sceneview.github.io> before adding it to the app.

---

## 2. Studio lighting: the `.ktx` IBL

The image-based light provides the soft ambient light and reflections on skin, eyes and cloth. A
**studio HDRI** (softboxes on a dark room) gives exactly the reference's look; an outdoor HDRI
does not.

1. Pick a studio HDRI, e.g. one of the Poly Haven "studio" HDRIs (CC0). 2k is plenty.
2. Pre-filter it with **`cmgen`** from the Filament release that matches the runtime (1.77.x):

   ```bash
   cmgen --format=ktx --size=256 --deploy=out/ studio_small_08_2k.hdr
   # → out/studio_small_08_2k/studio_small_08_2k_ibl.ktx  (+ _skybox.ktx, not needed)
   ```

3. Copy the `_ibl.ktx` to `app/src/main/assets/environments/studio/studio_ibl.ktx`.

The skybox is intentionally **not** loaded: a physical matte charcoal cyclorama (floor + wall) is
the background, so it catches the studio falloff and blurs naturally with depth of field.

`.ktx`, `.glb` and `.hdr` are listed in `androidResources.noCompress` because Filament reads them
uncompressed.

Prefer a raw `.hdr`? Swap the environment factory in `HostStage.kt` for
`environmentLoader.createHDREnvironment("environments/studio.hdr", createSkybox = false)`. It
pre-filters on the GPU at startup (~100–200 ms) instead of shipping a pre-baked `.ktx`.

### Tuning the light rig

All numbers live in `stage/StudioRig.kt`:

| Light | Default | Effect |
|---|---|---|
| `IBL_INTENSITY` | 6 500 | Overall ambient. Lower it for a moodier room. |
| `KEY_LUX` / `KEY_DIRECTION` | 9 500 lx, from camera-left, high | Face modelling and the main shadow side |
| `FILL_LUX` | 1 600 lx, low right | How dark the shadow side gets |
| `RIM_CANDELA` ×2 | 70 000 cd, behind-above | Hair and shoulder edges against the dark wall |
| `TOP_CANDELA` | 38 000 cd, overhead | Top-down studio falloff on the floor |

Exposure is physical: **f/2 · 1/3600 s · ISO 100**, which is the same EV as SceneView's default but
with a wide-open aperture. To brighten or darken the scene, change `ISO`. Leave the aperture alone,
because the aperture drives the bokeh.

---

## 3. Depth of field (the background bokeh)

Filament's DOF is physically based: the blur comes from **aperture (f/2)**, **focal length (60 mm)**
and **focus distance** (camera → active face, recomputed every frame as the ring turns). At ~2.2 m
focus, the bodies at the back of the ring (~4.9 m) get strong blur and the wall (~8.6 m) gets
creamy blur.

- More or less blur: `DOF_COC_SCALE` (1 = physical; the default 1.8 is cinematic).
- Cap the largest bokeh disc on low-end GPUs: `DOF_MAX_APERTURE_M`.
- The DOF pass costs ~1–2 ms on mid-range Adreno/Mali. On weak devices, set `DOF_COC_SCALE = 0f`, or
  switch `renderQuality` to `RenderQuality.Performance`.
- On flagship tablets, `renderQuality = RenderQuality.Cinematic` adds 4× MSAA and higher-quality AO.

---

## 4. Portraits (the square thumbnail in the card)

Render them from the **same model in Blender with the same HDRI**, so the thumbnail matches the
live body: an 85 mm camera, head and shoulders, a neutral grey background (#9A9A98 → #5E5E5E
gradient), 512 × 512 px, exported as WebP (quality 85) to `assets/portraits/host_0N.webp`.

---

## 5. Checklist before a body goes in

- [ ] Faces +Z, +Y up, neutral standing pose, one looping `Idle` clip
- [ ] ≤ 60 k tris, ≤ 6 materials, ≤ 4 influences per vertex
- [ ] Skin roughness 0.45–0.55 with a map, specular ≈ 0.5, no baked lighting in the albedo
- [ ] Hair mostly `MASK`; cloth uses `KHR_materials_sheen`
- [ ] Passes the glTF Validator with no errors
- [ ] `heightCm` in `HostRoster.kt` set to the character's real height
- [ ] Portrait rendered with the same HDRI
