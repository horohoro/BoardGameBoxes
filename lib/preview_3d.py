"""
Generic 3D Box Modeling, Wavefront OBJ/MTL Exporter, and Exact Per-Pixel Z-Buffer
Isometric Renderer (NumPy + Pillow) for Laser-Cut Board Game Boxes.
"""

import math
import os
import numpy as np
from PIL import Image, ImageFont


class Box3D:
    """Axis-aligned 3D rectangular prism (x0..x1, y0..y1, z0..z1) in mm with explosion offset."""
    def __init__(self, x0, y0, z0, x1, y1, z1, mat, group="box", explode=(0, 0, 0), label=""):
        self.x0, self.y0, self.z0 = float(x0), float(y0), float(z0)
        self.x1, self.y1, self.z1 = float(x1), float(y1), float(z1)
        self.mat = mat
        self.group = group
        self.explode = explode
        self.label = label

    def shifted(self, factor=0.0):
        dx, dy, dz = self.explode
        return (
            self.x0 + dx * factor, self.y0 + dy * factor, self.z0 + dz * factor,
            self.x1 + dx * factor, self.y1 + dy * factor, self.z1 + dz * factor,
        )


def add_open_box(parts, x0, y0, z0, L, W, H, t, mat_wall, mat_floor, group, explode, skip_floor=False):
    """Append a 5-sided open-top rectangular wooden box (floor + 4 walls)."""
    if not skip_floor:
        parts.append(Box3D(x0, y0, z0, x0 + L, y0 + W, z0 + t, mat_floor, group, explode))
    z_bot = z0 + (0 if skip_floor else t)
    parts.append(Box3D(x0, y0, z_bot, x0 + L, y0 + t, z0 + H, mat_wall, group, explode))
    parts.append(Box3D(x0, y0 + W - t, z_bot, x0 + L, y0 + W, z0 + H, mat_wall, group, explode))
    parts.append(Box3D(x0, y0 + t, z_bot, x0 + t, y0 + W - t, z0 + H, mat_wall, group, explode))
    parts.append(Box3D(x0 + L - t, y0 + t, z_bot, x0 + L, y0 + W - t, z0 + H, mat_wall, group, explode))


def add_registration_rim(parts, x0, y0, z0, L, W, rim_w, t, mat, group, explode):
    """Append a hollow 4-strip rectangular registration rim under a lid or stacked tier."""
    parts.append(Box3D(x0, y0, z0, x0 + L, y0 + rim_w, z0 + t, mat, group, explode))
    parts.append(Box3D(x0, y0 + W - rim_w, z0, x0 + L, y0 + W, z0 + t, mat, group, explode))
    parts.append(Box3D(x0, y0 + rim_w, z0, x0 + rim_w, y0 + W - rim_w, z0 + t, mat, group, explode))
    parts.append(Box3D(x0 + L - rim_w, y0 + rim_w, z0, x0 + L, y0 + W - rim_w, z0 + t, mat, group, explode))


