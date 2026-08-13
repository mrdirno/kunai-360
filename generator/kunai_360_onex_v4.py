#!/usr/bin/env python3
"""
KUNAI-360 — Insta360 ONE X kunai housing (v4, operator fit/ergonomics pass 2026-05-31).

v4.1 CHANGELOG (operator feature-relocation pass 2026-05-31 — locations only, except battery door):
  - Charge-port oval: center moved to the old TOP-edge point (+12.5mm toward camera top); size unchanged.
  - Battery door: TOP edge only raised +7mm (34.4->27.4 from top); bottom edge fixed, NOT recentered.
    (This is the ONE real cutout-size change — door height 45.6->52.6mm; operator confirmed.)
  - 0.25mm nudges (no size change): top mic UP, lens DOWN, display UP, larger button DOWN, smaller
    button DOWN, front bottom LED slit DOWN, front+back bottom mic UP, back-middle LED DOWN.

v4 CHANGELOG (operator print-test feedback on the v3 part):
  1. Battery door SWAPPED to the -Y edge (was +Y, "wrong side"); charge port SWAPPED to +Y
     (was -Y / "on the battery side"; matches v1 intent). Neither sits on the other's edge.
  2. Snap-rim (tongue/groove) now CLEARED across the battery-door + charge-port spans so the seal
     can no longer obstruct either opening (operator: door "can not be blocked by the snap on rim").
  3. Camera cavity tightened -1 mm in BOTH width (CAM_CL 0.8->0.3) and height (CAV_T 18.5->17.5)
     for a snug fit (was "kinda sloppy"). [height note: 17.5 < 18.3 caliper body — see CAV_T.]
  4. Finger hole RE-OPENED through the seam: v3's seam mating-land re-filled a solid disc across the
     3/4" ring bore (the "false wall" the operator was drilling out). Bore re-carved LAST.
  5. Ergonomic COUNTERSINKS (conical pan-head seats) on lens / display / both buttons / both mics so
     a fingertip nests in to press (operator: "cone on concave like pan screws").
  6. Mic holes +1 mm dia (Ø1.7 -> Ø2.7), no longer sub-printable slivers.
  7. BACK-FACE gyroid fixed: v3 sampled the field at the back face's Z~=0 where the gyroid degenerates
     to "squiggly stripes"; v4 extrudes ONE good front-surface slice into BOTH faces (identical real
     maze) and ISLAND-CLEANS it so it prints brim-free (operator: minimal-connection parts swept off).

ORIGINAL DESIGN NOTES (carried from v1/v3):

A kunai-silhouette handheld housing/grip for the Insta360 ONE X. Built with the REAL Pearl Box
fab method: a 3-D VOXEL scalar field meshed with skimage.measure.marching_cubes (NOT a heightmap,
NOT a boolean, NOT vertex displacement). The house gyroid texture (`coral_field`,
abs(gyroid)-0.6 double-wall maze) is carried verbatim from generate_pearl_box_magnets_v8.py /
pearl_box_v2_voxel_v4.py and embossed as a relief band on the broad GRIP faces only.

DESIGN DOCTRINE (the "pro" 360 decision):
  Insta360's invisible-selfie-stick principle: anything BELOW the lens head along the thin
  stitch-seam axis is stitched out and vanishes; anything beside/above the lens blocks the
  sphere. So:
    - Lens optical axis = Z (the camera's two fisheye lenses point +Z and -Z out the broad faces).
    - The stitch SEAM is the Z mid-plane, extending outward through the thin edges. The kunai
      blade + handle lie IN this plane (flat plate, thin in Z) so they sit on the seam and read
      as the "invisible stick" — edge-on to both lenses.
    - The lens HEAD sits at high-X (toward the blade). Over the lens-head footprint BOTH broad
      faces are cut fully open (LENS WINDOW) so each fisheye has a clear >180deg view.
    - The kunai BLADE points past the lens toward the scene; its tip is BLUNTED + BEVELED
      (operator safety directive: "so it doesn't poke someone's face out").
    - The RING pommel (3/4in = 19.05 mm ID finger hole) is at low-X — finger-spin / lanyard /
      grip. You hold the ring end; lens+blade point away.

ASSEMBLY: Z-axis clamshell. Two halves (top +Z / bottom -Z) meet on the Z mid-plane. Camera
body is gripped by the enclosed grip region; lens head pokes through the open lens window.
Halves held by the Pearl Box magnet standard (Ø6.4 x 3.2 pockets) on a flat mating land — an
OPENABLE seam (you reopen it to swap the camera), so per QCC-3 it uses a flat magnet land, not a
glue band (documented exception, mirrors the drawer open-seam exception in v4).

QCCs satisfied (../QCC_CHECKLIST.md):
  - QCC-1 sacrificial membrane: LENS_WINDOW and PORT slot are >=5 mm voids. In the declared print
    orientation (broad face UP, mating land on the bed) neither is bed-facing, so no membrane is
    forced. If sliced broad-face-DOWN, set WINDOW_MEMBRANE>0 (a sacrificial cap over the window).
  - QCC-2 inner lining: LINING = 2.0 mm solid behind the gyroid relief band (watertight).
  - QCC-3 seam land: flat MATE_LAND on the Z mid-plane (openable magnet seam, not glued — the
    drawer-style open-seam exception; documented above).
  - QCC-4 print orientation: see KUNAI_360.md / printed below. Each half: mating land DOWN on the
    bed (largest flat surface, broad textured face up, no first-layer bridging over the window).
  - QCC-5 watertight + face count: voxel RES, MIN_BODY_FACES floater cleanup + is_watertight
    assert before export (SCAR L857 hard gate). Same mesh_from_vol pattern as v4.

Output: ../versions/kunai_360_onex_v1/  (kunai_top.stl, kunai_bottom.stl)

NOTE ON DIMENSIONS: ONE X external body is the widely-cited 115 x 48 x 28 mm. Lens-head length,
lens dome protrusion, and USB-C / microSD port locations are confirmed against a parallel web
spec pull; the constants below are the working values — adjust LENS_HEAD_L / LENS_DOME / PORT_*
if the spec sheet refines them.
"""
import os, gc, sys
import numpy as np
import trimesh
from skimage import measure
from scipy import ndimage

