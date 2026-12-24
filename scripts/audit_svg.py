# -*- coding: utf-8 -*-
"""General-purpose SVG geometric, typography, and minimalism auditor.

Geometry and legibility checks for kit-generated SVGs. Strict mode promotes warnings.
  1. [TXT-TXT]       Text-on-text overlap
  2. [WIRE-TXT]      Wire or arrowhead crossing text without a protective white pill
  3. [WIRE-NODE]     Wire cutting through box / table header / polygon / gate / circle interior
  4. [WIRE-EDGE]     Wire running collinearly along / merging into a box border
  5. [WIRE-OVERLAP]  Collinear / nearly-coincident overlapping wire segments (H, V, or diagonal)
  6. [WIRE-ARROW]    Another wire passing through / obscuring an arrowhead
  7. [DOT-BAD]       Junction dot with < 3 outgoing rays, hitting arrowhead, or sitting on node edge
  8. [T-NO-DOT]      Wire terminating on interior of another wire without a junction dot
  9. [WIRE-STUB]     Dangling non-arrow trunk wire endpoint floating in empty space
 10. [CLK-HIT]       Non-control wire or text colliding with a clock triangle
 11. [OUT-CANVAS]    Text extending outside the SVG viewBox
 12. [TXT-OVERFLOW]  Text overflowing a box, header, circle or polygon
 13. [PRINT-FONT]    Printed font size at `data-print-mm` below minimum readable floor (default 6.5 pt)
 14. [ARROW-CAP]     Arrowed wire uses protruding square/round linecap or refX too close to tip
 15. [ARROW-CRAMPED] Fallback arrowhead (error) or lead-in below 14 px (warning)
 16. [LOW-CONTRAST]  Advisory for faint fills or similar text and box colors
 17. [PROSE-WARN]    Advisory warning for verbose prose sentences or footnote prefixes inside diagrams

Usage:
  python audit_svg.py path/to/fig.svg [more.svg ...] [--min-pt 6.5] [--strict]
"""

import argparse
import math
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

PROSE_PREFIX_RE = re.compile(r"^(注|说明|提示|备注|Note)\s*[:：]", re.I)


def parse_path_subpaths(d):
    """Parse SVG path `d` into subpaths of straight segments [(x1, y1, x2, y2), ...]."""
    tokens = re.findall(r"[MLHVQCAZmlhvqcaz]|[-+]?\d*\.?\d+", d)
    i = 0
    cmd = None
    cx = cy = sx = sy = 0.0
    subpaths, cur = [], []

    def flush():
        nonlocal cur
        if cur:
            subpaths.append(cur)
            cur = []

    while i < len(tokens):
        t = tokens[i]
        if re.match(r"[A-Za-z]", t):
            cmd = t
            i += 1
            if cmd in ("Z", "z"):
                if abs(cx - sx) > 1e-6 or abs(cy - sy) > 1e-6:
                    cur.append((cx, cy, sx, sy))
                cx, cy = sx, sy
                flush()
            continue
        if cmd == "M":
            flush()
            cx, cy = float(tokens[i]), float(tokens[i + 1])
            i += 2
            sx, sy = cx, cy
            cmd = "L"
        elif cmd == "L":
            nx, ny = float(tokens[i]), float(tokens[i + 1])
            i += 2
            if abs(nx - cx) > 1e-6 or abs(ny - cy) > 1e-6:
                cur.append((cx, cy, nx, ny))
            cx, cy = nx, ny
        elif cmd == "H":
            nx = float(tokens[i])
            i += 1
            if abs(nx - cx) > 1e-6:
                cur.append((cx, cy, nx, cy))
            cx = nx
        elif cmd == "V":
            ny = float(tokens[i])
            i += 1
            if abs(ny - cy) > 1e-6:
                cur.append((cx, cy, cx, ny))
            cy = ny
        elif cmd == "A":
            rx, ry = float(tokens[i]), float(tokens[i + 1])
            nx, ny = float(tokens[i + 5]), float(tokens[i + 6])
            i += 7
            mx, my = (cx + nx) / 2.0 + rx * 0.5, (cy + ny) / 2.0
            cur.append((cx, cy, mx, my))
            cur.append((mx, my, nx, ny))
            cx, cy = nx, ny
        elif cmd == "Q":
            x1, y1, x2, y2 = [float(tokens[i + k]) for k in range(4)]
            i += 4
            px, py = cx, cy
            for k in range(1, 13):
                u = k / 12.0
                nx = (1 - u) ** 2 * cx + 2 * (1 - u) * u * x1 + u ** 2 * x2
                ny = (1 - u) ** 2 * cy + 2 * (1 - u) * u * y1 + u ** 2 * y2
                cur.append((px, py, nx, ny))
                px, py = nx, ny
            cx, cy = x2, y2
        elif cmd == "C":
            x1, y1, x2, y2, x3, y3 = [float(tokens[i + k]) for k in range(6)]
            i += 6
            px, py = cx, cy
            for k in range(1, 13):
                u = k / 12.0
                nx = (1 - u) ** 3 * cx + 3 * (1 - u) ** 2 * u * x1 + 3 * (1 - u) * u ** 2 * x2 + u ** 3 * x3
                ny = (1 - u) ** 3 * cy + 3 * (1 - u) ** 2 * u * y1 + 3 * (1 - u) * u ** 2 * y2 + u ** 3 * y3
                cur.append((px, py, nx, ny))
                px, py = nx, ny
            cx, cy = x3, y3
        else:
            i += 1
    flush()
    return subpaths


