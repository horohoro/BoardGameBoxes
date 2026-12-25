"""
Parametric 3D Geometry Generator, Wavefront OBJ/MTL Exporter, and Isometric Render
Sheet for Race for the Galaxy (Arc 1) Compact Big Box Designs.

Uses the shared reusable renderer/exporter in lib/preview_3d.py.
Design 2 reflects the FINAL production cut geometry:
  - 170 x 122 x 105 mm (L+W+H = 397 mm | 2.18 L | 2 planks)
  - Card bays: PLAYERS -> BASE -> NEW WORLDS -> TGS -> RvI -> BoW
  - Extra-deep 54 mm U-scoop card dividers, explicit risers, solid tray end walls.
"""

import os
import sys
from PIL import Image, ImageDraw

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

from lib.preview_3d import (  # noqa: E402
    Box3D,
    add_open_box,
    add_registration_rim,
    export_obj,
    load_ui_font,
    render_design_panel,
)

MATERIALS = {
    "wood_outer":   (222, 188, 138),
    "wood_inner":   (204, 166, 114),
    "wood_tray":    (234, 205, 160),
    "wood_rim":     (186, 146,  96),
    "wood_lid":     (228, 196, 148),
    "wood_riser":   (184, 146,  98),
    "card_base":    ( 52, 108, 184),
    "card_player":  ( 92,  76, 158),
    "card_nw":      ( 46, 168, 158),
    "card_tgs":     (218, 142,  44),
    "card_rvi":     (196,  62,  66),
    "card_bow":     (138,  78, 178),
    "goal_large":   (232, 196,  68),
    "goal_small":   (228, 162,  64),
    "tracks":       ( 72,  82,  96),
    "disk":         (196,  64,  72),
    "vp_base":      (236, 210,  96),
    "vp_3":         ( 88, 178, 112),
    "cubes":        ( 58, 148, 212),
    "prestige":     (154,  86, 210),
}

RETAIL_BASE_DIMS = (275.0, 191.0, 65.0)


def add_cards_and_dividers(
    parts, x_start, lane_len, y0, y_span, z0, card_w, card_h, explode_cards, explode_div,
    t=3.0, scoop_d=12.0, final_order=False
):
    """Place all 6 color-coded card packs + 5 wooden U-scoop dividers proportionally across lane_len."""
    if final_order:
        specs = [
            ("Players (22mm)", 22.0, "card_player"),
            ("Base (45mm)",    45.0, "card_base"),
            ("New W. (3mm)",    3.0, "card_nw"),
            ("TGS (10mm)",     10.0, "card_tgs"),
            ("RvI (18mm)",     18.0, "card_rvi"),
            ("BoW (23.5mm)",   23.5, "card_bow"),
        ]
    else:
        specs = [
            ("Base (45mm)",    45.0, "card_base"),
            ("Players (22mm)", 22.0, "card_player"),
            ("New W. (3mm)",    3.0, "card_nw"),
            ("TGS (10mm)",     10.0, "card_tgs"),
            ("RvI (18mm)",     18.0, "card_rvi"),
            ("BoW (23.5mm)",   23.5, "card_bow"),
        ]
    raw_sum = sum(s[1] for s in specs)
    usable = lane_len - (len(specs) - 1) * t
    base_pad = 1.5
    rem_extra = max(0.0, (usable - raw_sum) - len(specs) * base_pad)
    bay_x = x_start
    cy = y0 + (y_span - card_w) / 2.0
    for idx, (lbl, thick, mat) in enumerate(specs):
        bay_w = thick + base_pad + rem_extra * (thick / raw_sum)
        cx = bay_x + (bay_w - thick) / 2.0
        parts.append(Box3D(cx, cy, z0, cx + thick, cy + card_w, z0 + card_h, mat, f"cards_{idx}", explode_cards, lbl))
        bay_x += bay_w
        if idx < len(specs) - 1:
            div_h = card_h - 1.0
            sh_w = 15.2 if scoop_d >= 40.0 else y_span * 0.28
            parts.append(Box3D(bay_x, y0 + 0.3, z0, bay_x + t, y0 + y_span - 0.3, z0 + div_h - scoop_d, "wood_inner", "dividers", explode_div))
            parts.append(Box3D(bay_x, y0 + 0.3, z0 + div_h - scoop_d, bay_x + t, y0 + sh_w, z0 + div_h, "wood_inner", "dividers", explode_div))
            parts.append(Box3D(bay_x, y0 + y_span - sh_w, z0 + div_h - scoop_d, bay_x + t, y0 + y_span - 0.3, z0 + div_h, "wood_inner", "dividers", explode_div))
            bay_x += t