# ============================ Insta360 ONE X ============================
# Body dims LOCKED from the official Insta360 ONE X CAD drawing (operator-supplied 2026-05-30):
#   width 48.00 | height 114.56 | flat body 18.10 thick | at-bulge 27.60 | dome protrusion 4.75/side
#   (18.10 + 2*4.75 = 27.60 ✓) | lens Ø24.00.
CAM_L   = 114.63     # X  body length top-to-bottom                              [operator]
CAM_W   = 48.0       # Y  body width  (the two fisheye broad faces)              [CAD]
CAM_T   = 18.3       # Z  FLAT-slab thickness front-to-back, no bulge — OPERATOR CALIPER (matches CAD 18.10)
CAM_CL  = 0.3        # width (Y) clearance/side — v4: tightened 0.8->0.3 (operator: cavity "kinda sloppy", inner WIDTH -1mm total)
LENS_DIAM   = 24.0   # fisheye lens Ø                                            [CAD]
LENS_HEAD_L = 30.0   # X length of the dual-lens head region at the top of the body
LENS_DOME   = 4.35   # each dome protrudes beyond the flat slab: (27 total bulge - 18.3)/2 [operator]
# ONE X ports: Micro-USB-B (NOT USB-C — that's X2+) on one thin (±Y) edge; battery door on the
# opposite thin edge; microSD + 1/4-20 tripod on the bottom (-X) end cap. Battery swaps happen by
# opening the magnet clamshell, so only the USB charge slot + a bottom microSD/tripod opening are cut.
PORT_X0, PORT_X1 = 6.0, 34.0   # X span of the USB slot measured from the cavity bottom (-X)
PORT_EDGE = "+Y"               # thin edge the USB port faces (+Y or -Y); slot cut there

# ============================ housing ============================
WALL     = 3.0       # side/end wall (Y) thickness
# Pearl-Box DRAWER gyroid (operator: "follow the math of the pearl box drawer"): the gyroid is
# carved THROUGH the broad-face wall band, leaving a thin solid backing — same as build_drawer in
# pearl_box_v2_voxel_v4.py (DFRONT 6 mm front band, 1.5 mm solid backing). So the broad (Z) faces
# get a thicker wall to carry real maze depth; camera cavity/fit is unchanged.
GYR_WALL = 3.0       # broad-face (Z) wall thickness (back to slim — gyroid is now a shallow engrave)
GYR_BACK = 1.5       # solid backing behind the gyroid on the cavity side -> watertight
# Print-failure fix (2026-05-31): SHALLOW-engrave the gyroid into a SOLID FLAT face so the lands sit
# flush with the surface (big connected bed-contact plane -> face-down, NO brim); a solid perimeter
# RIM keeps the maze off the thin edge (auto-drops the thin blade tip + ring -> they stay solid).
RIM_W        = 3.0   # solid perimeter rim — gyroid eroded inward from the outline by this much
GYR_VOID     = 1.5   # gyroid engrave depth (shallow) — the rest of the face stays solid & flush
GROOVE_LEVEL = -0.15 # engrave where coral_field < this (thinner channels -> more solid land = contact)
GYR_COLLAR   = 2.0   # solid ring kept around every opening (no thin gyroid slivers at hole edges)
RES     = 0.5        # voxel resolution (mm)
PAD     = 3.0        # grid padding (mm)
EPS     = 0.4
MATE_LAND = 2.5      # flat solid land on the Z mid-plane seam (magnet mating, QCC-3 openable)

# Cavity (camera pocket), centered in Y and Z.
CAV_W = CAM_W + 2*CAM_CL          # Y  (48 + 1.6 = 49.6)
CAV_T = 17.5                      # Z  v4: inner HEIGHT -1mm (18.5->17.5) per operator "tighter fit". NOTE: 17.5 < 18.3 caliper
                                  #     body => relies on typical FDM cavity over-bloat to land on the real 18.3; if the camera
                                  #     won't seat, the printed pocket is NOT oversized — bump CAV_T back toward 18.3.
THICK = CAV_T + 2*GYR_WALL       # total housing Z thickness (18.5 + 10 = 28.5; broad faces carry gyroid)
MIDZ  = THICK / 2.0              # clamshell split plane
WIDTH = CAV_W + 2*WALL           # grip Y width
CY    = WIDTH / 2.0
CZ    = THICK / 2.0

# ---- X layout (ring pommel -> camera body/handle -> ROUND lens at head -> short blunt point) ----
# v2 (operator feedback 2026-05-30, confirmed by the ONE X "Find device" photo): the fisheye is
# ROUND, so the opening is a circular through-bore (RLENS) on the Z optical axis — both fisheyes
# at once — NOT a rectangle. The lens sits at the HEAD (high-X); the camera body + grip + ring are
# the handle BELOW it = the invisible selfie stick that stitches out. v1's 72 mm blade ran PAST
# the lens (in-shot); v2 shortens it to a blunt point that lies in the Z stitch-seam plane (thin
# in Z) so it sits on the stitch line — the least-visible place for it.
RING_OD   = 28.0                 # ring outer Ø (slimmer than v2 — de-emphasize the pommel "ball")
RING_ID   = 19.05                # 3/4in finger hole (operator spec)
RING_CX   = RING_OD / 2.0        # ring center X
NECK_X0   = RING_OD - 5.0        # neck overlaps the ring slightly
BODY_X0   = RING_OD + 6.0        # camera cavity bottom (-X, tripod/microSD end, near ring)
BODY_X1   = BODY_X0 + CAM_L + 2*CAM_CL   # camera cavity top (+X) = camera lens-head top edge
# ROUND lens bore on the Z optical axis, centered ~20 mm below the camera top edge (dome center).
RLENS     = 13.0                 # lens opening radius (Ø26 bore = Ø24 lens + 1 mm ring) [CAD/operator]
LENS_CX   = BODY_X1 - 23.25      # lens bore center: v4.1 nudged DOWN 0.25mm (23.0->23.25 from top) [operator 2026-05-31]
LENS_X0   = LENS_CX - RLENS      # texture stops below the lens

