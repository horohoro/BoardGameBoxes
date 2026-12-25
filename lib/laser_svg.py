"""
Generic VisiCut-Safe Laser-Cutting SVG Library for Epilog Mini 24 & ~3 mm Plywood.

Features:
  - Inline presentation attributes ONLY (zero <style>, zero <text>, zero <transform>)
    so every VisiCut version parses cuts (#FF0000) and engraves (#000000) reliably.
  - Cross-platform font auto-discovery + high-DPI OpenCV/PIL vector outline tracing
    (text_to_svg_path, text_path_rotated, render_bitmap_to_svg_path).
  - Zero-double-cut orthogonal joinery builders:
      * build_notched_floor_perimeter (single closed path for base/tray floors)
      * build_finger_wall_notched / build_finger_wall_tabbed (inset base tabs -> zero corner binding!)
  - Built-in CLI validator & legacy-VisiCut 2-file splitter:
      python -m lib.laser_svg validate <file.svg> [--max-w 450] [--max-h 300]
      python -m lib.laser_svg split    <file.svg> <out_dir>
"""

import argparse
import copy
import math
import os
import re
import sys
import xml.etree.ElementTree as ET
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

CUT_ATTRS     = 'fill="none" stroke="#FF0000" stroke-width="0.1"'
ENGRAVE_ATTRS = 'fill="#000000" fill-rule="evenodd" stroke="#000000" stroke-width="0.01"'
ANNOT_ATTRS   = 'fill="#0066FF" fill-rule="evenodd" stroke="#0066FF" stroke-width="0.01"'

SVG_NS = "http://www.w3.org/2000/svg"
ET.register_namespace("", SVG_NS)
SHAPE_TAGS = {"path", "rect", "circle", "ellipse", "line", "polyline", "polygon"}


def find_font(style="bold"):
    """Locate a crisp sans-serif TrueType font across Windows, Linux, and macOS."""
    candidates = {
        "bold": [
            r"C:\Windows\Fonts\segoeuib.ttf",
            r"C:\Windows\Fonts\arialbd.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
            "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
        ],
        "regular": [
            r"C:\Windows\Fonts\segoeui.ttf",
            r"C:\Windows\Fonts\arial.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
            "/System/Library/Fonts/Supplemental/Arial.ttf",
        ],
        "black": [
            r"C:\Windows\Fonts\ariblk.ttf",
            r"C:\Windows\Fonts\impact.ttf",
            r"C:\Windows\Fonts\arialbd.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
            "/System/Library/Fonts/Supplemental/Arial Black.ttf",
        ],
    }
    for path in candidates.get(style, candidates["bold"]):
        if os.path.exists(path):
            return path
    raise FileNotFoundError(f"No suitable {style} TrueType font found on this system.")


# ==============================================================================
# SVG PRIMITIVES & PATH BUILDERS
# ==============================================================================
def pts_to_path(pts, close=True):
    """Convert list of (x, y) tuples to an SVG path 'd' string, stripping redundant vertices."""
    cleaned = [pts[0]]
    for p in pts[1:]:
        if abs(p[0] - cleaned[-1][0]) > 1e-4 or abs(p[1] - cleaned[-1][1]) > 1e-4:
            cleaned.append(p)
    if close and len(cleaned) > 1 and abs(cleaned[-1][0] - cleaned[0][0]) < 1e-4 and abs(cleaned[-1][1] - cleaned[0][1]) < 1e-4:
        cleaned.pop()
    d = "M " + " L ".join(f"{x:.2f},{y:.2f}" for x, y in cleaned)
    return d + (" Z" if close else "")


def svg_path_cut(d):
    return f'  <path d="{d}" {CUT_ATTRS} />'


def svg_rect_cut(x, y, w, h):
    return f'  <rect x="{x:.2f}" y="{y:.2f}" width="{w:.2f}" height="{h:.2f}" {CUT_ATTRS} />'


def svg_path_engrave(d):
    return f'  <path d="{d}" {ENGRAVE_ATTRS} />'


def svg_path_annot(d):
    return f'  <path d="{d}" {ANNOT_ATTRS} />'


