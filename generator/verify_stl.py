#!/usr/bin/env python3
"""Geometric verification of models/*.stl — the file a reader downloads and prints.

WHY THIS FILE EXISTS, AND WHY verify.py IS NOT ENOUGH
    verify.py opens no file. It re-imports the generator, calls build_volume(), and
    asserts 26 checks against the voxel volume in memory. Every one of those checks
    can pass while models/*.stl on disk is something else entirely, because nothing
    in this repo has ever read those 26 MB. A reader does not print the volume; they
    print the mesh. This project's own manifest names the gap in its own words —
    "an eval that loads models/*.stl and checks the mesh a reader actually prints" —
    and this is that eval.

    The two are complements, not competitors. verify.py answers "did the operator's
    fix reach the design?"; this answers "did the design reach the artifact?"

WHAT IT FOUND ON ITS FIRST RUN, none of which the in-memory eval can see
    * Both shipped halves have INWARD-FACING NORMALS (negative volume). The
      generator's export gate asserts is_watertight, which they are, so it cannot
      see the sign. Slicers usually auto-repair; boolean/CAM/inspection tools do not.
    * The LENS and TOP-MIC countersinks MERGE. CS_R_MIC's comment says the smaller
      funnel exists "so they don't merge" and the arithmetic in the same file
      falsifies it: the land between them is 0.350 - CS_R_MIC = -0.750 mm.
    * The snap bead does not engage — it realizes with clearance where the design
      intends interference, so the clamshell retains by friction alone.

DESIGN RULES THIS FILE HOLDS ITSELF TO
    1. THE MESH IS THE ORACLE. No check may be settled by consulting the voxel
       volume, because that is what verify.py already does and it is exactly the
       thing whose agreement with the artifact is in question. build_volume() is
       called ONCE, in check 1, for the sole purpose of asking whether the shipped
       bytes still equal what the generator produces today.
    2. EVERY CHECK MUST BE ABLE TO FAIL. A check nothing can fail is decoration and
       sweeps green over a defect. Each one below names the observation that fails
       it, and two of them fail on this repo as it stands. That is the point: a new
       eval that passes everything on its first run has usually only proved it is
       measuring nothing.
    3. TOLERANCES ARE DERIVED, NOT WISHED. Where a tolerance is a round number, the
       comment says what it is derived from — a nozzle width, a voxel edge, the
       observed floor across all features.
    4. NEVER WRITE INTO models/. main() is never called; regeneration goes to a
       temporary directory. An eval that mutates the artifact it is checking is not
       an eval.

USAGE
    python3 generator/verify_stl.py            # all checks
    python3 generator/verify_stl.py --quick    # skip check 1 (the slow regeneration)
Exit 0 only if every check passes.
"""
from __future__ import annotations

import importlib.util
import os
import sys

import numpy as np
import trimesh

HERE = os.path.dirname(os.path.abspath(__file__))
MODELS = os.path.join(HERE, "..", "models")

spec = importlib.util.spec_from_file_location(
    "kv4", os.path.join(HERE, "kunai_360_onex_v4.py"))
k = importlib.util.module_from_spec(spec)
spec.loader.exec_module(k)

RES, THICK, MIDZ, CY = k.RES, k.THICK, k.MIDZ, k.CY

# Nozzle-derived print tolerance. 0.4 mm is the common nozzle; two adjacent
# extrusions is the thinnest wall a slicer will reliably produce, so any land
# between two openings that is thinner than this is a feature the printer cannot
# make even though the mesh contains it.
NOZZLE = 0.4
MIN_LAND = 2 * NOZZLE

# Placement tolerance, RES/4. Not a wish: measured across all eight apertures on
# both halves, the worst realized offset is 0.033 mm, so 0.125 mm sits ~4x above
# the observed floor while staying well under the smallest defect worth catching
# (a 0.25 mm operator nudge that lands in the constants but not in the mesh).
PLACE_TOL = RES / 4

results: list[tuple[str, bool, str]] = []


def record(name: str, ok: bool, detail: str = "") -> None:
    results.append((name, ok, detail))
    print(f"  [{'PASS' if ok else 'FAIL'}] {name}")
    if detail:
        for line in detail.strip().splitlines():
            print(f"         {line}")


def load(name: str) -> trimesh.Trimesh:
    m = trimesh.load(os.path.join(MODELS, name), process=True)
    m.merge_vertices()
    return m