# v3 — proper ANGULAR DIAMOND BLADE (operator: "make it look less like a penis").
# Silhouette: narrow straight HANDLE -> hard SHOULDER/guard -> broad straight-edged DIAMOND blade
# peaking over the camera top -> blunt point. Straight edges (not curves) read as a weapon, not a
# shaft. The round lens bore sits in the broad blade as the "eye".
GRIP_W       = WIDTH              # narrow straight handle width (wraps the 48 mm camera)
SHOULDER_X   = BODY_X1 - 52.0     # where the blade flares out of the handle (the guard line)
BLADE_PEAK_X = BODY_X1            # blade widest at the camera top, then tapers to the point
BLADE_MAXW   = 78.0              # blade max width (clearly wider than the ~54 handle)
BLADE_LEN    = 32.0              # blade point length above the camera top
LENGTH       = BODY_X1 + BLADE_LEN  # blunt blade tip X
TIP_FLAT     = 7.0                # BLUNTED tip width (no sharp point) — safety directive
TIP_BEVEL    = 5.0                # bevel/round radius blended into the tip corners
BLADE_BASEW  = BLADE_MAXW         # (kept for grid() extents)

# ---- ONE X front-face features (from the front photos; centered on width Y) ----
# Positions measured DOWN from the camera top edge (BODY_X1). Estimates from the photos — nudge if
# your unit differs. FRONT face = +Z (lens dome + OLED + 2 buttons + LED); the back face -Z has
# only the rear fisheye (the round bore exposes both).
FRONT_Z      = +1                 # +1 = features on +Z face
DISP_X       = BODY_X1 - 52.75    # display / settings window center: v4.1 nudged UP 0.25mm (53.0->52.75 from top) [operator 2026-05-31]
DISP_R       = 10.5               # ROUND window: Ø21 cutout (measured Ø20 + 1 mm) [operator]
MIDBTN_X     = BODY_X1 - 75.75    # main / enter (LARGER) button center: v4.1 nudged DOWN 0.25mm (75.5->75.75 from top) [operator 2026-05-31]
MIDBTN_R     = 7.0                # Ø14 [operator]
SMBTN_X      = BODY_X1 - 93.45    # small (power, SMALLER) button center: v4.1 nudged DOWN 0.25mm (93.2->93.45 from top) [operator 2026-05-31]
SMBTN_R      = 4.5                # Ø9 [operator]
LED_X        = BODY_X1 - 104.85   # front LED strip (bottom slit): v4.1 nudged DOWN 0.25mm (104.6->104.85 from top) [operator 2026-05-31]
LED_W, LED_L = 7.0, 2.0           # LED slot: 7 mm wide (Y) x 2 mm tall (X) [operator]
MIC_X        = BODY_X1 - 6.35     # tiny top mic hole center: v4.1 nudged UP 0.25mm (6.6->6.35 from top) [operator 2026-05-31]
MIC_R        = 1.35               # v4: Ø2.7 — operator "1mm bigger" (was Ø1.7, too small + near RES limit) [operator]
MIC2_X       = BODY_X0 + 4.65     # tiny bottom mic hole (front+back mirror): v4.1 nudged UP 0.25mm (4.4->4.65 up from bottom) [operator 2026-05-31]
BACK_LED_X   = BODY_X1 - 55.25    # BACK-face LED strip (middle): v4.1 nudged DOWN 0.25mm (55.0->55.25 from top) [operator 2026-05-31]
BTM_OVAL_W   = 34.6               # bottom stand/tripod + microSD access: oval opening WIDTH (Y) [operator]
BTM_OVAL_T   = 11.6               # bottom oval opening height (Z) [operator]
TOP_OVAL_W   = 27.0               # top-end grille oval opening WIDTH (Y) [operator]
TOP_OVAL_T   = 4.5                # top-end grille oval opening height (Z) [operator]
# Battery door — RIGHT side thin edge (+Y), rectangle spanning the full camera thickness (Z).
BATT_TOP_FT  = 27.4               # door TOP edge: v4.1 raised top-only +7mm (34.4->27.4 from top); height 45.6->52.6mm, bottom edge UNCHANGED, NOT recentered [operator 2026-05-31]
BATT_BOT_FT  = 80.0               # door BOTTOM edge: 80 mm from camera top — UNCHANGED (only the top expands) [operator]
BATT_EDGE    = -1                 # v4: SWAPPED to -Y (operator: battery door was on the wrong side). Charge port -> +Y.
BATT_DEPTH   = 5.5                # door cuts toward center by 5.5 mm (Y depth into the body) [operator]

