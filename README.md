# KUNAI-360

A printable housing for the Insta360 ONE X, generated from code rather than modelled
by hand. Two halves, both watertight, both verified geometrically before they are
allowed out.

![The case](docs/PREVIEW.png)

## Why it is a generator and not an STL

The camera is a fixed set of holes in fixed places — lens, display, two buttons, three
mics, a charge port, a battery door, an LED slit. Every one of those is a constant in
`generator/kunai_360_onex_v4.py`, so a fit complaint becomes a number, not a remodel.
The changelog in [`docs/CHANGELOG_v4.md`](docs/CHANGELOG_v4.md) is a list of real
print-test complaints and the exact constant each one moved.

That is the whole point of the project. "The battery door is on the wrong side"
should be `BATT_EDGE = -1`, not an afternoon.

![Feature map](docs/FEATURE_MAP.png)

## Print it

```bash
pip install numpy trimesh scikit-image scipy
python3 generator/kunai_360_onex_v4.py       # writes both halves
python3 generator/verify.py                  # 26 geometric checks, exits 1 on any failure
```

Or print the STLs in `models/` directly. Both halves are brim-free on both faces by
construction — small first-layer islands under 12 mm² are carved away so nothing
minimally-connected is left for the nozzle to sweep.

| Part | Size | Faces | Watertight |
|---|---|---|---|
| `models/kunai_bottom.stl` | 182 × 78 × 14 mm | ~265 k | yes |
| `models/kunai_top.stl` | 182 × 78 × 12 mm | ~255 k | yes |

## Read this before you print

`CAV_T` is **17.5 mm**, below the 18.3 mm caliper reading of the camera body. It only
seats if your printed pocket runs oversized, which is typical FDM wall bow. **If the
camera will not drop in, that is why** — raise `CAV_T` toward 18.3. Width had a real
1.6 mm of slop and is the safe axis to tighten; height is not.

Verification is geometric, not "it ran": `verify.py` checks that each feature landed
where the constant said, that the tongue-and-groove seal is broken across the door and
port so the rim cannot block them, and that both halves are watertight. It returns 26/26
— **against the voxel volume it rebuilds in memory, not against the STLs in `models/`.**
It imports the generator and calls `build_volume()`; it opens no file.

That distinction is not pedantry, and this line used to hide it by reading "26/26 on the
shipped models". If you print the meshes in `models/` rather than regenerating them,
nothing in this repo has checked the bytes you downloaded. Wish It Better §2's E2 asks
for a check at the artifact the reader touches, and this is one of the two clauses
keeping this project at L0 rather than L1 — see `wish-it-better.json`, which names both
and the way back.

## Where it came from

It began as a request from a family member for a printed kunai — the throwing-knife
silhouette is theirs, drawn on paper. Enclosing a 360 camera in it was the author's
own idea, which is the less generous half of the story and worth saying out loud.

The surface pattern is a Schoen gyroid. v3 sampled it at each face's true Z, and the
back face sits at Z≈0 where the three-term gyroid collapses to `sin(SX)cos(SY)+sin(SY)`
— degenerate stripes, which is why the back "looked like a squiggly pattern." v4
samples one slice at the front-surface Z and extrudes it into both faces, so both get
the same real maze and the straight-extruded grooves carry no internal overhang.

Method notes, including the voxel/marching-cubes approach: [`docs/METHOD.md`](docs/METHOD.md).

## Wish it better

This project is on the [Wish It Better](https://mrdirno.github.io/vibe-cards/) network.
Fork it, point your agent at it, and send the improvement back — or just open an issue
saying what did not fit. Print-test feedback is the most valuable thing you can send,
because every constant in here came from someone printing it and complaining.

There is a physical card for this project: tap it and it opens this repository.
The cards are made with [Card Studio](https://mrdirno.github.io/vibe-cards/studio/).

**Licence, split on purpose.** The generator and the verifier are MIT — take them.
The kunai silhouette is not the author's: it came from a family member's drawing,
given freely and never given to be sold, so the form and the printed models are
CC BY-NC 4.0. See [`LICENSE`](LICENSE) and [`LICENSE-DESIGN`](LICENSE-DESIGN).
