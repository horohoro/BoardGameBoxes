"""
Production Laser-Cut SVG Generator for Race for the Galaxy (Arc 1) Compact Big Box.
Design 2 (FINAL): Single-Shell Portrait (170 x 122 x 105 mm | L+W+H = 397 mm | 2.18 L)

Target Machine:  Epilog Mini 24 + VisiCut
Target Material: 2x ~3 mm craft plywood planks (450 x 300 mm, active bounds <= 430 x 280 mm)

Generates (inside cut_files/ next to this script):
  Spotless 2-color production files (Red Cut + Black Engrave ONLY):
    1. cut_files/rftg_plank1.svg                  (Plank 1 front: Lid Logo + Base Floor + Walls + Tray + Divs 1-2 front)
    2. cut_files/rftg_plank1_backside_engrave.svg (Plank 1 flip pass: Lid Underside Rules + Divs 1-2 backside labels)
    3. cut_files/rftg_plank2.svg                  (Plank 2 front: Lid Rim + Nested Parts + Spine + Divs 3-5 front)
    4. cut_files/rftg_plank2_backside_engrave.svg (Plank 2 flip pass: Divs 3-5 backside labels)
  Blue-annotated reference files (#0066FF Blue -> Ignore in VisiCut, matching 3D Explorer IDs):
    5. cut_files/annotated/rftg_plank1_annotated.svg
    6. cut_files/annotated/rftg_plank2_annotated.svg
"""

import math
import os
import sys
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

# Allow running from repository root or directly from the game directory
REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

from lib.laser_svg import (  # noqa: E402
    ENGRAVE_ATTRS,
    add_blue_annotations,
    build_finger_wall_notched,
    build_finger_wall_tabbed,
    build_notched_floor_perimeter,
    find_font,
    pts_to_path,
    render_bitmap_to_svg_path,
    svg_path_cut,
    svg_path_engrave,
    svg_rect_cut,
    text_path_rotated,
    text_to_svg_path,
    write_svg,
)

FONT_BOLD = find_font("bold")
FONT_REG  = find_font("regular")
FONT_BLK  = find_font("black")

# ==============================================================================
# STRUCTURAL CONSTANTS (mm) — RIGHT-HANDED 3D WORLD COORDINATES
# ==============================================================================
T_SLOT = 3.0   # Through-mortise / finger-notch width (fits 2.6-3.0mm plywood sheets)
T_TAB  = 2.9   # Through-tab protrusion depth
T_CORN = 3.0   # Corner finger joint depth so outer corners sit flush

L_OUT, W_OUT, H_OUT = 170.0, 122.0, 105.0
L_IN,  W_IN         = 164.0, 116.0
H_WALL              = 99.0   # Z = 3..102 (96mm usable under 3mm lid rim -> 93mm cards + 3mm air gap)

Y_SPINE      = 72.0   # Main Spine Wall: Y_3d = 72.0 .. 75.0
Y_LOW_SPINE  = 102.5  # Lower Track/Goal Spine: Y_3d = 102.5 .. 105.5
H_SPINE      = 96.0   # Z = 3..99
H_LOW_SPINE  = 54.0   # Z = 3..57

# Final Card Bay Order (X_3d = 3.0 .. 167.0):
#   PLAYERS -> BASE -> NEW WORLDS -> EXP 1: TGS -> EXP 2: RvI -> EXP 3: BoW
CARD_BAYS = [
    ("PLAYERS (6x9)",  26.8, "PLY"),
    ("BASE + 5 START", 53.4, "BASE"),
    ("NEW WORLDS",      5.0, "NW"),
    ("EXP 1: TGS",     13.0, "TGS"),
    ("EXP 2: RvI",     22.2, "RvI"),
    ("EXP 3: BoW",     28.6, "BoW"),
]
DIV_X = []
BAY_RANGES = []
_cx = 3.0
for idx, (flbl, bw, slbl) in enumerate(CARD_BAYS):
    BAY_RANGES.append((flbl, _cx, _cx + bw, slbl))
    _cx += bw
    if idx < len(CARD_BAYS) - 1:
        DIV_X.append(_cx)
        _cx += T_SLOT
assert abs(_cx - 167.0) < 1e-6, f"Card lane sum mismatch: {_cx}"

# Card Divider geometry:
#   Body: 68.4 x 92.0 mm (Z = 3..95)
#   Extra-deep U-scoop: 38.0mm wide x 54.0mm deep (Z = 41..95 -> 59% down 93mm card, past center of gravity!)
#   Solid lower bridge: 38.0mm tall (Z = 3..41)
#   Rear Spine tab: Z = 24..36 (12mm tall, 5mm solid wood below Z=41 U-bottom!)
CARD_DIV_U_DEPTH = 54.0
CARD_DIV_Y_TABS  = [(12.5, 26.5), (48.5, 62.5)]  # 100% symmetric around Card Lane center Y_3d = 37.5!
CARD_DIV_TAB_Z   = (24.0, 36.0)

# Lower Goal Dividers (X_3d = 81..84 and 131..134)
GOAL_DIV_X     = [81.0, 131.0]
GOAL_DIV_Y_TAB = (82.25, 95.25)
GOAL_DIV_TAB_Z = (7.0, 19.0)     # 12mm tall -> 5.0mm vertical solid wood web below CARD_DIV_TAB_Z (24..36)!

# Upper Lift-Out Token Tray (Outer 163 x 43 x 39 mm; Inner 157 x 37 x 36 mm; solid end walls!)
TR_L, TR_W, TR_H = 163.0, 43.0, 36.0
TR_DIV_X = [69.0, 110.0]

# Outer Wall & Spine Inset Base Tabs (3D world coordinates)
LONG_WALL_BASE_TABS  = [(19.0, 41.0), (74.0, 96.0), (129.0, 151.0)]
SHORT_WALL_BASE_TABS = [(22.0, 44.0), (78.0, 100.0)]
SPINE_BASE_TABS      = [(10.0, 25.0), (48.0, 72.0), (144.0, 160.0)]
LOW_SPINE_BASE_TABS  = [(20.0, 42.0), (95.0, 117.0), (142.0, 158.0)]
TRACK_RISER_X        = [28.0, 139.0]
TRACK_RISER_Y_TAB    = (108.5, 116.0)
VP3_RISER_X          = 149.0
TR_LONG_TABS         = [(20.0, 40.0), (71.5, 91.5), (123.0, 143.0)]
SPINE_SIDE_TAB_Z     = [(7.0, 19.0), (83.0, 95.0)]

