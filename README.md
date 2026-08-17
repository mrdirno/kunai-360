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
where the constant said, and that the tongue-and-groove seal is broken across the door
and port so the rim cannot block them. It returns 26/26 — **against the voxel volume it
rebuilds in memory, not against the STLs in `models/`.** It imports the generator and
calls `build_volume()`; it opens no file.

Two further things this paragraph claimed and did not deliver, both found by an
adversarial pass on 2026-08-14 and both corrected here rather than quietly dropped.

It said `verify.py` also checks "that both halves are watertight". **It does not.** The
`assert m.is_watertight` lives in the generator's `main()`; `verify.py` imports that module
under the name `kv4`, so its `if __name__ == "__main__"` guard never fires and the assert
never runs. The one entry point `verify.py` calls is `build_volume()`, whose call graph
contains no mesh code at all. Watertightness is asserted when you *generate* the STLs, not
when you verify them — which is the same E2 gap as the sentence below, one clause to the
left. Absence of the token was not the proof; reachability was.

And 26/26 is **not the run's verdict**. The script ends `exit(0 if (ok and audit_ok) else
1)`, and today it exits **1**: `ALL PASS  |  realized-center audit: REVIEW`, because the
top mic realizes at X=142.280 against an intended 142.880 — delta -0.600 mm, where the
audit's own header defines landed as `|delta| < RES/2` = 0.25 mm on a 0.50 mm voxel. The
twenty-six checks pass. The run does not, and quoting the count without the exit code is
how that stayed invisible.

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

If you do not have a GitHub account, the box at the bottom of
<https://mrdirno.github.io/kunai-360/> takes a wish with no account and no address, and
that page is what `wish_channel` declares. Until 2026-08-17 the declared channel was a
mailto to a personal address — on a page an NFC chip opens permanently, which is the one
place an address can never be taken back. The reasoning that put it there is kept
verbatim in `wish-it-better.json`, under `_wish_channel_was_a_mailto`.

There is a physical card for this project: tap it and it opens **this page**, not this
repository. The chip carries `persona500.com/c/KUNAI-001`, which redirects to
<https://mrdirno.github.io/kunai-360/> (measured 2026-08-14: 302, against a random-slug
control on the same prefix that lands elsewhere). The distinction is the network's
`shape.site` rule and it is load-bearing: a chip is permanent, so its destination has to
be a surface that can be edited the day someone asks, and a repo page is not that.
The cards are made with [Card Studio](https://mrdirno.github.io/vibe-cards/studio/).

**Licence, split on purpose.** The generator and the verifier are MIT — take them.
The kunai silhouette is not the author's: it came from a family member's drawing,
given freely and never given to be sold, so the form and the printed models are
CC BY-NC 4.0. See [`LICENSE`](LICENSE) and [`LICENSE-DESIGN`](LICENSE-DESIGN).