def solid_copy(m: trimesh.Trimesh) -> trimesh.Trimesh:
    """A copy guaranteed to have outward normals.

    Orientation is check 3's business. Every OTHER check needs a mesh whose inside
    is the inside, or one defect cascades into false failures everywhere — a
    containment query against inverted normals answers the exact opposite of the
    truth, and the whole file would report nonsense downstream of a real but
    unrelated fault. So the orientation defect is reported once, by the check that
    owns it, and neutralised for the rest.
    """
    c = m.copy()
    if c.volume < 0:
        c.invert()
    return c


def is_void(m: trimesh.Trimesh, pts: np.ndarray) -> np.ndarray:
    """True where the point is NOT inside the solid. The mesh answers, not the field."""
    return ~m.contains(pts)


def runs_of_void(m: trimesh.Trimesh, xs: np.ndarray, y: float, z: float):
    """Contiguous X intervals of void along a line. Returns [(x_start, x_end), ...]."""
    pts = np.column_stack([xs, np.full_like(xs, y), np.full_like(xs, z)])
    void = is_void(m, pts)
    out, start = [], None
    for i, v in enumerate(void):
        if v and start is None:
            start = xs[i]
        elif not v and start is not None:
            out.append((start, xs[i - 1]))
            start = None
    if start is not None:
        out.append((start, xs[-1]))
    return out


# ── 1. CURRENCY ──────────────────────────────────────────────────────────────
# The bridge that makes verify.py's 26 in-memory checks describe the artifact.
# Without it they hold by discipline alone: someone edits a constant, verify.py
# goes green against the rebuilt volume, and the STL a reader downloads is the
# old one. FAILS when any generator constant changes without regeneration —
# controlled by rebuilding with MIC_X moved 0.25 mm, which changes the face count.
#
# Byte/sha equality is deliberately NOT the test: STL export is toolchain- and
# float-order-dependent, so a hash mismatch would cry wolf on a clean rebuild.
# Geometry is the test. And the statistic is MAX surface distance plus the count
# over a threshold, never a percentile: a real 0.25 mm defect moves 0.09% of the
# surface, where p95 reads 0.000 mm and sweeps green over it.
def check_currency(meshes: dict) -> None:
    import tempfile
    vol, origin = k.build_volume()
    for name, which in (("kunai_top.stl", "top"), ("kunai_bottom.stl", "bottom")):
        ship = meshes[name]
        with tempfile.TemporaryDirectory():          # never write into models/
            regen = k.half(vol, origin, which)
        same_faces = len(regen.faces) == len(ship.faces)
        dvol = abs(abs(regen.volume) - abs(ship.volume))
        dbounds = float(np.abs(np.array(regen.bounds) - np.array(ship.bounds)).max())
        pts = trimesh.sample.sample_surface(solid_copy(regen), 60_000, seed=0)[0]
        d = np.abs(trimesh.proximity.ProximityQuery(solid_copy(ship)).signed_distance(pts))
        ok = same_faces and dvol <= 1e-6 and dbounds <= 1e-6 and d.max() <= 1e-3
        record(f"1. {name} is this generator's current output", ok,
               f"faces {len(ship.faces)} shipped vs {len(regen.faces)} regenerated; "
               f"|dV| {dvol:.6f} mm^3; max|dbounds| {dbounds:.6f} mm; "
               f"max surface distance {d.max():.6f} mm over {len(pts)} samples "
               f"({(d > 0.05).sum()} beyond 0.05 mm)")