# Fixed sheet positions of the 5 Card Dividers (shared by Front Cut AND Backside Flip Engrave SVGs!)
P1_DIV_SPECS = [
    ("P1-03", 350.0,  0.0, "PLY",  "BASE", "Bay 1 PLY | Bay 2 BASE"),
    ("P1-04", 350.0, 99.0, "BASE", "NW",   "Bay 2 BASE | Bay 3 NW"),
]
P2_DIV_SPECS = [
    ("P2-12", 175.0, 120.0, "NW",  "TGS", "Bay 3 NW | Bay 4 TGS"),
    ("P2-13", 253.0, 120.0, "TGS", "RvI", "Bay 4 TGS | Bay 5 RvI"),
    ("P2-14", 331.0, 120.0, "RvI", "BoW", "Bay 5 RvI | Bay 6 BoW"),
]


# ==============================================================================
# AUTOMATED 3D JOINERY & WEB CLEARANCE SELF-TEST
# ==============================================================================
def verify_3d_joinery():
    for tx0, tx1 in SPINE_BASE_TABS:
        for dx in DIV_X:
            assert tx1 + 2.9 <= dx or dx + T_SLOT + 2.9 <= tx0, f"Spine tab {tx0}..{tx1} too close to Card Div {dx}"
        for gx in GOAL_DIV_X:
            assert tx1 + 2.9 <= gx or gx + T_SLOT + 2.9 <= tx0, f"Spine tab {tx0}..{tx1} too close to Goal Div {gx}"
    for i in range(len(DIV_X) - 1):
        web = DIV_X[i + 1] - (DIV_X[i] + T_SLOT)
        assert web >= 3.0, f"Card Div web too thin: {web:.2f} mm"
    assert CARD_DIV_TAB_Z[0] - GOAL_DIV_TAB_Z[1] >= 4.5, "Card & Goal divider spine tabs too close vertically!"
    assert (95.0 - CARD_DIV_U_DEPTH) - CARD_DIV_TAB_Z[1] >= 4.5, "U-scoop cuts too close to Card Div Spine tab!"
    assert (W_OUT - (Y_SPINE + T_SLOT)) == 47.0
    print(f"3D Joinery Self-Test: PASS | DIV_X={[round(x, 1) for x in DIV_X]} | U-depth={CARD_DIV_U_DEPTH}mm (59% of card)")


def annot_lines(annots, cx, cy, lines, size_mm=3.2, line_gap=4.4, angle_deg=0.0):
    add_blue_annotations(annots, cx, cy, lines, FONT_BOLD, FONT_REG, size_mm, line_gap, angle_deg)


def engrave_divider_both_shoulders(target_els, ox, oy, label):
    """Engrave a single crisp deck name onto BOTH top U-shoulders (left & right ears)."""
    bx = ox + T_TAB
    d_l, _ = text_to_svg_path(label, FONT_BOLD, 3.2, bx + 7.6,  oy + 10.0, 0.15)
    d_r, _ = text_to_svg_path(label, FONT_BOLD, 3.2, bx + 60.8, oy + 10.0, 0.15)
    target_els.append(svg_path_engrave(d_l))
    target_els.append(svg_path_engrave(d_r))


