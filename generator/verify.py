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

# ============================ QN_VL_944 — sub-RES realized-center audit (L945) ============================
# The L944 carry-over: "report intended-vs-MESHED feature-center delta — quantify whether the 0.25mm
# nudges actually land or get voxel-rounded." The checks above assert the CONSTANT moved (C) and that
# VOID exists at the new spot (A/B); they do NOT measure where the realized void CENTROID actually is.
# This audit sweeps the void along each feature's primary axis (X, the length axis where the nudges
# act) and reports the realized centroid vs the intended center. Sovereign source = the voxel volume.
def realized_center_x(cx_intended, face_z, dy=0.0, half_span=8.0):
    """Centroid (along X) of the void column at (CY+dy, face_z) within +-half_span of intended."""
    xs = np.arange(cx_intended - half_span, cx_intended + half_span + 1e-6, k.RES)
    void_xs = [x for x in xs if is_void(x, CY + dy, face_z)]
    if not void_xs:
        return None, 0
    return float(np.mean(void_xs)), len(void_xs)

# front-face features sit just under the +Z surface; sample at THICK-0.5
FRONT_Z = THICK - 0.5
audit = [
    ("lens (DOWN 0.25)",   k.LENS_CX,   FRONT_Z, 0.0, k.RLENS + 2),
    ("display (UP 0.25)",  k.DISP_X,    FRONT_Z, 0.0, k.DISP_R + 2),
    ("mid-btn (DOWN 0.25)",k.MIDBTN_X,  FRONT_Z, 0.0, k.MIDBTN_R + 2),
    ("sm-btn (DOWN 0.25)", k.SMBTN_X,   FRONT_Z, 0.0, k.SMBTN_R + 2),
    ("top-mic (UP 0.25)",  k.MIC_X,     FRONT_Z, 0.0, k.MIC_R + 2),
]
print("\n=== QN_VL_944 realized-center audit (RES=%.2fmm voxel; |delta| < RES/2 = landed sub-voxel) ===" % k.RES)
VOX_NOISE = k.RES / 2.0
audit_ok = True
for name, cx, fz, dy, span in audit:
    rc, n = realized_center_x(cx, fz, dy, span)
    if rc is None:
        print(f"  [n/a ] {name:22s} intended X={cx:.3f} — no void found at sample plane")
        audit_ok = False
        continue
    d = rc - cx
    tag = "LANDED" if abs(d) <= VOX_NOISE else ("within-1vox" if abs(d) <= k.RES else "OFF")
    if abs(d) > k.RES:
        audit_ok = False
    print(f"  [{tag:11s}] {name:22s} intended X={cx:.3f}  realized X={rc:.3f}  delta={d:+.3f}mm (n={n})")

print("\n=== KUNAI v4 GEOMETRIC VERIFICATION ===")
ok = True
for name, passed in results:
    print(f"  [{'PASS' if passed else 'FAIL'}] {name}")
    ok = ok and passed
print(f"\n{'ALL PASS' if ok else 'SOME FAILED'}  |  realized-center audit: {'OK' if audit_ok else 'REVIEW'}")
exit(0 if (ok and audit_ok) else 1)