def build_design_1():
    t = 3.0
    L, W, H = 172.0, 102.0, 112.0
    parts = []
    add_open_box(parts, 0, 0, 0, L, W, 75.0, t, "wood_outer", "wood_outer", "bot_shell", (0, 0, 0))
    add_cards_and_dividers(parts, 3.0, L - 6.0, 3.0, 96.0, 3.0, 93.0, 67.0, (0, 0, 32), (0, 0, 14))

    ex_top = (0, 0, 86)
    add_registration_rim(parts, 3.4, 3.4, 72.0, L - 6.8, W - 6.8, 5.0, t, "wood_rim", "top_tier", ex_top)
    add_open_box(parts, 0, 0, 75.0, L, W, 34.0, t, "wood_tray", "wood_tray", "top_tier", ex_top)
    z_f, z_t = 78.0, 106.0
    parts.append(Box3D(3.0, 82.5, z_f, 169.0, 85.5, z_t, "wood_inner", "top_tier", ex_top))
    parts.append(Box3D(56.0, 3.0, z_f, 59.0, 82.5, z_t, "wood_inner", "top_tier", ex_top))
    parts.append(Box3D(106.0, 3.0, z_f, 109.0, 82.5, z_t, "wood_inner", "top_tier", ex_top))
    parts.append(Box3D(59.0, 55.5, z_f, 106.0, 58.5, z_t, "wood_inner", "top_tier", ex_top))
    parts.append(Box3D(109.0, 35.5, z_f, 169.0, 38.5, z_t, "wood_inner", "top_tier", ex_top))
    parts.append(Box3D(135.5, 38.5, z_f, 138.5, 82.5, z_t, "wood_inner", "top_tier", ex_top))

    ex_comp = (0, 0, 106)
    parts.append(Box3D(6.0, 86.2, z_f, 166.0, 98.2, z_f + 28.0, "tracks", "tracks", (0, 0, 114), "6 Military Tracks"))
    parts.append(Box3D(4.0, 4.5, z_f, 55.0, 80.5, z_f + 18.5, "goal_large", "goals_L", ex_comp, "8 Large Goals + Leader"))
    parts.append(Box3D(11.0, 24.0, z_f + 18.5, 48.0, 61.0, z_f + 20.6, "disk", "disk", (0, 0, 116), "Takeover Disk"))
    parts.append(Box3D(60.0, 3.8, z_f, 105.0, 54.8, z_f + 24.5, "goal_small", "goals_S", ex_comp, "12 Small Goals"))
    parts.append(Box3D(61.0, 60.5, z_f, 104.0, 80.5, z_f + 16.0, "cubes", "cubes", ex_comp, "24 Cubes + 3 Mil"))
    parts.append(Box3D(111.5, 5.5, z_f, 166.5, 33.5, z_f + 18.0, "vp_base", "vp_base", ex_comp, "Base VP Chips"))
    parts.append(Box3D(110.5, 44.0, z_f, 134.0, 77.0, z_f + 18.0, "vp_3", "vp_3", ex_comp, "9x 3-VP Chips"))
    parts.append(Box3D(140.5, 41.0, z_f, 167.0, 80.0, z_f + 19.0, "prestige", "prestige", ex_comp, "BoW Prestige"))

    ex_lid = (0, 0, 152)
    add_registration_rim(parts, 3.4, 3.4, 106.0, L - 6.8, W - 6.8, 5.0, t, "wood_rim", "lid", ex_lid)
    parts.append(Box3D(0, 0, 109.0, L, W, 112.0, "wood_lid", "lid", ex_lid, "Engraved Lid"))
    return {"name": "Design 1: Two-Tier Bento", "dims": (L, W, H), "parts": parts}