def export_obj(design, materials, out_obj_path, explode_factor=0.0):
    """Export a 3D box design to standard Wavefront OBJ + MTL (units: mm, Y-up)."""
    os.makedirs(os.path.dirname(os.path.abspath(out_obj_path)), exist_ok=True)
    mtl_path = os.path.splitext(out_obj_path)[0] + ".mtl"
    mtl_name = os.path.basename(mtl_path)

    with open(mtl_path, "w", encoding="utf-8") as mf:
        mf.write(f"# Materials for {design['name']}\n")
        for mname, (r, g, b) in materials.items():
            mf.write(f"newmtl {mname}\n")
            mf.write(f"Kd {r/255.0:.4f} {g/255.0:.4f} {b/255.0:.4f}\n")
            mf.write(f"Ka {r/255.0*0.35:.4f} {g/255.0*0.35:.4f} {b/255.0*0.35:.4f}\n")
            mf.write("Ks 0.15 0.15 0.15\nNs 32.0\nd 1.0\n\n")

    L, W, _ = design["dims"]
    cx, cy, cz = L / 2.0, W / 2.0, 0.0
    face_defs = [
        (1, 4, 3, 2), (5, 6, 7, 8),
        (1, 2, 6, 5), (3, 4, 8, 7),
        (4, 1, 5, 8), (2, 3, 7, 6),
    ]

    with open(out_obj_path, "w", encoding="utf-8") as of:
        of.write(f"# {design['name']} (explode={explode_factor})\n")
        of.write("# Units: millimeters (Y-up)\n")
        of.write(f"mtllib {mtl_name}\n\n")
        v_off = 0
        for i, p in enumerate(design["parts"]):
            x0, y0, z0, x1, y1, z1 = p.shifted(explode_factor)
            verts = [
                (x0 - cx, z0 - cz, -(y0 - cy)), (x1 - cx, z0 - cz, -(y0 - cy)),
                (x1 - cx, z0 - cz, -(y1 - cy)), (x0 - cx, z0 - cz, -(y1 - cy)),
                (x0 - cx, z1 - cz, -(y0 - cy)), (x1 - cx, z1 - cz, -(y0 - cy)),
                (x1 - cx, z1 - cz, -(y1 - cy)), (x0 - cx, z1 - cz, -(y1 - cy)),
            ]
            of.write(f"g {p.group}_{i}\nusemtl {p.mat}\n")
            for vx, vy, vz in verts:
                of.write(f"v {vx:.3f} {vy:.3f} {vz:.3f}\n")
            for a, b, c, d in face_defs:
                of.write(f"f {a+v_off} {b+v_off} {c+v_off} {d+v_off}\n")
            v_off += 8


