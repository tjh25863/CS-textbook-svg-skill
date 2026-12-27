"""Units, inherited presentation attributes and SVG user-space transforms for static review."""

import math
import re

DEFAULT_MIN_PT = 6.0
TEXT_CONTRAST_HINT = 4.0  # Screen legibility heuristic, shared by the kit and auditor.
_NAMED_PAINTS = {
    "black": "#000", "silver": "#c0c0c0", "gray": "#808080", "white": "#fff",
    "maroon": "#800000", "red": "#f00", "purple": "#800080", "fuchsia": "#f0f",
    "green": "#008000", "lime": "#0f0", "olive": "#808000", "yellow": "#ff0",
    "navy": "#000080", "blue": "#00f", "teal": "#008080", "aqua": "#0ff",
    "orange": "#ffa500", "cyan": "#0ff", "magenta": "#f0f", "darkblue": "#00008b",
    "darkgray": "#a9a9a9", "lightgray": "#d3d3d3", "dimgray": "#696969",
    "slategray": "#708090", "darkslategray": "#2f4f4f", "whitesmoke": "#f5f5f5",
}
IDENTITY = (1, 0, 0, 1, 0, 0)
_UNITS = {"": 1, "px": 1, "pt": 96/72, "pc": 16, "mm": 96/25.4,
          "cm": 96/2.54, "in": 96, "q": 96/101.6}
_INHERITED = {"font-size", "text-anchor", "fill", "fill-opacity", "stroke-width",
              "stroke-linecap", "visibility", "marker-start", "marker-end"}
_LENGTHS = {"x", "y", "cx", "cy", "r", "rx", "ry", "width", "height", "stroke-width", "font-size",
            "x1", "y1", "x2", "y2"}


def paint_rgb(value):
    """Resolve supported solid SVG paints to 0–255 sRGB channels."""
    raw = (value or "").strip().lower().replace("grey", "gray")
    raw = _NAMED_PAINTS.get(raw, raw)
    if re.fullmatch(r"#[0-9a-f]{3}(?:[0-9a-f]{3})?", raw):
        digits = raw[1:]
        if len(digits) == 3:
            digits = "".join(c * 2 for c in digits)
        r, g, b = bytes.fromhex(digits)
    else:
        match = re.fullmatch(r"rgb\(([^()]*)\)", raw)
        if not match:
            return None
        body = match[1]
        fields = body.split(",") if "," in body else body.split()
        if len(fields) != 3:
            return None
        channels = []
        for field in fields:
            token = field.strip()
            try:
                n = float(token[:-1]) * 255 / 100 if token.endswith("%") else float(token)
            except ValueError:
                return None
            if not math.isfinite(n):
                return None
            channels.append(max(0, min(n, 255)))
        r, g, b = channels
    return r, g, b


def paint_luma(value):
    """Keep the original gamma-encoded brightness for monochrome export."""
    rgb = paint_rgb(value)
    if rgb is None:
        return None
    r, g, b = rgb
    return (0.2126 * r + 0.7152 * g + 0.0722 * b) / 255


def contrast_ratio(first, second):
    """Relative luminance contrast of two opaque sRGB triples."""
    def luminance(rgb):
        channels = (v / 255 for v in rgb)
        linear = (v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4 for v in channels)
        return sum(w * c for w, c in zip((.2126, .7152, .0722), linear))

    low, high = sorted((luminance(first), luminance(second)))
    return (high + .05) / (low + .05)


def length(value):
    number, unit = re.fullmatch(r"(.*?)([a-z]*)", str(value).lower().strip()).groups()
    if unit not in _UNITS or not math.isfinite(float(number)):
        raise ValueError(f"Unsupported SVG length {value!r}")
    return float(number) * _UNITS[unit]


def opacity(raw):
    """Resolve numeric and percentage opacity. Keep unresolved CSS visible for review."""
    value = raw.strip()
    try:
        level = float(value[:-1]) / 100 if value.endswith("%") else float(value)
    except ValueError:
        return 1.0
    return max(0.0, min(1.0, level)) if math.isfinite(level) else 1.0


def numbers(raw):
    return [float(v) for v in re.split(r"[\s,]+", raw.strip()) if v]


def apply(m, x, y):
    a, b, c, d, e, f = m
    return a*x+c*y+e, b*x+d*y+f


def inverse(m):
    a, b, c, d, e, f = m
    det = a*d - b*c
    if not det:
        raise ValueError("Singular transform")
    return d/det, -b/det, -c/det, a/det, (c*f-d*e)/det, (b*e-a*f)/det