def build_design_2_final():
    """FINAL SELECTED DESIGN: 170 x 122 x 105 mm (L+W+H = 397 mm, 54mm U-scoops, solid tray walls)."""
    t = 3.0
    L, W, H = 170.0, 122.0, 105.0
    parts = []
    add_open_box(parts, 0, 0, 0, L, W, 102.0, t, "wood_outer", "wood_outer", "shell", (0, 0, 0))
    parts.append(Box3D(3.0, 72.0, 3.0, 167.0, 75.0, 99.0, "wood_inner", "shell", (0, 0, 0)))

    add_cards_and_dividers(
        parts, 3.0, L - 6.0, 3.0, 69.0, 3.0, 67.0, 93.0,
        explode_cards=(0, 0, 48), explode_div=(0, 0, 24),
        scoop_d=54.0, final_order=True,
    )

    # Lower Setup Zone + Explicit Risers (P2-06, P2-07, P2-08)
    # P2-15 Lower Track/Goal Spine with 20mm finger dips over Large & Small Goals (solid over 3-VP!)
    parts.append(Box3D(3.0, 102.5, 3.0, 167.0, 105.5, 37.0, "wood_inner", "shell", (0, 0, 0)))
    parts.append(Box3D(3.0, 102.5, 37.0, 22.0, 105.5, 57.0, "wood_inner", "shell", (0, 0, 0)))
    parts.append(Box3D(62.0, 102.5, 37.0, 94.5, 105.5, 57.0, "wood_inner", "shell", (0, 0, 0)))
    parts.append(Box3D(120.5, 102.5, 37.0, 167.0, 105.5, 57.0, "wood_inner", "shell", (0, 0, 0)))
    parts.append(Box3D(81.0, 75.0, 3.0, 84.0, 102.5, 57.0, "wood_inner", "shell", (0, 0, 0)))
    parts.append(Box3D(131.0, 75.0, 3.0, 134.0, 102.5, 57.0, "wood_inner", "shell", (0, 0, 0)))
    parts.append(Box3D(28.0, 105.5, 3.0, 31.0, 119.0, 25.0, "wood_riser", "shell", (0, 0, 0)))
    parts.append(Box3D(139.0, 105.5, 3.0, 142.0, 119.0, 25.0, "wood_riser", "shell", (0, 0, 0)))
    parts.append(Box3D(3.0, 105.5, 25.0, 167.0, 119.0, 28.0, "wood_riser", "shell", (0, 0, 0)))
    parts.append(Box3D(149.0, 75.0, 3.0, 152.0, 102.5, 33.0, "wood_riser", "shell", (0, 0, 0)))
    parts.append(Box3D(134.0, 75.0, 33.0, 167.0, 102.5, 36.0, "wood_riser", "shell", (0, 0, 0)))

    ex_low = (0, 0, 48)
    parts.append(Box3D(5.0, 106.2, 28.0, 165.0, 118.2, 56.0, "tracks", "tracks", (0, 0, 56), "6 Military Tracks"))
    parts.append(Box3D(4.0, 76.5, 3.0, 80.0, 95.0, 54.0, "goal_large", "goals_L", ex_low, "8 Large Goals + Leader"))
    parts.append(Box3D(22.0, 96.5, 3.0, 59.0, 98.8, 40.0, "disk", "disk", (0, 0, 54), "Takeover Disk"))
    parts.append(Box3D(85.0, 76.5, 3.0, 130.0, 101.0, 54.0, "goal_small", "goals_S", ex_low, "12 Small Goals"))
    parts.append(Box3D(138.0, 76.5, 36.0, 163.0, 101.0, 54.0, "vp_3", "vp_3", ex_low, "9x 3-VP Chips"))

    # Solid-Wall Upper Lift-Out Token Tray (Z = 57.5..96.5)
    ex_tray = (0, 0, 96)
    add_open_box(parts, 3.5, 75.5, 57.5, 163.0, 43.0, 39.0, t, "wood_tray", "wood_tray", "token_tray", ex_tray)
    parts.append(Box3D(72.5, 78.5, 60.5, 75.5, 115.5, 96.5, "wood_inner", "token_tray", ex_tray))
    parts.append(Box3D(113.5, 78.5, 60.5, 116.5, 115.5, 96.5, "wood_inner", "token_tray", ex_tray))

    ex_tok = (0, 0, 110)
    parts.append(Box3D(9.0, 81.0, 60.5, 70.0, 113.0, 81.5, "vp_base", "vp_base", ex_tok, "Base VP Chips"))
    parts.append(Box3D(77.5, 81.0, 60.5, 111.5, 113.0, 80.5, "cubes", "cubes", ex_tok, "24 Cubes + 3 Mil"))
    parts.append(Box3D(118.5, 81.0, 60.5, 161.0, 113.0, 81.5, "prestige", "prestige", ex_tok, "BoW Prestige"))

    # Flat Hinge-Ready Lid (Z = 102..105, 6mm rim Z = 99..102)
    ex_lid = (0, 0, 152)
    add_registration_rim(parts, 3.4, 3.4, 99.0, L - 6.8, W - 6.8, 6.0, t, "wood_rim", "lid", ex_lid)
    parts.append(Box3D(0, 0, 102.0, L, W, 105.0, "wood_lid", "lid", ex_lid, "Engraved Lid"))
    return {"name": "Design 2: Single-Shell Portrait (FINAL)", "dims": (L, W, H), "parts": parts}