def write_svg(path, width_mm, height_mm, elements):
    """Write a VisiCut-safe SVG with inline attributes and clean engrave-first <g> groups."""
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    eng, cut, ann, other = [], [], [], []
    for el in elements:
        low = el.lower()
        if 'stroke="#0066ff"' in low or 'fill="#0066ff"' in low:
            ann.append("  " + el)
        elif 'stroke="#000000"' in low or 'fill="#000000"' in low:
            eng.append("  " + el)
        elif 'stroke="#ff0000"' in low:
            cut.append("  " + el)
        else:
            other.append(el)

    body = []
    if eng:
        body.append('  <g id="engrave">')
        body.extend(eng)
        body.append('  </g>')
    if cut:
        body.append('  <g id="cut">')
        body.extend(cut)
        body.append('  </g>')
    if ann:
        body.append('  <g id="annotations">')
        body.extend(ann)
        body.append('  </g>')
    body.extend(other)

    svg = (
        f'<?xml version="1.0" encoding="UTF-8"?>\n'
        f'<svg xmlns="{SVG_NS}" width="{width_mm:.1f}mm" height="{height_mm:.1f}mm" '
        f'viewBox="0 0 {width_mm:.1f} {height_mm:.1f}">\n'
        + "\n".join(body)
        + "\n</svg>\n"
    )
    with open(path, "w", encoding="utf-8") as f:
        f.write(svg)


# ==============================================================================
# BITMAP & TEXT VECTORIZATION (Eliminates all font dependencies in VisiCut!)
# ==============================================================================
def render_bitmap_to_svg_path(binary_inv, target_x0, target_y0, px_per_mm, eps_px=1.6):
    """Convert thresholded binary image (255=ink, 0=background) to an SVG path 'd'."""
    contours, _ = cv2.findContours(binary_inv, cv2.RETR_TREE, cv2.CHAIN_APPROX_NONE)
    if not contours:
        return ""
    scale = 1.0 / px_per_mm
    parts = []
    for cnt in contours:
        if cv2.contourArea(cnt) < 3.0:
            continue
        approx = cv2.approxPolyDP(cnt, eps_px, True)
        if len(approx) < 3:
            continue
        pts = approx.reshape(-1, 2)
        cmds = [
            f"{'M' if i == 0 else 'L'}{target_x0 + px * scale:.2f},{target_y0 + py * scale:.2f}"
            for i, (px, py) in enumerate(pts)
        ]
        cmds.append("Z")
        parts.append(" ".join(cmds))
    return " ".join(parts)


def text_to_svg_path(text, font_file, font_size_mm, target_cx, target_cy, letter_spacing_mm=0.0):
    """Render text at 120 px/mm (3048 DPI) and extract true filled vector paths."""
    px_per_mm = 120.0
    font_px = int(round(font_size_mm * px_per_mm))
    font = ImageFont.truetype(font_file, font_px)
    spacing_px = int(round(letter_spacing_mm * px_per_mm))

    char_boxes = []
    total_w = 0.0
    for idx, ch in enumerate(text):
        adv = font.getlength(ch)
        char_boxes.append((ch, total_w))
        total_w += adv + (spacing_px if idx < len(text) - 1 else 0)

    pad = int(font_px * 0.6)
    img_w = int(math.ceil(total_w)) + pad * 2
    img_h = int(font_px * 2.2) + pad * 2
    im = Image.new("L", (img_w, img_h), 255)
    draw = ImageDraw.Draw(im)
    for ch, x_off in char_boxes:
        draw.text((pad + x_off, pad), ch, fill=0, font=font)

    arr = np.array(im)
    _, binary = cv2.threshold(arr, 128, 255, cv2.THRESH_BINARY_INV)
    contours, _ = cv2.findContours(binary, cv2.RETR_TREE, cv2.CHAIN_APPROX_NONE)
    if not contours:
        raise ValueError(f"No contours extracted for text: {text!r}")

    valid = [c for c in contours if cv2.contourArea(c) >= 4.0]
    all_pts = np.vstack(valid)
    bx, by, bw, bh = cv2.boundingRect(all_pts)

    scale = 1.0 / px_per_mm
    scaled_w, scaled_h = bw * scale, bh * scale
    ox = target_cx - scaled_w / 2.0
    oy = target_cy - scaled_h / 2.0
    eps_px = 2.2

    parts = []
    for cnt in valid:
        approx = cv2.approxPolyDP(cnt, eps_px, True)
        if len(approx) < 3:
            continue
        pts = approx.reshape(-1, 2)
        cmds = [
            f"{'M' if i == 0 else 'L'}{ox + (px - bx) * scale:.2f},{oy + (py - by) * scale:.2f}"
            for i, (px, py) in enumerate(pts)
        ]
        cmds.append("Z")
        parts.append(" ".join(cmds))
    return " ".join(parts), (scaled_w, scaled_h)


