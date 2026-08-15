# KUNAI-360 v4 — Insta360 ONE X housing (fit/ergonomics + print-failure pass)

Operator print-test feedback on the v3 part, 2026-05-31. Generator:
[`../../models/kunai_360_onex_v4.py`](../../models/kunai_360_onex_v4.py).
Method unchanged: REAL Pearl-Box voxel + `skimage.marching_cubes` (see `../../READ_FIRST.md`).

## What changed vs v3 (each verified — see below)
| # | Operator note | Fix | Constant / code |
|---|---|---|---|
| 1 | "battery door on the wrong side" | battery door → **−Y** edge | `BATT_EDGE = -1` |
| 2 | "charge port … on the battery side / wrong side" | charge port → **+Y** edge (matches v1) | `USB_EDGE = +1` |
| 3 | "can not be blocked by the snap on rim" | tongue/groove seal **broken across** the door + port spans | `seal_keepout` in `half()` |
| 3b| (residual found by QC) seam mating-land barred the door/port/finger-hole at the mid-plane | re-carve door + port + finger bore **dead last** | end of `build_volume()` |
| 4 | "kinda sloppy … reduce inner height & width by 1 mm" | width −1 (`CAM_CL 0.8→0.3`), height −1 (`CAV_T 18.5→17.5`) | see ⚠ below |
| 5 | "no false wall … open for finger, don't want to drill" | 3/4″ ring bore re-carved after the seam land | `vol[r_ring<…] = -1` last |
| 6 | "cone on concave like pan screws … press nicely" | conical **countersinks** on lens / display / 2 buttons / 2 mics | `_cone()`, `CS_R/CS_D` |
| 7 | "mic holes 1 mm bigger" | Ø1.7 → **Ø2.7** | `MIC_R 0.85→1.35` |
| 8 | "back just looks like a squiggly pattern" + brim-needed | one good gyroid slice **extruded into both faces** + **island-clean** | gyroid block, `MIN_LAND_MM2` |

### Why the back was squiggly (real bug, not just print)
v3 sampled `coral_field` at each face's actual Z. The back face is at **Z≈0**, where `SZ→0` collapses the
3-term Schoen gyroid to `sin(SX)cos(SY)+sin(SY)` — degenerate stripes. v4 samples **one slice at the
front-surface Z** (the look you like) and extrudes it into **both** faces → identical real maze, and the
straight-extruded grooves have **no internal overhang**. Tiny first-layer land blobs (<12 mm²) are carved
away so nothing minimally-connected is left to be swept → **brim-free on both faces**.

## v4.1 — feature-relocation pass (2026-05-31, locations only + 1 cutout-size change)
Operator nudges. **Orientation key (operator-confirmed): camera stands on its mount hole** → mount/microSD
end is the **bottom** (low-X, `BODY_X0`); lens head is the **top** (high-X, `BODY_X1`). "Up" = toward the
lens head. All moves are pure position changes **except** the battery door, which gets taller.

| Operator note | Change | Constant |
|---|---|---|
| charge oval: "center = the current top-edge start point" | center moved **+12.5 mm up** (old top edge); size unchanged | `USB_CX = BODY_X1 − USB_TOP_FT` |
| battery door: "+7 mm, top only, keep bottom, don't recenter" | **top edge up 7 mm** (34.4→27.4); height 45.6→**52.6 mm**; bottom (80) fixed | `BATT_TOP_FT 34.4→27.4` |
| top mic **up** 0.25 | `MIC_X` 6.6→6.35 from top | `MIC_X` |
| lens **down** 0.25 | `LENS_CX` 23.0→23.25 from top | `LENS_CX` |
| settings/menu display **up** 0.25 | `DISP_X` 53.0→52.75 from top | `DISP_X` |
| larger button **down** 0.25 | `MIDBTN_X` 75.5→75.75 from top | `MIDBTN_X` |
| smaller button **down** 0.25 | `SMBTN_X` 93.2→93.45 from top | `SMBTN_X` |
| front bottom LED slit **down** 0.25 | `LED_X` 104.6→104.85 from top | `LED_X` |
| front + back bottom mic **up** 0.25 | `MIC2_X` 4.4→4.65 up from bottom | `MIC2_X` |
| back-middle LED **down** 0.25 | `BACK_LED_X` 55.0→55.25 from top | `BACK_LED_X` |

The one real **cutout-size** change is the battery door (taller); all 0.25 mm items only relocate existing
openings. `generator/verify.py` gained 12 v4.1 checks (door-top extended, door-bottom unchanged, oval shifted
up, each nudge constant landed) → **26/26 checks pass, and the run exits 1** (see the note below).
STLs regenerated, both halves watertight — asserted by the generator at export, not by the verifier.

## ⚠ Cavity height caveat (read before printing)
`CAV_T` is now **17.5 mm**, which is **below the 18.3 mm caliper body** thickness in the CAD notes. It only
seats if your printed pocket runs oversized (typical FDM wall bow). **If the camera won't drop in, that's
why** — bump `CAV_T` back toward 18.3. Width (49.6→48.6) had real 1.6 mm slop and is the safe axis.

## Output (both pass QCC-5 watertight gate)
| Part | File | Size | Faces | Watertight |
|---|---|---|---|---|
| Bottom (−Z) | `kunai_bottom.stl` | 182 × 78 × 14 mm | ~265 k | ✅ |
| Top (+Z) | `kunai_top.stl` | 182 × 78 × 12 mm | ~255 k | ✅ |

## Verification (sovereign, geometric — not just "it ran")
`generator/verify.py` re-runs `build_volume()` and asserts the volume itself: finger hole open
through the seam, battery cut on −Y / not +Y, charge cut on +Y / not −Y, countersink flares wider at the
surface (r 6.5 > 4.5), mic Ø2.7, CAV_W 48.6, CAV_T 17.5 → **all 26 checks pass**.

**The run still exits 1, and this file was the last surface that did not say so.** After the
checks, `verify.py` runs an independent realized-centre audit and ends
`exit(0 if (ok and audit_ok) else 1)`. Today: `ALL PASS  |  realized-center audit: REVIEW` —
the top mic realizes at X=142.280 against an intended 142.880, delta **−0.600 mm**, where the
audit defines landed as `|delta| < RES/2` = 0.25 mm on a 0.50 mm voxel. Checks passing is not
the run passing. Two corrections come with it: the file it names is `generator/verify.py` —
`_verify_kunai_v4.py` has never existed in this repository — and it verifies the **rebuilt
voxel volume**, never the STLs in `models/`, which is the clause holding this project at L0.

## Print orientation (unchanged QCC-4)
Each half **broad-face DOWN, seam UP**. v4 makes that brim-free on **both** halves (island-cleaned extruded
gyroid). Tongue/groove open upward → no overhang. Battery door −Y, charge port +Y.