# ---- clamshell marriage: TONGUE-AND-GROOVE seal + snap bead (replaces magnets) ----
# Operator 2026-05-30: drop the magnets ("little loops"), use a printed snap-and-seal join. A
# continuous tongue on the bottom half rises into a groove in the top half (seals the camera bay
# from dust/light + self-aligns); a snap bead on the tongue clicks past the groove mouth for
# hardware-free retention. No magnets to source/glue.
TONGUE_H = 2.2                   # tongue height above the seam plane (Z)
TG_IN, TG_OUT = 1.4, 3.0         # tongue ring band: 1.4-3.0 mm inside the outer edge (1.6 mm tongue)
TG_CLEAR = 0.18                  # groove clearance per side (assembly + seal)
SNAP = 0.45                      # snap-bead radial bump on the tongue for retention
# NOTE: snap clearances (~0.2 mm) are near the RES=0.5 voxel limit — expect a test-print tune.

# ---- Micro-USB charge port: LEFT (-Y) thin edge, oval ----
USB_EDGE     = +1                # v4: SWAPPED to +Y (operator: charge port was on the battery side / wrong side; matches v1 intent).
USB_TOP_FT   = 87.0             # oval TOP starts 87 mm from camera top [operator]
USB_LEN      = 25.0             # oval length along X [operator]
USB_T        = 6.5             # oval Z-height — REVERTED to 6.5 (operator: the original slit size was correct). The oval is
                               #     CENTERED on the seam (Z mid-plane), so the clamshell split halves it: each printed half shows
                               #     a half-oval "slit" at its seam edge; joined, the two slits == the full open oval. The thing that
                               #     made it print CLOSED was the seam mating-land capping it ("sacrificial part") -> re-carved open below.
# v4.1 (operator 2026-05-31): "move the oval so the center of the oval is the current start point of the
#   top of the oval." The old center sat at USB_TOP_FT + USB_LEN/2 (=99.5mm from top); the old TOP EDGE
#   sat at USB_TOP_FT (=87mm). Now the CENTER sits at the old top edge -> drop the -USB_LEN/2 term, oval
#   shifts +X (toward camera top) by USB_LEN/2 = 12.5mm. Length/height (USB_LEN/USB_T) UNCHANGED.
USB_CX       = BODY_X1 - USB_TOP_FT                  # oval center X (was -USB_TOP_FT - USB_LEN/2.0)

# ---- v4 ERGONOMIC COUNTERSINKS (operator: lens/display/2 buttons/mic = "cone on concave like pan
#      screws so the finger can press nicely into the case"). Each opening gets a conical funnel that
#      WIDENS toward the outer face (countersunk pan-head seat): nominal radius at the inner wall,
#      +CS_R wider at the surface, over CS_D of axial depth. A fingertip nests into the cone to reach
#      the button -> ergonomic press. Lens funnels on BOTH broad faces (it is a through-bore).
CS_R   = 2.2     # default cone extra-radius at the outer surface (mm)
CS_D   = 2.5     # default cone axial depth from the outer surface (mm)
CS_R_MIC = 1.1   # smaller funnel for the tiny mic holes (so they don't merge)
CS_D_MIC = 1.6

# ---- print-orientation membrane (QCC-1). 0 = no cap (window faces up in declared orient). ----
WINDOW_MEMBRANE = 0.0

OUT = os.path.join(os.path.dirname(__file__), "..", "versions", "kunai_360_onex_v4")

# ---- house gyroid texture (verbatim from pearl_box_v2_voxel_v4.coral_field) ----
SCALE = 1.2
SCALE_MIN, SCALE_MAX = 4.2, 7.2
W_XY, W_Z = 0.048, 0.048
TWIST_K = 0.01

def coral_field(X, Y, Z):
    """resonant_coral_field_clean — abs(gyroid)-0.6 double-wall maze, twist about grip center."""
    freq_osc = 0.05 / SCALE
    mod = np.sin((X + Y + Z*0.5) * freq_osc) * 0.5 + 0.5
    cs = SCALE_MIN + mod * (SCALE_MAX - SCALE_MIN)
    cs_mid = (SCALE_MIN + SCALE_MAX) * 0.5
    cs = np.where(cs < cs_mid, cs * 2.0, cs).astype(np.float32)
    dx = X - (BODY_X0 + BODY_X1) / 2.0
    dy = Y - CY
    tw = np.sqrt(dx*dx + dy*dy) * (TWIST_K / SCALE)
    xt = dx*np.cos(tw) - dy*np.sin(tw)
    yt = dx*np.sin(tw) + dy*np.cos(tw)
    SX = xt*cs*W_XY; SY = yt*cs*W_XY; SZ = Z*cs*W_Z
    val = np.sin(SX)*np.cos(SY) + np.sin(SY)*np.cos(SZ) + np.sin(SZ)*np.cos(SX)
    return (np.abs(val) - 0.6).astype(np.float32)


def grid():
    xr = np.arange(-PAD, LENGTH + PAD, RES, dtype=np.float32)
    yr = np.arange(-(BLADE_BASEW - WIDTH)/2.0 - PAD, WIDTH + (BLADE_BASEW - WIDTH)/2.0 + PAD, RES, dtype=np.float32)
    zr = np.arange(-PAD - LENS_DOME, THICK + PAD + LENS_DOME, RES, dtype=np.float32)
    X, Y, Z = np.meshgrid(xr, yr, zr, indexing='ij')
    return X, Y, Z, (xr[0], yr[0], zr[0])


