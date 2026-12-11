"""The three hosts. Ages/sex/build follow the HUD roster; everything else is art direction."""

CONFIGS = {
    # 01 · 37 · MAN · 186 cm · PRIME / HEAVY
    "host_01": dict(
        human=dict(gender=1.0, age_years=37, muscle=0.62, weight=0.62, height=0.72, proportions=0.55,
                   ethnic={"caucasian": 0.55, "african": 0.15, "asian": 0.30}),
        skin=dict(tone=(0.60, 0.43, 0.34), redness=0.10, stubble=0.55, age=0.25, lips=(0.55, 0.33, 0.30),
                  brow=(0.10, 0.07, 0.05), brow_thickness=1.25, seed=11),
        hair=dict(style="crop", color=(0.075, 0.055, 0.045), gray=0.08, thickness=0.007, top_volume=0.010, drape=10, seed=12),
        garments=[
            dict(name="Shirt", region="shirt", drape=40, color=(0.20, 0.215, 0.22), thickness=0.007, sheen=0.6, weave=0.55, seed=13),
            dict(name="Pants", region="pants", drape=30, color=(0.075, 0.08, 0.085), thickness=0.005, sheen=0.25, weave=0.8, seed=14),
            dict(name="Shoes", region="shoes", drape=40, color=(0.05, 0.045, 0.04), thickness=0.009, sheen=0.0, weave=0.1, seed=15, rough=0.45),
        ],
        sleeve="short",
    ),
    # 02 · 24 · WOMAN · 174 cm · YOUNG / THIN — the reference look: white tee, short brown hair
    "host_02": dict(
        human=dict(gender=0.0, age_years=24, muscle=0.45, weight=0.28, height=0.62, proportions=0.65,
                   ethnic={"caucasian": 0.75, "asian": 0.10, "african": 0.15}),
        skin=dict(tone=(0.74, 0.55, 0.45), redness=0.16, stubble=0.0, age=0.0, lips=(0.66, 0.36, 0.36),
                  brow=(0.17, 0.10, 0.06), brow_thickness=0.9, seed=21),
        hair=dict(style="pixie", color=(0.20, 0.11, 0.06), gray=0.0, thickness=0.011, top_volume=0.018, drape=14, seed=22),
        garments=[
            dict(name="Shirt", region="shirt", drape=40, color=(0.80, 0.80, 0.79), thickness=0.007, sheen=0.7, weave=0.5, seed=23),
            dict(name="Pants", region="pants", drape=30, color=(0.16, 0.165, 0.17), thickness=0.005, sheen=0.3, weave=0.8, seed=24),
            dict(name="Shoes", region="shoes", drape=40, color=(0.75, 0.74, 0.72), thickness=0.009, sheen=0.0, weave=0.1, seed=25, rough=0.55),
        ],
        sleeve="short",
    ),
    # 03 · 59 · WOMAN · 161 cm · WORN / WIRY
    "host_03": dict(
        human=dict(gender=0.0, age_years=59, muscle=0.4, weight=0.42, height=0.35, proportions=0.45,
                   ethnic={"caucasian": 0.6, "asian": 0.25, "african": 0.15}),
        skin=dict(tone=(0.70, 0.53, 0.44), redness=0.12, stubble=0.0, age=0.85, lips=(0.58, 0.36, 0.36),
                  brow=(0.42, 0.40, 0.38), brow_thickness=0.75, seed=31),
        hair=dict(style="crop_f", color=(0.62, 0.61, 0.60), gray=0.75, thickness=0.010, top_volume=0.015, drape=12, seed=32),
        garments=[
            dict(name="Shirt", region="shirt", drape=40, color=(0.24, 0.29, 0.27), thickness=0.008, sheen=0.5, weave=0.7, seed=33),
            dict(name="Pants", region="pants", drape=30, color=(0.13, 0.12, 0.11), thickness=0.006, sheen=0.25, weave=0.8, seed=34),
            dict(name="Shoes", region="shoes", drape=40, color=(0.22, 0.15, 0.10), thickness=0.009, sheen=0.0, weave=0.1, seed=35, rough=0.5),
        ],
        sleeve="long",
    ),
}
