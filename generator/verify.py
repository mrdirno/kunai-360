#!/usr/bin/env python3
"""Geometric verification probe for kunai_360_onex_v4 — sovereign-signal check that each operator
fix is actually present in the voxel volume (not just that the build ran). Run after the generator."""
import numpy as np
import importlib.util, os

here = os.path.dirname(__file__)
spec = importlib.util.spec_from_file_location("kv4", os.path.join(here, "kunai_360_onex_v4.py"))
k = importlib.util.module_from_spec(spec); spec.loader.exec_module(k)

vol, origin = k.build_volume()
ox, oy, oz = origin
def idx(x, y, z):
    return (int(round((x-ox)/k.RES)), int(round((y-oy)/k.RES)), int(round((z-oz)/k.RES)))
def is_void(x, y, z):
    i, j, kk = idx(x, y, z)
    return vol[i, j, kk] < 0
CY, MIDZ, THICK = k.CY, k.MIDZ, k.THICK
results = []

# 1. FINGER HOLE open through Z including the seam mid-plane (no "false wall")
col = [is_void(k.RING_CX, CY, z) for z in np.linspace(1.0, THICK-1.0, 25)]
results.append(("finger hole open through full Z (incl. seam)", all(col)))
# 1b. FINGER HOLE truly through — open at BOTH outer surface layers (no sacrificial cap either face)
surf = is_void(k.RING_CX, CY, 0.3) and is_void(k.RING_CX, CY, THICK-0.3)
results.append(("finger hole open at both surfaces (no sacrificial cap)", surf))

# 2. BATTERY DOOR on -Y (void), NOT on +Y (solid) at the door X mid-span
bx = k.BODY_X1 - (k.BATT_TOP_FT + k.BATT_BOT_FT)/2.0
yb_neg = CY - (k.CAV_W/2.0 + k.WALL/2.0)   # just inside the -Y wall
yb_pos = CY + (k.CAV_W/2.0 + k.WALL/2.0)
results.append(("battery door cut on -Y edge", is_void(bx, yb_neg, MIDZ)))
results.append(("battery door NOT on +Y edge (solid)", not is_void(bx, yb_pos, MIDZ)))
# battery door is ONE continuous opening across its full height — NO central divider at the seam
bdoor_zs = np.arange(MIDZ - k.CAV_T/2.0 + 0.5, MIDZ + k.CAV_T/2.0 - 0.5, k.RES)
b_one = all(is_void(bx, yb_neg, z) for z in bdoor_zs)
results.append(("battery door ONE opening, no central divider (open full Z)", b_one))

# 3. CHARGE PORT on +Y (void), NOT on -Y (solid) at the USB center
results.append(("charge port cut on +Y edge", is_void(k.USB_CX, yb_pos, MIDZ)))
results.append(("charge port NOT on -Y edge (solid)", not is_void(k.USB_CX, yb_neg, MIDZ)))
# 3b. NO sacrificial membrane: the oval must be open through the ENTIRE +Y wall thickness at the seam
wall_ys = np.arange(CY + k.CAV_W/2.0 - 0.5, CY + k.CAV_W/2.0 + k.WALL + 0.5, k.RES)
thru = all(is_void(k.USB_CX, y, MIDZ) for y in wall_ys)
results.append(("charge oval open through FULL wall at seam (no sacrificial cap)", thru))
# 3c. oval SPANS the seam (a half-slit each side) -> two slits join into the oval
spans = is_void(k.USB_CX, yb_pos, MIDZ - 2.0) and is_void(k.USB_CX, yb_pos, MIDZ + 2.0)
results.append(("charge oval spans the seam (half-slit per clamshell half)", spans))

# 4. COUNTERSINK on the small button (+Z face): opening wider at the surface than deeper in
def void_radius_at(cx, z, face_y=CY, rmax=12.0):
    r = 0.0
    while r < rmax and is_void(cx, face_y + r, z):
        r += k.RES
    return r