def half_width_at(x):
    """Half-width (Y from center) of the kunai silhouette at X. v3 angular diamond blade.
       handle (straight) -> shoulder/guard (flare) -> blade peak -> straight taper to blunt tip."""
    hw = np.full_like(x, GRIP_W / 2.0)
    # GUARD: flare from handle to blade max between SHOULDER_X and BLADE_PEAK_X (lower blade edge)
    in_lo = (x >= SHOULDER_X) & (x < BLADE_PEAK_X)
    tl = np.clip((x - SHOULDER_X) / max(BLADE_PEAK_X - SHOULDER_X, 1e-6), 0.0, 1.0)
    hw = np.where(in_lo, (GRIP_W/2.0)*(1.0-tl) + (BLADE_MAXW/2.0)*tl, hw)
    # BLADE: straight taper from max width down to the blunt tip (upper blade edge)
    in_up = x >= BLADE_PEAK_X
    tu = np.clip((x - BLADE_PEAK_X) / max(LENGTH - BLADE_PEAK_X, 1e-6), 0.0, 1.0)
    hw = np.where(in_up, (BLADE_MAXW/2.0)*(1.0-tu) + (TIP_FLAT/2.0)*tu, hw)
    # NECK: narrow toward the ring pommel
    in_neck = x < BODY_X0
    neck_t = np.clip((x - NECK_X0) / max(BODY_X0 - NECK_X0, 1e-6), 0.0, 1.0)
    hw = np.where(in_neck & (x >= NECK_X0), (RING_OD/2.0)*(1.0-neck_t) + (GRIP_W/2.0)*neck_t, hw)
    return hw


