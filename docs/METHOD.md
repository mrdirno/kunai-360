# READ THIS FIRST — 3D Fab Lab build process (don't be lazy)

**RULE #1: the design almost always already has a GENERATOR + reference DOCS. Read the source
before building. Do NOT guess or reverse-engineer the look by eye — it wastes hours and produces
the wrong thing.** (Hard lesson from the Pearl Box build: eyeballing the gyroid failed ~6 times;
reading `generate_pearl_box_magnets_v8.py` solved it in one pass.)

**RULE #2: every part must clear the QCC checklist before STL ship.** See
[`QCC_CHECKLIST.md`](QCC_CHECKLIST.md). Standing items:
- **QCC-1** — sacrificial outer membrane on every bed-facing void ≥ 5 mm (fan bores, cable cutouts,
  IEC inlets, panel apertures); operator slices the cap off post-print.
- **QCC-2** — ≥ 2 mm solid inner lining behind any outer texture (watertightness).
- **QCC-3** — ≥ 2 mm flat glue band on every split-part seam.
- **QCC-4** — declare intended print orientation per part (which face on the bed + why).
- **QCC-5** — STL must be watertight + under the ~80 MB face-count ceiling.

New generators cite the QCCs they satisfy in the module docstring.

## Where the real generators / math live
- Fab vault root: `/Volumes/CLAUDE-CODE/FABRICATION_VAULT/01_MASTER_ARCHIVE/FABRICATION/product_design/`
- **Pearl Box (gyroid box):** `containers/pearl_jewelry_box/source/generate_pearl_box_magnets_v8.py`
  → function `resonant_coral_field_clean()`. 4-drawer = `generate_coral_4drawer_magnets.py`.
- **Math foundation:** `08_WAVE_RESEARCH/The Anisotropic Gyroid Prismatic Helix - Engineering.md`
  (AGPH: `G0 = sin x cos y + sin y cos z + sin z cos x − t`; `AGPH = G0(A(z)·R(z)·(x,y,z·a(z)))`).
- **Lamps:** `05_PRACTICAL_DESIGN_2025/FAVORITES/children/generators/` (`child_67_liquid_gyroid`,
  `child_27_gyroid_lattice`, `child_67_schoen_gyroid_twin`) + `FAVORITES/14_swarm/`, `FAVORITES/19_voronoi/`
  (`*_gen.py`). Lamp parts depend on `fabrication.library.lamp_lib`. READ these before building lamps.
- TPMS reference library (STLs + manifests, no generators): `*/library/TPMS_*`.

## THE METHOD (gyroid surface relief) — what the real generator does
A **3-D VOXEL scalar field meshed with `skimage.measure.marching_cubes`**. NOT a 2.5-D heightmap,
NOT vertex displacement, NOT a boolean.
- gyroid `sin x cos y + sin y cos z + sin z cos x`; **`abs(val) − 0.6`** → the double-wall maze.
- **radial twist** about box center; **cell-size modulation** `current_scale 3.5→9.0` via
  `(x+y+z·0.5)·freq_osc`; **Z-anisotropy** (SZ·0.05 vs SX/SY·0.12).
- Sample at RESOLUTION ≈ 0.3–0.55 mm; write the gyroid value **into the wall band only**, force the
  rest solid(+1)/void(−1), add a **2 mm solid lining** for watertightness; texture the drawer fronts too.
- Decimate the marching-cubes output with `fast_simplification` to ~70 MB so files are usable.
- Sample in **assembled coordinates** if the model is split, so the pattern is continuous across the seam.

## STANDARD FAB CLEARANCES (read from the generators — reuse verbatim)
| Feature | Spec |
|---|---|
| Magnet pocket (6×3 mm neodymium) | Ø**6.4** × **3.2** deep (6+0.4 FDM comp, 3+0.2 clearance), Ø8.4 boss |
| Rubber foot recess | Ø**8** × **0.5** deep, inset **12 mm** from corners |
| Finger pull (Chicago/M2) | Ø**2** hole + Ø**12** flat boss in the drawer front |
| Single-gang (Decora) opening | **33.3 mm** wide rectangle (operator drills own screws) |
| IEC C14 inlet aperture | ~**28 × 20 mm** (switched-combo snap-in ~47 × 27 mm) |
| Cooling fan | **70 mm** frame, **61.5 mm** screw centers, Ø**66** bore (intake low / exhaust high) |
| Min wall thickness | **3/16″ = 4.76 mm** (don't be fragile); emboss texture OUTWARD so it never thins |
| Print-bed limit | each printed half must fit **Anycubic Kobra S1 = 250 × 250 × 250 mm** |

## TOOLING (this Mac)
- Python: `numpy`, `trimesh`, `scikit-image` (`marching_cubes`), `fast_simplification` (`pip --break-system-packages`).
- OpenSCAD is broken (Xcode license). Headless 3-D render impossible (pyglet/Cocoa) — preview via
  heightmap hillshade (matplotlib LightSource) or just open the STL in **OrcaSlicer** (auto-repairs).

## THIS BUILD (Orin Nano Super + DE10-Nano enclosure)
See `docs/` (PEARL_BOX_METHOD, ORIN_NANO_SUPER, DE10_NANO) and `box_v2_REAL_pearl/README.md`.
Generators: `models/pearl_box_v2_voxel.py` (carve), `models/pearl_box_v2.py` (geometry),
`models/gyroid_relief.py` (preview/AGPH studies). Inner 16×8×3″; open middle; front-loading drawer
(glues via flat seam wall + square hole); 70 mm end fans; magnet row; feet; finger pulls; one rear
single-gang opening. Print one half per Kobra S1.