def build_design_3():
    t = 3.0
    L, W, H = 174.0, 164.0, 79.0
    parts = []
    add_open_box(parts, 0, 0, 0, L, W, 76.0, t, "wood_outer", "wood_outer", "shell", (0, 0, 0))
    parts.append(Box3D(3.0, 98.0, 3.0, 171.0, 101.0, 73.0, "wood_inner", "shell", (0, 0, 0)))
    add_cards_and_dividers(parts, 3.0, L - 6.0, 3.0, 95.0, 3.0, 93.0, 67.0, (0, 0, 38), (0, 0, 18))

    parts.append(Box3D(3.0, 101.0, 3.0, 6.0, 161.0, 16.0, "wood_inner", "shell", (0, 0, 0)))
    parts.append(Box3D(168.0, 101.0, 3.0, 171.0, 161.0, 16.0, "wood_inner", "shell", (0, 0, 0)))
    parts.append(Box3D(7.0, 141.0, 3.0, 167.0, 159.0, 15.0, "tracks", "tracks", (0, 0, 26), "6 Military Tracks"))
    parts.append(Box3D(68.0, 103.0, 3.0, 105.0, 140.0, 5.2, "disk", "disk", (0, 0, 30), "Takeover Disk"))

    ex_mid = (0, 0, 58)
    add_open_box(parts, 3.5, 101.5, 16.0, 167.0, 59.0, 28.0, t, "wood_tray", "wood_tray", "goals_tray", ex_mid)
    parts.append(Box3D(84.5, 104.5, 19.0, 87.5, 157.5, 44.0, "wood_inner", "goals_tray", ex_mid))
    parts.append(Box3D(134.5, 104.5, 19.0, 137.5, 157.5, 44.0, "wood_inner", "goals_tray", ex_mid))
    ex_mid_c = (0, 0, 68)
    parts.append(Box3D(7.5, 105.5, 19.0, 83.5, 156.5, 37.5, "goal_large", "goals_L", ex_mid_c, "8 Large Goals + Leader"))
    parts.append(Box3D(88.5, 105.5, 19.0, 133.5, 156.5, 43.5, "goal_small", "goals_S", ex_mid_c, "12 Small Goals"))
    parts.append(Box3D(140.0, 118.0, 19.0, 165.0, 143.0, 37.0, "vp_3", "vp_3", ex_mid_c, "9x 3-VP Chips"))

    ex_top = (0, 0, 102)
    add_open_box(parts, 3.5, 101.5, 44.0, 167.0, 59.0, 29.0, t, "wood_tray", "wood_tray", "token_tray", ex_top)
    parts.append(Box3D(72.5, 104.5, 47.0, 75.5, 157.5, 73.0, "wood_inner", "token_tray", ex_top))
    parts.append(Box3D(116.5, 104.5, 47.0, 119.5, 157.5, 73.0, "wood_inner", "token_tray", ex_top))
    ex_top_c = (0, 0, 114)
    parts.append(Box3D(9.0, 107.0, 47.0, 70.0, 155.0, 64.0, "vp_base", "vp_base", ex_top_c, "Base VP Chips"))
    parts.append(Box3D(78.0, 107.0, 47.0, 114.0, 155.0, 63.0, "cubes", "cubes", ex_top_c, "24 Cubes + 3 Mil"))
    parts.append(Box3D(122.0, 107.0, 47.0, 165.0, 155.0, 64.0, "prestige", "prestige", ex_top_c, "BoW Prestige"))

    ex_lid = (0, 0, 156)
    add_registration_rim(parts, 3.4, 3.4, 73.0, L - 6.8, W - 6.8, 5.0, t, "wood_rim", "lid", ex_lid)
    parts.append(Box3D(0, 0, 76.0, L, W, 79.0, "wood_lid", "lid", ex_lid, "Engraved Lid"))
    return {"name": "Design 3: Low-Profile Landscape", "dims": (L, W, H), "parts": parts}


