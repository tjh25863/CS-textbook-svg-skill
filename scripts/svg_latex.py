"""Optional vector math for trusted local generators. Never evaluate TeX read from an SVG."""

from functools import lru_cache
import math
from pathlib import Path
import re
import shutil
import subprocess
from tempfile import TemporaryDirectory
import xml.etree.ElementTree as ET

# dvisvgm reports big points (72/in), while LaTeX uses TeX points (72.27/in).
_BP = 72 / 72.27
_TEMPLATE = r"""\documentclass[10pt]{article}
\usepackage{amsmath,amssymb}
%s
\pagestyle{empty}
\begin{document}
\setbox0=\hbox{$%s
%s
$}
\typeout{SVGBASELINE=\the\ht0}
\shipout\box0
\end{document}
"""


def _run(args, directory):
    try:
        result = subprocess.run(args, cwd=directory, stdin=subprocess.DEVNULL,
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=30)
    except subprocess.TimeoutExpired as exc:
        raise ValueError(f"{Path(args[0]).name} exceeded 30 seconds") from exc
    log = result.stdout.decode("utf-8", errors="replace")
    if result.returncode:
        raise ValueError(f"{Path(args[0]).name} failed\n{log[-1200:].strip()}")
    return log


@lru_cache(maxsize=2)
def _tools(engine):
    if engine not in ("latex", "xelatex"):
        raise ValueError("Use latex or xelatex")
    tex, converter = shutil.which(engine), shutil.which("dvisvgm")
    if not tex or not converter:
        raise ValueError(f"Vector math requires {engine} and dvisvgm on PATH")
    with TemporaryDirectory() as work:
        miktex = "miktex" in _run([tex, "--version"], work).lower()
    return tex, converter, miktex


@lru_cache(maxsize=128)
def _compile(source, engine, preamble, display):
    """Cache size- and color-independent outlines in memory, never in the project."""
    if not source.strip():
        raise ValueError("Empty LaTeX formula")
    tex, converter, miktex = _tools(engine)
    style = r"\displaystyle" if display else r"\textstyle"
    args = [tex, "-no-shell-escape", "-interaction=nonstopmode", "-halt-on-error"]
    if miktex:
        args.append("-disable-installer")
    if engine == "xelatex":
        args.append("-no-pdf")
    with TemporaryDirectory(prefix="svg-math-") as work:
        folder = Path(work)
        (folder / "formula.tex").write_text(_TEMPLATE % (preamble, style, source), encoding="utf-8")
        log = _run([*args, "formula.tex"], folder)
        baseline = re.search(r"SVGBASELINE=([0-9.]+)pt", log)
        if not baseline or "Missing character:" in log:
            raise ValueError("Missing LaTeX baseline or glyph. Check the expression and fonts.")
        dvi = "formula.xdv" if engine == "xelatex" else "formula.dvi"
        _run([converter, "--no-fonts=1", "--no-specials", "--exact-bbox",
              "--output=formula.svg", dvi], folder)
        root = ET.parse(folder / "formula.svg").getroot()

    x, y, w, h = map(float, root.get("viewBox", "0 0 0 0").split())
    if w <= 0 or h <= 0:
        raise ValueError("Formula has no visible content")
    # Keep only standalone geometry. No page IDs, links, scripts or external resources.
    def geometry(el):
        tag = el.tag.rsplit("}", 1)[-1]
        if tag == "defs" and not len(el):
            return ""
        if tag not in ("g", "path", "rect"):
            raise ValueError(f"Unsupported dvisvgm output <{tag}>")
        el.tag = tag
        el.attrib.pop("id", None)
        if set(el.attrib) - {"d", "x", "y", "width", "height", "transform", "fill-rule"}:
            raise ValueError(f"Unexpected dvisvgm attributes on <{tag}>")
        for child in el:
            geometry(child)
        return ET.tostring(el, encoding="unicode")

    outlines = "".join(geometry(el) for el in root)
    return (x, y, w, h), float(baseline[1]) * _BP, outlines


def formula(source, size, engine, preamble, display):
    if not math.isfinite(size) or size <= 0:
        raise ValueError("Formula size must be positive")
    (x, y, w, h), baseline, paths = _compile(source, engine, preamble, display)
    scale = size / (10 * _BP)
    return w * scale, h * scale, (baseline-y) * scale, (x, y, scale, paths)


def place(x, y, source, size, color, align, valign, engine, preamble, display):
    """Return a self-contained group and its ink bounds in drawing coordinates."""
    if align not in ("start", "middle", "end") or valign not in ("baseline", "top", "middle", "bottom"):
        raise ValueError("Invalid formula alignment")
    w, h, ascent, (vx, vy, scale, paths) = formula(source, size, engine, preamble, display)
    left = x - {"start": 0, "middle": w/2, "end": w}[align]
    top = y - {"baseline": ascent, "top": 0, "middle": h/2, "bottom": h}[valign]
    attrs = {"data-role": "formula", "data-latex": source, "data-engine": engine,
             "data-display": str(bool(display)).lower(), "data-size": str(size),
             "data-bbox": f"{left} {top} {w} {h}", "fill": color, "aria-label": source}
    if preamble:
        attrs["data-preamble"] = preamble
    group = ET.Element("g", attrs)
    transform = f"translate({left} {top}) scale({scale}) translate({-vx} {-vy})"
    # Insert the validated paths without parsing or renaming them on every cache hit.
    prefix = ET.tostring(group, encoding="unicode", short_empty_elements=False)[:-4]
    svg = f'{prefix}<g transform="{transform}">{paths}</g></g>'
    return svg, {"x": left, "y": top, "w": w, "h": h, "baseline": top + ascent}