def clip_seg_rect(x1, y1, x2, y2, rx, ry, rw, rh):
    x_min, x_max, y_min, y_max = rx, rx + rw, ry, ry + rh
    dx, dy = x2 - x1, y2 - y1
    p = [-dx, dx, -dy, dy]
    q = [x1 - x_min, x_max - x1, y1 - y_min, y_max - y1]
    u1, u2 = 0.0, 1.0
    for pi, qi in zip(p, q):
        if abs(pi) < 1e-9:
            if qi < 0:
                return 0.0
        else:
            t = qi / pi
            if pi < 0:
                u1 = max(u1, t)
            else:
                u2 = min(u2, t)
    if u1 > u2:
        return 0.0
    return (u2 - u1) * math.hypot(dx, dy)


def seg_intersects_rect(x1, y1, x2, y2, rx, ry, rw, rh):
    x_min, x_max, y_min, y_max = rx, rx + rw, ry, ry + rh
    dx, dy = x2 - x1, y2 - y1
    p = [-dx, dx, -dy, dy]
    q = [x1 - x_min, x_max - x1, y1 - y_min, y_max - y1]
    u1, u2 = 0.0, 1.0
    for pi, qi in zip(p, q):
        if abs(pi) < 1e-9:
            if qi < 0:
                return False
        else:
            t = qi / pi
            if pi < 0:
                u1 = max(u1, t)
            else:
                u2 = min(u2, t)
    return u1 <= u2


def pt_to_seg_dist_and_t(px, py, x1, y1, x2, y2):
    dx, dy = x2 - x1, y2 - y1
    l2 = dx * dx + dy * dy
    if l2 < 1e-9:
        return math.hypot(px - x1, py - y1), 0.0
    t = max(0.0, min(1.0, ((px - x1) * dx + (py - y1) * dy) / l2))
    qx, qy = x1 + t * dx, y1 + t * dy
    return math.hypot(px - qx, py - qy), t


def est_text_bbox(el):
    txt = "".join(el.itertext())
    x = float(el.attrib.get("x", 0))
    y = float(el.attrib.get("y", 0))
    sz = float(el.attrib.get("font-size", 12))
    align = el.attrib.get("text-anchor", "start")
    cls = el.attrib.get("class", "")
    w = 0.0
    for ch in txt:
        if ord(ch) > 127 and ch not in "·—–×±≤≥≠←→↔⊕⋯⋮∞−":
            w += sz * 0.98
        elif ch in "· ":
            w += sz * 0.42
        else:
            w += sz * (0.58 if "mono" in cls else 0.54)
    x0 = x - w / 2.0 if align == "middle" else (x - w if align == "end" else x)
    return (x0, y - sz * 0.84, w, sz * 1.04, txt)


def rect_overlap(a, b, pad=0.0):
    return not (
        a[0] + a[2] - pad <= b[0]
        or b[0] + b[2] - pad <= a[0]
        or a[1] + a[3] - pad <= b[1]
        or b[1] + b[3] - pad <= a[1]
    )


def in_polygon(x, y, pts):
    """Even-odd test for the kit's simple polygons, including concave ALUs."""
    inside = False
    for i, (ax, ay) in enumerate(pts):
        bx, by = pts[i - 1]
        if (ay > y) != (by > y) and x < ax + (bx - ax) * (y - ay) / (by - ay):
            inside = not inside
    return inside