def generate_comparison_sheet(designs, out_png_path):
    S = 2
    W_img, H_img = 1600 * S, 1080 * S
    img = Image.new("RGBA", (W_img, H_img), (246, 244, 239, 255))
    draw = ImageDraw.Draw(img, "RGBA")

    f_title = load_ui_font(28 * S, bold=True)
    f_sub   = load_ui_font(15 * S, bold=False)
    f_head  = load_ui_font(18 * S, bold=True)
    f_meta  = load_ui_font(13 * S, bold=False)
    f_tag   = load_ui_font(12 * S, bold=True)
    f_leg   = load_ui_font(12 * S, bold=False)

    draw.rectangle([0, 0, W_img, 86 * S], fill=(28, 35, 48, 255))
    draw.text((32 * S, 16 * S), "RACE FOR THE GALAXY — Compact 3mm Plywood Big Box Designs (To Scale)", font=f_title, fill=(248, 246, 240, 255))
    draw.text((32 * S, 54 * S), "All 3 designs fit Base (2nd Ed) + New Worlds + TGS + RvI + Reserved Brink of War (sleeved) | Dashed grey = Retail Base Box (275x191x65 mm)", font=f_sub, fill=(182, 196, 218, 255))

    subtitles = [
        ("172 x 102 x 112 mm  |  L+W+H = 386 mm  |  1.96 L  |  2 Planks", "Smallest L+W+H — Two-tier Bento stack (rubber band)"),
        ("170 x 122 x 105 mm  |  L+W+H = 397 mm  |  2.18 L  |  2 Planks", "SELECTED FINAL — Direct pull, 54mm U-scoops & hinge-ready lid"),
        ("174 x 164 x  79 mm  |  L+W+H = 417 mm  |  2.25 L  |  2-3 Planks", "Flattest profile — 2 flat lift-out trays + hinge-ready"),
    ]

    col_w = (W_img - 64 * S) // 3
    for i, d in enumerate(designs):
        x0 = 24 * S + i * (col_w + 8 * S)
        x1 = x0 + col_w
        border_col = (48, 102, 168, 255) if i == 1 else (214, 210, 202, 255)
        draw.rounded_rectangle([x0, 102 * S, x1, 976 * S], radius=12 * S, fill=(255, 255, 255, 255), outline=border_col, width=4 if i == 1 else 2)
        draw.text((x0 + 18 * S, 114 * S), d["name"], font=f_head, fill=(32, 42, 58, 255))
        draw.text((x0 + 18 * S, 140 * S), subtitles[i][0], font=f_tag, fill=(48, 102, 168, 255))
        draw.text((x0 + 18 * S, 160 * S), subtitles[i][1], font=f_meta, fill=(96, 104, 118, 255))
        draw.line([(x0 + 16 * S, 184 * S), (x1 - 16 * S, 184 * S)], fill=(230, 226, 220, 255), width=2)

        draw.text((x0 + 18 * S, 192 * S), "ASSEMBLED (vs. Retail Base Box)", font=f_tag, fill=(110, 118, 130, 255))
        render_design_panel(img, (x0 + 10 * S, 210 * S, x1 - 10 * S, 515 * S), d, MATERIALS, 0.0, az_deg=-36, el_deg=26, retail_dims=RETAIL_BASE_DIMS)

        draw.line([(x0 + 16 * S, 522 * S), (x1 - 16 * S, 522 * S)], fill=(230, 226, 220, 255), width=2)
        draw.text((x0 + 18 * S, 530 * S), "EXPLODED VIEW (Trays, Cards & Expansions)", font=f_tag, fill=(110, 118, 130, 255))
        render_design_panel(img, (x0 + 10 * S, 548 * S, x1 - 10 * S, 966 * S), d, MATERIALS, 0.85, az_deg=-38, el_deg=27)

    draw.rounded_rectangle([24 * S, 990 * S, W_img - 24 * S, 1064 * S], radius=10 * S, fill=(255, 255, 255, 255), outline=(214, 210, 202, 255), width=2)
    legend_items = [
        ("card_player", "Players (22mm)"), ("card_base", "Base Deck (45mm)"), ("card_nw", "New Worlds (3mm)"),
        ("card_tgs", "Exp 1: TGS (10mm)"), ("card_rvi", "Exp 2: RvI (18mm)"), ("card_bow", "Exp 3: BoW (23.5mm)"),
        ("goal_large", "Large Goals + Leader"), ("goal_small", "Small Goals"), ("tracks", "6 Military Tracks"),
        ("vp_base", "Base VP Chips"), ("vp_3", "3-VP Goal Chips"), ("cubes", "24 Cubes + Mil"),
        ("prestige", "BoW Prestige"), ("disk", "Takeover Disk"),
    ]
    lx, ly = 40 * S, 1004 * S
    for idx, (m, txt) in enumerate(legend_items):
        if idx == 7:
            lx, ly = 40 * S, 1034 * S
        draw.rounded_rectangle([lx, ly + 2 * S, lx + 16 * S, ly + 18 * S], radius=3 * S, fill=MATERIALS[m] + (255,), outline=(60, 60, 60, 200), width=1)
        draw.text((lx + 22 * S, ly + 1 * S), txt, font=f_leg, fill=(40, 46, 56, 255))
        lx += 216 * S

    img.resize((1600, 1080), Image.Resampling.LANCZOS).save(out_png_path)
    print(f"Saved comparison render: {out_png_path}")


