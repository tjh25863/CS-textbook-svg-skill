# -*- coding: utf-8 -*-
"""General-purpose textbook & course-report SVG diagram builder.

Built-in palettes (default: color):
  - color (Dual-Accent): Ink skeleton + classic or balanced blue (control/active) + red (feedback/alert)
  - semantic (Cross-Modal): Ink outlines + low-saturation semantic hues (Green / Cyan / Amber / Void)
  - bw (Monochrome): Neutral fills and strokes for black-and-white diagrams

Zero third-party dependencies (Python stdlib only). Emits semantic `data-role` attributes
compatible with `audit_svg.py` and real-font verification in `render_svg.py`.
"""

from contextlib import contextmanager
from functools import lru_cache
from html import escape
import math
from pathlib import Path
import re
import warnings
import xml.etree.ElementTree as ET

if __package__:
    from . import svg_latex
    from .svg_layout import anchors, distribute, label_position, route_ortho
    from .svg_path import commands, trim
    from .svg_units import DEFAULT_MIN_PT, TEXT_CONTRAST_HINT, contrast_ratio, paint_luma, paint_rgb
else:
    import svg_latex
    from svg_layout import anchors, distribute, label_position, route_ortho
    from svg_path import commands, trim
    from svg_units import DEFAULT_MIN_PT, TEXT_CONTRAST_HINT, contrast_ratio, paint_luma, paint_rgb

# ==============================================================================
# Palette Tokens
# ==============================================================================
PAPER = "#ffffff"

# Neutral ink & surface scale (shared across Color & B&W modes)
INK = "#111111"
TEXT = "#262626"
MUTED = "#525252"
SUBTLE = "#94a3b8"
BORDER = "#cbd5e1"
GRID = "#cbd5e1"
SURFACE = "#fafafa"
SURFACE_ALT = "#f4f4f5"
HDR_BG = "#e5e7eb"
HDR_DARK = "#3f3f46"

# bw: Pure B&W monochrome tokens (monochrome textbook style)
BW_INK = "#161616"
BW_MID = "#666666"
BW_LIGHT = "#bdbdbd"
BW_SOFT = "#e4e4e4"
BW_GRID = "#a4a4a4"

# color: Dual-accent textbook tokens
BLUE = BLUE_CLASSIC = "#1d4ed8"
BLUE_SOLID = BLUE_CLASSIC_SOLID = "#3460dc"  # Deep blue backgrounds for headers and large blocks with white text
BLUE_SOFT = "#f8faff"   # Whisper-light wash for bordered focus blocks & panels
BLUE_TINT = BLUE_CLASSIC_TINT = "#e8f0fe"  # Selected rows and fields
BLUE_MID = BLUE_CLASSIC_MID = "#dbeafe"    # Deeper step for ordered scales
_BLUE_HATCH = "#bfdbfe"

# Balanced blue shares the same near-white BLUE_SOFT.
BLUE_BALANCED = "#24629c"
BLUE_BALANCED_SOLID = "#3a72a6"
BLUE_BALANCED_TINT = "#e0edf8"
BLUE_BALANCED_MID = "#c8dff3"
_BALANCED_BLUES = {
    BLUE: BLUE_BALANCED,
    BLUE_SOLID: BLUE_BALANCED_SOLID,
    BLUE_TINT: BLUE_BALANCED_TINT,
    BLUE_MID: BLUE_BALANCED_MID,
    _BLUE_HATCH: "#abcce8",
}

RED = "#aa373e"
RED_SOFT = "#fdeeee"
RED_MID = "#f6d6d6"

# semantic: Dependency and timeline colors
GREEN = "#357343"
GREEN_SOFT = "#e3f3e1"

CYAN = "#007077"
CYAN_SOFT = "#d9f2f3"

AMBER = "#9c550b"
AMBER_SOFT = "#fff0d1"

VOID_BG = "#f4f4f5"
VOID_BR = "#64748b"
VOID_TXT = "#475569"

_GATE_COLORS = {
    "hw": (PAPER, INK), "ctrl": (BLUE_SOFT, BLUE), "blue": (BLUE_SOFT, BLUE),
    "red": (RED_SOFT, RED), "fwd": (RED_SOFT, RED), "green": (GREEN_SOFT, GREEN),
    "cyan": (CYAN_SOFT, CYAN), "amber": (AMBER_SOFT, AMBER),
}


def _style_key(component, key, choices, default):
    """Keep the fallback for older scripts while making an ignored style visible."""
    if key in choices:
        return key
    warnings.warn(f"Unknown {component} style {key!r}. Using {default!r}. "
                  f"Available styles: {', '.join(map(str, choices))}", stacklevel=3)
    return default


WIRE_STYLES = {
    # Color / Architecture / Circuit
    "heavy":  (INK,      2.15, None,      "arr-ink",   "arr-ink-rev"),
    "data":   (INK,      1.65, None,      "arr-ink",   "arr-ink-rev"),
    "ctrl":   (BLUE,     1.55, "6 4",     "arr-blue",  "arr-blue-rev"),
    "blue":   (BLUE,     1.70, None,      "arr-blue",  "arr-blue-rev"),
    "fwd":    (RED,      1.75, "9 3 2 3", "arr-red",   "arr-red-rev"),
    "red":    (RED,      1.65, None,      "arr-red",   "arr-red-rev"),
    # Semantic multi-track (semantic)
    "green":  (GREEN,    1.80, None,      "arr-green", "arr-green-rev"),
    "cyan":   (CYAN,     1.80, None,      "arr-cyan",  "arr-cyan-rev"),
    "amber":  (AMBER,    1.80, None,      "arr-amber", "arr-amber-rev"),
    # Pure B&W diff & graph (bw)
    "bw":     (BW_INK,   1.60, None,      "arr-bw",    "arr-bw-rev"),
    "bw_new": (BW_INK,   2.25, None,      "arr-bw",    "arr-bw-rev"),
    "bw_dash":(BW_INK,   1.55, "6 4",     "arr-bw",    "arr-bw-rev"),
    "bw_mid": (BW_MID,   1.45, None,      "arr-mid",   "arr-mid-rev"),
    "bw_del": (BW_MID,   1.25, "5 3.5",   "arr-mid",   "arr-mid-rev"),
    "bw_old": (BW_LIGHT, 1.35, None,      "arr-light", "arr-light-rev"),
    "bw_ref": (BW_LIGHT, 1.15, "2 3",     None,        None),
    # Auxiliary / Grid
    "aux":    (MUTED,    1.35, None,      "arr-muted", "arr-muted-rev"),
    "grid":   (GRID,     0.95, "3 3",     None,        None),
}


# Marker geometry: refX inside the wide base (2.5 / 10) ensures triangle thickness
# at the shaft termination is > 1.8x the thickest stroke, eliminating blunt/protruding tips.
# Path endpoints are retracted by (10 - MARKER_REF_X)/10 * sz so the razor-sharp tip lands
# on the requested coordinate for straight segments, approximately for curves.
MARKER_REF_X = 2.5
MARKER_SPECS = {
    "arr-ink":   (INK,      7.8),
    "arr-bw":    (BW_INK,   7.8),
    "arr-blue":  (BLUE,     7.5),
    "arr-red":   (RED,      7.5),
    "arr-green": (GREEN,    7.5),
    "arr-cyan":  (CYAN,     7.5),
    "arr-amber": (AMBER,    7.5),
    "arr-muted": (MUTED,    7.2),
    "arr-mid":   (BW_MID,   7.4),
    "arr-light": (BW_LIGHT, 7.2),
}


def _retract_path(d, pull_start=0.0, pull_end=0.0, *, marker_points=None):
    """Trim open wires. A curved shaft uses an explicit triangle along its last chord."""
    if pull_start <= 0 and pull_end <= 0:
        return d, None, None, None, None
    cmds = commands(d)
    if not cmds or any(op == "Z" for op, _ in cmds):
        raise ValueError("Arrowed wires need an open path")
    # Ignore zero-length end lines without collapsing loops or moving the tip.
    clean = []
    for op, pts in cmds:
        if op == "L" and pts[0] == clean[-1][1][-1]:
            continue
        clean.append((op, pts))
    cmds = clean
    if len(cmds) < 2 or cmds[1][0] == "M" or cmds[-1][0] == "M":
        raise ValueError("Arrowed wire needs a nonempty first and last segment")
    start, end = cmds[0][1][0], cmds[-1][1][-1]

    def retract(at_start, pull):
        if pull <= 0:
            return None
        tip = start if at_start else end
        idx = 1 if at_start else len(cmds)-1
        op, pts = cmds[idx]
        curve = op in ("Q", "C")
        while True:
            points = [cmds[idx-1][1][-1]] + pts
            if at_start:
                points.reverse()
            if curve:
                # Arc expansion may make a span shorter than the arrow.
                cut = trim(points, pull, tip)
                if cut and math.dist(cut[0], cut[-1]) > 1e-5:
                    break
                adjacent = idx + (1 if at_start else -1)
                if 0 < adjacent < len(cmds) and cmds[adjacent][0] in ("Q", "C"):
                    if at_start:
                        cmds[0][1][0] = pts[-1]
                    cmds.pop(idx)
                    idx = 1 if at_start else adjacent
                    op, pts = cmds[idx]
                    continue
            else:
                length = math.dist(*points)
                if length > pull + .5:
                    cut = [points[0], tuple(b + (a-b)*pull/length for a,b in zip(*points))]
                    break
            cut = [points[0], points[0]]
            op = "L"
            break

        base = cut[-1]
        if at_start:
            cut.reverse()
            cmds[0][1][0] = cut[0]
        cmds[idx] = (op, cut[1:])
        if not curve and length > pull + .5:
            # SVG getBBox() ignores markers. Record the kit triangle for fitting and auditing.
            if marker_points is not None:
                size = pull * 10 / (10 - MARKER_REF_X)
                dx, dy = ((b-t)*size/pull for b,t in zip(base, tip))
                marker_points.extend([tip, (tip[0]+dx-.35*dy, tip[1]+dy+.35*dx),
                                      (tip[0]+dx+.35*dy, tip[1]+dy-.35*dx)])
            return None
        distance = math.dist(tip, base)
        if distance < 1e-6:
            raise ValueError("No room for an arrowhead on this path")
        role = "curve-tip" if curve and op != "L" else "arrow-head"
        return (*tip, (tip[0]-base[0])/distance, (tip[1]-base[1])/distance, role)

    end_poly = retract(False, pull_end)
    start_poly = retract(True, pull_start)
    drawn = " ".join(op + " ".join(f"{x:.2f} {y:.2f}" for x, y in pts) for op, pts in cmds)
    return drawn, start, end, start_poly, end_poly