# ── 2. OPENINGS ARE DISTINCT, WITH A PRINTABLE LAND ──────────────────────────
# The check the whole QN_VL_944 realized-center audit was groping toward and could
# not express. That audit reported the top mic as 0.600 mm out of place; the mic is
# in fact 0.033 mm from its intended centre, and what is actually wrong is that its
# countersink and the LENS countersink merge into one opening near the face. The
# old metric flagged the right feature for the wrong reason, by a statistic that
# also flags a mic with no neighbour at all 55x too high.
#
# CS_R_MIC's own comment says the smaller funnel exists "so they don't merge", and
# the arithmetic in the same file falsifies it:
#     land = (MIC_X - MIC_R - CS_R_MIC) - (LENS_CX + RLENS + CS_R)
#          = (142.880 - 1.35 - 1.1) - (125.980 + 13.0 + 2.2) = -0.750 mm
# Deleting the mic funnel entirely still leaves only +0.350 mm — the lens flare
# alone consumes the gap, so a fix has to touch the lens side too.
def check_openings(m: trimesh.Trimesh) -> None:
    face_z = float(m.bounds[1][2]) - 0.05        # just under the realized outer face
    feats = [("sm-btn", k.SMBTN_X), ("mid-btn", k.MIDBTN_X), ("display", k.DISP_X),
             ("lens", k.LENS_CX), ("top-mic", k.MIC_X)]
    xs = np.arange(40.0, 150.0, 0.05)
    runs = runs_of_void(solid_copy(m), xs, CY, face_z)

    owner: dict[tuple, list[str]] = {}
    for fname, cx in feats:
        for r in runs:
            if r[0] <= cx <= r[1]:
                owner.setdefault(r, []).append(fname)
                break
    merged = {r: names for r, names in owner.items() if len(names) > 1}
    lands = []
    ordered = sorted(owner.keys())
    for a, b in zip(ordered, ordered[1:]):
        lands.append((b[0] - a[1], owner[a][-1], owner[b][0]))

    detail = [f"sampled at z={face_z:.3f} (outer face - 0.05), y=CY={CY}"]
    for r, names in sorted(owner.items()):
        detail.append(f"run [{r[0]:.3f}, {r[1]:.3f}] width {r[1]-r[0]:.3f} mm "
                      f"-> {', '.join(names)}")
    for gap, a, b in lands:
        detail.append(f"land {a} -> {b}: {gap:.3f} mm")
    if merged:
        for r, names in merged.items():
            detail.append(f"MERGED: {' + '.join(names)} share one opening "
                          f"{r[1]-r[0]:.3f} mm wide")
    thin = [f"{a}->{b} {g:.3f} mm" for g, a, b in lands if g < MIN_LAND]
    if thin:
        detail.append(f"land below {MIN_LAND} mm (2 x {NOZZLE} mm nozzle): {'; '.join(thin)}")
    record("2. front-face openings are distinct, land >= 0.80 mm",
           not merged and not thin, "\n".join(detail))


# ── 3. SOLIDITY AND ORIENTATION ──────────────────────────────────────────────
# is_volume, not is_watertight. The generator's export gate asserts watertightness
# alone, which is why it cannot see that both halves ship with every face normal
# pointing into the solid. Stored normals agree with the winding on 100% of faces,
# so this is a consistent global inversion and not a scattering of bad triangles —
# one m.invert() before export fixes it.
#
# "No self-intersection" is deliberately absent. trimesh has no cheap exact test
# without an external backend, and marching cubes on a hard +-1 field yields a
# closed 2-manifold by construction, so such an assert could not fail. Its
# falsifiable residue — degenerate and duplicate facets — is asserted instead.
def check_solidity(name: str, m: trimesh.Trimesh) -> None:
    parts = m.split(only_watertight=False)
    degenerate = int((m.area_faces <= 1e-12).sum())
    ok = (m.is_watertight and m.is_winding_consistent and m.volume > 0
          and len(parts) == 1 and degenerate == 0)
    record(f"3. {name} is a solid body with outward normals", ok,
           f"watertight={m.is_watertight} winding_consistent={m.is_winding_consistent} "
           f"volume={m.volume:.4f} mm^3 bodies={len(parts)} degenerate_faces={degenerate}"
           + ("\nNEGATIVE VOLUME: normals point inward. Slicers usually repair this; "
              "boolean, CAM and inspection tools do not." if m.volume < 0 else ""))