def build_volume():
    X, Y, Z, origin = grid()
    dy = Y - CY

    # ---------- silhouette (extruded in Z over the housing thickness) ----------
    hw = half_width_at(X)
    in_profile = (np.abs(dy) <= hw) & (X >= NECK_X0) & (X <= LENGTH)
    in_z = (Z >= 0.0) & (Z <= THICK)
    solid = in_profile & in_z

    # ring annulus (its own disc so the finger hole is clean)
    r_ring = np.sqrt((X - RING_CX)**2 + dy**2)
    ring = (r_ring <= RING_OD/2.0) & in_z
    solid = solid | ring

    vol = np.full(X.shape, -1.0, dtype=np.float32)
    vol[solid] = 1.0

    # ring finger hole (3/4in) through Z
    vol[(r_ring < RING_ID/2.0)] = -1.0

    # ---------- camera cavity ----------
    cav = ((X > BODY_X0) & (X < BODY_X1) &
           (np.abs(dy) < CAV_W/2.0) &
           (Z > MIDZ - CAV_T/2.0) & (Z < MIDZ + CAV_T/2.0))
    vol[cav] = -1.0

    # retention shoulder: a 2 mm lip at the lens end so the camera can't slide out +X.
    # (cavity already stops at BODY_X1; the lens window above keeps the head clear.)

    # ---------- ROUND lens bore: circular opening on the Z optical axis, both faces ----------
    # v2: matches the round fisheye. A single Z-cylinder exposes BOTH the front and back lens
    # (they're back-to-back, coaxial). Centered at the head (LENS_CX).
    lens = (np.sqrt((X - LENS_CX)**2 + dy**2) < RLENS)
    vol[lens] = -1.0   # full Z-through round opening so each fisheye sees clear
    if WINDOW_MEMBRANE > 0.0:
        # sacrificial cap on the bed-facing broad face (QCC-1) if sliced bore-down
        cap = lens & (Z < WINDOW_MEMBRANE)
        vol[cap] = 1.0

    # ---------- blunted/beveled blade tip (safety) ----------
    # round the last TIP_BEVEL mm corners so the tip is a soft blunt nub, not a point.
    tip_zone = X > (LENGTH - TIP_BEVEL)
    # distance from the rounded tip centerline endpoints
    tip_cx = LENGTH - TIP_BEVEL
    # carve outside a capsule of radius (TIP_FLAT/2 + ...) -> rounds the corners
    rad_tip = np.sqrt(np.clip(X - tip_cx, 0, None)**2 + np.clip(np.abs(dy) - TIP_FLAT/2.0, 0, None)**2)
    vol[tip_zone & (rad_tip > TIP_BEVEL)] = -1.0

    # ---------- v4 gyroid: ONE nice slice, EXTRUDED into BOTH faces, island-cleaned ----------
    # THREE bugs fixed vs v3 (all operator-reported):
    #  (1) "back just looks like a squiggly pattern": v3 sampled coral_field at each face's real Z. The
    #      BACK face is at Z~=0, where SZ=Z*cs*W_Z -> 0, so sin(SZ)cos(SX)=0 and cos(SZ)=1: the 3-term
    #      Schoen gyroid DEGENERATES to sin(SX)cos(SY)+sin(SY) -- squiggly stripes, not the maze. The
    #      FRONT (high Z) sampled a real slice -> "nice". FIX: sample ONE good slice at the front-
    #      surface Z (the look the operator likes) and use it for BOTH faces -> identical real gyroid.
    #  (2) "minimal-connection parts get swept off the plate" (needed brim): a 3-D iso-surface engrave
    #      leaves overhung lips + tiny first-layer islands. FIX: the slice is EXTRUDED straight down the
    #      engrave depth (vertical groove walls, zero internal overhang) and then ISLAND-CLEANED so no
    #      sweep-prone blob is printed -> no brim needed on either face.
    #  (3) v3's solid-collar list omitted the mics/LED; kept here + extended.
    x1 = X[:, 0, 0]; y1 = Y[0, :, 0]
    X2, Y2 = np.meshgrid(x1, y1, indexing='ij'); dy2 = Y2 - CY
    Zc = np.full_like(X2, THICK)                          # constant slice @ the front surface (reads well)
    cf2 = coral_field(X2, Y2, Zc)                         # 2-D real gyroid maze (abs(Schoen)-0.6)
    sil2 = (((np.abs(dy2) <= half_width_at(X2)) & (X2 >= NECK_X0) & (X2 <= LENGTH)) |
            (np.sqrt((X2 - RING_CX)**2 + dy2**2) <= RING_OD/2.0))
    gyr2 = ndimage.binary_erosion(sil2, iterations=max(1, int(round(RIM_W / RES))))
    # solid collars around EVERY opening (no thin gyroid slivers at hole edges) — v4: + mics, finger ring
    near = ((np.sqrt((X2 - LENS_CX)**2 + dy2**2) < RLENS + GYR_COLLAR) |
            (np.sqrt((X2 - DISP_X)**2 + dy2**2) < DISP_R + GYR_COLLAR) |
            (np.sqrt((X2 - MIDBTN_X)**2 + dy2**2) < MIDBTN_R + GYR_COLLAR) |
            (np.sqrt((X2 - SMBTN_X)**2 + dy2**2) < SMBTN_R + GYR_COLLAR) |
            (np.sqrt((X2 - MIC_X)**2 + dy2**2) < MIC_R + GYR_COLLAR) |
            (np.sqrt((X2 - MIC2_X)**2 + dy2**2) < MIC_R + GYR_COLLAR) |
            (np.sqrt((X2 - RING_CX)**2 + dy2**2) < RING_ID/2.0 + GYR_COLLAR))
    face2 = gyr2 & (~near)                                # where gyroid is allowed (2-D)
    g2 = (cf2 < GROOVE_LEVEL) & face2                     # groove (void) cells
    # ---- ISLAND CLEAN: any solid LAND blob too small / weakly tied to the plate is sweep-prone.
    #      Carve those tiny blobs into the groove (so nothing minimally-connected is printed). The
    #      large connected land matrix (+ the solid RIM it touches) carries bed adhesion brim-free.
    MIN_LAND_MM2 = 12.0
    min_cells = int(round(MIN_LAND_MM2 / (RES * RES)))
    land = face2 & (~g2)
    lbl, n = ndimage.label(land)
    if n > 0:
        sizes = np.bincount(lbl.ravel())
        small_lbls = np.where(sizes < min_cells)[0]
        small_lbls = small_lbls[small_lbls != 0]
        if small_lbls.size:
            g2 = g2 | np.isin(lbl, small_lbls)            # merge tiny islands into the groove
    n_islands = int((np.bincount(ndimage.label(face2 & ~g2)[0].ravel())[1:] >= min_cells).sum())
    g2e = g2[:, :, None]
    vol[g2e & (Z > THICK - GYR_VOID) & (~cav) & (~lens)] = -1.0   # extruded recess, +Z (front) face
    vol[g2e & (Z < GYR_VOID) & (~cav) & (~lens)] = -1.0          # extruded recess, -Z (back) face
    print(f"  gyroid: extruded 1 slice into both faces; first-layer land blobs >= {MIN_LAND_MM2:.0f}mm^2: "
          f"{n_islands} (tiny islands carved away, brim-free)", flush=True)
    del cf2, sil2, X2, Y2, dy2, gyr2, face2, g2, g2e, land, lbl

    # ---------- v3 FRONT-FACE CUTOUTS: OLED display + middle button + small button ----------
    # Carve through the FRONT wall (+Z) so the operator can read the OLED and press both buttons
    # while the camera is housed. (The lens bore above already exposes the front+back fisheyes.)
    # These override the gyroid relief. The back face (-Z) stays solid except the lens bore.
    if FRONT_Z > 0:
        front_wall = Z > (MIDZ + CAV_T/2.0 - 0.6)     # from just inside the cavity face out to +Z surface
    else:
        front_wall = Z < (MIDZ - CAV_T/2.0 + 0.6)
    disp = (np.sqrt((X - DISP_X)**2 + dy**2) < DISP_R)                       # round display/settings window Ø21
    midb = (np.sqrt((X - MIDBTN_X)**2 + dy**2) < MIDBTN_R)                    # main (enter) button Ø14
    smb  = (np.sqrt((X - SMBTN_X)**2 + dy**2) < SMBTN_R)                      # small (power) button Ø9
    led  = (np.abs(X - LED_X) < LED_L/2.0) & (np.abs(dy) < LED_W/2.0)         # LED strip slot 7x2
    mic  = (np.sqrt((X - MIC_X)**2 + dy**2) < MIC_R)                          # tiny top mic hole Ø1.7
    mic2 = (np.sqrt((X - MIC2_X)**2 + dy**2) < MIC_R)                         # tiny bottom mic hole Ø1.7
    vol[(disp | midb | smb | led | mic | mic2) & front_wall] = -1.0

    # ---------- v3 BACK-face cutout: rear LED strip (-Z face) ----------
    back_wall = Z < (MIDZ - CAV_T/2.0 + 0.6)
    bled  = (np.abs(X - BACK_LED_X) < LED_L/2.0) & (np.abs(dy) < LED_W/2.0)   # rear LED 7x2
    bmic2 = (np.sqrt((X - MIC2_X)**2 + dy**2) < MIC_R)                        # rear bottom mic Ø1.7 (mirror of front)
    vol[(bled | bmic2) & back_wall] = -1.0

    # ---------- v3 BOTTOM oval: stand/tripod screw + microSD access at the -X end ----------
    # Opens the camera's bottom face. Limited to X > NECK_X0 so the ring pommel stays attached.
    btm = (((dy)/(BTM_OVAL_W/2.0))**2 + ((Z-MIDZ)/(BTM_OVAL_T/2.0))**2 < 1.0) & (X > NECK_X0) & (X < BODY_X0 + 0.5)
    vol[btm] = -1.0

    # ---------- v3 TOP oval: camera top grille vent out through the blade (+X end) ----------
    topo = (((dy)/(TOP_OVAL_W/2.0))**2 + ((Z-MIDZ)/(TOP_OVAL_T/2.0))**2 < 1.0) & (X > BODY_X1 - 1.0)
    vol[topo] = -1.0

    # ---------- v4 BATTERY DOOR: -Y thin edge (SWAPPED from +Y), full camera thickness ----------
    batt = ((X > BODY_X1 - BATT_BOT_FT) & (X < BODY_X1 - BATT_TOP_FT) &
            (BATT_EDGE*dy > CAV_W/2.0 - 0.6) &
            (np.abs(Z - MIDZ) < CAV_T/2.0 + 0.5))
    vol[batt] = -1.0

    # ---------- v4 Micro-USB charge port: +Y thin edge (SWAPPED from -Y), OVAL centered on the side ----------
    usb_oval = (((X - USB_CX)/(USB_LEN/2.0))**2 + ((Z - MIDZ)/(USB_T/2.0))**2 < 1.0)
    usb = usb_oval & (USB_EDGE*dy > CAV_W/2.0 - 0.6)
    vol[usb] = -1.0

    # ---------- v4 ERGONOMIC COUNTERSINK FUNNELS on lens / display / 2 buttons / mics ----------
    # The opening widens toward the outer face so a fingertip nests in and presses cleanly. t = depth/csd
    # from the surface (t=0 at surface => widest; t=1 at depth csd => nominal R0). Two profiles:
    #   'cone' : allowed = R0 + csr*(1-t)            straight conical countersink (flat-head seat)
    #   'dish' : allowed = R0 + csr*sqrt(1-t^2)      CONCAVE pan-head dish — stays WIDE deeper, then
    #            necks down to the button. Gives the fingertip more real-estate the farther it presses
    #            in, without widening the SURFACE footprint (so the two buttons can't merge). v4: the
    #            two buttons use 'dish' + a DEEPER csd so the finger reaches almost to the button.
    # Front face = +Z (outer surface Z=THICK); back face = -Z (Z=0). Lens funnels BOTH faces.
    def _cone(cx, R0, csr, csd, face, profile='cone'):
        rr = np.sqrt((X - cx)**2 + dy**2)
        if face >= 0:                                   # +Z outer face at Z = THICK
            t = np.clip((THICK - Z) / csd, 0.0, 1.0)
            zone = Z > (THICK - csd)
        else:                                           # -Z outer face at Z = 0
            t = np.clip(Z / csd, 0.0, 1.0)
            zone = Z < csd
        prof = np.sqrt(np.clip(1.0 - t*t, 0.0, 1.0)) if profile == 'dish' else (1.0 - t)
        vol[zone & (rr < (R0 + csr * prof))] = -1.0
    CS_D_BTN = min(GYR_WALL - 0.4, 2.8)                 # buttons: dish nearly the full front-wall depth
    # front-face features (+Z): display (cone), the two buttons (deep CONCAVE dish), the two mics (cone)
    _cone(DISP_X,   DISP_R,   CS_R,     CS_D,     +1, 'cone')
    _cone(MIDBTN_X, MIDBTN_R, CS_R,     CS_D_BTN, +1, 'dish')
    _cone(SMBTN_X,  SMBTN_R,  CS_R,     CS_D_BTN, +1, 'dish')
    _cone(MIC_X,    MIC_R,    CS_R_MIC, CS_D_MIC, +1, 'cone')
    _cone(MIC2_X,   MIC_R,    CS_R_MIC, CS_D_MIC, +1, 'cone')
    # lens through-bore: funnel BOTH broad faces (eases the fisheye sightline + nicer edge)
    _cone(LENS_CX,  RLENS,    CS_R,     CS_D,     +1, 'cone')
    _cone(LENS_CX,  RLENS,    CS_R,     CS_D,     -1, 'cone')
    # rear bottom mic mirror (-Z face)
    _cone(MIC2_X,   MIC_R,    CS_R_MIC, CS_D_MIC, -1, 'cone')

    # ---------- flat mating land on the Z mid-plane (openable seam, QCC-3) ----------
    # force a smooth solid band at the seam so the two halves meet flat (no gyroid in the seam).
    seam_band = solid & (Z > MIDZ - MATE_LAND) & (Z < MIDZ + MATE_LAND) & (~cav) & (~lens)
    # only the wall frame around the cavity (don't re-fill the cavity/window)
    vol[seam_band & (np.abs(dy) >= CAV_W/2.0 - 0.1)] = 1.0   # side walls
    vol[seam_band & ((X <= BODY_X0) | (X >= BODY_X1))] = 1.0  # end walls + blade + ring necks

    # ---------- v4 RE-OPEN the seam-blocked openings, LAST (operator: nothing should wall these) ----
    # The seam mating land above re-fills the side walls + ends at the mid-plane to make the clamshell
    # mate flat. But that land crosses THREE real openings, leaving a ~5 mm solid bar across each at the
    # seam: (a) the 3/4" finger hole (the "false wall" being drilled out), (b) the battery door, (c) the
    # charge port. There is no wall to mate over a hole, so re-carve all three through Z, dead last.
    vol[r_ring < RING_ID/2.0] = -1.0   # finger bore
    vol[batt] = -1.0                   # battery door (-Y), full height incl. seam
    vol[usb]  = -1.0                   # charge port (+Y), full oval incl. seam

    # (Marriage method is now the tongue-and-groove snap-seal added per-half in half() — no magnets.)

    del X, Y, Z, dy, solid, cav, lens; gc.collect()
    return vol, origin