def crosses_polygon(x1, y1, x2, y2, pts):
    # Sample only candidate segments whose bounds already intersect the shape.
    steps = max(1, math.ceil(math.hypot(x2 - x1, y2 - y1) / 2))
    for i in range(1, steps):
        x = x1 + (x2 - x1) * i / steps
        y = y1 + (y2 - y1) * i / steps
        if in_polygon(x, y, pts) and all(
            pt_to_seg_dist_and_t(x, y, *p, *pts[j - 1])[0] > 2.5 for j, p in enumerate(pts)
        ):
            return True
    return False


def quantize_angle(dx, dy):
    ang = math.degrees(math.atan2(dy, dx)) % 360.0
    return int(round(ang / 15.0)) % 24


def _hex_luminance(hex_col):
    """Return BT.709 relative luminance in [0.0, 1.0] for #rgb or #rrggbb, else None."""
    c = (hex_col or "").strip().lower()
    if not c.startswith("#"):
        return None
    h = c[1:]
    if len(h) == 3:
        h = "".join(ch * 2 for ch in h)
    if len(h) != 6 or not all(ch in "0123456789abcdef" for ch in h):
        return None
    r, g, b = int(h[0:2], 16) / 255.0, int(h[2:4], 16) / 255.0, int(h[4:6], 16) / 255.0
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def audit_svg(svg_path, min_print_pt=6.5, check_prose=True):
    tree = ET.parse(svg_path)
    root = tree.getroot()
    vb_parts = [float(v) for v in root.attrib.get("viewBox", "").split()]
    if len(vb_parts) == 4:
        vx, vy, W, H = vb_parts
    else:
        vx, vy = 0.0, 0.0
        W = float(root.attrib.get("width", 780))
        H = float(root.attrib.get("height", 400))
    mm = float(root.attrib.get("data-print-mm", "150"))

    wires = []
    rect_boxes = []
    activations = []
    rect_nodes = []
    circle_nodes = []
    texts = []
    clk_tris = []
    pills = {}
    wire_order = []
    polygons = []
    dots = []
    tap_dots = []
    markers = {}
    arrow_cap_checks = []
    fallback_arrowheads = []
    semantic_fills = set()

    for el in root.iter():
        if el.tag.split("}")[-1] == "marker":
            mid = el.attrib.get("id", "")
            if not mid:
                continue
            ref_x = float(el.attrib.get("refX", 0))
            mw = float(el.attrib.get("markerWidth", 7.0))
            vb = [float(v) for v in el.attrib.get("viewBox", "0 0 10 10").split()]
            vb_w = vb[2] if len(vb) == 4 else 10.0
            is_rev = mid.endswith("-rev")
            markers[mid] = (ref_x, mw, vb_w, is_rev)

    wire_idx = 0
    for order, el in enumerate(root):
        tag = el.tag.split("}")[-1]
        role = el.attrib.get("data-role", "")
        if tag == "rect":
            x = float(el.attrib.get("x", 0))
            y = float(el.attrib.get("y", 0))
            w = float(el.attrib.get("width", 0))
            h = float(el.attrib.get("height", 0))
            if role == "pill":
                if el.get("fill") != "none" and float(el.get("fill-opacity", 1)) >= 0.85:
                    pills[order + 1] = (x, y, x + w, y + h)
            elif role in ("box", "table_hdr", "activation"):
                if role == "activation":
                    activations.append((x, y, x + w, y + h))
                rect_boxes.append((x, y, w, h, el.get("fill")))
                rect_nodes.append((x, y, w, h, "rect", None))
                fl = (el.attrib.get("fill") or "").strip().lower()
                if role in ("box", "activation") and fl not in ("", "none", "#ffffff", "#fff", "white", "#fafafa"):
                    semantic_fills.add(fl)
        elif tag == "polygon":
            pts = [tuple(map(float, p.split(","))) for p in el.attrib.get("points", "").strip().split()]
            if not pts:
                continue
            xs = [p[0] for p in pts]
            ys = [p[1] for p in pts]
            bb = (min(xs), min(ys), max(xs) - min(xs), max(ys) - min(ys))
            if role == "clk":
                clk_tris.append(bb)
            elif role == "arrow-head":
                fallback_arrowheads.append(bb)
            elif role == "box":
                polygons.append(pts)
                rect_nodes.append((*bb, "polygon", pts))
                fl = (el.attrib.get("fill") or "").strip().lower()
                if fl not in ("", "none", "#ffffff", "#fff", "white", "#fafafa"):
                    semantic_fills.add(fl)
        elif tag == "circle":
            cx = float(el.attrib.get("cx", 0))
            cy = float(el.attrib.get("cy", 0))
            r = float(el.attrib.get("r", 0))
            if role == "dot":
                dots.append((cx, cy))
            elif role == "tap-dot":
                tap_dots.append((cx, cy))
            elif role == "node" or (role not in ("legend", "node_inner") and r >= 10):
                circle_nodes.append((cx, cy, r))
                fl = (el.attrib.get("fill") or "").strip().lower()
                if fl not in ("", "none", "#ffffff", "#fff", "white", "#fafafa"):
                    semantic_fills.add(fl)
        elif tag == "path":
            if role == "gate":
                segs = [s for sp in parse_path_subpaths(el.attrib.get("d", "")) for s in sp]
                if segs:
                    xs = [s[0] for s in segs] + [s[2] for s in segs]
                    ys = [s[1] for s in segs] + [s[3] for s in segs]
                    rect_nodes.append((min(xs), min(ys), max(xs) - min(xs), max(ys) - min(ys), "gate", None))
            elif role.startswith("wire-") and role != "wire-grid":
                subpaths = parse_path_subpaths(el.attrib.get("d", ""))
                if subpaths:
                    has_end = "marker-end" in el.attrib or "data-tip-end" in el.attrib
                    has_start = "marker-start" in el.attrib or "data-tip-start" in el.attrib
                    tip_end = tuple(map(float, el.attrib["data-tip-end"].split(","))) if "data-tip-end" in el.attrib else None
                    tip_start = tuple(map(float, el.attrib["data-tip-start"].split(","))) if "data-tip-start" in el.attrib else None
                    wire_order.append(order)
                    wires.append((wire_idx, role, subpaths, has_end, has_start, tip_end, tip_start))
                    if "marker-end" in el.attrib or "marker-start" in el.attrib:
                        arrow_cap_checks.append((
                            role,
                            el.attrib.get("stroke-linecap", "butt"),
                            float(el.attrib.get("stroke-width", 1.5)),
                            el.attrib.get("marker-end", ""),
                            el.attrib.get("marker-start", ""),
                        ))
                    wire_idx += 1
        elif tag == "text":
            bx, by, bw, bh, txt = est_text_bbox(el)
            sz = float(el.attrib.get("font-size", 12))
            texts.append((bx, by, bw, bh, txt, sz, order, el.get("fill")))

    errors = []
    warnings = []

    flat_segs = []
    arrow_tips = []
    open_ends = []
    for w_i, role, subpaths, has_end, has_start, tip_end, tip_start in wires:
        for sp_i, sp in enumerate(subpaths):
            for s_i, (x1, y1, x2, y2) in enumerate(sp):
                flat_segs.append((w_i, sp_i, s_i, role, x1, y1, x2, y2))
            if sp:
                sx, sy = sp[0][0], sp[0][1]
                ex, ey = sp[-1][2], sp[-1][3]
                is_last = sp_i == len(subpaths) - 1
                is_first = sp_i == 0
                if has_end and is_last:
                    tx, ty = tip_end if tip_end else (ex, ey)
                    arrow_tips.append((tx, ty, w_i, role))
                    if len(sp) >= 2:
                        p_seg, l_seg = sp[-2], sp[-1]
                        pl = math.hypot(p_seg[2] - p_seg[0], p_seg[3] - p_seg[1])
                        ll = math.hypot(l_seg[2] - l_seg[0], l_seg[3] - l_seg[1])
                        if pl > 1e-3 and ll > 1e-3:
                            dot_ang = ((p_seg[2] - p_seg[0]) * (l_seg[2] - l_seg[0]) +
                                       (p_seg[3] - p_seg[1]) * (l_seg[3] - l_seg[1])) / (pl * ll)
                            if dot_ang < 0.85:  # genuine bend (> ~32 deg), not smooth Bezier curve
                                lead_in = math.hypot(tx - l_seg[0], ty - l_seg[1])
                                if lead_in < 14.0:
                                    warnings.append(
                                        f"  [ARROW-CRAMPED] {role} final bend too close to arrowhead @({tx:.0f},{ty:.0f}) "
                                        f"(lead-in={lead_in:.1f}px < 14px; widen routing channel)"
                                    )
                if has_start and is_first:
                    tx, ty = tip_start if tip_start else (sx, sy)
                    arrow_tips.append((tx, ty, w_i, role))
                    if len(sp) >= 2:
                        f_seg, n_seg = sp[0], sp[1]
                        fl = math.hypot(f_seg[2] - f_seg[0], f_seg[3] - f_seg[1])
                        nl = math.hypot(n_seg[2] - n_seg[0], n_seg[3] - n_seg[1])
                        if fl > 1e-3 and nl > 1e-3:
                            dot_ang = ((f_seg[2] - f_seg[0]) * (n_seg[2] - n_seg[0]) +
                                       (f_seg[3] - f_seg[1]) * (n_seg[3] - n_seg[1])) / (fl * nl)
                            if dot_ang < 0.85:
                                lead_in = math.hypot(f_seg[2] - tx, f_seg[3] - ty)
                                if lead_in < 14.0:
                                    warnings.append(
                                        f"  [ARROW-CRAMPED] {role} start bend too close to arrowhead @({tx:.0f},{ty:.0f}) "
                                        f"(lead-in={lead_in:.1f}px < 14px; widen routing channel)"
                                    )
                open_ends.append((sx, sy, w_i, sp_i, role, has_start and is_first, has_end or has_start))
                open_ends.append((ex, ey, w_i, sp_i, role, has_end and is_last, has_end or has_start))

    for bb in fallback_arrowheads:
        errors.append(
            f"  [ARROW-CRAMPED] ultra-short stub triggered fallback arrowhead @({bb[0]:.0f},{bb[1]:.0f}); widen approach >= 14px"
        )

    # 0. Arrowhead sharpness check (prevent blunt/protruding shafts)
    for role, cap, sw, me, ms in arrow_cap_checks:
        if cap in ("square", "round"):
            errors.append(f"  [ARROW-CAP] {role} uses stroke-linecap='{cap}' with arrow marker (use 'butt')")
        for m_attr in (me, ms):
            m_hit = re.search(r"url\(#([^)]+)\)", m_attr)
            if not m_hit or m_hit.group(1) not in markers:
                continue
            ref_x, mw, vb_w, is_rev = markers[m_hit.group(1)]
            dist_from_tip = ref_x if is_rev else (vb_w - ref_x)
            # Assume standard ~70% base-height triangle; thickness at refX must exceed stroke-width
            tri_h_at_ref = 0.70 * mw * max(0.0, dist_from_tip / vb_w)
            if tri_h_at_ref < sw + 0.2:
                errors.append(
                    f"  [ARROW-CAP] {role} marker '#{m_hit.group(1)}' refX={ref_x} too close to tip "
                    f"(head height {tri_h_at_ref:.2f}px < sw {sw:.2f}px)"
                )

    # 1. Text vs Text overlap
    for i in range(len(texts)):
        for j in range(i + 1, len(texts)):
            if not texts[i][4].strip() or not texts[j][4].strip():
                continue
            if rect_overlap(texts[i][:4], texts[j][:4], pad=1.8):
                errors.append(f"  [TXT-TXT] '{texts[i][4]}' <-> '{texts[j][4]}'")

    # 2. Wire or arrowhead crossing Text (skip if covered by white pill)
    for w_i, role, subpaths, _, _, tip_end, tip_start in wires:
        segs = [s for sp in subpaths for s in sp]
        if tip_end and subpaths and subpaths[-1]:
            ex, ey = subpaths[-1][-1][2], subpaths[-1][-1][3]
            segs.append((ex, ey, tip_end[0], tip_end[1]))
        if tip_start and subpaths and subpaths[0]:
            sx, sy = subpaths[0][0][0], subpaths[0][0][1]
            segs.append((tip_start[0], tip_start[1], sx, sy))
        for bx, by, bw, bh, txt, _, order, _ in texts:
            if not txt.strip():
                continue
            if order in pills and wire_order[w_i] < order - 1:
                left, top, right, bottom = pills[order]
                if left <= bx and top <= by and right >= bx + bw and bottom >= by + bh:
                    continue
            for s in segs:
                if seg_intersects_rect(s[0], s[1], s[2], s[3], bx + 1.5, by + 2.0, max(1, bw - 3), max(1, bh - 3.5)):
                    errors.append(f"  [WIRE-TXT] {role} hits '{txt}' @({bx:.0f},{by:.0f})")
                    break

    # 3. Wire cutting through ANY box / table_hdr / polygon / gate / circle interior, or hugging box border
    for w_i, sp_i, s_i, role, x1, y1, x2, y2 in flat_segs:
        is_h = abs(y1 - y2) < 1e-3
        is_v = abs(x1 - x2) < 1e-3
        for rx, ry, rw, rh, nk, pts in rect_nodes:
            pad = 2.5 if pts else 3.5
            if rw <= 2 * pad or rh <= 2 * pad:
                continue
            clen = clip_seg_rect(x1, y1, x2, y2, rx + pad, ry + pad, rw - 2 * pad, rh - 2 * pad)
            if clen > 4.0:
                if pts and not crosses_polygon(x1, y1, x2, y2, pts):
                    continue
                errors.append(
                    f"  [WIRE-NODE] {role} ({x1:.0f},{y1:.0f})->({x2:.0f},{y2:.0f}) cuts {nk} ({rx:.0f},{ry:.0f},{rw:.0f}x{rh:.0f})"
                )
            elif nk == "rect":
                if is_h and (abs(y1 - ry) < 2.0 or abs(y1 - (ry + rh)) < 2.0):
                    ov = min(max(x1, x2), rx + rw) - max(min(x1, x2), rx)
                    if ov > 8.0:
                        errors.append(
                            f"  [WIRE-EDGE] {role} y={y1:.0f} merges with box edge ({rx:.0f},{ry:.0f},{rw:.0f}x{rh:.0f}, ov={ov:.0f}px)"
                        )
                elif is_v and (abs(x1 - rx) < 2.0 or abs(x1 - (rx + rw)) < 2.0):
                    ov = min(max(y1, y2), ry + rh) - max(min(y1, y2), ry)
                    if ov > 8.0:
                        errors.append(
                            f"  [WIRE-EDGE] {role} x={x1:.0f} merges with box edge ({rx:.0f},{ry:.0f},{rw:.0f}x{rh:.0f}, ov={ov:.0f}px)"
                        )
        for cx, cy, r in circle_nodes:
            dist, _ = pt_to_seg_dist_and_t(cx, cy, x1, y1, x2, y2)
            if dist < max(1.0, r - 2.5):
                errors.append(
                    f"  [WIRE-NODE] {role} ({x1:.0f},{y1:.0f})->({x2:.0f},{y2:.0f}) cuts circle @({cx:.0f},{cy:.0f}, r={r:.0f})"
                )

    # 4. Collinear overlapping wire segments (H, V, and diagonal) + wire obscuring another arrowhead
    n_fs = len(flat_segs)
    for i in range(n_fs):
        w1, sp1, _, r1, ax1, ay1, ax2, ay2 = flat_segs[i]
        adx, ady = ax2 - ax1, ay2 - ay1
        alen = math.hypot(adx, ady)
        if alen < 1e-3:
            continue
        aux, auy = adx / alen, ady / alen
        for j in range(i + 1, n_fs):
            w2, sp2, _, r2, bx1, by1, bx2, by2 = flat_segs[j]
            if w1 == w2 and sp1 == sp2:
                continue
            bdx, bdy = bx2 - bx1, by2 - by1
            blen = math.hypot(bdx, bdy)
            if blen < 1e-3:
                continue
            bux, buy = bdx / blen, bdy / blen
            # Parallel test (|cross| < sin(2.5 deg) ~= 0.044)
            if abs(aux * buy - auy * bux) > 0.044:
                continue
            perp = abs((bx1 - ax1) * (-auy) + (by1 - ay1) * aux)
            if perp >= 2.4:
                continue
            pb1 = (bx1 - ax1) * aux + (by1 - ay1) * auy
            pb2 = (bx2 - ax1) * aux + (by2 - ay1) * auy
            ov = min(alen, max(pb1, pb2)) - max(0.0, min(pb1, pb2))
            if ov > 2.0:
                errors.append(
                    f"  [WIRE-OVERLAP] {r1} ({ax1:.0f},{ay1:.0f})->({ax2:.0f},{ay2:.0f}) <-> "
                    f"{r2} ({bx1:.0f},{by1:.0f})->({bx2:.0f},{by2:.0f}) (ov={ov:.0f}px)"
                )

    for tx, ty, tw_i, trole in arrow_tips:
        # A retracted shaft can stop outside the bar while its arrow tip still enters it.
        if any(left + 0.5 < tx < right - 0.5 and top + 0.5 < ty < bottom - 0.5
               for left, top, right, bottom in activations):
            errors.append(f"  [WIRE-NODE] {trole} tip inside activation bar @({tx:g},{ty:g})")
        for w_i, sp_i, s_i, role, x1, y1, x2, y2 in flat_segs:
            if w_i == tw_i:
                continue
            dist, _ = pt_to_seg_dist_and_t(tx, ty, x1, y1, x2, y2)
            if dist <= 3.5:
                errors.append(f"  [WIRE-ARROW] {role} passes through arrowhead of {trole} @({tx:.0f},{ty:.0f})")
                break

    # 5. Misplaced junction dots
    for cx, cy in dots:
        rays = set()
        for w_i, sp_i, s_i, role, x1, y1, x2, y2 in flat_segs:
            dist, _ = pt_to_seg_dist_and_t(cx, cy, x1, y1, x2, y2)
            if dist <= 2.4:
                if math.hypot(x2 - x1, y2 - y1) < 1e-3:
                    continue
                if math.hypot(cx - x1, cy - y1) <= 2.4:
                    rays.add(quantize_angle(x2 - x1, y2 - y1))
                elif math.hypot(cx - x2, cy - y2) <= 2.4:
                    rays.add(quantize_angle(x1 - x2, y1 - y2))
                else:
                    rays.add(quantize_angle(x2 - x1, y2 - y1))
                    rays.add(quantize_angle(x1 - x2, y1 - y2))
        if len(rays) < 3:
            errors.append(f"  [DOT-BAD] dot @({cx:.0f},{cy:.0f}) has only {len(rays)} outgoing wire rays")
        for ax, ay, _, ar in arrow_tips:
            if math.hypot(cx - ax, cy - ay) <= 4.5:
                errors.append(f"  [DOT-BAD] dot @({cx:.0f},{cy:.0f}) overlaps arrowhead of {ar}")
        for rx, ry, rw, rh, nk, pts in rect_nodes:
            if pts and not in_polygon(cx, cy, pts):
                continue
            if rx - 2 <= cx <= rx + rw + 2 and ry - 2 <= cy <= ry + rh + 2:
                errors.append(f"  [DOT-BAD] dot @({cx:.0f},{cy:.0f}) sits on/in a node")

    # 6. T-junctions missing a dot + dangling stubs
    all_dots = dots + tap_dots

    def has_dot_near(px, py, tol=4.5):
        return any(math.hypot(px - dx, py - dy) <= tol for dx, dy in all_dots)

    def near_any_node(px, py, tol=7.0):
        for rx, ry, rw, rh, nk, pts in rect_nodes:
            if rx - tol <= px <= rx + rw + tol and ry - tol <= py <= ry + rh + tol:
                if not pts or in_polygon(px, py, pts) or any(
                    pt_to_seg_dist_and_t(px, py, *p, *pts[j - 1])[0] <= tol for j, p in enumerate(pts)
                ):
                    return True
        for cx, cy, r in circle_nodes:
            if math.hypot(px - cx, py - cy) <= r + tol:
                return True
        return False

    reported_t = set()
    for px, py, w_i, sp_i, role, has_arr, wire_has_any_arr in open_ends:
        touches_other = False
        for w2, sp2, s2, r2, x1, y1, x2, y2 in flat_segs:
            if w2 == w_i and sp2 == sp_i:
                continue
            dist, _ = pt_to_seg_dist_and_t(px, py, x1, y1, x2, y2)
            if dist <= 2.2:
                touches_other = True
                d_s = math.hypot(px - x1, py - y1)
                d_e = math.hypot(px - x2, py - y2)
                if (not has_arr) and (not has_dot_near(px, py)) and (not near_any_node(px, py, tol=4.0)):
                    if d_s > 2.5 and d_e > 2.5:
                        key = (round(px), round(py))
                        if key not in reported_t:
                            reported_t.add(key)
                            errors.append(f"  [T-NO-DOT] {role} @({px:.0f},{py:.0f}) T-joins {r2} without dot")
        if (not wire_has_any_arr) and (not touches_other) and (not near_any_node(px, py, tol=7.0)) and (not has_dot_near(px, py, tol=3.0)):
            errors.append(f"  [WIRE-STUB] dangling trunk {role} endpoint @({px:.0f},{py:.0f})")

    # 7. Clock-triangle collisions
    for _, _, _, role, x1, y1, x2, y2 in flat_segs:
        if role == "wire-ctrl":
            continue
        for tx, ty, tw, th in clk_tris:
            if seg_intersects_rect(x1, y1, x2, y2, tx - 1, ty - 1, tw + 2, th + 2):
                errors.append(f"  [CLK-HIT] {role} hits clk triangle @({tx+tw/2:.0f},{ty+th:.0f})")
    for bx, by, bw, bh, txt, _, _, _ in texts:
        for tri in clk_tris:
            if rect_overlap((bx, by, bw, bh), tri, pad=0.5):
                errors.append(f"  [CLK-HIT] '{txt}' hits clk triangle")

    # 8. Canvas bounds, box overflow, print-size floor, grayscale contrast, and anti-prose check
    for fl in sorted(semantic_fills):
        lum = _hex_luminance(fl)
        if lum is not None and (1.0 - lum) < 0.055:
            warnings.append(
                f"  [LOW-CONTRAST] fill='{fl}' has luminance {lum * 100:.1f}% (may vanish in B&W print; darken <= 94%)"
            )

    min_pt_seen = 999.0
    col_pt = mm * 72.0 / 25.4
    for bx, by, bw, bh, txt, sz, order, color in texts:
        s = txt.strip()
        if not s:
            continue
        if bx < vx + 1.5 or bx + bw > vx + W - 1.5 or by < vy + 1.5 or by + bh > vy + H - 1.5:
            errors.append(f"  [OUT-CANVAS] '{s}' ({bx:.0f},{by:.0f},{bw:.0f}x{bh:.0f})")
        tcx, tcy = bx + bw / 2.0, by + bh / 2.0
        cand = [b for b in rect_boxes if b[0] <= tcx <= b[0] + b[2] and b[1] <= tcy <= b[1] + b[3]]
        if cand:
            b = min(cand, key=lambda r: r[2] * r[3])
            if bx < b[0] - 2.5 or bx + bw > b[0] + b[2] + 2.5 or by < b[1] - 2.5 or by + bh > b[1] + b[3] + 2.5:
                errors.append(f"  [TXT-OVERFLOW] '{s}' overflows box ({b[0]:.0f},{b[1]:.0f},{b[2]:.0f}x{b[3]:.0f})")
            ink, bg = _hex_luminance(color), _hex_luminance(b[4])
            if order not in pills and ink is not None and bg is not None and abs(ink - bg) < 0.20:
                warnings.append(f"  [LOW-CONTRAST] '{s}' has similar text and box colors ({color}, {b[4]})")
        dx, dy = max(0, bw / 2 - 2), max(0, bh / 2 - 2)
        corners = [(tcx + x, tcy + y) for x in (-dx, dx) for y in (-dy, dy)]
        for cx, cy, r in circle_nodes:
            if math.hypot(tcx - cx, tcy - cy) < r and any(
                math.hypot(x - cx, y - cy) > r + 1 for x, y in corners
            ):
                errors.append(f"  [TXT-OVERFLOW] '{s}' overflows circle @({cx:g},{cy:g})")
        for pts in polygons:
            if in_polygon(tcx, tcy, pts) and not all(in_polygon(x, y, pts) for x, y in corners):
                errors.append(f"  [TXT-OVERFLOW] '{s}' overflows polygon")
        pt = sz * col_pt / W
        if pt < min_pt_seen:
            min_pt_seen = pt
        if pt < min_print_pt:
            errors.append(f"  [PRINT-FONT] {sz}px @ W={W:.0f} ({mm:.0f}mm) => {pt:.2f}pt < {min_print_pt}pt in '{s}'")
        if check_prose:
            cjk = sum(1 for ch in s if ord(ch) > 127)
            if PROSE_PREFIX_RE.search(s) or cjk > 24 or len(s) > 64:
                warnings.append(f"  [PROSE-WARN] verbose text (prefer report body): '{s}'")

    return errors, warnings, min_pt_seen, mm