def load_ui_font(size, bold=False):
    candidates = [
        r"C:\Windows\Fonts\segoeuib.ttf" if bold else r"C:\Windows\Fonts\segoeui.ttf",
        r"C:\Windows\Fonts\arialbd.ttf" if bold else r"C:\Windows\Fonts\arial.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ]
    for path in candidates:
        if os.path.exists(path):
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def camera_basis(az_deg, el_deg):
    az, el = math.radians(az_deg), math.radians(el_deg)
    V = np.array([math.cos(el) * math.sin(az), -math.cos(el) * math.cos(az), math.sin(el)], dtype=np.float64)
    R = np.array([math.cos(az), math.sin(az), 0.0], dtype=np.float64)
    U = np.cross(V, R)
    return R, U, V


def _rasterize_tri_zbuf(color_buf, z_buf, p0, p1, p2, col_rgb):
    H_px, W_px = z_buf.shape
    x0, y0, z0 = p0
    x1, y1, z1 = p1
    x2, y2, z2 = p2
    min_x = max(0, int(math.floor(min(x0, x1, x2))))
    max_x = min(W_px - 1, int(math.ceil(max(x0, x1, x2))))
    min_y = max(0, int(math.floor(min(y0, y1, y2))))
    max_y = min(H_px - 1, int(math.ceil(max(y0, y1, y2))))
    if min_x > max_x or min_y > max_y:
        return
    denom = (y1 - y2) * (x0 - x2) + (x2 - x1) * (y0 - y2)
    if abs(denom) < 1e-6:
        return
    xs = np.arange(min_x, max_x + 1, dtype=np.float64)[None, :] + 0.5
    ys = np.arange(min_y, max_y + 1, dtype=np.float64)[:, None] + 0.5
    w0 = ((y1 - y2) * (xs - x2) + (x2 - x1) * (ys - y2)) / denom
    w1 = ((y2 - y0) * (xs - x2) + (x0 - x2) * (ys - y2)) / denom
    w2 = 1.0 - w0 - w1
    mask = (w0 >= -1e-4) & (w1 >= -1e-4) & (w2 >= -1e-4)
    if not np.any(mask):
        return
    z_interp = w0 * z0 + w1 * z1 + w2 * z2
    sub_z = z_buf[min_y:max_y + 1, min_x:max_x + 1]
    upd = mask & (z_interp > sub_z)
    if not np.any(upd):
        return
    sub_z[upd] = z_interp[upd]
    color_buf[min_y:max_y + 1, min_x:max_x + 1][upd] = col_rgb


def _rasterize_line_zbuf(color_buf, z_buf, p0, p1, col_rgb, bias=1.2, thickness=1, alpha=1.0, dashed=False):
    H_px, W_px = z_buf.shape
    x0, y0, z0 = p0
    x1, y1, z1 = p1
    dist = math.hypot(x1 - x0, y1 - y0)
    steps = max(2, int(math.ceil(dist * 1.5)))
    ts = np.linspace(0.0, 1.0, steps)
    if dashed:
        ts = ts[(((ts * dist) / 10.0).astype(int) % 2) == 0]
        if len(ts) == 0:
            return
    xs = np.round(x0 + (x1 - x0) * ts).astype(int)
    ys = np.round(y0 + (y1 - y0) * ts).astype(int)
    zs = z0 + (z1 - z0) * ts + bias
    valid = (xs >= 0) & (xs < W_px) & (ys >= 0) & (ys < H_px)
    xs, ys, zs = xs[valid], ys[valid], zs[valid]
    if len(xs) == 0:
        return
    for ox in range(-thickness // 2, thickness // 2 + 1):
        for oy in range(-thickness // 2, thickness // 2 + 1):
            px = np.clip(xs + ox, 0, W_px - 1)
            py = np.clip(ys + oy, 0, H_px - 1)
            vis = zs >= z_buf[py, px]
            if not np.any(vis):
                continue
            vx, vy = px[vis], py[vis]
            if alpha >= 0.99:
                color_buf[vy, vx] = col_rgb
            else:
                bg = color_buf[vy, vx].astype(np.float32)
                fg = np.array(col_rgb, dtype=np.float32)
                color_buf[vy, vx] = np.clip(bg * (1.0 - alpha) + fg * alpha, 0, 255).astype(np.uint8)


def render_design_panel(img, box_rect, design, materials, explode_factor, az_deg=-34, el_deg=29, retail_dims=None):
    """Render an exact per-pixel Z-buffered 3D orthographic view inside box_rect=(x0, y0, x1, y1)."""
    rx0, ry0, rx1, ry1 = box_rect
    rw, rh = rx1 - rx0, ry1 - ry0
    color_buf = np.full((rh, rw, 3), (255, 255, 255), dtype=np.uint8)
    z_buf = np.full((rh, rw), -1e9, dtype=np.float64)
    R, U, V = camera_basis(az_deg, el_deg)

    shifted_boxes = [(p, p.shifted(explode_factor)) for p in design["parts"]]
    all_pts = []
    for _, (x0, y0, z0, x1, y1, z1) in shifted_boxes:
        all_pts.extend([(x0, y0, z0), (x1, y1, z1)])
    L, W, _ = design["dims"]
    cx, cy = L / 2.0, W / 2.0
    if retail_dims:
        rL, rW, rH = retail_dims
        for sx in (-rL / 2 + cx, rL / 2 + cx):
            for sy in (-rW / 2 + cy, rW / 2 + cy):
                for sz in (0.0, rH):
                    all_pts.append((sx, sy, sz))

    pts_arr = np.array(all_pts, dtype=np.float64)
    u_c, v_c = pts_arr @ R, pts_arr @ U
    scale = min((rw * 0.88) / max(1.0, u_c.max() - u_c.min()), (rh * 0.88) / max(1.0, v_c.max() - v_c.min()))
    ox = rw / 2.0 - ((u_c.min() + u_c.max()) / 2.0) * scale
    oy = rh / 2.0 + ((v_c.min() + v_c.max()) / 2.0) * scale

    def proj_pt(pt):
        p = np.asarray(pt, dtype=np.float64)
        return (ox + float(p @ R) * scale, oy - float(p @ U) * scale, float(p @ V))

    light = np.array([-0.42, -0.52, 0.74], dtype=np.float64)
    light /= np.linalg.norm(light)
    face_specs = [
        ((0, 3, 2, 1), ( 0,  0, -1)), ((4, 5, 6, 7), ( 0,  0,  1)),
        ((0, 1, 5, 4), ( 0, -1,  0)), ((2, 3, 7, 6), ( 0,  1,  0)),
        ((3, 0, 4, 7), (-1,  0,  0)), ((1, 2, 6, 5), ( 1,  0,  0)),
    ]

    edge_q, lid_top_quad = [], None
    for p, (x0, y0, z0, x1, y1, z1) in shifted_boxes:
        pc = [proj_pt(c) for c in [
            (x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
            (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1),
        ]]
        base_col = np.array(materials[p.mat], dtype=np.float64)
        edge_col = tuple(max(0, int(c * 0.36)) for c in materials[p.mat])
        for idxs, norm in face_specs:
            n_vec = np.array(norm, dtype=np.float64)
            if float(n_vec @ V) <= 1e-4:
                continue
            ndotl = max(0.0, float(n_vec @ light))
            shade = 0.54 + 0.48 * ndotl + (0.05 if norm == (0, 0, 1) else 0.0)
            col_rgb = tuple(min(255, max(0, int(c * shade))) for c in base_col)
            p0, p1, p2, p3 = pc[idxs[0]], pc[idxs[1]], pc[idxs[2]], pc[idxs[3]]
            _rasterize_tri_zbuf(color_buf, z_buf, p0, p1, p2, col_rgb)
            _rasterize_tri_zbuf(color_buf, z_buf, p0, p2, p3, col_rgb)
            for ea, eb in ((p0, p1), (p1, p2), (p2, p3), (p3, p0)):
                edge_q.append((ea, eb, edge_col))
            if p.group == "lid" and p.mat == "wood_lid" and norm == (0, 0, 1):
                lid_top_quad = (p0, p1, p2, p3)

    for ea, eb, ecol in edge_q:
        _rasterize_line_zbuf(color_buf, z_buf, ea, eb, ecol, bias=1.6, thickness=1, alpha=0.82)

    if lid_top_quad is not None:
        q0, q1, q2, q3 = lid_top_quad
        def lerp3(u, v):
            tx, ty, tz = q0[0] + (q1[0] - q0[0]) * u, q0[1] + (q1[1] - q0[1]) * u, q0[2] + (q1[2] - q0[2]) * u
            bx, by, bz = q3[0] + (q2[0] - q3[0]) * u, q3[1] + (q2[1] - q3[1]) * u, q3[2] + (q2[2] - q3[2]) * u
            return (tx + (bx - tx) * v, ty + (by - ty) * v, tz + (bz - tz) * v)
        burn = (72, 46, 22)
        bpts = [lerp3(0.08, 0.12), lerp3(0.92, 0.12), lerp3(0.92, 0.88), lerp3(0.08, 0.88)]
        for k in range(4):
            _rasterize_line_zbuf(color_buf, z_buf, bpts[k], bpts[(k + 1) % 4], burn, bias=2.2, thickness=2, alpha=0.75)
        for u0, u1, v, th in [(0.18, 0.82, 0.34, 4), (0.34, 0.66, 0.50, 2), (0.14, 0.86, 0.66, 4)]:
            _rasterize_line_zbuf(color_buf, z_buf, lerp3(u0, v), lerp3(u1, v), burn, bias=2.2, thickness=th, alpha=0.85)

    if retail_dims:
        rL, rW, rH = retail_dims
        rc = [
            proj_pt((cx - rL/2, cy - rW/2, 0.0)), proj_pt((cx + rL/2, cy - rW/2, 0.0)),
            proj_pt((cx + rL/2, cy + rW/2, 0.0)), proj_pt((cx - rL/2, cy + rW/2, 0.0)),
            proj_pt((cx - rL/2, cy - rW/2, rH)),  proj_pt((cx + rL/2, cy - rW/2, rH)),
            proj_pt((cx + rL/2, cy + rW/2, rH)),  proj_pt((cx - rL/2, cy + rW/2, rH)),
        ]
        for a, b in [(0,1),(1,2),(2,3),(3,0),(4,5),(5,6),(6,7),(7,4),(0,4),(1,5),(2,6),(3,7)]:
            _rasterize_line_zbuf(color_buf, z_buf, rc[a], rc[b], (98, 114, 138), bias=1e4, thickness=2, alpha=0.55, dashed=True)

    img.paste(Image.fromarray(color_buf, mode="RGB").convert("RGBA"), (rx0, ry0))