MIN_BODY_FACES = 500   # QCC-5 floater cleanup


def mesh_from_vol(vol, origin):
    verts, faces, _, _ = measure.marching_cubes(vol, level=0.0)
    verts = verts * RES + np.array(origin, dtype=np.float32)
    m = trimesh.Trimesh(vertices=verts, faces=faces, process=True)
    m.merge_vertices()
    bodies = m.split(only_watertight=False)
    keep = [b for b in bodies if len(b.faces) >= MIN_BODY_FACES]
    if not keep:
        keep = [max(bodies, key=lambda b: len(b.faces))]
    return trimesh.util.concatenate(keep) if len(keep) > 1 else keep[0]


def half(vol, origin, which):
    """Clip to a clamshell half + add the tongue-and-groove snap-seal at the Z mid-plane.
       TONGUE on the bottom half rises into a GROOVE in the top half (seals the camera bay + aligns);
       a snap BEAD on the tongue clicks past the groove mouth for hardware-free retention. No magnets.
       Print each half BROAD-FACE DOWN (seam UP) so the tongue/groove open upward -> NO overhang."""
    v = vol.copy()
    nx, ny, nz = v.shape
    z = origin[2] + np.arange(nz) * RES
    if which == "bottom":
        v[:, :, z > MIDZ] = -1.0
    else:
        v[:, :, z < MIDZ] = -1.0

    # 2-D silhouette of the whole kunai (handle + blade + ring), then erode inward for the seal ring.
    x = origin[0] + np.arange(nx) * RES
    y = origin[1] + np.arange(ny) * RES
    X2, Y2 = np.meshgrid(x, y, indexing='ij')
    dy2 = Y2 - CY
    sil = (((np.abs(dy2) <= half_width_at(X2)) & (X2 >= NECK_X0) & (X2 <= LENGTH)) |
           (np.sqrt((X2 - RING_CX)**2 + dy2**2) <= RING_OD/2.0))
    def er(d):
        it = int(round(d / RES))
        return ndimage.binary_erosion(sil, iterations=it) if it > 0 else sil
    tongue2d = er(TG_IN) & (~er(TG_OUT))                              # tongue ring band
    bead2d   = er(TG_IN - SNAP) & (~er(TG_OUT))                       # bead: SNAP further outboard
    groove2d = er(TG_IN - TG_CLEAR) & (~er(TG_OUT + TG_CLEAR))        # groove: wider, receives tongue
    relief2d = er(TG_IN - SNAP - TG_CLEAR) & (~er(TG_OUT + TG_CLEAR)) # bead snap-in relief
    # v4 SNAP-RIM CLEARANCE (operator: battery door "can not be blocked by the snap on rim"): the seal
    # ring runs along the thin edges exactly where the battery door (-Y) and charge port (+Y) are cut,
    # so tongue/groove material protruded INTO those openings. Break the seal ring across each opening's
    # X-span on its own edge (+2 mm margin) so nothing obstructs the door or the charge slot.
    door_open = ((X2 > BODY_X1 - BATT_BOT_FT - 2.0) & (X2 < BODY_X1 - BATT_TOP_FT + 2.0) &
                 (BATT_EDGE * dy2 > 0.0))
    usb_open  = ((np.abs(X2 - USB_CX) < USB_LEN/2.0 + 2.0) & (USB_EDGE * dy2 > 0.0))
    seal_keepout = door_open | usb_open
    tongue2d &= ~seal_keepout
    bead2d   &= ~seal_keepout
    groove2d &= ~seal_keepout
    relief2d &= ~seal_keepout
    zt   = (z >= MIDZ) & (z < MIDZ + TONGUE_H)
    zbed = (z >= MIDZ + 0.45*TONGUE_H) & (z < MIDZ + 0.45*TONGUE_H + 0.8)
    zg   = (z >= MIDZ - 0.01) & (z < MIDZ + TONGUE_H + 0.4)
    if which == "bottom":
        v[tongue2d[:, :, None] & zt[None, None, :]] = 1.0            # tongue
        v[bead2d[:, :, None]   & zbed[None, None, :]] = 1.0          # snap bead on the tongue
    else:
        v[groove2d[:, :, None] & zg[None, None, :]] = -1.0          # groove
        v[relief2d[:, :, None] & zbed[None, None, :]] = -1.0        # bead snaps into here
    return mesh_from_vol(v, origin)


