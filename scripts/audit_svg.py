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
  8. [T-NO-DOT]      Missing dot at a wire junction with three or more branches
  9. [WIRE-STUB]     Dangling non-arrow trunk wire endpoint floating in empty space
 10. [CLK-HIT]       Non-control wire or text colliding with a clock triangle
 11. [OUT-CANVAS]    Visible geometry extending outside the SVG viewBox
 12. [TXT-OVERFLOW]  Text overflowing a box, header, circle or polygon
 13. [PRINT-FONT]    Label size at `data-print-mm` below the configured minimum (default 6.0 pt)
 14. [ARROW-CAP]     Arrowed wire uses protruding square/round linecap or refX too close to tip
 15. [ARROW-CRAMPED] Fallback arrowhead (error) or lead-in below 14 px (warning)
 16. [LOW-CONTRAST]  Low contrast between text and its visible background
 17. [PROSE-WARN]    Advisory warning for verbose prose sentences or footnote prefixes inside diagrams
 18. [INVALID-PATH]  Malformed path data, skipped without stopping the rest of the audit
 19. [TXT-NODE]      Part of an outside label crosses a node or covers an activation
 20. [PILL-NODE]     A label mask obscures an earlier node outline or activation
 21. [PILL-ARROW]    A label mask obscures an earlier arrowhead
 22. [TXT-EDGE]      Tight clearance between text and a rectangular border
 23. [WIRE-GAP]      Parallel wire very close to a rectangular border
 24. [ARROW-OVERLAP] Arrowhead triangles obscure one another
 25. [PILL-WIRE]     An opaque mask covers part of a signal wire (warning)
 26. [ARROW-GAP]     An arrow may stop short of a nearby node (note)
 27. [TAP-SOURCE]    A tap lacks a nearby node or second wire (note)
 28. [UNTAGGED]      Wire crosses an unclassified shape (note)
 29. [NODE-NODE]     Node contours partially overlap (warning)

Usage:
  python audit_svg.py path/to/fig.svg [more.svg ...] [--min-pt 6.0] [--strict]
