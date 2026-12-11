# The Hosts: Host Selection screen

[![Android build](https://github.com/blazebaal104/the-hosts-selection/actions/workflows/android.yml/badge.svg)](https://github.com/blazebaal104/the-hosts-selection/actions/workflows/android.yml)

![The three hosts](docs/previews/hosts.jpg)

Pure-Kotlin Android character-select screen: a **Jetpack Compose** tactical HUD over a **SceneView 4.79
(Filament 1.77)** 3D studio with PBR lighting, skeletal idle animations, a rotating body carousel and
physically based depth of field. No XML layouts, no game engine.

## Run

1. Open the folder in a current Android Studio that supports AGP 9.5 (Gradle JDK 21).
2. Run `app` on a device or emulator with OpenGL ES 3.0. The screen is locked to landscape.
3. The three bodies ship in `app/src/main/assets/models/`. To swap in your own, see **docs/ASSET_GUIDE.md**.

Every push builds a debug APK on GitHub Actions. Download it from the run's **Artifacts** (`the-hosts-debug-apk`).

`./gradlew test` runs the pricing and carousel-math unit tests.

## Controls

| Action | Touch | Keyboard | Gamepad / D-pad |
|---|---|---|---|
| Previous / next body | tap a list row, swipe the 3D view, tap the ← → pill | ← → ↑ ↓, A/D, W/S | D-pad, L1/R1 |
| Pick the gear | `G` prompt | G, Enter | A, Y, D-pad centre |
| Back to the squad | `ESC` prompt, system back | Esc, Backspace | B |

Swiping scrubs the ring live under your finger and snaps to the nearest body on release.

## Layout

```
app/src/main/java/com/thehosts/selection/
├── MainActivity.kt                 immersive full-screen host
├── model/
│   ├── HostModels.kt               HostNpc, NpcStats, NpcTrait, TraitModifier (+ lease pricing)
│   └── HostRoster.kt               the three bodies, wallet, in-world clock
├── ui/
│   ├── HostSelectionViewModel.kt   StateFlow state, carousel stepping, events
│   ├── theme/                      palette, Barlow Condensed / Semi Condensed typography
│   └── hud/
│       ├── HostSelectionScreen.kt  root: stage + swipe layer + vignettes + scaled HUD + input
│       ├── HeaderBar.kt            THE HOSTS + status strip with 1 dp hairlines
│       ├── BodyList.kt             tab, animated rows, carousel progress line
│       ├── NpcCard.kt              header box, stat grid, perk/flaw stack, cost footer
│       ├── HudPrimitives.kt        pills, badges, HP pips, AP diamonds, hazard stripes
│       ├── TraitIcons.kt           Canvas-drawn trait glyphs
│       ├── ControlPrompts.kt       touchable keycap prompts
│       └── Portrait.kt             asset-loaded mugshot with silhouette fallback
├── stage/
│   ├── HostStage.kt                SceneView: camera, DOF, IBL, lights, set, bodies
│   ├── StudioRig.kt                every lighting / lens / exposure number
│   └── CarouselMath.kt             ring placement (pure Kotlin, unit-tested)
└── input/HostInput.kt              keyboard / D-pad / gamepad → intents
```

## Design notes

- **One animated value drives everything.** `carousel` (an `Animatable`) is passed to the 3D ring, the
  camera's framing and focus, and the HUD's progress line, so all of them move together frame by frame.
  The ViewModel keeps an unbounded `carouselStep`, so wrapping from body 03 to 01 turns the ring
  forward instead of spinning it back.
- **The HUD is authored at 1280 × 720 dp** and scaled uniformly through `LocalDensity`, so phones and
  tablets get the same composition as the reference frame.
- **Prices are computed, not hard-coded.** Each body's lease is its base price × every `LEASE ±%`
  trait modifier, rounded to $50 ($2,930 × 0.70 → **$2,050**). The balance is wallet − lease
  (**$17,950 LEFT**) and turns coral when negative.
- **Render on demand.** SceneView 4.x parks the GPU when nothing moves. Every direct Filament write in
  this project (DOF options, IBL intensity) calls `requestRender()`, as the library requires.

## The bundled bodies

`host_01.glb` (37 · man), `host_02.glb` (24 · woman) and `host_03.glb` (59 · woman) are **MetaHumans**
made in Unreal Engine 5.8 and converted for mobile by `tools/metahuman/`:

- face, body, outfit and hair/eyebrow cards merged into one skinned mesh on a 56-joint skeleton
- materials rebuilt from MetaHuman's source textures (skin, eyes, teeth), garments recoloured per host
- an original 6-second looping `Idle` (arms relaxed from the A-pose, breathing, weight shift, head drift)

Each body is ~120 k triangles and ~9–10 MB with 2 k face, body and hair textures and baked ambient occlusion, skinned to ≤ 4 influences.
To regenerate or restyle them, see `tools/metahuman/README.md`.

## Credits & licences

- Code: yours.
- Bodies: MetaHumans created with MetaHuman Creator in Unreal Engine; their meshes and textures are
  Epic Games content used under the MetaHuman / Unreal Engine licence terms. The `Idle` animation and
  the conversion tools are original to this repo.
- Studio lighting: "Monochrome Studio 02" HDRI by Poly Haven (CC0 1.0).
- Fonts: Barlow Condensed and Barlow Semi Condensed (SIL OFL 1.1, see `docs/FONTS_OFL_LICENSE.txt`).