r_surf  = void_radius_at(k.SMBTN_X, THICK - 0.5)            # at outer surface
r_deep  = void_radius_at(k.SMBTN_X, THICK - 2.6)            # near the button
results.append((f"small-button countersink flares (surf r={r_surf:.1f} > deep r={r_deep:.1f})", r_surf > r_deep + 0.4))
# 4b. button uses a CONCAVE dish: at mid-depth it stays WIDER than a straight cone would (more finger room)
CS_D_BTN = min(k.GYR_WALL - 0.4, 2.8)
r_mid_btn = void_radius_at(k.SMBTN_X, THICK - 0.5*CS_D_BTN)
cone_mid  = k.SMBTN_R + 0.5*k.CS_R                          # what a straight cone gives at mid-depth
results.append((f"button is concave dish (mid r={r_mid_btn:.1f} > cone-equiv {cone_mid:.1f})", r_mid_btn > cone_mid))

# 5. MIC hole enlarged: radius >= ~1.2 mm (Ø2.7 target) at the surface
rmic = void_radius_at(k.MIC_X, THICK - 0.5)
results.append((f"mic hole enlarged (surface void r={rmic:.1f} >= 1.2)", rmic >= 1.2))

# 6. CAVITY tightened: CAV_W==48.6, CAV_T==17.5
results.append((f"cavity width -1mm (CAV_W={k.CAV_W:.1f}==48.6)", abs(k.CAV_W-48.6) < 0.05))
results.append((f"cavity height -1mm (CAV_T={k.CAV_T:.1f}==17.5)", abs(k.CAV_T-17.5) < 0.05))

# ============================ v4.1 RELOCATION CHECKS (2026-05-31) ============================
# Sovereign signal that each location nudge actually moved VOID in the volume — not just constants.
yb_neg = CY - (k.CAV_W/2.0 + k.WALL/2.0)
yb_pos = CY + (k.CAV_W/2.0 + k.WALL/2.0)

# A. Battery door TOP raised +7mm (34.4->27.4 from top), bottom edge (80) UNCHANGED.
#    New top region 27.4..34.4 from top must now be OPEN; bottom edge still closes just past 80.
x_newtop = k.BODY_X1 - 30.0    # inside the new 7mm extension (was solid in v4)
x_bot_in = k.BODY_X1 - 79.0    # just inside the (unchanged) bottom edge -> open
x_bot_out = k.BODY_X1 - 82.0   # just past the bottom edge -> solid
results.append(("v4.1 batt door top EXTENDED (open at 30mm-from-top, -Y)", is_void(x_newtop, yb_neg, MIDZ)))
results.append(("v4.1 batt door bottom edge UNCHANGED (open at 79, solid at 82)",
                is_void(x_bot_in, yb_neg, MIDZ) and not is_void(x_bot_out, yb_neg, MIDZ)))

# B. Charge oval center moved to old top-edge point: center now at BODY_X1-87 (was -99.5).
#    New center must be OPEN; region 76mm-from-top (newly inside the up-shifted oval) must be OPEN.
results.append(("v4.1 charge oval center at 87mm-from-top (+Y, open)", is_void(k.BODY_X1 - 87.0, yb_pos, MIDZ)))
results.append(("v4.1 charge oval shifted UP (open at 78mm-from-top, +Y)", is_void(k.BODY_X1 - 78.0, yb_pos, MIDZ)))

# C. 0.25mm feature nudges — assert each constant landed at its new value (locations only).
def near(a, b): return abs(a - b) < 0.001
results.append(("v4.1 top mic UP (MIC_X = top-6.35)",      near(k.BODY_X1 - k.MIC_X, 6.35)))
results.append(("v4.1 lens DOWN (LENS_CX = top-23.25)",    near(k.BODY_X1 - k.LENS_CX, 23.25)))
results.append(("v4.1 display UP (DISP_X = top-52.75)",     near(k.BODY_X1 - k.DISP_X, 52.75)))
results.append(("v4.1 larger btn DOWN (MIDBTN_X = top-75.75)", near(k.BODY_X1 - k.MIDBTN_X, 75.75)))
results.append(("v4.1 smaller btn DOWN (SMBTN_X = top-93.45)",  near(k.BODY_X1 - k.SMBTN_X, 93.45)))
results.append(("v4.1 front LED slit DOWN (LED_X = top-104.85)", near(k.BODY_X1 - k.LED_X, 104.85)))
results.append(("v4.1 bottom mic UP (MIC2_X = bottom+4.65)",   near(k.MIC2_X - k.BODY_X0, 4.65)))
results.append(("v4.1 back-middle LED DOWN (BACK_LED_X = top-55.25)", near(k.BODY_X1 - k.BACK_LED_X, 55.25)))