def generate_lid_engraving_preview(out_png_path):
    S = 2
    W_img, H_img = 1400 * S, 640 * S
    img = Image.new("RGBA", (W_img, H_img), (246, 244, 239, 255))
    draw = ImageDraw.Draw(img, "RGBA")

    f_hdr = load_ui_font(22 * S, bold=True)
    f_sub = load_ui_font(13 * S, bold=False)
    f_lbl = load_ui_font(15 * S, bold=True)

    draw.rectangle([0, 0, W_img, 74 * S], fill=(28, 35, 48, 255))
    draw.text((28 * S, 14 * S), "LASER-ENGRAVED LID MOCKUP — Front Logo & Underside Quick-Reference Rules", font=f_hdr, fill=(248, 246, 240, 255))
    draw.text((28 * S, 45 * S), "Design 2 Final lid scale (170 x 122 mm; inner rules zone inside 6 mm registration rim) | Epilog Mini 24 flip-in-place jig", font=f_sub, fill=(182, 196, 218, 255))

    def draw_wood_plate(x0, y0, w, h, title_str):
        draw.text((x0, y0 - 28 * S), title_str, font=f_lbl, fill=(42, 52, 68, 255))
        draw.rounded_rectangle([x0, y0, x0 + w, y0 + h], radius=8 * S, fill=(232, 204, 158, 255), outline=(145, 105, 62, 255), width=4)
        grain_layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        gd = ImageDraw.Draw(grain_layer, "RGBA")
        for gy in range(10, h - 10, 14):
            a = 12 if (gy // 14) % 3 == 0 else 6
            gd.line([(6, gy), (w - 6, gy)], fill=(150, 104, 52, a), width=2)
        img.alpha_composite(grain_layer, (x0, y0))

    pw, ph = 620 * S, 445 * S
    lx0, ly0 = 50 * S, 138 * S
    draw_wood_plate(lx0, ly0, pw, ph, "TOP OF LID (Outside — Custom Extended-Italic Sci-Fi Logo)")

    burn, burn_soft = (58, 36, 18, 235), (92, 60, 32, 185)
    m, ch = 26 * S, 24 * S
    pts = [
        (lx0 + m + ch, ly0 + m), (lx0 + pw - m - ch, ly0 + m),
        (lx0 + pw - m, ly0 + m + ch), (lx0 + pw - m, ly0 + ph - m - ch),
        (lx0 + pw - m - ch, ly0 + ph - m), (lx0 + m + ch, ly0 + ph - m),
        (lx0 + m, ly0 + ph - m - ch), (lx0 + m, ly0 + m + ch), (lx0 + m + ch, ly0 + m),
    ]
    draw.line(pts, fill=burn_soft, width=4)

    cx_l, cy_l = lx0 + pw // 2, ly0 + ph // 2
    draw.arc([cx_l - 230 * S, cy_l - 138 * S, cx_l + 230 * S, cy_l + 114 * S], start=208, end=332, fill=burn_soft, width=3)
    draw.arc([cx_l - 230 * S, cy_l - 138 * S, cx_l + 230 * S, cy_l + 114 * S], start=28, end=152, fill=burn_soft, width=3)
    for sx, sy, sr in [(cx_l - 210 * S, cy_l - 115 * S, 8 * S), (cx_l + 215 * S, cy_l + 110 * S, 7 * S), (cx_l + 195 * S, cy_l - 125 * S, 5 * S)]:
        draw.line([(sx - sr, sy), (sx + sr, sy)], fill=burn, width=3)
        draw.line([(sx, sy - sr), (sx, sy + sr)], fill=burn, width=3)

    f_logo_big = load_ui_font(66 * S, bold=True)
    f_logo_mid = load_ui_font(22 * S, bold=True)
    f_logo_sub = load_ui_font(13 * S, bold=True)

    def draw_tracked(cx, cy, text, font, spacing, fill):
        widths = [draw.textlength(ch_c, font=font) for ch_c in text]
        x = cx - (sum(widths) + spacing * (len(text) - 1)) / 2.0
        for ch_c, cw in zip(text, widths):
            draw.text((x, cy), ch_c, font=font, fill=fill, anchor="lm")
            x += cw + spacing

    draw_tracked(cx_l, cy_l - 66 * S, "RACE", f_logo_big, 16 * S, burn)
    draw.line([(cx_l - 180 * S, cy_l - 12 * S), (cx_l - 80 * S, cy_l - 12 * S)], fill=burn_soft, width=3)
    draw_tracked(cx_l, cy_l - 12 * S, "FOR THE", f_logo_mid, 7 * S, burn)
    draw.line([(cx_l + 80 * S, cy_l - 12 * S), (cx_l + 180 * S, cy_l - 12 * S)], fill=burn_soft, width=3)
    draw_tracked(cx_l, cy_l + 54 * S, "GALAXY", f_logo_big, 12 * S, burn)
    draw_tracked(cx_l, cy_l + 152 * S, "BASE + FIRST ARC EXPANSIONS", f_logo_sub, 4 * S, burn_soft)

    rx0, ry0 = 730 * S, 138 * S
    draw_wood_plate(rx0, ry0, pw, ph, "UNDERSIDE OF LID (Inside — Quick-Reference Rules inside Rim)")
    rim_px = 26 * S
    draw.rectangle([rx0 + 12 * S, ry0 + 12 * S, rx0 + pw - 12 * S, ry0 + ph - 12 * S], outline=(168, 126, 78, 255), width=rim_px)
    ix0, iy0 = rx0 + 34 * S, ry0 + 34 * S
    iw, ih = pw - 68 * S, ph - 68 * S
    draw.rectangle([ix0, iy0, ix0 + iw, iy0 + ih], outline=burn_soft, width=2)
    draw.line([(ix0 + iw // 2, iy0 + 12 * S), (ix0 + iw // 2, iy0 + ih - 12 * S)], fill=burn_soft, width=2)

    f_sec = load_ui_font(13 * S, bold=True)
    f_r   = load_ui_font(11 * S, bold=False)
    f_rb  = load_ui_font(11 * S, bold=True)

    def draw_section(x, y, heading, lines):
        draw.rectangle([x, y, x + (iw // 2 - 26 * S), y + 20 * S], fill=(74, 46, 22, 220))
        draw.text((x + 6 * S, y + 3 * S), heading, font=f_sec, fill=(238, 214, 174, 255))
        y += 28 * S
        for bold_part, rest in lines:
            draw.text((x, y), bold_part, font=f_rb, fill=burn)
            bw = draw.textlength(bold_part, font=f_rb)
            draw.text((x + bw, y), rest, font=f_r, fill=burn)
            y += 20 * S
        return y + 8 * S

    col1_x, col2_x = ix0 + 14 * S, ix0 + iw // 2 + 10 * S
    y1 = draw_section(col1_x, iy0 + 14 * S, "SETUP", [
        ("VP Pool: ", "12 VP / player (24/36/48/60/72)"),
        ("  10-VP: ", "Final round only | BoW: +5 VP"),
        ("Start Hand: ", "Deal 6 cards -> keep 4"),
        ("Start World: ", "1 random (or 1 Red + 1 Blue,"),
        ("  ", "pick 1 while viewing your 6 cards)"),
        ("2P Adv: ", "9 action cards, pick 2/round"),
        ("Goals (TGS+): ", "2 Most (5VP) + 4 First (3VP)"),
    ])
    draw_section(col1_x, y1, "ENDGAME & TIEBREAKER", [
        ("Triggers: ", "12+ cards in tableau OR"),
        ("  ", "VP pool empty (finish round)"),
        ("Tiebreaker: ", "Most (cards in hand +"),
        ("  ", "goods on worlds) remaining"),
    ])
    draw_section(col2_x, iy0 + 14 * S, "TRICKY RULES", [
        ("Hand Limit: ", "10 cards (checked ONLY at"),
        ("  ", "end of round, after Produce)"),
        ("Cost Floor: ", "Min cost 0 (no card refund)"),
        ("Windfall: ", "Good on Settle; Produce bonus"),
        ("  ", "covers max 1 windfall world"),
        ("Consume: ", "Mandatory if you have valid"),
        ("  ", "goods & unused Consume powers"),
        ("First Tie: ", "Same phase -> 1 tile, others"),
        ("  ", "take a 3-VP chip (permanent)"),
        ("Most Tie: ", "Strictly pass to steal; game-"),
        ("  ", "end tie -> non-holder +3 VP"),
        ("Takeover: ", "Atk Mil >= Def + Mil (ties->Atk)"),
        ("Prestige: ", "Unspent Prestige = 1 VP each"),
    ])

    img.resize((1400, 640), Image.Resampling.LANCZOS).save(out_png_path)
    print(f"Saved lid mockup: {out_png_path}")


if __name__ == "__main__":
    base = os.path.dirname(os.path.abspath(__file__))
    m_dir = os.path.join(base, "models_3d")
    p_dir = os.path.join(base, "previews")
    os.makedirs(m_dir, exist_ok=True)
    os.makedirs(p_dir, exist_ok=True)

    d1, d2, d3 = build_design_1(), build_design_2_final(), build_design_3()
    for slug, d in [("design1_bento", d1), ("design2_portrait", d2), ("design3_landscape", d3)]:
        export_obj(d, MATERIALS, os.path.join(m_dir, f"{slug}_assembled.obj"), explode_factor=0.0)
        export_obj(d, MATERIALS, os.path.join(m_dir, f"{slug}_exploded.obj"),  explode_factor=0.9)
        print(f"Exported OBJ/MTL for {slug}: dims={d['dims']}, parts={len(d['parts'])}")

    generate_comparison_sheet([d1, d2, d3], os.path.join(p_dir, "designs_3d_comparison.png"))
    generate_lid_engraving_preview(os.path.join(p_dir, "lid_engravings_preview.png"))