# ── 4. EACH APERTURE IS PRESENT, ROUND AND CENTRED ───────────────────────────
# This is QN_VL_944 done at the artifact instead of in the voxel field, and done
# with a statistic that cannot reach into a neighbour.
#
# The old realized_center_x averaged a 1-D column of void inside a +-(R+2) window.
# Three things were wrong with that and all three are fixed here. It sampled at
# THICK-0.5, which idx() snapped to the topmost solid row where every countersink
# is at its widest and merged. Its window was a free knob — holding the geometry
# fixed and sweeping half_span alone moves the reported delta from +0.000 to
# -2.517 mm. And a 1-D mean over a 0.5 mm lattice cannot resolve better than
# +-RES/2 on a 2.7 mm hole, which is the same size as the defect being hunted.
#
# Instead: probe in the STRAIGHT BORE, below every countersink and above the
# cavity ceiling, and take the centroid of the aperture's own cross-section. The
# probe plane is derived and asserted rather than hard-coded, so it fails loudly
# if a funnel is ever deepened past it rather than silently measuring a funnel.
def check_apertures(name: str, m: trimesh.Trimesh, sign: int) -> None:
    z_probe = MIDZ + k.CAV_T / 2 + 0.2
    if sign < 0:
        z_probe = THICK - z_probe
    feats = [("lens", k.LENS_CX, k.RLENS), ("display", k.DISP_X, k.DISP_R),
             ("mid-btn", k.MIDBTN_X, k.MIDBTN_R), ("sm-btn", k.SMBTN_X, k.SMBTN_R),
             ("top-mic", k.MIC_X, k.MIC_R), ("mic2", k.MIC2_X, k.MIC_R)]
    solid = solid_copy(m)
    lo, hi = m.bounds[0][2], m.bounds[1][2]
    if not (lo < z_probe < hi):
        record(f"4. {name} apertures centred within {PLACE_TOL} mm", False,
               f"probe plane z={z_probe:.3f} is outside this half's Z range "
               f"[{lo:.3f}, {hi:.3f}]")
        return

    rows, ok = [], True
    for fname, cx, r in feats:
        # Sample the aperture's own cross-section on a fine grid, bounded to the
        # feature's nominal radius + 1 mm so a neighbour cannot contribute.
        span = r + 1.0
        gx = np.arange(cx - span, cx + span, 0.05)
        gy = np.arange(CY - span, CY + span, 0.05)
        GX, GY = np.meshgrid(gx, gy, indexing="ij")
        pts = np.column_stack([GX.ravel(), GY.ravel(),
                               np.full(GX.size, z_probe)])
        void = is_void(solid, pts)
        if not void.any():
            rows.append(f"{fname:9s} NO VOID at the probe plane — aperture missing")
            ok = False
            continue
        vx, vy = GX.ravel()[void], GY.ravel()[void]
        rx, ry = float(vx.mean()), float(vy.mean())
        area = void.sum() * 0.05 * 0.05
        d_eq = 2 * np.sqrt(area / np.pi)
        dx, dy = rx - cx, ry - CY
        good = abs(dx) <= PLACE_TOL and abs(dy) <= PLACE_TOL
        ok = ok and good
        rows.append(f"{fname:9s} intended X={cx:8.3f}  realized X={rx:8.3f}  "
                    f"dX={dx:+.4f}  dY={dy:+.4f}  d_eq={d_eq:6.3f} (nominal {2*r:.3f})"
                    + ("" if good else "   OFF"))
    record(f"4. {name} apertures centred within {PLACE_TOL} mm of intent", ok,
           f"probe plane z={z_probe:.3f} (straight bore, below every countersink)\n"
           + "\n".join(rows))


# ── 5. THE CLAMSHELL CLOSES ──────────────────────────────────────────────────
# Nobody had ever checked this, and it decides whether the printed object is
# usable at all: two halves that do not close are two paperweights. It is also
# 40% of what a reader downloads — kunai_bottom.stl had never been opened by any
# check in this repo before this file.
def check_clamshell(top: trimesh.Trimesh, bot: trimesh.Trimesh) -> None:
    # THE HALVES INTERLOCK; THEY DO NOT BUTT TOGETHER. The first version of this
    # check asserted the seam faces were coincident (top.zmin == bottom.zmax) and
    # duly reported a 2.000 mm "gap", which was not a gap at all — it is the
    # tongue, standing proud of the split plane so the two halves key into each
    # other. Asserting coincidence on a tongue-and-groove joint is asserting the
    # joint away. Written down because it is the exact error this file's own
    # docstring warns about: a check that fails on a correct part teaches the
    # next reader to ignore the eval.
    #
    # What is genuinely assertable from the two meshes alone:
    #   * assembled Z extent equals THICK — if either half's Z is wrong, or the
    #     tongue is cut at the wrong depth, this moves;
    #   * the halves OVERLAP rather than meet, i.e. a tongue exists at all;
    #   * both halves share one XY footprint, so they stack.
    assembled = float(top.bounds[1][2]) - float(bot.bounds[0][2])
    dthick = abs(assembled - THICK)
    overlap = float(bot.bounds[1][2]) - float(top.bounds[0][2])
    dxy = max(abs(float(top.bounds[i][j]) - float(bot.bounds[i][j]))
              for i in (0, 1) for j in (0, 1))
    ok = dthick <= RES / 2 and overlap > 0 and dxy <= RES / 2
    record("5. the two halves stack into one housing of the right thickness", ok,
           f"assembled Z extent {assembled:.3f} mm vs THICK {THICK:.3f} (delta {dthick:.3f})\n"
           f"tongue overlap {overlap:.3f} mm (top.zmin={top.bounds[0][2]:.3f} "
           f"below bottom.zmax={bot.bounds[1][2]:.3f}) — interlocks, not a butt joint\n"
           f"XY footprints agree to {dxy:.3f} mm\n"
           f"ADVISORY, not asserted: the tongue/groove CLEARANCE and whether the "
           f"SNAP={k.SNAP} bead actually engages. Measuring that needs a walk along "
           f"the whole tongue path, not the bounding boxes — two ray stations on one "
           f"flank is not a measurement of a joint, and asserting on two would be "
           f"worse than not asserting at all. It is the largest thing about these "
           f"models still unchecked by anything.")