"""

import argparse
import math
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

PROSE_PREFIX_RE = re.compile(r"^(注|说明|提示|备注|Note)\s*[:：]", re.I)


if __package__:
    from .svg_cli import configure_output
    from .svg_units import (DEFAULT_MIN_PT, TEXT_CONTRAST_HINT, apply, contrast_ratio, inverse,
                            length, numbers, opacity, paint_rgb, visible_elements)
    from .svg_path import parse_path_subpaths
else:
    from svg_cli import configure_output
    from svg_units import (DEFAULT_MIN_PT, TEXT_CONTRAST_HINT, apply, contrast_ratio, inverse,
                            length, numbers, opacity, paint_rgb, visible_elements)
    from svg_path import parse_path_subpaths


def bounds(points):
    xs, ys = zip(*points)
    return min(xs), min(ys), max(xs)-min(xs), max(ys)-min(ys)


def corners_of(m, x, y, w, h):
    return [apply(m, u, v) for u, v in ((x,y), (x+w,y), (x+w,y+h), (x,y+h))]


def rounded_corners(m, x, y, w, h, rx, ry):
    """Approximate each quarter ellipse with enough points for the node tolerance."""
    count = max(4, math.ceil(math.sqrt(max(rx, ry))))
    points = []
    for i, (cx, cy) in enumerate(((x+w-rx, y+h-ry), (x+rx, y+h-ry),
                                  (x+rx, y+ry), (x+w-rx, y+ry))):
        for j in range(count+1):
            angle = (i+j/count)*math.pi/2
            points.append(apply(m, cx+rx*math.cos(angle), cy+ry*math.sin(angle)))
    return points


def overlaps(a, b, pad):
    """Separating axes of two transformed text rectangles or arrowhead triangles."""
    for pts in (a, b):
        for i, (x, y) in enumerate(pts):
            u, v = pts[i-1]
            dx, dy = x-u, y-v
            if dx == dy == 0:
                continue
            pa, pb = ([dx*j-dy*i for i,j in shape] for shape in (a,b))
            if min(max(pa), max(pb)) - max(min(pa), min(pb)) <= pad*math.hypot(dx,dy):
                return False
    return True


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
    w = float(el.get("data-advance", w))
    x0 = x - w / 2.0 if align == "middle" else (x - w if align == "end" else x)
    scripts = el.get("data-scripts", "")
    up = .18 if "sup" in scripts else 0
    down = .14 if "sub" in scripts else 0
    return x0, y - sz*(.84+up), w, sz*(1.04+up+down), txt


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


def crosses_polygon(x1, y1, x2, y2, pts, inset=2.5):
    # Sample only candidate segments whose bounds already intersect the shape.
    steps = max(2, math.ceil(math.hypot(x2 - x1, y2 - y1) / 2))
    for i in range(1, steps):
        x = x1 + (x2 - x1) * i / steps
        y = y1 + (y2 - y1) * i / steps
        if in_polygon(x, y, pts) and all(
            pt_to_seg_dist_and_t(x, y, *p, *pts[j - 1])[0] > inset for j, p in enumerate(pts)
        ):
            return True
    return False


def partial_node_overlaps(contours):
    """Look for mutual boundary intrusion, allowing nesting and shared edges."""
    def enters(a, b):
        return any(crosses_polygon(*p, *a[j-1], b, inset=1) for j, p in enumerate(a))

    seen = []
    for _, role, pts in contours:
        # Activation intervals may nest or overlap. Panels are not nodes.
        if role == "activation" or len(pts) < 3:
            continue
        box = bounds(pts)
        for other, old in seen:
            if rect_overlap(box, old, pad=1) and enters(pts, other) and enters(other, pts):
                yield (f"  [NODE-NODE] Check overlap of {role} @({box[0]:g},{box[1]:g}) "
                       f"and node @({old[0]:g},{old[1]:g})")
        seen.append((pts, box))


def _hits_outline(region, contour, inset):
    """Clip each contour edge against an inset convex label or mask, in either winding."""
    # Inward unit normals give signed distances in viewBox units even after transforms.
    cx, cy = (sum(axis)/len(region) for axis in zip(*region))
    planes = []
    for i, (x, y) in enumerate(region):
        u, v = region[i-1]
        length = math.hypot(u-x, v-y)
        if length < 1e-8:
            continue
        nx, ny = (v-y)/length, (x-u)/length
        if (cx-x)*nx + (cy-y)*ny < 0:
            nx, ny = -nx, -ny
        planes.append((nx, ny, x*nx + y*ny + inset))
    if len(planes) < 3:
        return False
    for j, (x, y) in enumerate(contour):
        u, v = contour[j-1]
        lo, hi = 0., 1.
        for nx, ny, limit in planes:
            a, b = x*nx + y*ny - limit, u*nx + v*ny - limit
            if max(a, b) < 0:
                break
            if a < 0:
                lo = max(lo, a/(a-b))
            if b < 0:
                hi = min(hi, a/(a-b))
            if lo > hi:
                break
        else:
            return True
    return False


def occlusion_errors(labels, nodes, masks, heads):
    """Shared by the estimated static and shaped browser passes, in viewBox units."""
    errors = []
    # A curved wire stores its tip on the path and paints a separate triangle.
    vertices = {tuple(p) for _, _, pts in heads if len(pts) == 3 for p in pts}
    targets = [(order, role, pts, bounds(pts)) for order, role, pts in nodes + heads
               if pts and not (role == "arrow" and len(pts) == 1 and tuple(pts[0]) in vertices)]
    triangles = [(pts, box) for _, role, pts, box in targets if role == "arrow" and len(pts) == 3]
    for i, (a, box) in enumerate(triangles):
        for b, other in triangles[:i]:
            if rect_overlap(box, other) and overlaps(a, b, .25):
                errors.append(f"  [ARROW-OVERLAP] arrowheads near ({box[0]:.1f},{box[1]:.1f})")
    for is_mask, items in ((False, labels), (True, masks)):
        for order, name, region in items:
            bb = bounds(region)
            cx, cy = bb[0]+bb[2]/2, bb[1]+bb[3]/2
            for index, role, contour, box in targets:
                arrow = role == "arrow"
                if (is_mask and index >= order) or (arrow and not is_mask):
                    continue
                if not rect_overlap(bb, box):
                    continue
                inside = in_polygon(cx, cy, contour)
                if not is_mask and inside and role != "activation":
                    continue  # Interior labels have a separate overflow check.
                # A mask wholly within an ordinary node leaves its outline intact.
                if not (inside and (arrow or role == "activation")) and not _hits_outline(
                        region, contour, .1 if is_mask else 1.5):
                    continue
                code = "TXT-NODE"
                if is_mask:
                    code = "PILL-ARROW" if arrow else "PILL-NODE"
                errors.append(f"  [{code}] {name} @({cx:.1f},{cy:.1f}) overlaps {role} "
                              f"@({box[0]:.1f},{box[1]:.1f})")
    return errors


def quantize_angle(dx, dy):
    ang = math.degrees(math.atan2(dy, dx)) % 360.0
    return int(round(ang / 15.0)) % 24


def prose_notes(labels, boxes, area):
    """Suggest an editorial review. Exclude small fields, code and math from density."""
    candidates = []
    notes = []
    for x, y, w, h, text, size, order, color in labels:
        text = text.strip()
        cjk = len(re.findall(r"[\u3400-\u9fff]", text))
        words = len(re.findall(r"[A-Za-z]{2,}", text))
        if PROSE_PREFIX_RE.search(text) or cjk > 24 or words >= 12:
            notes.append(f"  [PROSE-WARN] Consider shortening '{text[:70]}'")
        if cjk < 6 and words < 4:
            continue
        cx, cy = x+w/2, y+h/2
        box = min((b for b in boxes if b[0] <= cx <= b[0]+b[2] and b[1] <= cy <= b[1]+b[3]),
                  key=lambda b: b[2]*b[3], default=None)
        if not box or box[3] >= 3*h:
            candidates.append((x, y, w, h, text, box))
    if sum(w*h for _, _, w, h, _, _ in candidates) > .28*area:
        notes.append("  [TEXT-DENSITY] Dense prose-like labels. Review at placement size.")
    runs = []
    for x, y, w, h, text, box in sorted(candidates, key=lambda r: r[1]):
        for run in runs:
            u, v, width, height, _, prev_box = run[-1]
            if (box == prev_box and .7*height < y-v < 2.15*height
                    and min(abs(x-u), abs(x+w/2-u-width/2)) < .8*h):
                break
        else:
            run = []
            runs.append(run)
        run.append((x, y, w, h, text, box))
        if len(run) == 3:
            notes.append(f"  [TEXT-PARAGRAPH] Review consecutive lines starting with '{run[0][4][:50]}'")
    return notes


def _blend(top, bottom, alpha):
    return tuple(a * alpha + b * (1 - alpha) for a, b in zip(top, bottom))


def _background_at(backgrounds, order, x, y):
    """Composite translucent fills over the first opaque shape behind the label."""
    overlays = []
    for index, points, rgb, alpha in reversed(backgrounds):
        if index >= order or not in_polygon(x, y, points):
            continue
        if rgb is None:
            return None  # Pattern or unsupported paint obscures what is below.
        if alpha >= 1:
            break
        overlays.append((rgb, alpha))
    else:
        # A mostly opaque label mask is a useful estimate even without a canvas.
        if not overlays or overlays[-1][1] < .85:
            return None
        rgb, _ = overlays.pop()
    for overlay, alpha in reversed(overlays):
        rgb = _blend(overlay, rgb, alpha)
    return rgb


def audit_svg(svg_path, min_print_pt=DEFAULT_MIN_PT, check_prose=True):
    tree = ET.parse(svg_path)
    root = tree.getroot()
    errors, warnings = [], []
    vb_parts = numbers(root.get("viewBox", ""))
    if len(vb_parts) == 4:
        vx, vy, W, H = vb_parts
    else:
        vx, vy = 0.0, 0.0
        W = length(root.get("width", 780))
        H = length(root.get("height", 400))
    if W <= 0 or H <= 0:
        raise ValueError("SVG canvas must have positive dimensions")
    mm = float(root.attrib.get("data-print-mm", "150"))

    wires = []
    rect_boxes = []
    backgrounds = []
    untagged = []
    rect_nodes = []
    circle_nodes = []
    texts = []
    clk_tris = []
    pills = {}
    contours, masks, heads = [], [], []
    triangles_by_tip = {}
    wire_order = []
    polygons = []
    dots = []
    tap_dots = []
    markers = {}
    arrow_cap_checks = []
    fallback_arrowheads = []

    for el in root.iter():
        if el.tag.split("}")[-1] == "marker":
            mid = el.attrib.get("id", "")
            if not mid:
                continue
            try:
                ref_x = length(el.get("refX", 0))
                mw = length(el.get("markerWidth", 7.0))
                vb = numbers(el.get("viewBox", "0 0 10 10"))
            except ValueError:
                warnings.append(f"  [SVG-LIMIT] Cannot measure marker {mid!r}")
                continue
            vb_w = vb[2] if len(vb) == 4 else 10.0
            if vb_w <= 0:
                raise ValueError(f"Invalid marker viewBox for {mid!r}")
            is_rev = mid.endswith("-rev")
            markers[mid] = (ref_x, mw, vb_w, is_rev)

    def check_canvas(label, bb):
        x, y, w, h = bb
        if x < vx-.1 or y < vy-.1 or x+w > vx+W+.1 or y+h > vy+H+.1:
            errors.append(f"  [OUT-CANVAS] {label} ({x:g},{y:g},{w:g}x{h:g})")

    wire_idx = 0
    text_frames = {}
    text_quads = {}
    prose_candidates = []
    for order, (el, m) in enumerate(visible_elements(root, warnings)):
        tag = el.tag.split("}")[-1]
        role = el.attrib.get("data-role", "")
        label = role or tag
        fill = el.get("fill", "black").strip().lower()
        alpha = opacity(el.get("fill-opacity", "1")) * opacity(el.get("opacity", "1"))
        if tag in ("line", "polyline"):
            if tag == "line":
                coords = [float(el.get(k, 0)) for k in ("x1","y1","x2","y2")]
            else:
                coords = numbers(el.get("points", ""))
            el.set("d", "M" + " ".join(map(str, coords)))
            tag = "path"
        if tag == "rect":
            x = float(el.attrib.get("x", 0))
            y = float(el.attrib.get("y", 0))
            w = float(el.attrib.get("width", 0))
            h = float(el.attrib.get("height", 0))
            rx = min(float(el.get("rx", el.get("ry", 0))), w/2)
            ry = min(float(el.get("ry", el.get("rx", 0))), h/2)
            rounded = rx > 0 and ry > 0
            pts = rounded_corners(m, x, y, w, h, rx, ry) if rounded else corners_of(m, x, y, w, h)
            x, y, w, h = bounds(pts)
            if role != "canvas-bg":
                check_canvas(label, (x, y, w, h))
            if role == "pill":
                if re.fullmatch(r"#[a-f0-9]{4}(?:[a-f0-9]{4})?", fill):
                    alpha *= int(fill[-2:] if len(fill) == 9 else fill[-1]*2, 16)/255
                elif fill.startswith("rgba(") and fill.endswith(")"):
                    alpha *= opacity(re.split(r"[,/]", fill[:-1])[-1])
                if fill not in ("none", "transparent") and alpha >= .85:
                    masks.append((order, "pill", pts))
                    pills[order + 1] = pts
            elif role in ("box", "table_hdr", "activation"):
                contours.append((order, role, pts))
                if rounded or abs(m[1]) > 1e-9 or abs(m[2]) > 1e-9:
                    polygons.append(pts)
                    rect_nodes.append((x, y, w, h, "polygon", pts))
                else:
                    rect_boxes.append((x, y, w, h, el.get("fill")))
                    rect_nodes.append((x, y, w, h, "activation" if role == "activation" else "rect", None))
        elif tag == "polygon":
            coords = numbers(el.get("points", ""))
            pts = [apply(m, x, y) for x, y in zip(coords[::2], coords[1::2])]
            if not pts:
                continue
            bb = bounds(pts)
            check_canvas(label, bb)
            if role == "clk":
                clk_tris.append(bb)
            elif role in ("arrow-head", "curve-tip"):
                heads.append((order, "arrow", pts))
                if len(pts) == 3:
                    triangles_by_tip[pts[1]] = pts
                if role == "arrow-head":
                    fallback_arrowheads.append(bb)
            elif role == "box":
                contours.append((order, role, pts))
                polygons.append(pts)
                rect_nodes.append((*bb, "polygon", pts))
        elif tag in ("circle", "ellipse"):
            cx = float(el.attrib.get("cx", 0))
            cy = float(el.attrib.get("cy", 0))
            r = float(el.attrib.get("r", 0))
            center = apply(m, cx, cy)
            rx, ry = math.hypot(m[0], m[2]), math.hypot(m[1], m[3])
            rw, rh = float(el.get("rx", r)), float(el.get("ry", r))
            dx, dy = math.hypot(m[0]*rw, m[2]*rh), math.hypot(m[1]*rw, m[3]*rh)
            check_canvas(label, (center[0]-dx, center[1]-dy, 2*dx, 2*dy))
            is_node = role == "node" or (tag == "circle" and role not in ("legend", "node_inner") and r * rx >= 10)
            has_fill = role in ("", "node", "node_inner") and fill not in ("none", "transparent") and alpha
            if is_node or has_fill:
                pts = [apply(m, cx+rw*math.cos(i*math.pi/32), cy+rh*math.sin(i*math.pi/32))
                       for i in range(64)]
                if has_fill:
                    backgrounds.append((order, pts, paint_rgb(fill), alpha))
            if tag == "ellipse" and role != "node":
                continue
            if role == "node" and (tag == "ellipse" or abs(rx-ry) > 1e-6 or abs(m[0]*m[1]+m[2]*m[3]) > 1e-6):
                contours.append((order, role, pts))
                polygons.append(pts)
                rect_nodes.append((*bounds(pts), "polygon", pts))
                continue
            cx, cy = center
            r *= rx
            if role == "dot":
                dots.append((cx, cy))
            elif role == "tap-dot":
                tap_dots.append((cx, cy))
            elif is_node:
                circle_nodes.append((cx, cy, r))
                contours.append((order, "node", pts))
        elif tag == "path":
            if el.get("data-marker-points"):
                coords = numbers(el.get("data-marker-points"))
                points = [apply(m, x, y) for x, y in zip(coords[::2], coords[1::2])]
                if points:
                    check_canvas(f"{label} arrowhead", bounds(points))
                for i in range(0, len(points)-2, 3):
                    heads.append((order, "arrow", points[i:i+3]))
                    triangles_by_tip[points[i]] = points[i:i+3]
            try:
                paths = parse_path_subpaths(el.get("d", ""))
            except ValueError as exc:
                location = f"#{el.get('id')}" if el.get("id") else f"element {order+1}"
                errors.append(f"  [INVALID-PATH] {location} ({label}): {exc}")
                continue
            subpaths = [[(*apply(m,x,y), *apply(m,u,v)) for x,y,u,v in path] for path in paths]
            if subpaths:
                check_canvas(label, bounds([p for path in subpaths for seg in path for p in (seg[:2], seg[2:])]))
            if role == "gate":
                for path in subpaths:
                    pts = [seg[:2] for seg in path]
                    contours.append((order, role, pts))
                    rect_nodes.append((*bounds(pts), "gate", pts))
            elif subpaths and role.startswith("wire-") and role != "wire-grid":
                has_end = "marker-end" in el.attrib or "data-tip-end" in el.attrib
                has_start = "marker-start" in el.attrib or "data-tip-start" in el.attrib
                tip_end = apply(m, *numbers(el.get("data-tip-end"))) if "data-tip-end" in el.attrib else None
                tip_start = apply(m, *numbers(el.get("data-tip-start"))) if "data-tip-start" in el.attrib else None
                if not el.get("data-marker-points"):
                    for tip in (tip_start, tip_end):
                        if tip:
                            heads.append((order, "arrow", [tip]))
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
        elif tag == "text" or role == "formula":
            if role == "formula":
                bx, by, bw, bh = numbers(el.get("data-bbox", ""))
                txt = el.get("data-latex", "formula")
                sz = float(el.get("data-size", 12))
            else:
                bx, by, bw, bh, txt = est_text_bbox(el)
                sz = float(el.attrib.get("font-size", 12))
            text_frames[order] = (inverse(m), (bx+1.5, by+2, max(1,bw-3), max(1,bh-3.5)))
            text_quads[order] = corners_of(m, bx, by, bw, bh)
            bx, by, bw, bh = bounds(text_quads[order])
            sz *= math.hypot(m[2], m[3])
            # Per-span inks need individual glyph positions, unavailable here.
            ink = paint_rgb(fill) if tag == "text" and not len(el) and alpha else None
            texts.append((bx, by, bw, bh, txt, sz, order, (ink, alpha)))
            if check_prose and role != "formula" and not {"math", "mono"}.intersection(el.get("class", "").split()):
                prose_candidates.append(texts[-1])

        if tag in ("rect", "polygon") and not role and el.get("stroke") not in (None, "none"):
            untagged.append((bounds(pts), pts))

        # Keep paint order separate from the rectangular overflow and spacing checks.
        if (tag in ("rect", "polygon") and role in ("", "box", "table_hdr", "activation", "pill",
                                                     "canvas-bg", "group", "shade")
                and fill not in ("none", "transparent") and alpha):
            backgrounds.append((order, pts, paint_rgb(fill), alpha))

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
                    arrow_tips.append((tx, ty, w_i, role, sp[-1][:2]))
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
                    arrow_tips.append((tx, ty, w_i, role, sp[0][2:]))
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

    labels = [(i, repr(t), text_quads[i]) for _, _, _, _, t, _, i, _ in texts if t.strip()]
    errors.extend(occlusion_errors(labels, contours, masks, heads))
    warnings.extend(partial_node_overlaps(contours))

    # 1. Text vs Text overlap
    for i in range(len(texts)):
        for j in range(i + 1, len(texts)):
            if not texts[i][4].strip() or not texts[j][4].strip():
                continue
            if (rect_overlap(texts[i][:4], texts[j][:4], pad=1.8)
                    and overlaps(text_quads[texts[i][6]], text_quads[texts[j][6]], 1.8)):
                errors.append(f"  [TXT-TXT] '{texts[i][4]}' <-> '{texts[j][4]}'")

    # 2. A mask can protect text yet hide an unrelated connection. Check actual
    # shaft segments only, leaving the arrowhead triangles to PILL-ARROW.
    for order, _, region in masks:
        box = bounds(region)
        for w_i, role, subpaths, *_ in wires:
            if wire_order[w_i] >= order:
                continue
            if any(seg_intersects_rect(*seg, *box) and _hits_outline(region, (seg[:2], seg[2:]), .5)
                   for path in subpaths for seg in path):
                warnings.append(f"  [PILL-WIRE] Mask @({box[0]:g},{box[1]:g}) covers {role}")

    for box, shape in untagged:
        if any(clip_seg_rect(x,y,u,v,*box) > 4 and crosses_polygon(x,y,u,v,shape)
               for _, _, _, _, x, y, u, v in flat_segs):
            warnings.append(f"  [UNTAGGED] Wire crosses shape @({box[0]:g},{box[1]:g}). "
                            "Check its role: box for nodes, group for containers.")

    # A mask painted over a wire can still keep the text legible.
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
                if all(in_polygon(*p, pills[order]) for p in text_quads[order]):
                    continue
            inv, local_bounds = text_frames[order]
            for x1, y1, x2, y2 in segs:
                if seg_intersects_rect(*apply(inv, x1, y1), *apply(inv, x2, y2), *local_bounds):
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
            if clen > 4.0 or (clen > 0 and clen >= math.hypot(x2-x1, y2-y1) - 1e-6):
                if pts and not crosses_polygon(x1, y1, x2, y2, pts):
                    continue
                errors.append(
                    f"  [WIRE-NODE] {role} ({x1:.0f},{y1:.0f})->({x2:.0f},{y2:.0f}) cuts {nk} ({rx:.0f},{ry:.0f},{rw:.0f}x{rh:.0f})"
                )
            elif nk in ("rect", "activation") and (is_h or is_v):
                # Only parallel runs count. An approaching wire may meet the border.
                pos, low, high, a, b, start, end = (
                    (y1, ry, ry+rh, x1, x2, rx, rx+rw) if is_h else
                    (x1, rx, rx+rw, y1, y2, ry, ry+rh))
                gap = max(low-pos, pos-high)
                run = min(max(a, b), end) - max(min(a, b), start)
                if run > 8 and abs(gap) < 2:
                    errors.append(f"  [WIRE-EDGE] {role} merges with {nk} @({rx:g},{ry:g}) "
                                  f"along {run:.1f}px")
                elif run > 8 and 2 <= gap < 4:
                    warnings.append(f"  [WIRE-GAP] {role} runs {gap:.1f}px from {nk} @({rx:g},{ry:g})")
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

    for tx, ty, tw_i, trole, _ in arrow_tips:
        check_canvas(f"{trole} tip", (tx, ty, 0, 0))
        # The retracted shaft may stop outside a node even when its tip enters it.
        for x, y, w, h, kind, pts in rect_nodes:
            tol = .5 if kind == "activation" else 1.
            if not (x+tol < tx < x+w-tol and y+tol < ty < y+h-tol):
                continue
            if pts and (not in_polygon(tx, ty, pts) or any(
                    pt_to_seg_dist_and_t(tx, ty, *a, *pts[i-1])[0] <= tol for i,a in enumerate(pts))):
                continue
            errors.append(f"  [WIRE-NODE] {trole} tip inside {kind} @({tx:g},{ty:g})")
            break
        if any(math.hypot(tx-cx, ty-cy) < r-1 for cx,cy,r in circle_nodes):
            errors.append(f"  [WIRE-NODE] {trole} tip inside circle @({tx:g},{ty:g})")
        triangle = triangles_by_tip.get((tx, ty))
        head_box = bounds(triangle) if triangle else None
        for w_i, sp_i, s_i, role, x1, y1, x2, y2 in flat_segs:
            if w_i == tw_i:
                continue
            # Catch contact at the tip as well as crossings through the base.
            # For custom markers without recorded geometry, estimate by distance.
            distance = pt_to_seg_dist_and_t(tx, ty, x1, y1, x2, y2)[0]
            hit = distance <= (0.8 if triangle else 3.5)
            if not hit and triangle and seg_intersects_rect(x1, y1, x2, y2, *head_box):
                hit = _hits_outline(triangle, ((x1, y1), (x2, y2)), .05)
            if hit:
                errors.append(f"  [WIRE-ARROW] {role} passes through arrowhead of {trole} @({tx:.0f},{ty:.0f})")
                break

    # 5. Count directions identically for split trunks and continuous wires.
    def junction_rays(cx, cy):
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
        return rays

    for cx, cy in dots:
        rays = junction_rays(cx, cy)
        if len(rays) < 3:
            errors.append(f"  [DOT-BAD] dot @({cx:.0f},{cy:.0f}) has only {len(rays)} outgoing wire rays")
        for ax, ay, _, ar, _ in arrow_tips:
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

    # Near misses are review hints. Outputs and sequence arrows can legitimately
    # end in free space, and taps need not be three-way junctions.
    for tx, ty, _, role, (x, y) in arrow_tips:
        span = math.hypot(tx-x, ty-y)
        if span < 1e-6 or near_any_node(tx, ty, tol=3) or has_dot_near(tx, ty):
            continue
        dx, dy = (tx-x)/span, (ty-y)/span
        if any(near_any_node(tx+d*dx, ty+d*dy, tol=0) for d in (4, 8, 12, 16)):
            warnings.append(f"  [ARROW-GAP] Check {role} tip @({tx:g},{ty:g}) near a node ahead.")
    for cx, cy in tap_dots:
        if near_any_node(cx, cy, tol=3):
            continue
        attached = {i for i, _, _, _, x, y, u, v in flat_segs
                    if pt_to_seg_dist_and_t(cx, cy, x, y, u, v)[0] <= 2.4}
        if len(attached) < 2:
            warnings.append(f"  [TAP-SOURCE] Check source of tap @({cx:g},{cy:g}).")

    reported_t = set()
    for px, py, w_i, sp_i, role, has_arr, wire_has_any_arr in open_ends:
        touches_other = False
        for w2, sp2, s2, r2, x1, y1, x2, y2 in flat_segs:
            if w2 == w_i and sp2 == sp_i:
                continue
            dist, _ = pt_to_seg_dist_and_t(px, py, x1, y1, x2, y2)
            if dist <= 2.2:
                touches_other = True
                break
        # Only inspect actual endpoints. Two through wires may cross freely.
        key = (round(px), round(py))
        if (touches_other and not has_arr and role != "wire-flow" and key not in reported_t and
                not has_dot_near(px, py) and not near_any_node(px, py, tol=4.0)
                and len(junction_rays(px, py)) >= 3):
            reported_t.add(key)
            errors.append(f"  [T-NO-DOT] {role} junction @({px:.0f},{py:.0f}) without dot")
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

    # 8. Canvas bounds, box overflow, label size, text contrast and prose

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
            elif min(bx-b[0], b[0]+b[2]-bx-bw, by-b[1], b[1]+b[3]-by-bh) < 1.5:
                warnings.append(f"  [TXT-EDGE] '{s}' close to border @({b[0]:g},{b[1]:g})")
        ink, alpha = color
        if ink is not None:
            bg = _background_at(backgrounds, order, tcx, tcy)
            if bg is not None:
                ratio = contrast_ratio(_blend(ink, bg, alpha), bg)
                if ratio < TEXT_CONTRAST_HINT:
                    warnings.append(f"  [LOW-CONTRAST] '{s}' text/background contrast ~{ratio:.2f}:1")
        corners = [(x + max(-2, min(2, tcx-x)), y + max(-2, min(2, tcy-y)))
                   for x, y in text_quads[order]]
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
        warnings.extend(prose_notes(prose_candidates, rect_boxes, W*H))
    return errors, warnings, min_pt_seen, mm


NOTE_PREFIXES = ("[PROSE-WARN]", "[TEXT-", "[ARROW-GAP]", "[TAP-SOURCE]", "[UNTAGGED]")


def audit_many(paths, min_print_pt=DEFAULT_MIN_PT, strict=False):
    total_err = 0
    for p in paths:
        errs, warns, min_pt, mm = audit_svg(p, min_print_pt=min_print_pt)
        notes = [w for w in warns if w.lstrip().startswith(NOTE_PREFIXES)]
        warns = [w for w in warns if w not in notes]
        n_fail = len(errs) + (len(warns) if strict else 0)
        total_err += n_fail
        tag = "PASS" if n_fail == 0 else f"FAIL ({n_fail})"
        minimum = f"{min_pt:.2f} pt" if min_pt != 999.0 else "n/a"
        print(f"[{tag}] {Path(p).name}  (min@{mm:.0f}mm = {minimum}, errs={len(errs)}, warns={len(warns)}, notes={len(notes)})")
        for line in errs[:25]:
            print(line)
        for line in warns[:10]:
            print(line)
        for line in notes[:5]:
            print(line)
    return total_err


def main():
    ap = argparse.ArgumentParser(description="Audit textbook SVG diagrams for geometry and legibility.")
    ap.add_argument("files", nargs="+", help="One or more .svg file paths")
    ap.add_argument("--min-pt", type=float, default=DEFAULT_MIN_PT, help="Minimum label size in pt at placement width (default: %(default)s)")
    ap.add_argument("--strict", action="store_true", help="Fail on warnings, excluding review notes")
    args = ap.parse_args()
    try:
        total = audit_many([Path(f) for f in args.files], min_print_pt=args.min_pt, strict=args.strict)
    except (OSError, ET.ParseError, ValueError) as exc:
        sys.exit(f"[FAIL] {exc}")
    sys.exit(0 if total == 0 else 1)


if __name__ == "__main__":
    configure_output()
    main()