def _arrow_polygon_svg(tip_x, tip_y, ux, uy, role, sz, col):
    """Explicit razor-sharp triangle polygon for a curved or cramped approach."""
    nx, ny = -uy, ux
    bx, by = tip_x - ux * sz, tip_y - uy * sz
    hw = sz * 0.35
    p1 = (bx + nx * hw, by + ny * hw)
    p2 = (bx - nx * hw, by - ny * hw)
    return (
        f'<polygon points="{p1[0]:.2f},{p1[1]:.2f} {tip_x:.2f},{tip_y:.2f} {p2[0]:.2f},{p2[1]:.2f}" '
        f'fill="{col}" stroke="none" data-role="{role}"/>'
    )


def _checked_rows(rows, ncols, nrows=None):
    rows = [tuple(row) for row in rows]
    if not ncols:
        raise ValueError("At least one column is required")
    if nrows is not None and len(rows) != nrows:
        raise ValueError(f"Expected {nrows} rows, received {len(rows)}")
    for i, row in enumerate(rows, 1):
        if len(row) != ncols:
            raise ValueError(f"Row {i} has {len(row)} cells, expected {ncols}")
    return rows


def est_text_width(s, size, mono=False):
    """Heuristic advance width in px for CJK + Latin strings (used for label pills)."""
    w = 0.0
    for ch in str(s):
        if ord(ch) > 127 and ch not in "·—–×±≤≥≠←→↔⊕⋯⋮∞−":
            w += size * 0.98
        elif ch in "· ":
            w += size * 0.42
        else:
            w += size * (0.60 if mono else 0.55)
    return w


def _export_paints(svg, mode, blue):
    """Apply document colors to paint attributes only, including markers and hatches."""
    if mode != "bw" and blue == "classic":
        return svg
    ET.register_namespace("", "http://www.w3.org/2000/svg")
    root = ET.fromstring(svg)
    for el in root.iter():
        for attr in ("fill", "stroke", "stop-color"):
            paint = el.get(attr)
            if paint is None:
                continue
            if mode == "bw":
                luma = paint_luma(paint)
                if luma is not None:
                    el.set(attr, "#" + f"{round(255*luma):02x}" * 3)
            elif (balanced := _BALANCED_BLUES.get(paint.lower())) is not None:
                el.set(attr, balanced)
    return ET.tostring(root, encoding="unicode") + "\n"


_CJK_RE = re.compile(r"[\u3400-\u9fff]")


def _has_label(value):
    """Zero is meaningful in technical labels. Only None and empty strings omit them."""
    return value is not None and value != ""


def _has_cjk(s):
    return bool(_CJK_RE.search(str(s)))


def _is_dark(color):
    rgb = paint_rgb(color)
    return rgb is not None and contrast_ratio(rgb, paint_rgb(PAPER)) > contrast_ratio(rgb, paint_rgb(INK))


def _on_fill(fill, explicit=None, default=INK):
    """Preserve explicit inks and light-background styling."""
    if explicit is not None:
        return explicit
    if _is_dark(fill):
        return PAPER
    rgb = paint_rgb(fill)
    if rgb is not None and default != INK and contrast_ratio(rgb, paint_rgb(default)) < TEXT_CONTRAST_HINT:
        return INK
    return default


def _heading_weight(weight):
    """Classify numeric and CSS weights without changing the exported attribute."""
    try:
        return float(weight) >= 600
    except (TypeError, ValueError):
        return str(weight).strip().lower() in ("bold", "bolder")