# ============================ QN_VL_944 — realized-center audit: WITHDRAWN (2026-08-15) ==================
# This file used to end with a "sub-RES realized-center audit" that swept a 1-D column of void along X
# inside a +-(R+2) window and reported its mean as the feature's realized centre. It made this script
# exit 1 on a CORRECT part, every run, for months. It is deleted rather than repaired, and the number
# it produced is written down here because a reader who saw it deserves to learn what it was.
#
# It reported:  [OFF] top-mic  intended X=142.880  realized X=142.280  delta=-0.600mm (n=12)
# The mic is not displaced. Measured on the shipped mesh — the thing a reader prints — its aperture
# centres at X=142.918, delta +0.038 mm, about one fifteenth of a voxel, and BETTER centred than the
# lens and display the same audit called LANDED.
#
# The -0.600 decomposes exactly. The window ran 139.530..146.030 and caught 12 void samples. NINE are
# the mic's own funnel (mean 143.030); THREE — at x = 139.5, 140.0, 140.5 — are the LENS countersink,
# 16.9 mm away, whose flare reaches into the window at that depth. (9*143.030 + 3*140.030)/12 = 142.280.
# The statistic was averaging two different holes.
#
# Three independent controls establish it was the metric and not the geometry:
#   * MIC2, the same primitive with no neighbour within 8 mm, was reported -0.350 mm; its true realized
#     centre is -0.006 mm. A 55x overstatement with nothing to blame it on.
#   * Holding the geometry fixed and sweeping only half_span moves the answer from +0.000 to -2.517 mm.
#     The output was a function of the knob.
#   * Its `lens` row read 126.230 — which is exactly BODY_X1 - 23.0, the PRE-v4.1 constant. The metric's
#     output on a landed nudge was numerically indistinguishable from that nudge having been reverted.
#   * The sample plane compounded it: FRONT_Z = THICK-0.5 = 23.000 is snapped by idx() to z = 23.150,
#     the topmost solid row, where every countersink is at its widest and the funnels have merged.
#
# THE MEASUREMENT IT WAS REACHING FOR NOW LIVES IN generator/verify_stl.py, check 4, done on
# models/*.stl instead of on this volume: a 2-D centroid of each aperture's own cross-section taken in
# the STRAIGHT BORE below every countersink, where no neighbour can contribute. All six apertures land
# within 0.038 mm.
#
# AND THE DEFECT IT WAS ACCIDENTALLY POINTING AT IS REAL, so this is not simply a false alarm removed.
# The lens and top-mic countersinks MERGE: land = (MIC_X - MIC_R - CS_R_MIC) - (LENS_CX + RLENS + CS_R)
# = 0.350 - CS_R_MIC = -0.750 mm, while CS_R_MIC's own comment on line 221 says the smaller funnel
# exists "so they don't merge". verify_stl.py check 2 asserts that land and FAILS on it today. The audit
# flagged the right feature for the wrong reason; the replacement flags the right feature for the right
# one, with a number a fix can be measured against.
print("\n=== KUNAI v4 GEOMETRIC VERIFICATION ===")
ok = True
for name, passed in results:
    print(f"  [{'PASS' if passed else 'FAIL'}] {name}")
    ok = ok and passed
print(f"\n{'ALL PASS' if ok else 'SOME FAILED'}")
print("realized feature centres are measured at the artifact: python3 generator/verify_stl.py")
exit(0 if ok else 1)