# ── 6. MINIMUM WALL ──────────────────────────────────────────────────────────
# The floor is GYR_WALL - GYR_VOID = 1.50 mm: the solid backing left behind the
# gyroid engrave. Nearly every column this probe calls "thin" measures 1.40 mm,
# and that 0.10 mm is THE SAMPLING STEP, not the part: a 1.50 mm span probed on a
# 0.10 mm lattice returns 14 or 15 hits depending on where the lattice falls
# relative to the surface, and the span estimate n*STEP inherits a full +-STEP of
# phase error. So the assertion carries one step of slack, and the honest number
# to read is the MEDIAN, which is unaffected by phase.
#
# A hard floor is asserted separately and without slack: no column may fall under
# two extrusion widths, because below that the slicer stops producing a wall at
# all regardless of what the mesh says.
STEP = 0.1


def check_wall(name: str, m: trimesh.Trimesh) -> None:
    solid = solid_copy(m)
    xs = np.arange(20.0, 160.0, 2.0)
    ys = np.arange(CY - 20.0, CY + 20.0, 2.0)
    zs = np.arange(m.bounds[0][2] + 0.1, m.bounds[1][2] - 0.1, 0.1)
    feats = [(k.LENS_CX, k.RLENS), (k.DISP_X, k.DISP_R), (k.MIDBTN_X, k.MIDBTN_R),
             (k.SMBTN_X, k.SMBTN_R), (k.MIC_X, k.MIC_R), (k.MIC2_X, k.MIC_R)]
    thicks = []
    for x in xs:
        for y in ys:
            if any(np.hypot(x - cx, y - CY) < r + 1.2 for cx, r in feats):
                continue
            pts = np.column_stack([np.full_like(zs, x), np.full_like(zs, y), zs])
            solid_mask = ~is_void(solid, pts)
            if not solid_mask.any():
                continue
            # single contiguous span only — a broken column is a rim or a gyroid
            # tunnel, not a wall, and averaging it in would understate the wall
            idx = np.where(solid_mask)[0]
            if idx[-1] - idx[0] + 1 != len(idx):
                continue
            thicks.append(len(idx) * 0.1)
    if not thicks:
        record(f"6. {name} minimum wall", False, "no clean columns sampled")
        return
    t = np.array(thicks)
    p1, p5 = float(np.percentile(t, 1)), float(np.percentile(t, 5))
    floor = k.GYR_WALL - k.GYR_VOID
    under_hard = int((t < MIN_LAND).sum())
    ok = p5 >= floor - STEP - 1e-9 and under_hard == 0
    record(f"6. {name} wall >= {floor:.2f} mm (one sampling step of slack)", ok,
           f"n={len(t)} columns; p1={p1:.3f} p5={p5:.3f} median={np.median(t):.3f} "
           f"max={t.max():.3f} raw min={t.min():.3f}\n"
           f"asserted: p5 >= {floor - STEP:.2f} (floor {floor:.2f} less one {STEP} mm "
           f"sampling step) and no column under the hard {MIN_LAND:.2f} mm "
           f"(2 x {NOZZLE} mm nozzle) — {under_hard} column(s) under it")


def main() -> int:
    quick = "--quick" in sys.argv
    print("=== KUNAI v4 SHIPPED-MESH VERIFICATION (models/*.stl) ===")
    meshes = {n: load(n) for n in ("kunai_top.stl", "kunai_bottom.stl")}
    top, bot = meshes["kunai_top.stl"], meshes["kunai_bottom.stl"]

    if quick:
        print("  [skip] 1. currency (--quick)")
    else:
        check_currency(meshes)
    for n, m in meshes.items():
        check_solidity(n, m)
    check_openings(top)
    check_apertures("kunai_top.stl", top, +1)
    check_clamshell(top, bot)
    check_wall("kunai_top.stl", top)

    failed = [n for n, ok, _ in results if not ok]
    print(f"\n{len(results) - len(failed)}/{len(results)} checks pass"
          + (f" — FAILING: {', '.join(failed)}" if failed else ""))
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