class SvgDoc:
    """Layered SVG builder with typography scaled to placement width and audit roles.

    Z-order from bottom to top:
      bg -> grid -> wires -> nodes -> fg_wires -> junctions -> texts
    """

    # (body_font, hdr_font, mono_font)
    FONT_PROFILES = {
        "sans": (
            '"Microsoft YaHei", "PingFang SC", "Noto Sans SC", "Noto Sans CJK SC", "Segoe UI", sans-serif',
            '"Microsoft YaHei", "PingFang SC", "Noto Sans SC", "Noto Sans CJK SC", "Segoe UI", sans-serif',
            'Consolas, "Cascadia Mono", "JetBrains Mono", "Courier New", "Microsoft YaHei", "PingFang SC", monospace',
        ),
        "slides": (
            '"Microsoft YaHei", "PingFang SC", "Noto Sans SC", "Noto Sans CJK SC", "Segoe UI", sans-serif',
            '"Microsoft YaHei", "PingFang SC", "Noto Sans SC", "Noto Sans CJK SC", "Segoe UI", sans-serif',
            'Consolas, "Cascadia Mono", "JetBrains Mono", "Courier New", "Microsoft YaHei", "PingFang SC", monospace',
        ),
        "thesis": (
            '"Times New Roman", "SimSun", "Songti SC", "Noto Serif SC", "Noto Serif CJK SC", serif',
            # Native-weight Songti serif for headings/module titles to avoid Windows SimSun faux-bold blur
            '"Times New Roman", "Noto Serif SC", "STZhongsong", "Songti SC", "SimHei", serif',
            # Sans CJK fallback inside monospace avoids serif SimSun clashing with sans Consolas
            'Consolas, "Cascadia Mono", "Courier New", "Microsoft YaHei", "PingFang SC", monospace',
        ),
    }

    def __init__(self, width=780, height=340, title="", desc="", print_mm=150, mode="color",
                 font_profile="sans", *, lang="zh", blue="classic"):
        self.w = width
        self.h = height
        self.title = title
        self.desc = desc
        self.print_mm = print_mm
        if lang not in ("zh", "en"):
            raise ValueError("Use 'zh' or 'en' for built-in labels, or supply custom labels")
        self.lang = lang
        if blue == "textbook":  # Preserve the color of scripts using the former name.
            blue = "balanced"
        if blue not in ("classic", "balanced"):
            raise ValueError("Use 'classic' or 'balanced' for blue")
        self.blue = blue
        self.mode = _style_key("mode", mode, ("color", "bw", "semantic"), "color")
        self.font_profile = _style_key("font_profile", font_profile, self.FONT_PROFILES, "sans")

        thesis = self.font_profile == "thesis"
        self._body_weight = 400 if thesis else 500
        self._label_weight = 400 if thesis else 600
        self._module_weight = 600 if thesis else 700
        self._activations = []
        self._messages = []
        self._measure = None
        self.defs = []
        self.bg = []
        self.grid = []
        self.wires = []
        self.nodes = []
        self.fg_wires = []
        self.junctions = []
        self.texts = []

    def _base_defs(self):
        m_lines = []
        rev_ref = 10.0 - MARKER_REF_X
        for mid, (col, sz) in MARKER_SPECS.items():
            m_lines.append(
                f'  <marker id="{mid}" viewBox="0 0 10 10" refX="{MARKER_REF_X}" refY="5" '
                f'markerWidth="{sz}" markerHeight="{sz}" markerUnits="userSpaceOnUse" orient="auto">'
                f'<path d="M0 1.5 L10 5 L0 8.5 Z" fill="{col}"/></marker>'
            )
            m_lines.append(
                f'  <marker id="{mid}-rev" viewBox="0 0 10 10" refX="{rev_ref}" refY="5" '
                f'markerWidth="{sz}" markerHeight="{sz}" markerUnits="userSpaceOnUse" orient="auto">'
                f'<path d="M10 1.5 L0 5 L10 8.5 Z" fill="{col}"/></marker>'
            )
        extra = "\n".join(self.defs)
        return (
            "<defs>\n"
            + "\n".join(m_lines)
            + f"""
  <pattern id="hatch-gray" width="7" height="7" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
    <rect width="7" height="7" fill="{SURFACE_ALT}"/>
    <line x1="0" y1="0" x2="0" y2="7" stroke="{GRID}" stroke-width="1.8"/>
  </pattern>
  <pattern id="hatch-blue" width="7" height="7" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
    <rect width="7" height="7" fill="{BLUE_SOFT}"/>
    <line x1="0" y1="0" x2="0" y2="7" stroke="{_BLUE_HATCH}" stroke-width="1.8"/>
  </pattern>
  <pattern id="hatch-red" width="7" height="7" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
    <rect width="7" height="7" fill="{RED_SOFT}"/>
    <line x1="0" y1="0" x2="0" y2="7" stroke="#e9abad" stroke-width="1.6"/>
  </pattern>
  <pattern id="hatch-amber" width="7" height="7" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
    <rect width="7" height="7" fill="{AMBER_SOFT}"/>
    <line x1="0" y1="0" x2="0" y2="7" stroke="#edc37a" stroke-width="1.6"/>
  </pattern>
{extra}
</defs>"""
        )

    def to_svg(self):
        body_font, hdr_font, mono_font = self.FONT_PROFILES[self.font_profile]
        out = [
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.w}" height="{self.h}" '
            f'viewBox="0 0 {self.w} {self.h}" data-print-mm="{self.print_mm}" '
            f'data-font-profile="{self.font_profile}" role="img" aria-labelledby="title desc">',
            f'<title id="title">{escape(self.title)}</title>',
            f'<desc id="desc">{escape(self.desc or self.title)}</desc>',
            self._base_defs(),
            "<style>",
            f'  text {{ font-family: {body_font}; }}',
            f'  text.hdr, tspan.hdr {{ font-family: {hdr_font}; }}',
            f'  text.mono {{ font-family: {mono_font}; }}',
            '  text.math { font-family: "Times New Roman", Georgia, Cambria, serif; font-style: italic; }',
            "</style>",
            f'<rect width="{self.w}" height="{self.h}" fill="{PAPER}" data-role="canvas-bg"/>',
        ]
        messages, labels = self._sequence_layers()
        for layer in (self.bg, self.grid, self.wires, self.nodes, self.fg_wires, messages,
                      self.junctions, self.texts, labels):
            out.extend(layer)
        out.append("</svg>\n")
        return _export_paints("\n".join(out), self.mode, self.blue)

    def save(self, path):
        p = Path(path)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(self.to_svg(), encoding="utf-8")
        return (p, self.w, self.h)

    # ==========================================================================
    # Low-Level Primitives
    # ==========================================================================
    def rect(self, layer, x, y, w, h, fill=PAPER, stroke=INK, sw=1.5, rx=0, dash=None, role=None, opacity=None):
        d = f' stroke-dasharray="{dash}"' if dash else ""
        r = f' rx="{rx}"' if rx else ""
        rl = f' data-role="{role}"' if role else ""
        op = f' fill-opacity="{opacity}"' if opacity is not None else ""
        st = f' stroke="{stroke}" stroke-width="{sw}"' if stroke and stroke != "none" else ' stroke="none"'
        layer.append(
            f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}"{r} fill="{fill}"{op}{st}{d}{rl}/>'
        )

    def poly(self, layer, pts, fill=PAPER, stroke=INK, sw=1.5, dash=None, role=None, join="round"):
        if not isinstance(pts, str):
            pts = " ".join(f"{px:.1f},{py:.1f}" for px, py in pts)
        d = f' stroke-dasharray="{dash}"' if dash else ""
        rl = f' data-role="{role}"' if role else ""
        st = f' stroke="{stroke}" stroke-width="{sw}"' if stroke and stroke != "none" else ' stroke="none"'
        layer.append(f'<polygon points="{pts}" fill="{fill}"{st} stroke-linejoin="{join}"{d}{rl}/>')

    def path(self, layer, d, fill="none", stroke=INK, sw=1.5, dash=None, role=None):
        da = f' stroke-dasharray="{dash}"' if dash else ""
        rl = f' data-role="{role}"' if role else ""
        layer.append(
            f'<path d="{d}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}" stroke-linejoin="round"{da}{rl}/>'
        )

    def circle(self, layer, cx, cy, r, fill=PAPER, stroke=INK, sw=1.5, dash=None, role=None):
        d = f' stroke-dasharray="{dash}"' if dash else ""
        rl = f' data-role="{role}"' if role else ""
        st = f' stroke="{stroke}" stroke-width="{sw}"' if stroke and stroke != "none" else ' stroke="none"'
        layer.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r:.1f}" fill="{fill}"{st}{d}{rl}/>')

    def line(self, layer, x1, y1, x2, y2, stroke=INK, sw=1.3, dash=None, role=None):
        d = f' stroke-dasharray="{dash}"' if dash else ""
        rl = f' data-role="{role}"' if role else ""
        layer.append(
            f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{stroke}" stroke-width="{sw}"{d}{rl}/>'
        )

    # ==========================================================================
    # Typography (Placement Width)
    # ==========================================================================
    def _calib_size(self, size, auto_scale=True):
        if not auto_scale:
            return size
        col_pt = self.print_mm * 72.0 / 25.4
        # Keep a small margin for rounding when exporting at placement size.
        floor_px = (DEFAULT_MIN_PT + 0.05) * self.w / col_pt
        return round(max(size, floor_px), 2)

    @contextmanager
    def font_metrics(self):
        """Use actual local browser font advances while laying out this document."""
        if self._measure is not None:
            yield self
            return
        if __package__:
            from .render_svg import browser_session
        else:
            from render_svg import browser_session
        with browser_session() as browser:
            page = browser.new_page()
            page.set_content('<svg><text x="0" y="0"></text></svg>')

            @lru_cache(maxsize=1024)
            def measure(text, size, weight, mono, italic):
                body_font, hdr_font, mono_font = self.FONT_PROFILES[self.font_profile]
                if italic:
                    font = '"Times New Roman", Georgia, Cambria, serif'
                elif mono:
                    font = mono_font
                elif self.font_profile == "thesis" and _heading_weight(weight):
                    font = hdr_font
                else:
                    font = body_font
                return page.evaluate("""async ([s, size, weight, font, italic]) => {
                    const t = document.querySelector("text");
                    t.textContent = s;
                    Object.assign(t.style, {fontFamily:font, fontSize:size+"px",
                        fontWeight:weight, fontStyle:italic ? "italic" : "normal"});
                    await document.fonts.ready;
                    const b = t.getBBox();
                    return [t.getComputedTextLength(), -b.y, b.y+b.height];
                }""", [text, size, weight, font, italic])

            self._measure = measure
            try:
                yield self
            finally:
                self._measure = None

    def measure_text(self, s, size=13, weight=400, mono=False, math=False, auto_scale=True):
        """Return advance, ascent and descent in drawing units, estimated by default."""
        size = self._calib_size(size, auto_scale)
        if self._measure:
            return tuple(self._measure(str(s), size, weight, mono, math))
        return est_text_width(s, size, mono), .84*size, .2*size

    def measure_latex(self, source, size=16, *, display=True, engine="latex", preamble="", auto_scale=True):
        """Measure ink width, ascent and descent using the same cached outlines as latex()."""
        size = self._calib_size(size, auto_scale)
        w, h, ascent, _ = svg_latex.formula(source, size, engine, preamble, display)
        return w, ascent, h-ascent

    def latex(self, x, y, source, size=16, color=TEXT, align="start", *,
              valign="baseline", display=True, engine="latex", preamble="", auto_scale=True, layer=None):
        """Typeset trusted local math and retain source on the self-contained SVG group."""
        size = self._calib_size(size, auto_scale)
        svg, box = svg_latex.place(x, y, source, size, color, align, valign, engine, preamble, display)
        (self.texts if layer is None else layer).append(svg)
        return box

    @staticmethod
    def _pill_extents(sz, ascent, descent, measured):
        if measured:
            return max(ascent + 1, sz * .88), max(descent + 1, sz * .32)
        return sz * .88, sz * .32

    def txt(
        self, x, y, s, size=13, weight=400, color=TEXT, align="start",
        mono=False, math=False, cls="", layer=None,
        pill=False, pill_fill=PAPER, pill_opacity=0.94, auto_scale=True, *, _metrics=None,
    ):
        sz = self._calib_size(size, auto_scale=auto_scale)
        tgt = self.texts if layer is None else layer
        if cls:
            c = cls
        elif mono:
            c = "mono"
        elif math:
            c = "math"
        elif self.font_profile == "thesis" and _heading_weight(weight):
            c = "hdr"
        else:
            c = ""
        ca = f' class="{c}"' if c else ""
        if _metrics is not None:
            w_est, ascent, descent, measured = _metrics
        else:
            measured = self._measure is not None
            if pill or measured:
                w_est, ascent, descent = self.measure_text(s, sz, weight, mono, math, False)
        if measured:
            ca += f' data-advance="{w_est:.3f}"'
        if pill:
            top, bottom = self._pill_extents(sz, ascent, descent, measured)
            px = x - w_est / 2 - 4 if align == "middle" else (x - w_est - 4 if align == "end" else x - 4)
            tgt.append(
                f'<rect x="{px:.1f}" y="{y - top:.1f}" width="{w_est + 8:.1f}" height="{top + bottom:.1f}" '
                f'fill="{pill_fill}" fill-opacity="{pill_opacity}" stroke="none" data-role="pill"/>'
            )
        tgt.append(
            f'<text x="{x:.1f}" y="{y:.1f}" text-anchor="{align}" font-size="{sz}" '
            f'font-weight="{weight}" fill="{color}"{ca}>{escape(str(s))}</text>'
        )

    def rich_txt(self, x, y, spans, size=12, align="start", mono=True, layer=None, auto_scale=True):
        """Render multi-styled inline spans: list of (text, color, bold, underline, optional sub/sup)."""
        sz = self._calib_size(size, auto_scale=auto_scale)
        tgt = self.texts if layer is None else layer
        ca = ' class="mono"' if mono else ""
        parts = []
        scripts = set()
        advance = 0
        for item in spans:
            t = item[0]
            col = item[1] if len(item) > 1 else TEXT
            bold = item[2] if len(item) > 2 else False
            ul = item[3] if len(item) > 3 else False
            fw = f' font-weight="{700 if bold else self._body_weight}"'
            td = ' text-decoration="underline"' if ul else ""
            shift = item[4] if len(item) > 4 else None
            if shift not in (None, "sub", "sup"):
                raise ValueError("Use sub or sup for a script span")
            attr = ' class="hdr"' if bold and not mono and self.font_profile == "thesis" else ""
            if shift:
                scripts.add(shift)
                amount = "-25%" if shift == "sub" else "50%"
                attr += f' font-size="72%" baseline-shift="{amount}"'
            advance += self.measure_text(t, sz*(.72 if shift else 1), 700 if bold else self._body_weight,
                                         mono, auto_scale=False)[0]
            parts.append(f'<tspan fill="{col}"{fw}{td}{attr}>{escape(str(t))}</tspan>')
        if scripts or self._measure:
            ca += f' data-advance="{advance:.3f}"'
        if scripts:
            ca += f' data-scripts="{" ".join(sorted(scripts))}"'
        tgt.append(
            f'<text x="{x:.1f}" y="{y:.1f}" text-anchor="{align}" font-size="{sz}"{ca}>{"".join(parts)}</text>'
        )

    # ==========================================================================
    # Wires, Orthogonal Paths, Curved Graph/FSM Edges & Self-Loops
    # ==========================================================================
    def wire(self, d, kind="data", arrow=True, arrow_start=False, sw=None, dash=None, layer=None, fg=False, role=None):
        tgt = layer if layer is not None else (self.fg_wires if fg else self.wires)
        kind = _style_key("wire", kind, WIRE_STYLES, "data")
        col, default_w, default_dash, mk, mk_rev = WIRE_STYLES[kind]
        if (arrow and not mk) or (arrow_start and not mk_rev):
            warnings.warn(f"Wire style {kind!r} has no arrowheads. Disable both arrow flags or choose a directed style.",
                          stacklevel=2)
            arrow = arrow_start = False
        width = sw if sw is not None else default_w
        use_dash = dash if dash is not None else default_dash
        da = f' stroke-dasharray="{use_dash}"' if use_dash else ""

        sz_end = MARKER_SPECS[mk][1] if (arrow and mk and mk in MARKER_SPECS) else 0.0
        sz_start = MARKER_SPECS[mk][1] if (arrow_start and mk and mk in MARKER_SPECS) else 0.0
        ext_ratio = (10.0 - MARKER_REF_X) / 10.0
        pull_end = sz_end * ext_ratio
        pull_start = sz_start * ext_ratio

        marker_points = []
        drawn_d, orig_s, orig_e, s_poly, e_poly = _retract_path(
            d, pull_start=pull_start, pull_end=pull_end, marker_points=marker_points)

        me = f' marker-end="url(#{mk})"' if (arrow and mk and e_poly is None) else ""
        ms = f' marker-start="url(#{mk_rev})"' if (arrow_start and mk_rev and s_poly is None) else ""
        tip_attrs = ""
        if marker_points:
            coords = " ".join(f"{x:.2f},{y:.2f}" for x, y in marker_points)
            tip_attrs += f' data-marker-points="{coords}"'
        if arrow and orig_e is not None:
            tip_attrs += f' data-tip-end="{orig_e[0]:.2f},{orig_e[1]:.2f}"'
        if arrow_start and orig_s is not None:
            tip_attrs += f' data-tip-start="{orig_s[0]:.2f},{orig_s[1]:.2f}"'
        rl = role or f"wire-{kind}"
        tgt.append(
            f'<path d="{drawn_d}" fill="none" stroke="{col}" stroke-width="{width}" '
            f'stroke-linecap="butt" stroke-linejoin="round"{da}{ms}{me} data-role="{rl}"{tip_attrs}/>'
        )
        if e_poly is not None:
            tgt.append(_arrow_polygon_svg(*e_poly, sz_end, col))
        if s_poly is not None:
            tgt.append(_arrow_polygon_svg(*s_poly, sz_start, col))

    def ortho_wire(self, pts, kind="data", arrow=True, arrow_start=False, start_dot=False,
                   sw=None, fg=False, *, strict=False, role=None):
        """Join the supplied points in order. For automatic bends, call route_ortho first."""
        pts = list(pts)
        if len(pts) < 2:
            raise ValueError("A wire needs at least two points")
        if strict:
            for a, b in zip(pts, pts[1:]):
                if a[0] != b[0] and a[1] != b[1]:
                    raise ValueError(f"Diagonal segment {a} to {b}. Add a bend or use route_ortho().")
        d = "M " + " L ".join(f"{x:.1f} {y:.1f}" for x, y in pts)
        self.wire(d, kind=kind, arrow=arrow, arrow_start=arrow_start, sw=sw, fg=fg, role=role)
        if start_dot:
            self.dot(pts[0][0], pts[0][1], kind=kind, r=2.8, tap=True)

    def dot(self, x, y, kind="data", r=3.0, tap=False):
        col = WIRE_STYLES[_style_key("dot", kind, WIRE_STYLES, "data")][0]
        rl = "tap-dot" if tap else "dot"
        self.junctions.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r:.1f}" fill="{col}" data-role="{rl}"/>')

    def edge(
        self, p1, p2, kind="bw", arrow=True, arrow_start=False,
        trim1=0.0, trim2=0.0, bend=0.0, sw=None, dash=None, fg=False,
        label=None, label_offset=None, label_size=12, label_color=None,
        label_weight=None, label_mono=False, label_math=False, label_pill=False,
    ):
        """Connect two points (e.g. graph/FSM node centers) with exact boundary trimming and optional arc bend."""
        x1, y1 = p1
        x2, y2 = p2
        dx, dy = x2 - x1, y2 - y1
        dist = math.hypot(dx, dy)
        if dist < 1e-6:
            return
        ux, uy = dx / dist, dy / dist
        if abs(bend) < 1e-6:
            sx, sy = x1 + ux * trim1, y1 + uy * trim1
            ex, ey = x2 - ux * trim2, y2 - uy * trim2
            d = f"M{sx:.1f} {sy:.1f} L{ex:.1f} {ey:.1f}"
            lx, ly = (sx + ex) / 2.0, (sy + ey) / 2.0
        else:
            nx, ny = -uy, ux
            cx = (x1 + x2) / 2.0 + nx * (bend * dist)
            cy = (y1 + y2) / 2.0 + ny * (bend * dist)
            d1 = math.hypot(cx - x1, cy - y1) or 1.0
            d2 = math.hypot(x2 - cx, y2 - cy) or 1.0
            sx, sy = x1 + (cx - x1) / d1 * trim1, y1 + (cy - y1) / d1 * trim1
            ex, ey = x2 - (x2 - cx) / d2 * trim2, y2 - (y2 - cy) / d2 * trim2
            d = f"M{sx:.1f} {sy:.1f} Q{cx:.1f} {cy:.1f} {ex:.1f} {ey:.1f}"
            lx = 0.25 * sx + 0.5 * cx + 0.25 * ex
            ly = 0.25 * sy + 0.5 * cy + 0.25 * ey

        self.wire(d, kind=kind, arrow=arrow, arrow_start=arrow_start, sw=sw, dash=dash, fg=fg)
        if _has_label(label):
            col = label_color or WIRE_STYLES.get(kind, WIRE_STYLES["data"])[0]
            weight = self._label_weight if label_weight is None else label_weight
            if label_offset is None:
                # Project the label onto the normal at the midpoint. Use the
                # outside of a bend, otherwise prefer above or right of the edge.
                w, up, down = self.measure_text(label, label_size, weight, label_mono, label_math)
                if label_pill:
                    up, down = self._pill_extents(self._calib_size(label_size), up, down,
                                                  self._measure is not None)
                    w += 8
                nx, ny = -uy, ux
                if bend < 0 or (not bend and (ny > 0 or (ny == 0 and nx < 0))):
                    nx, ny = -nx, -ny
                gap = 4 + (abs(nx)*w + abs(ny)*(up+down))/2
                if not bend:
                    # Flip near the canvas edge if the opposite side fits better.
                    def overflow(sign):
                        x, y = lx + sign*gap*nx, ly + sign*gap*ny
                        return max(0, w/2-x, x+w/2-self.w, (up+down)/2-y, y+(up+down)/2-self.h)
                    if overflow(-1) < overflow(1):
                        nx, ny = -nx, -ny
                label_offset = (gap*nx, gap*ny + (up-down)/2)
            self.txt(
                lx + label_offset[0], ly + label_offset[1], label,
                size=label_size, weight=weight, color=col, align="middle",
                mono=label_mono, math=label_math, pill=label_pill,
            )

    def self_loop(
        self, cx, cy, r, angle_deg=90, spread_deg=26, loop_size=46,
        kind="data", arrow=True, sw=None,
        label=None, label_gap=16, label_size=12, label_color=None, label_mono=True,
    ):
        """Draw a clean cubic Bezier self-loop on a circular state/graph node."""
        a_start = math.radians(angle_deg + spread_deg)
        a_end = math.radians(angle_deg - spread_deg)
        sx, sy = cx + math.cos(a_start) * (r + 1.2), cy + math.sin(a_start) * (r + 1.2)
        ex, ey = cx + math.cos(a_end) * (r + 2.2), cy + math.sin(a_end) * (r + 2.2)

        c1_ang = math.radians(angle_deg + spread_deg * 1.55)
        c2_ang = math.radians(angle_deg - spread_deg * 1.55)
        c_rad = r + loop_size * 1.15
        c1x, c1y = cx + math.cos(c1_ang) * c_rad, cy + math.sin(c1_ang) * c_rad
        c2x, c2y = cx + math.cos(c2_ang) * c_rad, cy + math.sin(c2_ang) * c_rad

        d = f"M{sx:.1f} {sy:.1f} C{c1x:.1f} {c1y:.1f}, {c2x:.1f} {c2y:.1f}, {ex:.1f} {ey:.1f}"
        self.wire(d, kind=kind, arrow=arrow, sw=sw)

        if label is not None:
            ax = 0.125 * sx + 0.375 * c1x + 0.375 * c2x + 0.125 * ex
            ay = 0.125 * sy + 0.375 * c1y + 0.375 * c2y + 0.125 * ey
            rad = math.radians(angle_deg)
            lx = ax + math.cos(rad) * label_gap
            ly = ay + math.sin(rad) * label_gap + (4 if math.sin(rad) >= 0 else 0)
            col = label_color or WIRE_STYLES.get(kind, WIRE_STYLES["data"])[0]
            self.txt(lx, ly, label, size=label_size, weight=self._label_weight, color=col, align="middle", mono=label_mono)

    def panel_arrow(self, cx, cy, length=24, kind="bw_mid"):
        """Minimalist inter-panel transition arrow (`->`) for multi-stage progressions."""
        self.wire(f"M{cx - length / 2:.1f} {cy:.1f} H{cx + length / 2:.1f}", kind=kind, arrow=True, sw=1.7)

    # ==========================================================================
    # Panels, Containers & Headers
    # ==========================================================================
    def domain_panel(self, x, y, w, h, title=None, tag=None, tone="white", dash=None, rx=0, title_size=13, tag_size=12):
        tones = {
            "white": (PAPER, SUBTLE, INK, MUTED),
            "side":  (SURFACE, SUBTLE, INK, MUTED),
            "blue":  (BLUE_SOFT, BLUE, BLUE, BLUE),
            "bw":    (PAPER, BW_GRID, BW_INK, BW_MID),
        }
        fill, stroke, tcol, rcol = tones[_style_key("domain_panel", tone, tones, "white")]
        self.rect(self.bg, x, y, w, h, fill=fill, stroke=stroke, sw=1.2, rx=rx, dash=dash, role="group")
        if _has_label(title):
            self.txt(x + 12, y + 22, title, size=title_size, weight=self._module_weight, color=tcol)
        if _has_label(tag):
            self.txt(x + w - 12, y + 21, tag, size=tag_size, weight=self._label_weight, color=rcol, align="end", mono=not _has_cjk(tag))

    def panel_header(self, cx, y, title, size=14.5, color=None):
        """Borderless floating sub-panel title for multi-panel textbook diagrams."""
        col = color or (BW_INK if self.mode == "bw" else INK)
        self.txt(cx, y, title, size=size, weight=self._module_weight, color=col, align="middle")

    # ==========================================================================
    # Universal Structural Blocks, Tables, Matrices, Arrays & Bit-Fields
    # ==========================================================================
    def clk_tick(self, cx, by, size=5.5, stroke=INK):
        self.poly(
            self.nodes,
            f"{cx-size:.1f},{by:.1f} {cx:.1f},{by-size*1.25:.1f} {cx+size:.1f},{by:.1f}",
            fill=PAPER, stroke=stroke, sw=1.25, role="clk",
        )

    def block(
        self, x, y, w, h, title, sub=None, lines=None, kind="hw",
        rx=0, clk=False, title_size=13, sub_size=12, line_size=12, *, outline=None, ports=None,
    ):
        """Draw a styled block. Optional outline vertices use local unit-square coordinates."""
        styles = {
            "hw":     (PAPER,       INK,    1.65, None,  INK),
            "reg":    (SURFACE_ALT, INK,    1.60, None,  INK),
            "ctrl":   (BLUE_SOFT,   BLUE,   1.60, None,  BLUE),
            "blue":   (BLUE_SOFT,   BLUE,   1.65, None,  BLUE),
            "red":    (RED_SOFT,    RED,    1.60, None,  RED),
            "green":  (GREEN_SOFT,  GREEN,  1.55, None,  GREEN),
            "cyan":   (CYAN_SOFT,   CYAN,   1.55, None,  CYAN),
            "amber":  (AMBER_SOFT,  AMBER,  1.55, None,  AMBER),
            "muted":  (SURFACE,     SUBTLE, 1.35, "5 3", TEXT),
            "bw":     (PAPER,       BW_INK, 1.55, None,  BW_INK),
            "bw_alt": (SURFACE_ALT, BW_INK, 1.55, None,  BW_INK),
            "bw_inv": (BW_INK,      BW_INK, 1.55, None,  PAPER),
        }
        fill, stroke, sw, dash, tcol = styles[_style_key("block", kind, styles, "hw")]
        title_size, sub_size, line_size = map(self._calib_size, (title_size, sub_size, line_size))
        has_sub = _has_label(sub)
        sub_mono = has_sub and not _has_cjk(sub)
        if w is None:
            widths = [self.measure_text(title, title_size, self._module_weight, auto_scale=False)[0]]
            if has_sub:
                widths.append(self.measure_text(sub, sub_size, self._label_weight, sub_mono, auto_scale=False)[0])
            for item in lines or ():
                text = item[0] if isinstance(item, tuple) else item
                mono = isinstance(item, tuple) and len(item) > 2 and item[2]
                widths.append(self.measure_text(text, line_size,
                              self._label_weight if mono else self._body_weight, mono, auto_scale=False)[0])
            w = math.ceil(max(widths) + 24)
        line_step = line_size + 5.5
        content_h = title_size + (sub_size + 5.5 if has_sub else 0)
        if lines:
            content_h += 8 + len(lines) * line_step
        if h is None:
            h = max(44 if has_sub else 36, math.ceil(content_h + 12)) + (10 if clk else 0)
        points = None
        if outline is not None:
            vertices = list(outline)
            if len(vertices) < 3 or any(not (0 <= u <= 1 and 0 <= v <= 1) for u, v in vertices):
                raise ValueError("outline needs at least three (u, v) vertices in [0, 1]")
            area2 = sum(u * vertices[i-1][1] - v * vertices[i-1][0] for i, (u, v) in enumerate(vertices))
            if abs(area2) < 1e-12:
                raise ValueError("outline must enclose a nonzero area")
            points = [(x + u * w, y + v * h) for u, v in vertices]
        # Resolve all ports before emitting any part of the shape.
        result = anchors(x, y, w, h, points, ports, rx, include_box=True)
        if points is None:
            self.rect(self.nodes, x, y, w, h, fill=fill, stroke=stroke, sw=sw, rx=rx, dash=dash, role="box")
        else:
            self.poly(self.nodes, points, fill=fill, stroke=stroke, sw=sw, dash=dash, role="box")
            x, y, w, h = (result[k] for k in ("x", "y", "w", "h"))
        cx = x + w / 2.0
        usable_h = h - (10 if clk else 0)
        n_lines = len(lines) if lines else 0
        if not has_sub and not lines:
            self.txt(cx, y + usable_h / 2.0 + title_size * 0.35, title, size=title_size, weight=self._module_weight, color=tcol, align="middle", auto_scale=False)
        else:
            # Center a title/subtitle pair even in compact headers. A fixed first
            # baseline of 18 px pushes descenders into the border at height 36.
            baseline = (usable_h - content_h) / 2.0 + title_size * 0.84
            cur_y = y + (max(18, baseline) if n_lines else baseline)
            self.txt(cx, cur_y, title, size=title_size, weight=self._module_weight, color=tcol, align="middle", auto_scale=False)
            if has_sub:
                cur_y += sub_size + 5.5
                scol = PAPER if kind == "bw_inv" else MUTED
                self.txt(cx, cur_y, sub, size=sub_size, weight=self._label_weight, color=scol, align="middle", mono=sub_mono, auto_scale=False)
            if lines:
                div_y = cur_y + 7.0
                # The rectangular divider could cross a sloping or concave outline.
                if outline is None:
                    self.line(self.nodes, x + 8, div_y, x + w - 8, div_y, stroke=BORDER, sw=0.9, role="divider")
                cur_y = div_y + line_size + 4.5
                for item in lines:
                    if isinstance(item, tuple):
                        s, col, is_mono = item[0], item[1], (item[2] if len(item) > 2 else False)
                    else:
                        s, col, is_mono = item, PAPER if kind == "bw_inv" else TEXT, False
                    self.txt(cx, cur_y, s, size=line_size, weight=self._label_weight if is_mono else self._body_weight, color=col, align="middle", mono=is_mono, auto_scale=False)
                    cur_y += line_step
        if clk:
            self.clk_tick(*result["bottom"], size=5.5)
        return result

    def table_block(
        self, x, y, cols, rows, hdr_h=28, row_h=30,
        header_fill=HDR_DARK, header_text=None, highlight_rows=None,
        hdr_size=12, cell_size=12, mono=None, grid_color=TEXT,
    ):
        """Structured lookup table (BTB, Page Table, TLB, Symbol Table, Routing Table).

        cols: list of (width, header_label)
        rows: list of sequences of cell strings (length == len(cols))
        header_fill: HDR_DARK by default. Use BLUE_SOLID for a deep blue header with white text.
        header_text: auto-selected (PAPER on dark fill, INK on light fill) when None.
        highlight_rows: dict {row_idx: (bg_fill, text_color)}. Selected rows use bold text.
        Returns dict with x/y/w/h, anchors (left/right/top/bottom), row_cys and col_xs.
        """
        cols = list(cols)
        rows = _checked_rows(rows, len(cols))
        highlight_rows = highlight_rows or {}
        if any(i not in range(len(rows)) for i in highlight_rows):
            raise ValueError("Selected row index is outside the table")
        h_sz = self._calib_size(hdr_size)
        c_sz = self._calib_size(cell_size)
        header_text = _on_fill(header_fill, header_text)

        def _is_mono(text):
            return (not _has_cjk(text)) if mono is None else mono

        for i, (width, header) in enumerate(cols):
            if width is None:
                widths = [self.measure_text(header, h_sz, 700, _is_mono(header), auto_scale=False)[0]]
                widths.extend(self.measure_text(row[i], c_sz,
                              700 if j in highlight_rows else self._body_weight, _is_mono(row[i]), auto_scale=False)[0]
                              for j, row in enumerate(rows))
                cols[i] = (math.ceil(max(widths) + 18), header)
        if hdr_h is None:
            hdr_h = math.ceil(h_sz * 1.25 + 12)
        if row_h is None:
            row_h = math.ceil(c_sz * 1.25 + 12)

        total_w = sum(cw for cw, _ in cols)
        total_h = hdr_h + len(rows) * row_h

        cx = x
        col_xs = []
        for cw, nm in cols:
            self.rect(self.nodes, cx, y, cw, hdr_h, fill=header_fill, stroke="none", sw=0, role="table_hdr")
            self.txt(cx + cw / 2.0, y + hdr_h / 2.0 + h_sz * 0.35, nm, size=h_sz, weight=700, color=header_text, align="middle", mono=_is_mono(nm), auto_scale=False)
            col_xs.append((cx, cx + cw))
            cx += cw
        row_cys = []
        for ri, rv in enumerate(rows):
            ry = y + hdr_h + ri * row_h
            row_cys.append(ry + row_h / 2.0)
            is_dots = all(str(v).strip() in ("⋮", "...", "…") for v in rv)
            bg_fill, t_col = highlight_rows.get(ri, (PAPER, MUTED if is_dots else INK))
            row_weight = 700 if ri in highlight_rows else self._body_weight
            cx = x
            for ci, (cw, _) in enumerate(cols):
                self.rect(self.nodes, cx, ry, cw, row_h, fill=bg_fill, stroke="none", sw=0, role="box")
                self.txt(cx + cw / 2.0, ry + row_h / 2.0 + c_sz * 0.35, rv[ci], size=c_sz, weight=row_weight, color=t_col, align="middle", mono=_is_mono(rv[ci]), auto_scale=False)
                cx += cw

        # Column separators inside light headers; unbroken fill inside dark headers
        if not _is_dark(header_fill):
            for _, x2 in col_xs[:-1]:
                self.line(self.nodes, x2, y, x2, y + hdr_h, stroke=grid_color, sw=1.0, role="divider")
        # Near-black crisp internal body gridlines (finer than the outer INK frame)
        for _, x2 in col_xs[:-1]:
            self.line(self.nodes, x2, y + hdr_h, x2, y + total_h, stroke=grid_color, sw=1.0, role="divider")
        for ri in range(1, len(rows)):
            ry = y + hdr_h + ri * row_h
            self.line(self.nodes, x, ry, x + total_w, ry, stroke=grid_color, sw=1.0, role="divider")
        # Crisp header bottom separator & outer table frame
        self.line(self.nodes, x, y + hdr_h, x + total_w, y + hdr_h, stroke=INK, sw=1.4, role="divider")
        self.rect(self.nodes, x, y, total_w, total_h, fill="none", stroke=INK, sw=1.55, role="table_frame")

        res = anchors(x, y, total_w, total_h, include_box=True)
        res.update(row_cys=row_cys, col_xs=col_xs)
        return res

    def matrix(
        self, x, y, cell_size, row_labels, col_labels, values,
        shade_pred=None, shade_fill=BW_SOFT, border_color=BW_GRID, label_color=BW_MID,
        text_size=13, label_size=13, *, shade_text=None,
    ):
        """Crisp textbook matrix (distance / adjacency / DP matrix) with outer row/col indices."""
        n_rows, n_cols = len(row_labels), len(col_labels)
        values = _checked_rows(values, n_cols, n_rows)
        t_sz, l_sz = self._calib_size(text_size), self._calib_size(label_size)
        for j, cl in enumerate(col_labels):
            self.txt(x + (j + 0.5) * cell_size, y - 9, cl, size=l_sz, weight=self._body_weight, color=label_color, align="middle", auto_scale=False)
        for i, rl in enumerate(row_labels):
            self.txt(x - 11, y + (i + 0.5) * cell_size + l_sz * 0.35, rl, size=l_sz, weight=self._body_weight, color=label_color, align="end", auto_scale=False)
            for j in range(n_cols):
                val = values[i][j]
                shaded = shade_pred(i, j, val) if shade_pred else False
                self.rect(
                    self.nodes, x + j * cell_size, y + i * cell_size, cell_size, cell_size,
                    fill=shade_fill if shaded else PAPER, stroke=border_color, sw=0.95, role="box",
                )
                self.txt(
                    x + (j + 0.5) * cell_size, y + (i + 0.5) * cell_size + t_sz * 0.35,
                    val, size=t_sz, weight=self._body_weight,
                    color=_on_fill(shade_fill, shade_text, BW_INK) if shaded else BW_INK,
                    align="middle", auto_scale=False,
                )
        w, h = n_cols * cell_size, n_rows * cell_size
        return anchors(x, y, w, h, include_box=True)

    def array_strip(
        self, x, y, cell_w, cell_h, values, indices=None,
        highlight=None, rx=0, gap=0, val_size=14, idx_size=12,
    ):
        """Horizontal array / buffer / cache-line strip with optional indices above."""
        highlight = highlight or {}
        v_sz, i_sz = self._calib_size(val_size), self._calib_size(idx_size)
        centers = []
        styles = {
            None: (PAPER, INK, INK, False),
            "inv": (BW_INK, BW_INK, PAPER, True),
            "soft": (BW_SOFT, BW_INK, BW_INK, True),
            "blue": (BLUE_TINT, BLUE, BLUE, True),
            "red": (RED_SOFT, RED, RED, True),
            "green": (GREEN_SOFT, GREEN, GREEN, True),
            "cyan": (CYAN_SOFT, CYAN, CYAN, True),
            "amber": (AMBER_SOFT, AMBER, AMBER, True),
        }
        # Paint highlighted outlines last so adjacent plain cells cannot cover a shared edge.
        highlights = []
        for i, v in enumerate(values):
            cx_left = x + i * (cell_w + gap)
            cx_mid = cx_left + cell_w / 2.0
            centers.append(cx_mid)
            style = highlight.get(i)
            layer = highlights if gap == 0 and style is not None else self.nodes
            if not isinstance(style, tuple):
                style = styles[_style_key("array_strip", style, styles, None)]
            fill, stroke, tcol, bold = style
            self.rect(layer, cx_left, y, cell_w, cell_h, fill=fill, stroke=stroke, sw=1.45, rx=rx, role="box")
            self.txt(cx_mid, y + cell_h / 2.0 + v_sz * 0.35, v, size=v_sz, weight=700 if bold else self._body_weight, color=tcol, align="middle", mono=not _has_cjk(v), auto_scale=False)
            if indices is not None and i < len(indices):
                self.txt(cx_mid, y - 8, indices[i], size=i_sz, weight=self._body_weight, color=MUTED, align="middle", mono=True, auto_scale=False)
        self.nodes.extend(highlights)
        return centers

    def bit_row(self, x, y, h, fields, bit_y_offset=-6, label_size=12.5, val_size=12,
                bit_size=11.5, mono=None, *, val_color=None, name_color=None):
        """Proportional bit-field / packet-header / instruction-format strip.

        fields: list of (width, bit_range, field_name[, value[, fill_color[, value_color]]])
        """
        cx = x
        spans = []
        l_sz = self._calib_size(label_size)
        v_sz = self._calib_size(val_size)
        b_sz = self._calib_size(bit_size)
        for item in fields:
            fw, bits_s, name = item[0], item[1], item[2]
            val = item[3] if len(item) > 3 else ""
            fl = item[4] if len(item) > 4 else PAPER
            self.rect(self.nodes, cx, y, fw, h, fill=fl, stroke=INK, sw=1.5, role="box")
            if _has_label(bits_s):
                self.txt(cx + fw / 2.0, y + bit_y_offset, bits_s, size=b_sz, weight=self._label_weight, color=MUTED, align="middle", mono=True, auto_scale=False)
            n_mono = (not _has_cjk(name)) if mono is None else mono
            if _has_label(val):
                v_mono = (not _has_cjk(val)) if mono is None else mono
                self.txt(cx + fw / 2.0, y + h * 0.42, name, size=l_sz, weight=self._module_weight, color=_on_fill(fl, name_color), align="middle", mono=n_mono, auto_scale=False)
                color = item[5] if len(item) > 5 and item[5] is not None else val_color
                self.txt(cx + fw / 2.0, y + h * 0.80, val, size=v_sz, weight=self._label_weight, color=_on_fill(fl, color, TEXT), align="middle", mono=v_mono, auto_scale=False)
            else:
                self.txt(cx + fw / 2.0, y + h / 2.0 + l_sz * 0.35, name, size=l_sz, weight=self._module_weight, color=_on_fill(fl, name_color), align="middle", mono=n_mono, auto_scale=False)
            spans.append((cx, cx + fw))
            cx += fw
        return spans

    def chevron(self, x, y, w, h, title, sub=None, tip=10, first=False, fill=SURFACE_ALT, stroke=INK, tcol=None, scol=None, sw=1.4, title_size=12.5, sub_size=11.5):
        t_sz, s_sz = self._calib_size(title_size), self._calib_size(sub_size)
        tcol = _on_fill(fill, tcol)
        scol = _on_fill(fill, scol, MUTED)
        if first:
            pts = f"{x:.1f},{y:.1f} {x+w-tip:.1f},{y:.1f} {x+w:.1f},{y+h/2:.1f} {x+w-tip:.1f},{y+h:.1f} {x:.1f},{y+h:.1f}"
            cx = x + (w - tip * 0.35) / 2.0
        else:
            pts = f"{x:.1f},{y:.1f} {x+w-tip:.1f},{y:.1f} {x+w:.1f},{y+h/2:.1f} {x+w-tip:.1f},{y+h:.1f} {x:.1f},{y+h:.1f} {x+tip:.1f},{y+h/2:.1f}"
            cx = x + w / 2.0 + tip * 0.12
        self.poly(self.nodes, pts, fill=fill, stroke=stroke, sw=sw, role="box")
        if _has_label(sub):
            self.txt(cx, y + h * 0.43, title, size=t_sz, weight=self._module_weight, color=tcol, align="middle", auto_scale=False)
            self.txt(cx, y + h * 0.78, sub, size=s_sz, weight=self._label_weight, color=scol, align="middle", mono=not _has_cjk(sub), auto_scale=False)
        else:
            self.txt(cx, y + h / 2.0 + t_sz * 0.35, title, size=t_sz, weight=self._module_weight, color=tcol, align="middle", auto_scale=False)

    def span_bracket(self, x1, x2, y, label, above=True, color=INK, size=12, mono=False, sw=1.5):
        sz = self._calib_size(size)
        tick = 5 if above else -5
        self.line(self.nodes, x1 + 2, y, x2 - 2, y, stroke=color, sw=sw, role="bracket")
        self.line(self.nodes, x1 + 2, y, x1 + 2, y + tick, stroke=color, sw=sw, role="bracket")
        self.line(self.nodes, x2 - 2, y, x2 - 2, y + tick, stroke=color, sw=sw, role="bracket")
        ty = y - 6 if above else y + sz + 5
        self.txt((x1 + x2) / 2.0, ty, label, size=sz, weight=self._module_weight, color=color, align="middle", mono=mono, auto_scale=False)

    def break_mark(self, cx, y_top, y_bot, fill=PAPER, stroke=INK):
        for yy in (y_top, y_bot):
            self.rect(self.junctions, cx - 4.2, yy - 1.8, 8.4, 3.6, fill=fill, stroke="none", sw=0, role="break")
            self.line(self.junctions, cx - 5, yy + 5, cx - 1, yy - 5, stroke=stroke, sw=1.6, role="break")
            self.line(self.junctions, cx + 1, yy + 5, cx + 5, yy - 5, stroke=stroke, sw=1.6, role="break")

    def break_mark_v(self, cy, x_left, x_right, fill=PAPER, stroke=INK):
        for xx in (x_left, x_right):
            self.rect(self.junctions, xx - 1.8, cy - 4.2, 3.6, 8.4, fill=fill, stroke="none", sw=0, role="break")
            self.line(self.junctions, xx - 5, cy - 1, xx + 5, cy - 5, stroke=stroke, sw=1.6, role="break")
            self.line(self.junctions, xx - 5, cy + 5, xx + 5, cy + 1, stroke=stroke, sw=1.6, role="break")

    # ==========================================================================
    # Graph, Tree & Finite State Machine Primitives
    # ==========================================================================
    def graph_node(self, cx, cy, r, label, style="white", sw=1.45, size=13, mono=False, bold=False):
        styles = {
            "white":     (PAPER,       BW_INK,  BW_INK),
            "filled":    (BW_INK,      BW_INK,  PAPER),
            "gray":      (SURFACE_ALT, BW_INK,  BW_INK),
            "muted":     (PAPER,       BW_MID,  BW_MID),
            "blue":      (BLUE_SOFT,   BLUE,    BLUE),
            "blue_tint": (BLUE_TINT,   BLUE,    BLUE),
            "blue_mid":  (BLUE_MID,    BLUE,    BLUE),
            "red":       (RED_SOFT,    RED,     RED),
            "green":     (GREEN_SOFT,  GREEN,   GREEN),
            "cyan":      (CYAN_SOFT,   CYAN,    CYAN),
            "amber":     (AMBER_SOFT,  AMBER,   AMBER),
        }
        fill, stroke, tcol = styles[_style_key("graph_node", style, styles, "white")]
        sz = self._calib_size(size)
        self.circle(self.nodes, cx, cy, r, fill=fill, stroke=stroke, sw=sw, role="node")
        self.txt(cx, cy + sz * 0.35, label, size=sz, weight=700 if (bold or style == "filled") else self._body_weight, color=tcol, align="middle", mono=mono, auto_scale=False)
        return anchors(cx-r, cy-r, 2*r, 2*r, include_box=True)

    def fsm_node(self, cx, cy, r, code, label=None, style="white", double=False, code_size=14.5, label_size=12):
        styles = {
            "white":     (PAPER,       INK,   INK),
            "gray":      (SURFACE_ALT, INK,   INK),
            "blue":      (BLUE_SOFT,   BLUE,  BLUE),
            "blue_tint": (BLUE_TINT,   BLUE,  BLUE),
            "blue_mid":  (BLUE_MID,    BLUE,  BLUE),
            "red":       (RED_SOFT,    RED,   RED),
            "green":     (GREEN_SOFT,  GREEN, GREEN),
            "cyan":      (CYAN_SOFT,   CYAN,  CYAN),
            "amber":     (AMBER_SOFT,  AMBER, AMBER),
        }
        fill, stroke, ccol = styles[_style_key("fsm_node", style, styles, "white")]
        c_sz, l_sz = self._calib_size(code_size), self._calib_size(label_size)
        self.circle(self.nodes, cx, cy, r, fill=fill, stroke=stroke, sw=1.8, role="node")
        if double:
            self.circle(self.nodes, cx, cy, r - 4.5, fill="none", stroke=stroke, sw=1.2, role="node_inner")
        if _has_label(label):
            self.txt(cx, cy - l_sz * 0.25, code, size=c_sz, weight=700, color=ccol, align="middle", mono=not _has_cjk(code), auto_scale=False)
            self.txt(cx, cy + l_sz * 1.15, label, size=l_sz, weight=self._label_weight, color=TEXT, align="middle", auto_scale=False)
        else:
            self.txt(cx, cy + c_sz * 0.35, code, size=c_sz, weight=700, color=ccol, align="middle", mono=not _has_cjk(code), auto_scale=False)
        return anchors(cx-r, cy-r, 2*r, 2*r, include_box=True)

    # ==========================================================================
    # Space-Time / Execution Timeline Primitives
    # ==========================================================================
    def time_grid(self, x0, top_y, n_cols, col_w, grid_h, labels=None, axis_label=..., axis_y=18):
        """Top timeline axis + column headers + vertical dashed cycle gridlines."""
        ax_x2 = x0 + n_cols * col_w + 4
        self.wire(f"M{x0:.1f} {axis_y:.1f} H{ax_x2:.1f}", kind="aux", arrow=True, sw=1.25, layer=self.grid, role="axis")
        if axis_label is ...:
            axis_label = "Clock cycle" if self.lang == "en" else "时钟周期"
        if axis_label:
            self.txt(x0 - 10, axis_y + 4, axis_label, size=12, weight=self._label_weight, color=MUTED, align="end")
        col_labels = labels or [f"C{c}" for c in range(1, n_cols + 1)]
        for i in range(n_cols + 1):
            gx = x0 + i * col_w
            self.line(self.grid, gx, top_y, gx, top_y + grid_h, stroke=GRID, sw=0.95, dash="3 3", role="wire-grid")
            if i < n_cols:
                self.txt(gx + col_w / 2.0, axis_y + 19, col_labels[i], size=12, weight=700, color=TEXT, align="middle", mono=True)

    def _stage_label(self, cx, cy, label, color, label_size, mono):
        # Keep Latin stage codes in the same face when a CJK status is appended.
        if mono is None:
            mono = not _has_cjk(label) or bool(re.search(r"[A-Za-z]", str(label)))
        sz = self._calib_size(label_size)
        self.txt(cx, cy + sz * 0.35, label, size=sz, weight=700, color=color,
                 align="middle", mono=mono, auto_scale=False)

    def stage_box(self, cx, cy, label, w=48, h=32, fill=PAPER, stroke=INK, txt_color=None, dashed=False, hatch=None,
                  *, label_size=12.5, mono=None):
        x, y = cx - w / 2.0, cy - h / 2.0
        use_fill = f"url(#{hatch})" if hatch else fill
        self.rect(self.nodes, x, y, w, h, fill=use_fill, stroke=stroke, sw=1.35, dash="4 2.5" if dashed else None, role="box")
        self._stage_label(cx, cy, label, _on_fill(use_fill, txt_color), label_size, mono)
        return anchors(x, y, w, h, include_box=True)

    def split_cell(self, cx, cy, label="Reg", shade="none", shade_fill=GREEN_SOFT, w=48, h=32,
                   *, label_size=12.5, mono=None):
        """Half-shaded cell (e.g. write in 1st half-cycle, read in 2nd half-cycle)."""
        x, y = cx - w / 2.0, cy - h / 2.0
        self.rect(self.nodes, x, y, w, h, fill=PAPER, stroke="none", sw=0, role="shade")
        if shade == "left":
            self.rect(self.nodes, x, y, w / 2.0, h, fill=shade_fill, stroke="none", sw=0, role="shade")
        elif shade == "right":
            self.rect(self.nodes, cx, y, w / 2.0, h, fill=shade_fill, stroke="none", sw=0, role="shade")
        if shade in ("left", "right"):
            self.line(self.nodes, cx, y, cx, y + h, stroke=GRID, sw=0.85, role="divider")
        self.rect(self.nodes, x, y, w, h, fill="none", stroke=INK, sw=1.35, role="box")
        self._stage_label(cx, cy, label, INK, label_size, mono)
        return anchors(x, y, w, h, include_box=True)

    # ==========================================================================
    # Hardware / Circuit Symbols (MUX, ALU, Adder, Pipeline Reg, Gates)
    # ==========================================================================
    def pipe_reg(self, x, y, w, h, name, fields=None, hdr_size=12, field_size=11.5, header_fill=HDR_DARK, header_text=None):
        h_sz = self._calib_size(hdr_size)
        f_sz = self._calib_size(field_size)
        hdr_h = max(26, math.ceil(h_sz * 1.25 + 10))
        header_text = _on_fill(header_fill, header_text)
        self.rect(self.nodes, x, y, w, h, fill=SURFACE_ALT, stroke=INK, sw=1.65, role="box")
        self.rect(self.nodes, x, y, w, hdr_h, fill=header_fill, stroke=INK, sw=1.2, role="table_hdr")
        self.txt(x + w / 2.0, y + hdr_h / 2.0 + h_sz * 0.35, name, size=h_sz, weight=700, color=header_text, align="middle", mono=not _has_cjk(name), auto_scale=False)
        result = anchors(x, y, w, h, include_box=True)
        if fields:
            for idx, (fy, lbl) in enumerate(fields):
                result[f"in{idx+1}"] = (x, fy)
                result[f"out{idx+1}"] = (x+w, fy)
                lines = lbl if isinstance(lbl, (list, tuple)) else (lbl,)
                top_b = fy - (len(lines) - 1) * (f_sz * 0.56)
                if idx > 0:
                    self.line(self.nodes, x + 3, top_b - f_sz - 2, x + w - 3, top_b - f_sz - 2, stroke=BORDER, sw=0.9, role="divider")
                for li, line_s in enumerate(lines):
                    if _has_label(line_s):
                        self.txt(x + w / 2.0, top_b + li * (f_sz + 2.5), line_s, size=f_sz, weight=self._label_weight, color=TEXT, align="middle", mono=not _has_cjk(line_s), auto_scale=False)
        self.clk_tick(x + w / 2.0, y + h, size=5.5)
        return result

    def mux(self, x, y, w, h, inputs=None, title=None, title_in=False, orient="right", fill=PAPER, lbl_size=11.5, port_color=None, *, title_color=None):
        ins = min(10, h * 0.16) if orient in ("right", "left") else min(10, w * 0.15)
        if orient == "right":
            pts = [(x,y), (x+w,y+ins), (x+w,y+h-ins), (x,y+h)]
        elif orient == "left":
            pts = [(x,y+ins), (x+w,y), (x+w,y+h), (x,y+h-ins)]
        elif orient == "down":
            pts = [(x,y), (x+w,y), (x+w-ins,y+h), (x+ins,y+h)]
        elif orient == "up":
            pts = [(x+ins,y), (x+w-ins,y), (x+w,y+h), (x,y+h)]
        else:
            raise ValueError("mux orient must be right, left, up or down")
        self.poly(self.nodes, pts, fill=fill, stroke=INK, sw=1.65, role="box")
        result = anchors(x, y, w, h, pts, include_box=True)
        result["out"] = result[{"up":"top", "down":"bottom"}.get(orient, orient)]
        sz = self._calib_size(lbl_size)
        port_color = _on_fill(fill, port_color, MUTED)
        if inputs:
            for i, (pos, lbl) in enumerate(inputs, 1):
                result[f"in{i}"] = {"right": (x,pos), "left": (x+w,pos),
                                   "down": (pos,y), "up": (pos,y+h)}[orient]
                if orient == "right":
                    self.txt(x + 5, pos + sz * 0.35, lbl, size=sz, weight=600, color=port_color, align="start", mono=True, auto_scale=False)
                elif orient == "left":
                    self.txt(x + w - 5, pos + sz * 0.35, lbl, size=sz, weight=600, color=port_color, align="end", mono=True, auto_scale=False)
                elif orient == "down":
                    self.txt(pos, y + sz + 3, lbl, size=sz, weight=600, color=port_color, align="middle", mono=True, auto_scale=False)
                else:
                    self.txt(pos, y + h - 5, lbl, size=sz, weight=600, color=port_color, align="middle", mono=True, auto_scale=False)
        if _has_label(title):
            t_sz = self._calib_size(12)
            inside = title_in or orient in ("down", "up")
            title_color = _on_fill(fill if inside else PAPER, title_color, TEXT)
            if inside:
                tx = x + w * (0.64 if orient == "right" else (0.36 if orient == "left" else 0.5))
                ty = y + h / 2.0 + t_sz * 0.35
                self.txt(tx, ty, title, size=t_sz, weight=self._module_weight, color=title_color, align="middle", mono=not _has_cjk(title), auto_scale=False)
            else:
                self.txt(x + w / 2.0, y - 7, title, size=t_sz, weight=self._module_weight, color=title_color, align="middle", mono=not _has_cjk(title), auto_scale=False)
        return result

    def alu(self, x, y, w, h, title="ALU", sub=None, fill=PAPER, *, tcol=None, scol=None):
        tcol = _on_fill(fill, tcol)
        scol = _on_fill(fill, scol, MUTED)
        sl = h * 0.17
        ny1, ny2 = y + h * 0.36, y + h * 0.64
        nx = x + w * 0.22
        pts = [(x,y), (x+w,y+sl), (x+w,y+h-sl), (x,y+h),
               (x,ny2), (nx,y+h/2), (x,ny1)]
        self.poly(self.nodes, pts, fill=fill, stroke=INK, sw=1.7, role="box")
        cx = x + w * 0.58
        if _has_label(sub):
            t_sz, s_sz = self._calib_size(14), self._calib_size(12)
            self.txt(cx, y + h / 2.0 - 2, title, size=t_sz, weight=self._module_weight, color=tcol, align="middle", mono=not _has_cjk(title), auto_scale=False)
            self.txt(cx, y + h / 2.0 + s_sz + 3, sub, size=s_sz, weight=self._label_weight, color=scol, align="middle", auto_scale=False)
        else:
            t_sz = self._calib_size(13 if w < 56 else 15)
            self.txt(cx, y + h / 2.0 + t_sz * 0.35, title, size=t_sz, weight=self._module_weight, color=tcol, align="middle", mono=not _has_cjk(title), auto_scale=False)
        return anchors(x, y, w, h, pts, {"in1": ("left", .22), "in2": ("left", .78)}, include_box=True)

    def adder(self, x, y, w, h, label="+", sub=None):
        ins = min(8, h * 0.15)
        pts = [(x,y), (x+w,y+ins), (x+w,y+h-ins), (x,y+h)]
        self.poly(self.nodes, pts, fill=PAPER, stroke=INK, sw=1.65, role="box")
        if _has_label(sub):
            l_sz, s_sz = self._calib_size(16), self._calib_size(11.5)
            self.txt(x + w * 0.52, y + h / 2.0 - 1, label, size=l_sz, weight=700, color=INK, align="middle", mono=True, auto_scale=False)
            self.txt(x + w * 0.52, y + h / 2.0 + s_sz + 3, sub, size=s_sz, weight=self._label_weight, color=MUTED, align="middle", mono=not _has_cjk(sub), auto_scale=False)
        else:
            l_sz = self._calib_size(17)
            self.txt(x + w * 0.52, y + h / 2.0 + l_sz * 0.35, label, size=l_sz, weight=700, color=INK, align="middle", mono=True, auto_scale=False)
        return anchors(x, y, w, h, pts, {"in1": ("left", .25), "in2": ("left", .75)}, include_box=True)

    def cmp_circle(self, cx, cy, r=18, sym="==", kind="hw"):
        fill, stroke = _GATE_COLORS[_style_key("cmp_circle", kind, _GATE_COLORS, "hw")]
        sz = self._calib_size(13)
        self.circle(self.nodes, cx, cy, r, fill=fill, stroke=stroke, sw=1.65, role="node")
        self.txt(cx, cy + sz * 0.35, sym, size=sz, weight=700, color=stroke, align="middle", mono=True, auto_scale=False)
        return anchors(cx-r, cy-r, 2*r, 2*r, include_box=True)

    def and_gate(self, x, y, w=38, h=36, kind="hw"):
        fill, stroke = _GATE_COLORS[_style_key("and_gate", kind, _GATE_COLORS, "hw")]
        r = h / 2.0
        d = f"M{x:.1f} {y:.1f} H{x+w-r:.1f} A{r:.1f} {r:.1f} 0 0 1 {x+w-r:.1f} {y+h:.1f} H{x:.1f} Z"
        self.nodes.append(f'<path d="{d}" fill="{fill}" stroke="{stroke}" stroke-width="1.65" data-role="gate"/>')
        sz = self._calib_size(14)
        self.txt(x + w * 0.43, y + h / 2.0 + sz * 0.35, "&", size=sz, weight=700, color=stroke, align="middle", mono=True, auto_scale=False)
        result = anchors(x, y, w, h, ports={"in1": ("left", .25), "in2": ("left", .75)}, include_box=True)
        dx = max(0, r-w/2)
        offset = math.sqrt(max(0, r*r-dx*dx))
        result.update(top=(x+w/2, y+r-offset), bottom=(x+w/2, y+r+offset))
        return result

    # ==========================================================================
    # Sequence Diagrams, Flowcharts & Layered Stacks
    # ==========================================================================
    def lifeline(self, cx, top_y, bot_y, title, sub=None, box_w=114, box_h=None, kind="hw"):
        """Size the default header for calibrated text. Honor explicit dimensions."""
        if box_w is None:
            widths = [self.measure_text(title, 13, self._module_weight)[0]]
            if _has_label(sub):
                widths.append(self.measure_text(sub, 11.5, self._label_weight, not _has_cjk(sub))[0])
            box_w = math.ceil(max(widths) + 24)
        header = self.block(cx - box_w / 2.0, top_y, box_w, box_h, title,
                            sub=sub, kind=kind, title_size=13, sub_size=11.5)
        box_h = header["bottom"][1] - top_y
        self.line(self.grid, cx, top_y + box_h, cx, bot_y, stroke=SUBTLE, sw=1.25, dash="5 4", role="wire-grid")
        return {"cx": cx, "top": top_y + box_h, "bot": bot_y}

    def activation_bar(self, cx, y1, y2, w=12, fill=BLUE_SOFT, stroke=BLUE):
        """Execution/active interval bar centered on a sequence-diagram lifeline."""
        left, right = cx - w / 2.0, cx + w / 2.0
        self._activations.append((left, right, y1, y2))
        self.rect(self.nodes, left, y1, w, y2 - y1, fill=fill, stroke=stroke, sw=1.25, role="activation")

    def seq_flow(self, messages, top, *, gap=12, size=12, mono=False, kind="data",
                 pill=True, obstacles=()):
        """Stack ordered horizontal messages below top, returning their arrow y positions."""
        if gap < 0:
            raise ValueError("Use a nonnegative row gap")
        reserved = sorted(obstacles, key=lambda b: b[1])
        bars = [(a, t, b-a, bottom-t) for a,b,t,bottom in self._activations]
        sz = self._calib_size(size)
        rows = []
        for x1, x2, label in messages:
            if x1 == x2:
                raise ValueError("Messages need distinct lifelines")
            left, right = sorted((x1, x2))
            width, up, down = self.measure_text(label, size, self._label_weight, mono)
            if pill:
                up, down = self._pill_extents(sz, up, down, self._measure is not None)
                width += 8
            # Reserve the full row for the caption, shaft and arrowhead.
            offset = down + 6
            start = top + gap
            for x, y, w, h in reserved:
                if x < right and x+w > left and y < start+up+offset+4+gap and y+h+gap > start:
                    start = y+h+gap
            y = start + up + offset
            if any(left < a and b < right and t-3 < y < bottom+3
                   for a,b,t,bottom in self._activations):
                raise ValueError(f"Intermediate activation blocks {label!r} at y={y:g}. Set its time manually.")
            cx = None
            if _has_label(label):
                # Use the measured caption baseline and keep both ends clear of bars.
                cx, _ = label_position([(left, y), (right, y)], width, up+down,
                                       bars+reserved, gap=6, above_only=True)
            rows.append((x1, x2, y, label, offset, cx))
            top = y + 4
        for x1, x2, y, label, offset, cx in rows:
            self.seq_msg(x1, x2, y, label, kind=kind, label_offset=-offset,
                         size=size, mono=mono, pill=pill, label_x=cx)
        return [row[2] for row in rows]

    def seq_msg(self, x1, x2, y, label, kind="data", arrow=True, label_offset=-7,
                size=12, mono=False, pill=True, *, y2=None, snap=True, weight=None, label_x=None):
        """Optional y2 marks arrival. Each end meets the bar active at its own time."""
        y2 = y if y2 is None else y2
        if x1 == x2:
            raise ValueError("Messages between distinct lifelines need different x coordinates")
        style = dict(size=size, weight=self._label_weight if weight is None else weight,
                     color=WIRE_STYLES.get(kind, WIRE_STYLES["data"])[0],
                     align="middle", mono=mono, pill=pill)
        width = 0
        if _has_label(label):
            # Freeze text metrics now, even if export happens outside font_metrics().
            width, ascent, descent = self.measure_text(label, size, style["weight"], mono)
            style["_metrics"] = (width, ascent, descent, self._measure is not None)
            if y != y2 and label_offset:
                extent = ascent if label_offset > 0 else descent
                label_offset = math.copysign(max(abs(label_offset), extent+3), label_offset)
        self._messages.append((x1, x2, y, y2, kind, arrow, snap, label, label_offset, style, width, label_x))

    def _sequence_layers(self):
        def facing_edge(x, y, rightward):
            active = sorted(((left, right) for left, right, top, bottom in self._activations
                             if top <= y <= bottom), reverse=not rightward)
            for left, right in active:
                if left <= x <= right:
                    x = right if rightward else left
            return x

        wires, labels = [], []
        for x1, x2, y, y2, kind, arrow, snap, label, offset, style, width, label_x in self._messages:
            if snap:
                forward = x1 < x2
                x1 = facing_edge(x1, y, forward)
                x2 = facing_edge(x2, y2, not forward)
                if (x2-x1) * (1 if forward else -1) <= 0:
                    raise ValueError(f"No space between activation bars for message {label!r} at y={y}")
            self.wire(f"M{x1:.1f} {y:.1f} L{x2:.1f} {y2:.1f}", kind=kind, arrow=arrow, layer=wires)
            if _has_label(label):
                # Keep a horizontal caption clear of the sloping line across its full width.
                cx = (x1+x2)/2 if label_x is None else label_x
                slope = (y2-y)/(x2-x1)
                if slope and offset:
                    offset += math.copysign(abs(slope)*(width/2+4), offset)
                self.txt(cx, y+slope*(cx-x1)+offset, label, layer=labels, **style)
        return wires, labels

    def diamond(self, cx, cy, w, h, title, sub=None, kind="hw", title_size=12.5, sub_size=11.5):
        """Decision diamond for flowcharts; returns bbox and vertex anchor coordinates."""
        styles = {
            **{key: (fill, ink, 1.6, ink) for key, (fill, ink) in _GATE_COLORS.items()},
            "bw":     (PAPER,       BW_INK, 1.55, BW_INK),
            "bw_alt": (SURFACE_ALT, BW_INK, 1.55, BW_INK),
        }
        fill, stroke, sw, tcol = styles[_style_key("diamond", kind, styles, "hw")]
        t_sz, s_sz = self._calib_size(title_size), self._calib_size(sub_size)
        pts = f"{cx:.1f},{cy-h/2:.1f} {cx+w/2:.1f},{cy:.1f} {cx:.1f},{cy+h/2:.1f} {cx-w/2:.1f},{cy:.1f}"
        self.poly(self.nodes, pts, fill=fill, stroke=stroke, sw=sw, role="box")
        if _has_label(sub):
            self.txt(cx, cy - 2, title, size=t_sz, weight=self._module_weight, color=tcol, align="middle", auto_scale=False)
            self.txt(cx, cy + s_sz + 3, sub, size=s_sz, weight=self._label_weight, color=MUTED, align="middle", mono=not _has_cjk(sub), auto_scale=False)
        else:
            self.txt(cx, cy + t_sz * 0.35, title, size=t_sz, weight=self._module_weight, color=tcol, align="middle", auto_scale=False)
        return {
            "x": cx - w / 2.0, "y": cy - h / 2.0, "w": w, "h": h,
            "top": (cx, cy - h / 2.0),
            "bottom": (cx, cy + h / 2.0),
            "left": (cx - w / 2.0, cy),
            "right": (cx + w / 2.0, cy),
        }

    def layer_stack(self, x, y, w, layers, layer_h=40, gap=6, title_size=13, sub_size=11.5):
        """Vertical protocol/architecture layer stack.

        layers: list of (title,) or (title, sub) or (title, sub, kind).
        Returns list of per-layer geometry dicts.
        """
        out = []
        for i, item in enumerate(layers):
            title = item[0]
            sub = item[1] if len(item) > 1 else None
            kind = item[2] if len(item) > 2 else "hw"
            ly = y + i * (layer_h + gap)
            self.block(x, ly, w, layer_h, title, sub=sub, kind=kind, title_size=title_size, sub_size=sub_size)
            cy = ly + layer_h / 2.0
            out.append({
                "x": x, "y": ly, "w": w, "h": layer_h, "cy": cy,
                "left": (x, cy), "right": (x + w, cy),
                "top": (x + w / 2.0, ly), "bottom": (x + w / 2.0, ly + layer_h),
            })
        return out

    # ==========================================================================
    # Compact Inline Legend
    # ==========================================================================
    def legend_bar(self, items, y=18, right_x=None, show_cross=False, *, cross_label=...):
        """Compact borderless inline legend: items = list of (wire_kind, label)."""
        if not items and not show_cross:
            return
        l_sz = self._calib_size(12)
        c_sz = self._calib_size(11.5)
        specs = []
        for kind, lbl in items:
            col = WIRE_STYLES.get(kind, WIRE_STYLES["data"])[0]
            w_est = 36 + self.measure_text(lbl, l_sz, self._label_weight, auto_scale=False)[0] + 18
            specs.append((kind, lbl, col, w_est))
        if show_cross:
            if cross_label is ...:
                cross_label = "Crossing / Junction" if self.lang == "en" else "无点交叉 / 实心相连"
            specs.append(("cross", cross_label, MUTED, 56 + self.measure_text(cross_label, c_sz, auto_scale=False)[0]))
        total_w = sum(s[3] for s in specs)
        rx = (self.w - 16) if right_x is None else right_x
        lx = rx - total_w + 10
        for st, lbl, col, w_est in specs:
            if st == "cross":
                self.line(self.bg, lx, y, lx + 12, y, stroke=INK, sw=1.3, role="legend")
                self.line(self.bg, lx + 6, y - 6, lx + 6, y + 6, stroke=INK, sw=1.3, role="legend")
                self.line(self.bg, lx + 20, y, lx + 32, y, stroke=INK, sw=1.3, role="legend")
                self.line(self.bg, lx + 26, y - 6, lx + 26, y + 6, stroke=INK, sw=1.3, role="legend")
                self.circle(self.bg, lx + 26, y, 2.3, fill=INK, stroke=INK, sw=0.5, role="legend")
                self.txt(lx + 38, y + c_sz * 0.35, lbl, size=c_sz, color=MUTED, auto_scale=False)
            else:
                directed = WIRE_STYLES.get(st, WIRE_STYLES["data"])[3] is not None
                self.wire(f"M{lx:.1f} {y:.1f} H{lx+28:.1f}", kind=st, arrow=directed, layer=self.bg, role="legend")
                self.txt(lx + 34, y + l_sz * 0.35, lbl, size=l_sz, weight=self._label_weight, color=col, auto_scale=False)
            lx += w_est