def audit_many(paths, min_print_pt=6.5, strict=False):
    total_err = 0
    for p in paths:
        errs, warns, min_pt, mm = audit_svg(p, min_print_pt=min_print_pt)
        n_fail = len(errs) + (len(warns) if strict else 0)
        total_err += n_fail
        tag = "PASS" if n_fail == 0 else f"FAIL ({n_fail})"
        minimum = f"{min_pt:.2f} pt" if min_pt != 999.0 else "n/a"
        print(f"[{tag}] {Path(p).name}  (min@{mm:.0f}mm = {minimum}, errs={len(errs)}, warns={len(warns)})")
        for line in errs[:25]:
            print(line)
        for line in warns[:10]:
            print(line)
    return total_err


def main():
    ap = argparse.ArgumentParser(description="Audit textbook SVG diagrams for geometric & print-size quality.")
    ap.add_argument("files", nargs="+", help="One or more .svg file paths")
    ap.add_argument("--min-pt", type=float, default=6.5, help="Minimum printed font size in pt (default: 6.5)")
    ap.add_argument("--strict", action="store_true", help="Treat advisory warnings as errors")
    args = ap.parse_args()
    total = audit_many([Path(f) for f in args.files], min_print_pt=args.min_pt, strict=args.strict)
    sys.exit(0 if total == 0 else 1)


if __name__ == "__main__":
    main()
