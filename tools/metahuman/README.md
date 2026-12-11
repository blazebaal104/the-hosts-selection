# MetaHuman → mobile glb

The three bundled hosts are MetaHumans made in Unreal Engine 5.8 (MetaHuman Creator presets, restyled),
built at HIGH quality and converted here for Filament/SceneView.

## 1. Export from Unreal (per host, into `Tools/export/HostNN/`)

| file | how |
|---|---|
| `face.glb` | glTF exporter, `SKM_*_FaceMesh`, LOD0 |
| `body_lod0.glb` | glTF exporter, `SKM_*_BodyMesh`, LOD0, material baking off |
| `outfit.glb` + `outfit.fbx` | glTF **and** FBX export of `*_Outfits` (the glTF skin weights are corrupt, the FBX ones are used) |
| `cards_<groom>.glb` | static `*_CardsMesh_Group0_LOD1` of each groom |
| `<groom>_CardsAtlas_Attribute.png` | the groom's cards atlas (eyebrows without one borrow `eyebrow_atlas.png`) |
| `Tools/tex/HostNN/*_s.png` | `T_Head_LOD1_{BC,N,SRMF}_VT`, `T_Body_{BC,N,SRMF}_VT`, `T_Teeth_BC`, `T_Eye{Iris,Sclera}{L,R}_BC`, downscaled |

The glTF exporter's baked face/body textures are unusable, so the source textures are exported instead.

## 2. Assemble (Blender 5.x as a Python module)

```
python3 -I mh_assemble.py -- Tools/export/Host02 Host02 raw_02.glb --tex Tools/tex/Host02 --render previews/h02
python3 glb_compress.py raw_02.glb host_02.glb
```

`mh_assemble.py` bakes the rest pose into the meshes, copies the FBX outfit weights, folds the ~900
facial/helper joints into a 56-joint core skeleton (≤ 4 influences), rebuilds the materials from the
source textures (iris composited into the sclera, DirectX → OpenGL normals), colours hair cards from
the attribute atlas, tints the garments and authors an original 6 s `Idle` (`idle_mh.py`).
It also bakes ambient occlusion (Cycles) for skin, body and garments. `glb_compress.py` packs it with roughness into one ORM texture, tunes specular/sheen for Filament and re-encodes opaque textures as JPEG with per-role size caps (~9–10 MB per host): `python3 glb_compress.py raw_02.glb host_02.glb raw_02_ao`.