def main():
    only = None
    for a in sys.argv[1:]:
        if a.startswith("--only="):
            only = a.split("=", 1)[1]
    os.makedirs(OUT, exist_ok=True)
    print(f"KUNAI-360 ONE X  len={LENGTH:.0f} width={BLADE_BASEW:.0f} thick={THICK:.0f}mm  "
          f"RES={RES}  ring_id={RING_ID}  tip_flat={TIP_FLAT}", flush=True)
    print("building voxel field...", flush=True)
    vol, origin = build_volume()

    parts = [("kunai_bottom", "bottom"), ("kunai_top", "top")]
    parts = [p for p in parts if (only is None or p[0] == only)]
    for name, which in parts:
        print(f"meshing {name} (marching-cubes)...", flush=True)
        m = half(vol, origin, which)
        # QCC-5 HARD GATE (SCAR L857): refuse non-watertight export.
        assert m.is_watertight, (
            f"{name}: WATERTIGHT GATE FAILED — do NOT slice. See QCC-5 in "
            f"fab-lab/QCC_CHECKLIST.md (marching-cubes floaters / carve edge-case)."
        )
        p = os.path.join(OUT, f"{name}.stl"); m.export(p)
        e = m.extents
        print(f"  {name:14} faces={len(m.faces):>8} watertight={m.is_watertight} "
              f"{e[0]:.0f}x{e[1]:.0f}x{e[2]:.0f}mm {os.path.getsize(p)/1e6:.1f}MB", flush=True)
        del m; gc.collect()
    print(f"-> {OUT}  (each half fits Kobra S1 250^3; print BROAD-FACE DOWN, seam UP -> extruded gyroid "
          f"lands = big connected bed contact + island-cleaned, NO brim on either face; tongue/groove "
          f"open upward, NO overhang. Battery door -Y, charge port +Y.)")


if __name__ == "__main__":
    main()