def multiply(m, n):
    a, b, c, d, e, f = n
    linear = (*m[:4], 0, 0)
    return (*apply(linear, a, b), *apply(linear, c, d), *apply(m, e, f))


def transform(value):
    m = IDENTITY
    value = value.strip()
    while value:
        match = re.match(r"(\w+)\s*\(([^()]*)\)", value)
        if not match:
            raise ValueError(f"Invalid transform {value!r}")
        name, raw = match.groups()
        v = numbers(raw)
        if name == "matrix" and len(v) == 6:
            part = tuple(v)
        elif name == "translate" and len(v) in (1, 2):
            part = (1, 0, 0, 1, v[0], v[1] if len(v) == 2 else 0)
        elif name == "scale" and len(v) in (1, 2):
            part = (v[0], 0, 0, v[-1], 0, 0)
        elif name == "rotate" and len(v) in (1, 3):
            angle = math.radians(v[0])
            c, s = math.cos(angle), math.sin(angle)
            x, y = v[1:] or (0, 0)
            part = (c, s, -s, c, x-c*x+s*y, y-s*x-c*y)
        elif name in ("skewX", "skewY") and len(v) == 1:
            k = math.tan(math.radians(v[0]))
            part = (1, 0, k, 1, 0, 0) if name == "skewX" else (1, k, 0, 1, 0, 0)
        else:
            raise ValueError(f"Unsupported transform {match[0]!r}")
        m = multiply(m, part)
        value = value[match.end():].lstrip(" ,\r\n\t")
    return m


def visible_elements(root, warnings):
    """Yield drawable elements in paint order. Flag cases requiring browser layout."""
    def warn(reason):
        message = f"  [SVG-LIMIT] {reason}. Check the rendered SVG."
        if message not in warnings:
            warnings.append(message)

    def walk(el, parent, inherited, parent_alpha=1.):
        tag = el.tag.split("}")[-1]
        if tag in {"defs", "marker", "pattern", "clipPath", "mask", "symbol", "title",
                   "metadata", "desc", "script", "linearGradient", "radialGradient"}:
            return
        if tag == "style":
            if re.search(r"\b(?:font(?:-size)?|transform|display|text-anchor|visibility|[xy])\s*:", el.text or ""):
                warn("Stylesheet layout rules are not resolved statically")
            return
        if tag in ("use", "foreignObject", "switch") or (tag == "svg" and el is not root):
            warn(f"Skipped <{tag}> content")
            return
        style = dict(pair.split(":", 1) for pair in el.get("style", "").split(";") if ":" in pair)
        el.attrib.update({k.strip(): v.strip() for k, v in style.items()})
        alpha = parent_alpha * opacity(el.get("opacity", "1"))
        if el.get("display") == "none" or alpha == 0:
            return
        if parent_alpha != 1:
            el.set("opacity", str(alpha))
        for name, value in inherited.items():
            el.attrib.setdefault(name, value)
        try:
            if "transform" in style or el.get("transform-origin"):
                raise ValueError("CSS transforms require browser layout")
            m = multiply(parent, transform(el.get("transform", "")))
            if m[0]*m[3] == m[1]*m[2]:
                return  # A singular transform paints nothing.
            if tag == "g" and el.get("data-role") == "formula" and el.get("data-bbox"):
                if el.get("visibility") not in ("hidden", "collapse"):
                    yield el, m
                return
            if tag in ("svg", "g", "a"):
                attrs = {k: v for k, v in el.items() if k in _INHERITED}
                for child in el:
                    yield from walk(child, m, attrs, alpha)
                return
            if el.get("visibility") in ("hidden", "collapse") or tag not in (
                    "rect", "polygon", "circle", "text", "path", "line", "polyline", "ellipse"):
                return
            for name in _LENGTHS.intersection(el.attrib):
                el.set(name, str(length(el.get(name))))
            if tag == "text" and not el.get("data-scripts") and (el.get("dx") or el.get("dy") or any(
                    child.tag.endswith("textPath") or {"x", "y", "dx", "dy", "font-size"} & child.attrib.keys()
                    for child in el.iter() if child is not el)):
                warn("Positioned text spans or text paths are approximate")
            yield el, m
        except ValueError as exc:
            warn(f"Skipped <{tag}> with {exc}")

    yield from walk(root, IDENTITY, {})