def text_path_rotated(text, font_file, font_size_mm, cx, cy, angle_deg=0.0, letter_spacing_mm=0.0):
    """Vectorize text centered at (cx, cy), optionally rotated by +90 or -90 degrees."""
    if abs(angle_deg) < 1e-3:
        d, _ = text_to_svg_path(text, font_file, font_size_mm, cx, cy, letter_spacing_mm)
        return d

    px_per_mm = 100.0
    font_px = int(round(font_size_mm * px_per_mm))
    font = ImageFont.truetype(font_file, font_px)
    spacing_px = int(round(letter_spacing_mm * px_per_mm))

    char_boxes = []
    tot_w = 0.0
    for i, ch in enumerate(text):
        adv = font.getlength(ch)
        char_boxes.append((ch, tot_w))
        tot_w += adv + (spacing_px if i < len(text) - 1 else 0)

    pad = int(font_px * 0.6)
    im = Image.new("L", (int(math.ceil(tot_w)) + pad * 2, int(font_px * 2.0) + pad * 2), 255)
    dr = ImageDraw.Draw(im)
    for ch, xo in char_boxes:
        dr.text((pad + xo, pad), ch, fill=0, font=font)

    arr = np.array(im)
    _, binary = cv2.threshold(arr, 128, 255, cv2.THRESH_BINARY_INV)
    ys, xs = np.where(binary > 0)
    if len(xs) == 0:
        return ""
    crop = binary[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    if abs(angle_deg - 90.0) < 1e-3:
        crop = cv2.rotate(crop, cv2.ROTATE_90_COUNTERCLOCKWISE)
    elif abs(angle_deg + 90.0) < 1e-3:
        crop = cv2.rotate(crop, cv2.ROTATE_90_CLOCKWISE)

    crop = cv2.copyMakeBorder(crop, 4, 4, 4, 4, cv2.BORDER_CONSTANT, value=0)
    h_px, w_px = crop.shape
    ox = cx - (w_px / px_per_mm) / 2.0
    oy = cy - (h_px / px_per_mm) / 2.0
    return render_bitmap_to_svg_path(crop, ox, oy, px_per_mm, eps_px=1.6)


def add_blue_annotations(annots, cx, cy, lines, font_bold, font_reg, size_mm=3.2, line_gap=4.4, angle_deg=0.0):
    """Append vectorized Blue (#0066FF) non-cutting assembly notes strictly inside a part."""
    n = len(lines)
    start_y = cy - ((n - 1) * line_gap) / 2.0
    for i, (txt, bold) in enumerate(lines):
        ff = font_bold if bold else font_reg
        sz = size_mm if bold else size_mm * 0.84
        if abs(angle_deg) < 1e-3:
            d, _ = text_to_svg_path(txt, ff, sz, cx, start_y + i * line_gap, 0.12)
        else:
            d = text_path_rotated(txt, ff, sz, cx + (i - (n - 1) / 2.0) * line_gap, cy, angle_deg, 0.12)
        if d:
            annots.append(svg_path_annot(d))


# ==============================================================================
# REUSABLE ZERO-DOUBLE-CUT ORTHOGONAL BOX JOINERY BUILDERS
# ==============================================================================
def build_notched_floor_perimeter(ox, oy, L, W, horiz_notches, vert_notches, depth=3.0):
    """Single continuous closed perimeter <path> with inward mortises along all 4 edges.
    Guarantees ZERO double-cutting along outer wall tab edges."""
    pts = [(ox, oy)]
    for x0, x1 in horiz_notches:
        pts.extend([(ox + x0, oy), (ox + x0, oy + depth), (ox + x1, oy + depth), (ox + x1, oy)])
    pts.append((ox + L, oy))
    for y0, y1 in vert_notches:
        pts.extend([(ox + L, oy + y0), (ox + L - depth, oy + y0), (ox + L - depth, oy + y1), (ox + L, oy + y1)])
    pts.append((ox + L, oy + W))
    for x0, x1 in reversed(horiz_notches):
        pts.extend([(ox + x1, oy + W), (ox + x1, oy + W - depth), (ox + x0, oy + W - depth), (ox + x0, oy + W)])
    pts.append((ox, oy + W))
    for y0, y1 in reversed(vert_notches):
        pts.extend([(ox, oy + y1), (ox + depth, oy + y1), (ox + depth, oy + y0), (ox, oy + y0)])
    return pts_to_path(pts)


def build_finger_wall_notched(ox, oy, L, H, n_fingers, base_tabs, t_corn=3.0, t_tab=2.9):
    """Outer wall spanning full outer length L, notched inward at k=0,2,... on left/right corners
    to receive perpendicular wall tabs, with inset bottom base tabs (zero corner binding!)."""
    sH = H / n_fingers
    pts = [(ox + t_corn, oy), (ox + L - t_corn, oy)]
    for k in range(n_fingers):
        y1, y2 = oy + k * sH, oy + (k + 1) * sH
        x_val = ox + L - t_corn if (k % 2 == 0) else ox + L
        pts.extend([(x_val, y1), (x_val, y2)])
    pts.append((ox + L - t_corn, oy + H))
    for tx0, tx1 in reversed(base_tabs):
        pts.extend([(ox + tx1, oy + H), (ox + tx1, oy + H + t_tab),
                    (ox + tx0, oy + H + t_tab), (ox + tx0, oy + H)])
    pts.append((ox + t_corn, oy + H))
    for k in range(n_fingers - 1, -1, -1):
        y1, y2 = oy + (k + 1) * sH, oy + k * sH
        x_val = ox + t_corn if (k % 2 == 0) else ox
        pts.extend([(x_val, y1), (x_val, y2)])
    return pts_to_path(pts)


def build_finger_wall_tabbed(ox, oy, W, H, n_fingers, base_tabs, t_corn=3.0, t_tab=2.9):
    """Perpendicular outer wall with outer span W (body W - 2*t_corn), tabbing outward at k=0,2,...
    into mating notched walls, with inset bottom base tabs (zero corner binding!)."""
    sH = H / n_fingers
    pts = [(ox, oy), (ox + W, oy)]
    for k in range(n_fingers):
        y1, y2 = oy + k * sH, oy + (k + 1) * sH
        x_val = ox + W if (k % 2 == 0) else ox + W - t_corn
        pts.extend([(x_val, y1), (x_val, y2)])
    pts.append((ox + W, oy + H))
    for tx0, tx1 in reversed(base_tabs):
        pts.extend([(ox + tx1, oy + H), (ox + tx1, oy + H + t_tab),
                    (ox + tx0, oy + H + t_tab), (ox + tx0, oy + H)])
    pts.append((ox, oy + H))
    for k in range(n_fingers - 1, -1, -1):
        y1, y2 = oy + (k + 1) * sH, oy + k * sH
        x_val = ox if (k % 2 == 0) else ox + t_corn
        pts.extend([(x_val, y1), (x_val, y2)])
    return pts_to_path(pts)


# ==============================================================================
# CLI VALIDATOR & LEGACY VISICUT 2-SVG SPLITTER
# ==============================================================================
def _local_tag(tag):
    return tag.split("}", 1)[-1] if "}" in tag else tag


def _parse_mm(val):
    if not val:
        return None
    m = re.match(r"^\s*([0-9]+(?:\.[0-9]+)?)\s*(mm)?\s*$", val.strip())
    return (float(m.group(1)), m.group(2) == "mm") if m else None


def validate_svg(svg_path, max_w=450.0, max_h=300.0):
    """Validate XML integrity, physical mm sizing, plank limits, and VisiCut inline-attribute rules."""
    errors, warnings = [], []
    try:
        tree = ET.parse(svg_path)
    except ET.ParseError as exc:
        print(f"FAIL: Invalid XML in {svg_path}: {exc}")
        return 1

    root = tree.getroot()
    if _local_tag(root.tag) != "svg":
        errors.append(f"Root tag is <{_local_tag(root.tag)}>, expected <svg>.")

    w_p = _parse_mm(root.attrib.get("width", ""))
    h_p = _parse_mm(root.attrib.get("height", ""))
    if not w_p or not w_p[1]:
        errors.append(f"Missing/non-mm width: {root.attrib.get('width')!r}")
    elif w_p[0] > max_w:
        errors.append(f"Width {w_p[0]:.1f} mm exceeds plank limit {max_w:.1f} mm.")
    if not h_p or not h_p[1]:
        errors.append(f"Missing/non-mm height: {root.attrib.get('height')!r}")
    elif h_p[0] > max_h:
        errors.append(f"Height {h_p[0]:.1f} mm exceeds plank limit {max_h:.1f} mm.")
    if "viewBox" not in root.attrib:
        errors.append("Missing viewBox attribute.")

    fills, strokes = set(), set()
    shapes = styles = texts = transforms = classes = 0
    for elem in root.iter():
        tag = _local_tag(elem.tag)
        if tag == "style":
            styles += 1
        elif tag == "text":
            texts += 1
        if "transform" in elem.attrib:
            transforms += 1
        if "class" in elem.attrib:
            classes += 1
        if tag in SHAPE_TAGS:
            shapes += 1
            f_v, s_v = elem.attrib.get("fill"), elem.attrib.get("stroke")
            if f_v is None or s_v is None:
                warnings.append(f"<{tag}> missing inline fill/stroke.")
            fills.add((f_v or "").lower())
            strokes.add((s_v or "").lower())

    if styles:
        errors.append(f"Found {styles} <style> block(s); use inline attributes.")
    if classes:
        errors.append(f"Found {classes} class='...' attribute(s); use inline attributes.")
    if texts:
        errors.append(f"Found {texts} raw <text> tag(s); vectorize all text to <path>.")
    if transforms:
        warnings.append(f"Found {transforms} transform attribute(s); prefer baked coordinates.")
    if shapes == 0:
        errors.append("No drawable shapes found.")
    if "none" in strokes:
        errors.append(
            "Found shape(s) with stroke='none'; give filled shapes a matching hairline stroke "
            "(e.g. stroke='#000000' stroke-width='0.01') so VisiCut 'Map by Stroke color' has zero 'none' rows."
        )

    w_str = f"{w_p[0]:.1f}mm" if w_p else "?"
    h_str = f"{h_p[0]:.1f}mm" if h_p else "?"
    print(f"File: {os.path.basename(svg_path)} | {w_str} x {h_str} | {shapes} shapes | fills={sorted(fills)} | strokes={sorted(strokes)}")
    for w in warnings:
        print(f"  WARN: {w}")
    for e in errors:
        print(f"  ERR:  {e}")
    print("  RESULT:", "PASS" if not errors else "FAIL")
    return 0 if not errors else 1


def split_for_legacy_visicut(svg_path, out_dir):
    """Split a dual-color SVG into *_engrave.svg and *_cut.svg with 0.15 mm corner registration dots."""
    tree = ET.parse(svg_path)
    root = tree.getroot()
    vx, vy, vw, vh = [float(v) for v in root.attrib["viewBox"].split()]
    stem = os.path.splitext(os.path.basename(svg_path))[0]
    os.makedirs(out_dir, exist_ok=True)
    dot_r = 0.075
    p1, p2 = (vx + dot_r, vy + dot_r), (vx + vw - dot_r, vy + vh - dot_r)

    def prune(elem, keep):
        for ch in list(elem):
            if _local_tag(ch.tag) in SHAPE_TAGS:
                if not keep(ch):
                    elem.remove(ch)
            else:
                prune(ch, keep)

    eng = copy.deepcopy(root)
    prune(eng, lambda e: e.attrib.get("fill", "none").lower() == "#000000")
    g_e = ET.SubElement(eng, f"{{{SVG_NS}}}g", {"id": "reg_dots_engrave"})
    for px, py in (p1, p2):
        ET.SubElement(g_e, f"{{{SVG_NS}}}circle", {
            "cx": f"{px:.3f}", "cy": f"{py:.3f}", "r": "0.070",
            "fill": "#000000", "stroke": "#000000", "stroke-width": "0.01",
        })
    eng_path = os.path.join(out_dir, f"{stem}_engrave.svg")
    ET.ElementTree(eng).write(eng_path, encoding="utf-8", xml_declaration=True)

    cut = copy.deepcopy(root)
    prune(cut, lambda e: e.attrib.get("stroke", "none").lower() == "#ff0000" and e.attrib.get("fill", "none").lower() == "none")
    g_c = ET.SubElement(cut, f"{{{SVG_NS}}}g", {"id": "reg_dots_cut"})
    for px, py in (p1, p2):
        ET.SubElement(g_c, f"{{{SVG_NS}}}circle", {"cx": f"{px:.3f}", "cy": f"{py:.3f}", "r": f"{dot_r:.3f}", "fill": "none", "stroke": "#FF0000", "stroke-width": "0.1"})
    cut_path = os.path.join(out_dir, f"{stem}_cut.svg")
    ET.ElementTree(cut).write(cut_path, encoding="utf-8", xml_declaration=True)
    print(f"Split complete -> {eng_path}, {cut_path}")
    return 0


def main():
    parser = argparse.ArgumentParser(description="VisiCut-safe SVG utilities.")
    sub = parser.add_subparsers(dest="cmd", required=True)
    pv = sub.add_parser("validate")
    pv.add_argument("svg")
    pv.add_argument("--max-w", type=float, default=450.0)
    pv.add_argument("--max-h", type=float, default=300.0)
    ps = sub.add_parser("split")
    ps.add_argument("svg")
    ps.add_argument("out_dir")
    args = parser.parse_args()
    if args.cmd == "validate":
        return validate_svg(args.svg, args.max_w, args.max_h)
    return split_for_legacy_visicut(args.svg, args.out_dir)


if __name__ == "__main__":
    sys.exit(main())