# ==============================================================================
# CUSTOM EXTENDED-ITALIC SCI-FI LOGOTYPE ("RACE FOR THE GALAXY")
# ==============================================================================
def build_rftg_logo_path(x0, y0, box_w, box_h, subtitle="BASE  +  FIRST ARC EXPANSIONS", compact=False):
    px_per_mm = 16.0
    W = int(round(box_w * px_per_mm))
    H = int(round(box_h * px_per_mm))
    im = Image.new("L", (W, H), 0)
    dr = ImageDraw.Draw(im)

    m = int(round((5.5 if compact else 7.5) * px_per_mm))
    ch = int(round((5.0 if compact else 7.0) * px_per_mm))

    def chamfer_pts(pad_px, ch_px):
        return [
            (pad_px + ch_px, pad_px), (W - pad_px - ch_px, pad_px),
            (W - pad_px, pad_px + ch_px), (W - pad_px, H - pad_px - ch_px),
            (W - pad_px - ch_px, H - pad_px), (pad_px + ch_px, H - pad_px),
            (pad_px, H - pad_px - ch_px), (pad_px, pad_px + ch_px),
            (pad_px + ch_px, pad_px),
        ]

    dr.line(chamfer_pts(m, ch), fill=255, width=max(2, int(round(0.75 * px_per_mm))))
    dr.line(chamfer_pts(m + int(2.0 * px_per_mm), int(ch * 0.85)), fill=255, width=max(1, int(round(0.35 * px_per_mm))))

    cx, cy = W // 2, H // 2
    arc_w = max(2, int(round(0.65 * px_per_mm)))
    if compact:
        rx = int(W * 0.36)
        ry = int(round(18.2 * px_per_mm))
        dr.arc([cx - rx, cy - ry, cx + rx, cy + ry], start=215, end=325, fill=255, width=arc_w)
        dr.arc([cx - rx, cy - ry, cx + rx, cy + ry], start=35,  end=145, fill=255, width=arc_w)
    else:
        rx = int(W * 0.41)
        ry = int(round(37.5 * px_per_mm))
        cy_arc = cy - int(round(3.5 * px_per_mm))
        dr.arc([cx - rx, cy_arc - ry, cx + rx, cy_arc + ry], start=210, end=330, fill=255, width=arc_w)
        dr.arc([cx - rx, cy_arc - ry, cx + rx, cy_arc + ry], start=30,  end=150, fill=255, width=arc_w)

    stars = [
        (int(W * 0.12), int(H * 0.25), int((2.1 if compact else 3.4) * px_per_mm)),
        (int(W * 0.88), int(H * 0.75), int((2.0 if compact else 3.1) * px_per_mm)),
        (int(W * 0.86), int(H * 0.23), int((1.4 if compact else 2.2) * px_per_mm)),
        (int(W * 0.14), int(H * 0.76), int((1.3 if compact else 1.9) * px_per_mm)),
    ]
    for sx, sy, sr in stars:
        r_in = max(2, int(sr * 0.22))
        dr.polygon([
            (sx, sy - sr), (sx + r_in, sy - r_in), (sx + sr, sy), (sx + r_in, sy + r_in),
            (sx, sy + sr), (sx - r_in, sy + r_in), (sx - sr, sy), (sx - r_in, sy - r_in),
        ], fill=255)

    def stamp_scifi_word(text, target_cy_px, font_h_mm, stretch_x=1.28, slant=0.20, track_mm=1.2):
        f_px = int(round(font_h_mm * px_per_mm))
        font = ImageFont.truetype(FONT_BLK, f_px)
        tr_px = int(round(track_mm * px_per_mm))
        ws = [font.getlength(c) for c in text]
        raw_w = int(math.ceil(sum(ws) + tr_px * (len(text) - 1))) + f_px
        raw_h = int(f_px * 1.6)
        tmp = Image.new("L", (raw_w, raw_h), 0)
        tdr = ImageDraw.Draw(tmp)
        xx = f_px // 2
        for ch_c, cw in zip(text, ws):
            tdr.text((xx, int(f_px * 0.2)), ch_c, fill=255, font=font)
            xx += cw + tr_px
        arr = np.array(tmp)
        ys, xs = np.where(arr > 128)
        crop = arr[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
        nh, nw = crop.shape
        ext_w = int(round(nw * stretch_x))
        ext = cv2.resize(crop, (ext_w, nh), interpolation=cv2.INTER_CUBIC)
        shift = int(round(nh * slant))
        out_w = ext_w + shift
        M = np.float32([[1.0, -slant, shift], [0.0, 1.0, 0.0]])
        sheared = cv2.warpAffine(ext, M, (out_w, nh), flags=cv2.INTER_CUBIC, borderValue=0)
        _, sheared = cv2.threshold(sheared, 128, 255, cv2.THRESH_BINARY)
        px0 = cx - out_w // 2
        py0 = int(target_cy_px) - nh // 2
        sx0, sy0 = max(0, px0), max(0, py0)
        sx1, sy1 = min(W, px0 + out_w), min(H, py0 + nh)
        canvas_arr = np.array(im)
        canvas_arr[sy0:sy1, sx0:sx1] = np.maximum(
            canvas_arr[sy0:sy1, sx0:sx1],
            sheared[sy0 - py0:sy1 - py0, sx0 - px0:sx1 - px0],
        )
        return Image.fromarray(canvas_arr), out_w

    if compact:
        im, _     = stamp_scifi_word("RACE",    cy - int(8.2 * px_per_mm), 9.2, 1.24, 0.20, 1.4)
        im, w_mid = stamp_scifi_word("FOR THE", cy - int(0.2 * px_per_mm), 3.5, 1.20, 0.16, 0.9)
        im, _     = stamp_scifi_word("GALAXY",  cy + int(8.0 * px_per_mm), 9.2, 1.16, 0.20, 0.9)
        dr = ImageDraw.Draw(im)
        ly = cy - int(0.2 * px_per_mm)
        bar_w = max(2, int(round(0.55 * px_per_mm)))
        dr.line([(cx - int(35 * px_per_mm), ly), (cx - w_mid // 2 - int(3 * px_per_mm), ly)], fill=255, width=bar_w)
        dr.line([(cx + w_mid // 2 + int(3 * px_per_mm), ly), (cx + int(35 * px_per_mm), ly)], fill=255, width=bar_w)
    else:
        im, _     = stamp_scifi_word("RACE",    cy - int(20.0 * px_per_mm), 18.0, 1.28, 0.21, 2.3)
        im, w_mid = stamp_scifi_word("FOR THE", cy - int(3.5 * px_per_mm),   5.6, 1.22, 0.16, 1.4)
        im, _     = stamp_scifi_word("GALAXY",  cy + int(13.0 * px_per_mm), 18.0, 1.18, 0.21, 1.6)
        dr = ImageDraw.Draw(im)
        ly = cy - int(3.5 * px_per_mm)
        bar_w = max(2, int(round(0.85 * px_per_mm)))
        dr.line([(cx - int(52 * px_per_mm), ly), (cx - w_mid // 2 - int(4.5 * px_per_mm), ly)], fill=255, width=bar_w)
        dr.line([(cx + w_mid // 2 + int(4.5 * px_per_mm), ly), (cx + int(52 * px_per_mm), ly)], fill=255, width=bar_w)
        if subtitle:
            im, _ = stamp_scifi_word(subtitle, cy + int(44.5 * px_per_mm), 3.5, 1.12, 0.10, 0.9)

    arr = np.array(im)
    _, binary = cv2.threshold(arr, 128, 255, cv2.THRESH_BINARY)
    return render_bitmap_to_svg_path(binary, x0, y0, px_per_mm, eps_px=1.0)


# ==============================================================================
# RFTG-SPECIFIC PART POLYGON BUILDERS (Zero Double-Cut)
# ==============================================================================
def build_main_spine_wall(ox, oy):
    L, H = L_OUT, H_SPINE
    side_y = [(99.0 - z1, 99.0 - z0) for z0, z1 in reversed(SPINE_SIDE_TAB_Z)]
    pts = [(ox + T_CORN, oy), (ox + L - T_CORN, oy)]
    for ty0, ty1 in side_y:
        pts.extend([(ox + L - T_CORN, oy + ty0), (ox + L - T_CORN + T_TAB, oy + ty0),
                    (ox + L - T_CORN + T_TAB, oy + ty1), (ox + L - T_CORN, oy + ty1)])
    pts.append((ox + L - T_CORN, oy + H))
    for tx0, tx1 in reversed(SPINE_BASE_TABS):
        pts.extend([(ox + tx1, oy + H), (ox + tx1, oy + H + T_TAB),
                    (ox + tx0, oy + H + T_TAB), (ox + tx0, oy + H)])
    pts.append((ox + T_CORN, oy + H))
    for ty0, ty1 in reversed(side_y):
        pts.extend([(ox + T_CORN, oy + ty1), (ox + T_CORN - T_TAB, oy + ty1),
                    (ox + T_CORN - T_TAB, oy + ty0), (ox + T_CORN, oy + ty0)])
    return pts_to_path(pts)


def build_card_divider_with_flip_relief(ox, oy):
    """Portrait Card Divider (68.4 x 92.0 mm, extra-deep 54 mm U-scoop) + zero-double-cut scrap relief notch."""
    W, H = 68.4, 92.0
    bx = ox + T_TAB
    u_x0, u_x1, u_d = 15.2, 53.2, CARD_DIV_U_DEPTH
    ty0, ty1 = 95.0 - CARD_DIV_TAB_Z[1], 95.0 - CARD_DIV_TAB_Z[0]
    bt1 = (72.0 - CARD_DIV_Y_TABS[1][1], 72.0 - CARD_DIV_Y_TABS[1][0])
    bt2 = (72.0 - CARD_DIV_Y_TABS[0][1], 72.0 - CARD_DIV_Y_TABS[0][0])
    div_pts = [
        (bx, oy), (bx + u_x0, oy), (bx + u_x0, oy + u_d), (bx + u_x1, oy + u_d),
        (bx + u_x1, oy), (bx + W, oy),
        (bx + W, oy + H),
        (bx + bt2[1], oy + H), (bx + bt2[1], oy + H + T_TAB), (bx + bt2[0], oy + H + T_TAB), (bx + bt2[0], oy + H),
        (bx + bt1[1], oy + H), (bx + bt1[1], oy + H + T_TAB), (bx + bt1[0], oy + H + T_TAB), (bx + bt1[0], oy + H),
        (bx, oy + H),
        (bx, oy + ty1), (bx - T_TAB, oy + ty1), (bx - T_TAB, oy + ty0), (bx, oy + ty0),
    ]
    xr = bx + W
    relief_pts = [
        (xr, oy + ty0 - 0.1), (xr + T_SLOT, oy + ty0 - 0.1),
        (xr + T_SLOT, oy + ty1 + 0.1), (xr, oy + ty1 + 0.1),
    ]
    return pts_to_path(div_pts, close=True), pts_to_path(relief_pts, close=False)


def build_lower_spine(ox, oy):
    """Lower Track/Goal Spine (164 x 54 mm) with 20mm finger dips over Large & Small Goals
    (for grabbing both Goals and 28mm Military Tracks), kept FULL height over the 3-VP chip bay!"""
    W, H = L_IN, H_LOW_SPINE
    dip_d = 20.0  # Z = 37..57 (leaves 9mm retaining wall above Z=28 track bed!)
    # Dips centered over Large Goals (X_local 0..78 -> 19..59) and Small Goals (81..128 -> 91.5..117.5)
    # Right bay (3-VP chips, X_local 131..164) stays flat full-height so loose chips never spill!
    pts = [
        (ox, oy),
        (ox + 19.0, oy), (ox + 19.0, oy + dip_d), (ox + 59.0, oy + dip_d), (ox + 59.0, oy),
        (ox + 91.5, oy), (ox + 91.5, oy + dip_d), (ox + 117.5, oy + dip_d), (ox + 117.5, oy),
        (ox + W, oy), (ox + W, oy + H),
    ]
    for tx0, tx1 in reversed(LOW_SPINE_BASE_TABS):
        lx0, lx1 = tx0 - 3.0, tx1 - 3.0
        pts.extend([(ox + lx1, oy + H), (ox + lx1, oy + H + T_TAB),
                    (ox + lx0, oy + H + T_TAB), (ox + lx0, oy + H)])
    pts.append((ox, oy + H))
    return pts_to_path(pts)


def build_goal_divider(ox, oy):
    W, H = 27.5, H_LOW_SPINE
    bx = ox + T_TAB
    ty0, ty1 = 57.0 - GOAL_DIV_TAB_Z[1], 57.0 - GOAL_DIV_TAB_Z[0]
    pts = [
        (bx, oy), (bx + W, oy),
        (bx + W, oy + ty0), (bx + W + T_TAB, oy + ty0), (bx + W + T_TAB, oy + ty1), (bx + W, oy + ty1),
        (bx + W, oy + H),
        (bx + 20.25, oy + H), (bx + 20.25, oy + H + T_TAB), (bx + 7.25, oy + H + T_TAB), (bx + 7.25, oy + H),
        (bx, oy + H),
        (bx, oy + ty1), (bx - T_TAB, oy + ty1), (bx - T_TAB, oy + ty0), (bx, oy + ty0),
    ]
    return pts_to_path(pts)


def build_track_riser(ox, oy):
    """Track Cradle Riser: 22.0 mm tall above inner floor (+ 2.9 mm base-floor finger on left; flat top on right)."""
    H, W = 22.0, 13.5
    bx = ox + T_TAB
    pts = [
        (bx, oy), (bx + H, oy), (bx + H, oy + W), (bx, oy + W),
        (bx, oy + 10.5), (bx - T_TAB, oy + 10.5), (bx - T_TAB, oy + 3.0), (bx, oy + 3.0),
    ]
    return pts_to_path(pts)


def build_3vp_riser(ox, oy):
    W, H = 27.5, 30.0
    pts = [
        (ox, oy), (ox + W, oy), (ox + W, oy + H),
        (ox + 20.25, oy + H), (ox + 20.25, oy + H + T_TAB),
        (ox + 7.25, oy + H + T_TAB), (ox + 7.25, oy + H),
        (ox, oy + H),
    ]
    return pts_to_path(pts)


def build_tray_divider(ox, oy):
    W, H = 37.0, TR_H
    bx = ox + T_TAB
    pts = [
        (bx, oy), (bx + W, oy),
        (bx + W, oy + 11.0), (bx + W + T_TAB, oy + 11.0), (bx + W + T_TAB, oy + 25.0), (bx + W, oy + 25.0),
        (bx + W, oy + H),
        (bx + 27.0, oy + H), (bx + 27.0, oy + H + T_TAB), (bx + 10.0, oy + H + T_TAB), (bx + 10.0, oy + H),
        (bx, oy + H),
        (bx, oy + 25.0), (bx - T_TAB, oy + 25.0), (bx - T_TAB, oy + 11.0), (bx, oy + 11.0),
    ]
    return pts_to_path(pts)


def build_lid_underside_rules_path():
    """Return crisp vectorized <path> for the 2-column quick-reference rules inside P1-01 Lid."""
    W, H = L_OUT, W_OUT
    px_per_mm = 18.0
    iw_px, ih_px = int(round(W * px_per_mm)), int(round(H * px_per_mm))
    im = Image.new("L", (iw_px, ih_px), 0)
    dr = ImageDraw.Draw(im)

    m_x = int(round(11.5 * px_per_mm))
    m_y = int(round(11.5 * px_per_mm))
    x1, y1 = iw_px - m_x, ih_px - m_y
    mid_x = iw_px // 2

    dr.rectangle([m_x, m_y, x1, y1], outline=255, width=max(2, int(round(0.35 * px_per_mm))))
    dr.line([(mid_x, m_y + int(3.0 * px_per_mm)), (mid_x, y1 - int(3.0 * px_per_mm))], fill=255, width=max(1, int(round(0.30 * px_per_mm))))

    f_hdr = ImageFont.truetype(FONT_BOLD, int(round(3.4 * px_per_mm)))
    f_b   = ImageFont.truetype(FONT_BOLD, int(round(2.9 * px_per_mm)))
    f_r   = ImageFont.truetype(FONT_REG,  int(round(2.9 * px_per_mm)))

    col_w  = (mid_x - m_x) - int(round(5.0 * px_per_mm))
    line_h = int(round(4.85 * px_per_mm))
    hdr_h  = int(round(5.2 * px_per_mm))

    def draw_section(sx, sy, title, rows):
        dr.rectangle([sx, sy, sx + col_w, sy + hdr_h], fill=255)
        dr.text((sx + int(round(1.8 * px_per_mm)), sy + hdr_h // 2), title, fill=0, font=f_hdr, anchor="lm")
        y = sy + hdr_h + int(round(4.0 * px_per_mm))
        for b_txt, r_txt in rows:
            dr.text((sx, y), b_txt, fill=255, font=f_b, anchor="lm")
            bw = int(math.ceil(f_b.getlength(b_txt)))
            dr.text((sx + bw, y), r_txt, fill=255, font=f_r, anchor="lm")
            y += line_h
        return y + int(round(2.5 * px_per_mm))

    c1x = m_x + int(round(2.6 * px_per_mm))
    c2x = mid_x + int(round(2.6 * px_per_mm))
    y_top = m_y + int(round(2.8 * px_per_mm))

    y1_end = draw_section(c1x, y_top, "SETUP", [
        ("VP Pool: ",     "12 VP/player (24/36/48/60/72)"),
        ("  10-VP: ",     "Final round only | BoW: +5 VP"),
        ("Start Hand: ",  "Deal 6 cards \u2192 keep 4"),
        ("Start World: ", "1 random (or 1 Red + 1 Blue,"),
        ("  ",            "pick 1 while viewing 6 cards)"),
        ("2P Adv: ",      "9 action cards, pick 2/round"),
        ("Goals (TGS+):", " 2 Most (5VP) + 4 First (3VP)"),
    ])
    draw_section(c1x, y1_end, "ENDGAME & TIEBREAKER", [
        ("Triggers: ",   "12+ tableau cards OR"),
        ("  ",           "VP pool empty (finish round)"),
        ("Tiebreaker: ", "Most (cards in hand +"),
        ("  ",           "goods on worlds) remaining"),
    ])

    draw_section(c2x, y_top, "TRICKY RULES", [
        ("Hand Limit: ", "10 cards (checked ONLY at"),
        ("  ",           "end of round, after Produce)"),
        ("Cost Floor: ", "Min cost 0 (no card refund)"),
        ("Windfall: ",   "Good on Settle; Produce bonus"),
        ("  ",           "covers max 1 windfall world"),
        ("Consume: ",    "Mandatory if you have valid"),
        ("  ",           "goods & unused Consume powers"),
        ("First Tie: ",  "Same phase \u2192 1 tile, others"),
        ("  ",           "take a 3-VP chip (permanent)"),
        ("Most Tie: ",   "Strictly pass to steal; game-"),
        ("  ",           "end tie \u2192 non-holder +3 VP"),
        ("Takeover: ",   "Atk Mil \u2265 Def + Mil (ties\u2192Atk)"),
        ("Prestige: ",   "Unspent Prestige = 1 VP each"),
    ])

    arr = np.array(im)
    _, binary = cv2.threshold(arr, 128, 255, cv2.THRESH_BINARY)
    return render_bitmap_to_svg_path(binary, 0.0, 0.0, px_per_mm, eps_px=0.9)


# ==============================================================================
# PLANK 1 GENERATOR (Front Clean + Front Annotated + Backside Flip Engrave)
# ==============================================================================
def generate_plank_1(out_clean, out_annot, out_back):
    W_S, H_S = 430.0, 280.0
    els, ann = [], []

    # 1. P1-01: LID PLATE at exact (0, 0) -> (170, 122)
    els.append(svg_rect_cut(0.0, 0.0, L_OUT, W_OUT))
    els.append(svg_path_engrave(build_rftg_logo_path(0.0, 0.0, L_OUT, W_OUT)))
    annot_lines(ann, 85.0, 117.5, [("P1-01: LID PLATE (flip in place for underside rules)", True)], size_mm=2.5)

    # 2. P1-02: BASE FLOOR at (175, 0) -> (345, 122) — Right-handed 3D projection
    bx, by = 175.0, 0.0

    def y_floor(y_3d_low, height_3d):
        return by + (W_OUT - (y_3d_low + height_3d))

    els.append(svg_path_cut(build_notched_floor_perimeter(
        bx, by, L_OUT, W_OUT, LONG_WALL_BASE_TABS, SHORT_WALL_BASE_TABS, T_SLOT
    )))
    for tx0, tx1 in SPINE_BASE_TABS:
        els.append(svg_rect_cut(bx + tx0, y_floor(Y_SPINE, T_SLOT), tx1 - tx0, T_SLOT))
    for dx in DIV_X:
        for y0_t, y1_t in CARD_DIV_Y_TABS:
            els.append(svg_rect_cut(bx + dx, y_floor(y0_t, y1_t - y0_t), T_SLOT, y1_t - y0_t))
    for tx0, tx1 in LOW_SPINE_BASE_TABS:
        els.append(svg_rect_cut(bx + tx0, y_floor(Y_LOW_SPINE, T_SLOT), tx1 - tx0, T_SLOT))
    for gx in GOAL_DIV_X:
        els.append(svg_rect_cut(bx + gx, y_floor(GOAL_DIV_Y_TAB[0], GOAL_DIV_Y_TAB[1] - GOAL_DIV_Y_TAB[0]), T_SLOT, GOAL_DIV_Y_TAB[1] - GOAL_DIV_Y_TAB[0]))
    for rx in TRACK_RISER_X:
        els.append(svg_rect_cut(bx + rx, y_floor(TRACK_RISER_Y_TAB[0], TRACK_RISER_Y_TAB[1] - TRACK_RISER_Y_TAB[0]), T_SLOT, TRACK_RISER_Y_TAB[1] - TRACK_RISER_Y_TAB[0]))
    els.append(svg_rect_cut(bx + VP3_RISER_X, y_floor(GOAL_DIV_Y_TAB[0], GOAL_DIV_Y_TAB[1] - GOAL_DIV_Y_TAB[0]), T_SLOT, GOAL_DIV_Y_TAB[1] - GOAL_DIV_Y_TAB[0]))

    for flbl, x0_b, x1_b, _ in BAY_RANGES:
        cx_b = bx + (x0_b + x1_b) / 2.0
        f_sz = 2.8 if (x1_b - x0_b) < 7.0 else 3.8
        d_txt = text_path_rotated(flbl, FONT_BOLD, f_sz, cx_b, by + 84.5, angle_deg=90.0, letter_spacing_mm=0.22)
        if d_txt:
            els.append(svg_path_engrave(d_txt))
    d_g1a, _ = text_to_svg_path("LARGE GOALS + LEADER", FONT_BOLD, 3.3, bx + 42.0, by + 29.5, 0.18)
    d_g1b, _ = text_to_svg_path("+ TAKEOVER DISK", FONT_REG, 2.9, bx + 42.0, by + 37.0, 0.18)
    els.append(svg_path_engrave(d_g1a))
    els.append(svg_path_engrave(d_g1b))
    d_g2, _ = text_to_svg_path("SMALL GOALS", FONT_BOLD, 3.3, bx + 107.5, by + 33.25, 0.18)
    els.append(svg_path_engrave(d_g2))
    annot_lines(ann, bx + 85.0, by + 9.5,  [("P1-02 BASE FLOOR (hollow under P2-18 track cradle)", True)], size_mm=2.4)
    annot_lines(ann, bx + 150.5, by + 22.8, [("P2-06 riser", False)], size_mm=2.2)

    # 3. P1-03 & P1-04: CARD DIVIDERS 1 & 2
    for pid, dx0, dy0, f_lbl, b_lbl, _ in P1_DIV_SPECS:
        d_div, d_rel = build_card_divider_with_flip_relief(dx0, dy0)
        els.append(svg_path_cut(d_div))
        els.append(svg_path_cut(d_rel))
        engrave_divider_both_shoulders(els, dx0, dy0, f_lbl)
        annot_lines(ann, dx0 + T_TAB + 34.2, dy0 + 72.0, [
            (f"{pid}: CARD DIV (flip in hole)", True),
            (f"Front: {f_lbl} | Back: {b_lbl}", False),
        ], size_mm=2.6, line_gap=3.8)

    # 4. P1-05 & P1-06: SOLID TRAY END WALLS
    for pid, y_off in [("P1-05", 198.0), ("P1-06", 241.0)]:
        els.append(svg_path_cut(build_finger_wall_tabbed(350.0, y_off, TR_W, TR_H, 3, [(13.0, 30.0)], T_CORN, T_TAB)))
        annot_lines(ann, 350.0 + TR_W / 2.0, y_off + TR_H / 2.0, [(f"{pid}: TRAY", True), ("END WALL", False)], size_mm=2.6, line_gap=3.6)

    # 5. P1-07 & P1-08: FRONT & BACK LONG WALLS
    els.append(svg_path_cut(build_finger_wall_notched(0.0, 127.0, L_OUT, H_WALL, 5, LONG_WALL_BASE_TABS, T_CORN, T_TAB)))
    annot_lines(ann, 85.0, 127.0 + H_WALL / 2.0, [("P1-07: FRONT LONG WALL", True), ("Card Lane outer side (170 x 99 mm)", False)], size_mm=3.6, line_gap=5.2)
    els.append(svg_path_cut(build_finger_wall_notched(175.0, 127.0, L_OUT, H_WALL, 5, LONG_WALL_BASE_TABS, T_CORN, T_TAB)))
    annot_lines(ann, 175.0 + 85.0, 127.0 + H_WALL / 2.0, [("P1-08: BACK LONG WALL", True), ("Component Bay outer side / hinge edge (170 x 99 mm)", False)], size_mm=3.6, line_gap=5.2)

    # 6. P1-09: UPPER TOKEN TRAY FLOOR
    tfx, tfy = 0.0, 234.0
    els.append(svg_path_cut(build_notched_floor_perimeter(
        tfx, tfy, TR_L, TR_W, TR_LONG_TABS, [(13.0, 30.0)], T_SLOT
    )))
    for tdx in TR_DIV_X:
        els.append(svg_rect_cut(tfx + tdx, tfy + 13.0, T_SLOT, 17.0))
    for (cx_w, l1, l2) in [
        (36.0,  "BASE VP CHIPS", "1 / 5 / 10 VP"),
        (91.0,  "24 CUBES",      "+ 3 MIL (RvI)"),
        (136.5, "BoW PRESTIGE",  "+ 11 MIL"),
    ]:
        da, _ = text_to_svg_path(l1, FONT_BOLD, 3.4, tfx + cx_w, tfy + 17.8, 0.2)
        db, _ = text_to_svg_path(l2, FONT_REG,  2.8, tfx + cx_w, tfy + 25.0, 0.15)
        els.append(svg_path_engrave(da))
        els.append(svg_path_engrave(db))
    annot_lines(ann, tfx + 81.5, tfy + 34.5, [("P1-09: UPPER LIFT-OUT TRAY FLOOR", True)], size_mm=2.5)

    # 7. P1-10: UPPER TRAY LONG WALL #1
    tlx, tly = 168.0, 234.0
    els.append(svg_path_cut(build_finger_wall_notched(tlx, tly, TR_L, TR_H, 3, TR_LONG_TABS, T_CORN, T_TAB)))
    for tdx in TR_DIV_X:
        els.append(svg_rect_cut(tlx + tdx, tly + 11.0, T_SLOT, 14.0))
    annot_lines(ann, tlx + 36.0, tly + 18.0, [("P1-10: TRAY LONG WALL #1", True)], size_mm=2.8)

    write_svg(out_clean, W_S, H_S, els)
    write_svg(out_annot, W_S, H_S, els + ann)

    # Plank 1 Backside Flip-In-Place Engrave SVG (anchored at exact (0.00, 0.00))
    r_dot = 0.070  # + 0.005 half-stroke = 0.075mm outer radius -> exact (0.000, 0.000) origin
    bw_p1, bh_p1 = 424.2, 194.0
    back_els = [
        f'  <circle cx="0.075" cy="0.075" r="{r_dot:.3f}" {ENGRAVE_ATTRS} />',
        f'  <circle cx="{bw_p1 - 0.075:.3f}" cy="{bh_p1 - 0.075:.3f}" r="{r_dot:.3f}" {ENGRAVE_ATTRS} />',
        svg_path_engrave(build_lid_underside_rules_path()),
    ]
    for _, dx0, dy0, _, b_lbl, _ in P1_DIV_SPECS:
        engrave_divider_both_shoulders(back_els, dx0, dy0, b_lbl)
    write_svg(out_back, bw_p1, bh_p1, back_els)
    print(f"Wrote Plank 1 (clean + annot + backside flip): {len(els)} front + {len(back_els)} backside elements")


# ==============================================================================
# PLANK 2 GENERATOR (Front Clean + Front Annotated + Backside Flip Engrave)
# ==============================================================================
def generate_plank_2(out_clean, out_annot, out_back):
    W_S, H_S = 430.0, 280.0
    els, ann = [], []

    # 1. P2-01: LID REGISTRATION RIM FRAME at (0, 0) -> (163.2, 115.2)
    rim_w, rim_h, rim_b = 163.2, 115.2, 6.0
    els.append(svg_rect_cut(0.0, 0.0, rim_w, rim_h))
    els.append(svg_rect_cut(rim_b, rim_b, rim_w - 2 * rim_b, rim_h - 2 * rim_b))
    annot_lines(ann, 81.6, 3.0, [("P2-01: LID REGISTRATION RIM (glues under P1-01 Lid)", True)], size_mm=2.3)

    # Nested small parts inside hollow rim
    els.append(svg_path_cut(build_goal_divider(9.5, 9.5)))
    annot_lines(ann, 9.5 + T_TAB + 13.75, 9.5 + 22.0, [("P2-02", True), ("GOAL DIV", False), ("(L | S)", False)], size_mm=2.4, line_gap=3.5)
    els.append(svg_path_cut(build_goal_divider(46.0, 9.5)))
    annot_lines(ann, 46.0 + T_TAB + 13.75, 9.5 + 22.0, [("P2-03", True), ("GOAL DIV", False), ("(S | 3VP)", False)], size_mm=2.4, line_gap=3.5)
    els.append(svg_path_cut(build_tray_divider(84.0, 9.5)))
    annot_lines(ann, 84.0 + T_TAB + 18.5, 9.5 + 18.0, [("P2-04", True), ("TRAY DIV #1", False)], size_mm=2.5, line_gap=3.6)

    px3, py3 = 84.0, 53.0
    els.append(svg_rect_cut(px3, py3, 33.0, 27.5))
    dp1, _ = text_to_svg_path("9x 3-VP", FONT_BOLD, 3.4, px3 + 16.5, py3 + 10.0, 0.2)
    dp2, _ = text_to_svg_path("GOALS",   FONT_BOLD, 3.4, px3 + 16.5, py3 + 17.0, 0.2)
    els.append(svg_path_engrave(dp1))
    els.append(svg_path_engrave(dp2))
    annot_lines(ann, px3 + 16.5, py3 + 23.2, [("P2-05 (atop P2-06)", True)], size_mm=2.1)

    els.append(svg_path_cut(build_3vp_riser(122.0, 53.0)))
    annot_lines(ann, 122.0 + 13.75, 53.0 + 15.0, [("P2-06", True), ("3-VP", False), ("RISER", False)], size_mm=2.4, line_gap=3.4)
    els.append(svg_path_cut(build_track_riser(9.5, 71.0)))
    annot_lines(ann, 9.5 + T_TAB + 11.0, 71.0 + 6.75, [("P2-07", True), ("TRACK RISER 1", False)], size_mm=2.0, line_gap=3.0)
    els.append(svg_path_cut(build_track_riser(9.5, 89.0)))
    annot_lines(ann, 9.5 + T_TAB + 11.0, 89.0 + 6.75, [("P2-08", True), ("TRACK RISER 2", False)], size_mm=2.0, line_gap=3.0)

    # 2. P2-09: LEFT SHORT WALL / BOOKSHELF SPINE
    lx, ly = 168.0, 0.0
    els.append(svg_path_cut(build_finger_wall_tabbed(lx, ly, W_OUT, H_WALL, 5, SHORT_WALL_BASE_TABS, T_CORN, T_TAB)))
    for z0, z1 in SPINE_SIDE_TAB_Z:
        els.append(svg_rect_cut(lx + 47.0, ly + (102.0 - z1), T_SLOT, z1 - z0))
    els.append(svg_path_engrave(build_rftg_logo_path(lx + 6.0, ly + 21.5, 110.0, 56.0, subtitle="", compact=True)))
    annot_lines(ann, lx + 82.0, ly + 12.5, [("P2-09: LEFT WALL (SPINE)", True)], size_mm=2.6)

    # 3. P2-10: RIGHT SHORT WALL
    rx, ry = 295.0, 0.0
    els.append(svg_path_cut(build_finger_wall_tabbed(rx, ry, W_OUT, H_WALL, 5, SHORT_WALL_BASE_TABS, T_CORN, T_TAB)))
    for z0, z1 in SPINE_SIDE_TAB_Z:
        els.append(svg_rect_cut(rx + 72.0, ry + (102.0 - z1), T_SLOT, z1 - z0))
    annot_lines(ann, rx + 61.0, ry + 50.0, [("P2-10: RIGHT SHORT WALL", True), ("Exterior face up (122 x 99 mm)", False)], size_mm=3.3, line_gap=4.8)

    # 4. P2-11: MAIN SPINE WALL
    sx, sy = 0.0, 120.0
    els.append(svg_path_cut(build_main_spine_wall(sx, sy)))
    for dx in DIV_X:
        els.append(svg_rect_cut(sx + dx, sy + (99.0 - CARD_DIV_TAB_Z[1]), T_SLOT, CARD_DIV_TAB_Z[1] - CARD_DIV_TAB_Z[0]))
    for gx in GOAL_DIV_X:
        els.append(svg_rect_cut(sx + gx, sy + (99.0 - GOAL_DIV_TAB_Z[1]), T_SLOT, GOAL_DIV_TAB_Z[1] - GOAL_DIV_TAB_Z[0]))
    annot_lines(ann, sx + 85.0, sy + 24.0, [("P2-11: MAIN SPINE WALL (separates Cards | Comp Bay)", True), ("Mid slots = 5 Card Dividers | Low slots = 2 Goal Dividers", False)], size_mm=3.1, line_gap=4.5)

    # 5. P2-12, P2-13, P2-14: CARD DIVIDERS 3, 4, 5
    for pid, dx0, dy0, f_lbl, b_lbl, _ in P2_DIV_SPECS:
        d_div, d_rel = build_card_divider_with_flip_relief(dx0, dy0)
        els.append(svg_path_cut(d_div))
        els.append(svg_path_cut(d_rel))
        engrave_divider_both_shoulders(els, dx0, dy0, f_lbl)
        annot_lines(ann, dx0 + T_TAB + 34.2, dy0 + 72.0, [
            (f"{pid}: CARD DIV (flip in hole)", True),
            (f"Front: {f_lbl} | Back: {b_lbl}", False),
        ], size_mm=2.6, line_gap=3.8)

    # 6. P2-15: LOWER TRACK/GOAL SPINE (with 20mm finger dips over Large & Small Goals, solid over 3-VP!)
    lsx, lsy = 0.0, 223.0
    els.append(svg_path_cut(build_lower_spine(lsx, lsy)))
    for gx in GOAL_DIV_X:
        els.append(svg_rect_cut(lsx + gx - 3.0, lsy + (57.0 - GOAL_DIV_TAB_Z[1]), T_SLOT, GOAL_DIV_TAB_Z[1] - GOAL_DIV_TAB_Z[0]))
    annot_lines(ann, lsx + 82.0, lsy + 29.0, [("P2-15: LOWER TRACK/GOAL SPINE (54 mm tall)", True), ("Dips over Large & Small Goals / Tracks (solid over 3-VP)", False)], size_mm=2.7, line_gap=4.0)

    # 7. P2-16: UPPER TRAY LONG WALL #2
    t2x, t2y = 169.0, 223.0
    els.append(svg_path_cut(build_finger_wall_notched(t2x, t2y, TR_L, TR_H, 3, TR_LONG_TABS, T_CORN, T_TAB)))
    for tdx in TR_DIV_X:
        els.append(svg_rect_cut(t2x + tdx, t2y + 11.0, T_SLOT, 14.0))
    annot_lines(ann, t2x + 36.0, t2y + 18.0, [("P2-16: TRAY LONG WALL #2", True)], size_mm=2.8)

    # 8. P2-17: UPPER TRAY DIVIDER #2
    els.append(svg_path_cut(build_tray_divider(338.0, 223.0)))
    annot_lines(ann, 338.0 + T_TAB + 18.5, 223.0 + 18.0, [("P2-17", True), ("TRAY DIV #2", False)], size_mm=2.5, line_gap=3.6)

    # 9. P2-18: RAISED TRACK CRADLE (clean solid plate resting/glued flat atop P2-07 & P2-08 pillars!)
    tcx, tcy = 169.0, 266.0
    els.append(svg_rect_cut(tcx, tcy, L_IN, 13.5))
    dt, _ = text_to_svg_path("6 MILITARY TRACKS (RvI)", FONT_BOLD, 3.6, tcx + L_IN / 2.0, tcy + 6.75, 0.25)
    els.append(svg_path_engrave(dt))
    annot_lines(ann, tcx + 13.0, tcy + 6.75, [("P2-18", True)], size_mm=2.3)

    write_svg(out_clean, W_S, H_S, els)
    write_svg(out_annot, W_S, H_S, els + ann)

    # Plank 2 Backside Flip-In-Place Engrave SVG (anchored at exact (0.00, 0.00))
    r_dot = 0.070  # + 0.005 half-stroke = 0.075mm outer radius -> exact (0.000, 0.000) origin
    bw_p2, bh_p2 = 406.0, 215.0
    back_els = [
        f'  <circle cx="0.075" cy="0.075" r="{r_dot:.3f}" {ENGRAVE_ATTRS} />',
        f'  <circle cx="{bw_p2 - 0.075:.3f}" cy="{bh_p2 - 0.075:.3f}" r="{r_dot:.3f}" {ENGRAVE_ATTRS} />',
    ]
    for _, dx0, dy0, _, b_lbl, _ in P2_DIV_SPECS:
        engrave_divider_both_shoulders(back_els, dx0, dy0, b_lbl)
    write_svg(out_back, bw_p2, bh_p2, back_els)
    print(f"Wrote Plank 2 (clean + annot + backside flip): {len(els)} front + {len(back_els)} backside elements")


if __name__ == "__main__":
    verify_3d_joinery()
    base = os.path.dirname(os.path.abspath(__file__))
    out_dir = os.path.join(base, "cut_files")
    ann_dir = os.path.join(out_dir, "annotated")
    os.makedirs(out_dir, exist_ok=True)
    os.makedirs(ann_dir, exist_ok=True)
    generate_plank_1(
        os.path.join(out_dir, "rftg_plank1.svg"),
        os.path.join(ann_dir, "rftg_plank1_annotated.svg"),
        os.path.join(out_dir, "rftg_plank1_backside_engrave.svg"),
    )
    generate_plank_2(
        os.path.join(out_dir, "rftg_plank2.svg"),
        os.path.join(ann_dir, "rftg_plank2_annotated.svg"),
        os.path.join(out_dir, "rftg_plank2_backside_engrave.svg"),
    )
