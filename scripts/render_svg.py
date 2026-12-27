# -*- coding: utf-8 -*-
"""Render SVG diagrams to high-DPI PNG (plus optional grayscale PNG & embedded-font vector PDF)
via headless Chrome/Edge + Playwright, with real post-shaping DOM bbox & wire-occlusion checks
and optional automatic tight canvas cropping (--fit).

Usage:
  python render_svg.py fig1.svg [fig2.svg ...] [--scale 2] [--pdf] [--gray] [--fit] [--pad 18]
"""

import argparse
from contextlib import ExitStack, contextmanager
import math
import os
from pathlib import Path
import shutil
import sys
from tempfile import NamedTemporaryFile
import xml.etree.ElementTree as ET


if __package__:
    from .svg_cli import configure_output
    from .audit_svg import occlusion_errors
    from .svg_units import length, numbers
else:
    from svg_cli import configure_output
    from audit_svg import occlusion_errors
    from svg_units import length, numbers


class RenderUnavailable(RuntimeError):
    """Browser support is missing, so static checks can still run."""


class DomCheckError(ValueError):
    """Rendering finished, but the browser found layout issues."""


def fit_path(src, in_place=False):
    return src if in_place else src.with_name(src.stem + "_fit.svg")


def _find_browser():
    candidates = []
    if sys.platform == "win32":
        for base in (os.getenv("PROGRAMFILES", "C:/Program Files"),
                     os.getenv("PROGRAMFILES(X86)", "C:/Program Files (x86)"),
                     os.getenv("LOCALAPPDATA")):
            if base:
                candidates.extend([Path(base) / "Google/Chrome/Application/chrome.exe",
                                   Path(base) / "Microsoft/Edge/Application/msedge.exe"])
    elif sys.platform == "darwin":
        for base in (Path("/Applications"), Path.home() / "Applications"):
            candidates.extend([base / "Google Chrome.app/Contents/MacOS/Google Chrome",
                               base / "Microsoft Edge.app/Contents/MacOS/Microsoft Edge"])
    else:
        candidates.extend(Path("/usr/bin") / name for name in
                          ("google-chrome", "chromium", "chromium-browser"))
    for path in candidates:
        if path.is_file() and os.access(path, os.X_OK):
            return str(path)
    if sys.platform != "win32":
        for name in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser",
                     "microsoft-edge", "microsoft-edge-stable"):
            path = shutil.which(name)
            if path:
                return path
    return None


def _svg_dimensions(svg_path):
    root = ET.parse(svg_path).getroot()
    w = root.attrib.get("width")
    h = root.attrib.get("height")
    if w and h:
        try:
            return math.ceil(length(w)), math.ceil(length(h))
        except ValueError:
            pass  # Dimensions with physical units may have a usable viewBox.
    vb = numbers(root.get("viewBox", ""))
    if len(vb) == 4:
        return int(round(float(vb[2]))), int(round(float(vb[3])))
    return 780, 400


def _rewrite_svg_fit(svg_path, dest, bbox, pad=18.0):
    """Rewrite SVG width/height/viewBox and canvas-bg rect to tightly frame content bbox + pad."""
    ET.register_namespace("", "http://www.w3.org/2000/svg")
    tree = ET.parse(svg_path)
    root = tree.getroot()
    vx = round(bbox["x"] - pad, 1)
    vy = round(bbox["y"] - pad, 1)
    vw = max(1, math.ceil(bbox["width"] + 2.0 * pad))
    vh = max(1, math.ceil(bbox["height"] + 2.0 * pad))
    root.set("width", str(vw))
    root.set("height", str(vh))
    root.set("viewBox", f"{vx:.1f} {vy:.1f} {vw} {vh}")
    for el in root:
        tag = el.tag.split("}")[-1]
        if tag == "rect" and el.get("data-role") == "canvas-bg":
            el.set("x", f"{vx:.1f}")
            el.set("y", f"{vy:.1f}")
            el.set("width", str(vw))
            el.set("height", str(vh))
            break
    tree.write(dest, encoding="utf-8", xml_declaration=False)
    return vw, vh


_VISIBLE_JS = """() => {
    const svg = document.querySelector('svg');
    if (!svg) return null;
    function visibleElement(el) {
        if (el.closest('defs,marker,pattern,clipPath,mask,symbol') ||
            !el.getClientRects().length || getComputedStyle(el).visibility !== 'visible') return false;
        for (; el; el = el.parentElement) {
            const css = getComputedStyle(el);
            if (css.display === 'none' || Number(css.opacity) === 0) return false;
            if (el === svg) break;
        }
        return true;
    }
    const visible = selector => [...svg.querySelectorAll(selector)].filter(visibleElement);
"""

_CONTENT_BBOX_JS = _VISIBLE_JS + """
    // A group bbox can include hidden descendants. Measure visible graphics
    // individually, keeping text runs, reused symbols and foreign objects whole.
    const els = visible('rect,circle,ellipse,line,polyline,polygon,path,text,image,use,foreignObject')
        .filter(el => el.getAttribute('data-role') !== 'canvas-bg' && !el.parentElement.closest('foreignObject'));
    let minX = Infinity, minY = Infinity, maxX = -Infinity, maxY = -Infinity;
    for (const el of els) {
        try {
            const b = el.getBBox();
            if (b.width === 0 && b.height === 0) continue;
            // Map child transforms into the root viewBox before measuring.
            const m = svg.getScreenCTM().inverse().multiply(el.getScreenCTM());
            for (const x of [b.x, b.x + b.width]) {
                for (const y of [b.y, b.y + b.height]) {
                    const p = new DOMPoint(x, y).matrixTransform(m);
                    minX = Math.min(minX, p.x);
                    minY = Math.min(minY, p.y);
                    maxX = Math.max(maxX, p.x);
                    maxY = Math.max(maxY, p.y);
                }
            }
        } catch (e) {}
    }
    // getBBox() omits SVG markers, including tips beyond retracted shafts.
    for (const el of visible('path[data-marker-points]')) {
        const m = svg.getScreenCTM().inverse().multiply(el.getScreenCTM());
        for (const pair of el.getAttribute('data-marker-points').trim().split(' ')) {
            const [x,y] = pair.split(',').map(Number);
            const p = new DOMPoint(x,y).matrixTransform(m);
            minX = Math.min(minX,p.x);
            maxX = Math.max(maxX,p.x);
            minY = Math.min(minY,p.y);
            maxY = Math.max(maxY,p.y);
        }
    }
    if (!isFinite(minX)) return null;
    return { x: minX, y: minY, width: maxX - minX, height: maxY - minY };
}"""


_DOM_CHECK_JS = _VISIBLE_JS + """
    const vb = svg.viewBox.baseVal;
    const [vx, vy, vw, vh] = vb.width ? [vb.x, vb.y, vb.width, vb.height] : [0, 0, innerWidth, innerHeight];
    const root = svg.getScreenCTM().inverse();
    const matrix = el => DOMMatrix.fromMatrix(root.multiply(el.getScreenCTM()));
    function frame(el) {
        const m = matrix(el), inv = m.inverse(), b = el.getBBox();
        const corners = (px=0, py=0) => {
            const dx = Math.max(0, b.width/2-px), dy = Math.max(0, b.height/2-py);
            return [-dx,dx].flatMap(x => [-dy,dy].map(y =>
                m.transformPoint({x:b.x+b.width/2+x, y:b.y+b.height/2+y})));
        };
        const center = m.transformPoint({x:b.x+b.width/2, y:b.y+b.height/2});
        const contains = pt => el.isPointInFill(inv.transformPoint(pt));
        return {el, inv, b, corners, center, contains, quad:corners()};
    }
    // A separating axis in either label's local coordinates rules out overlap.
    function separated(a, b) {
        const pts = b.quad.map(p => a.inv.transformPoint(p));
        return ['x','y'].some(axis => {
            const values = pts.map(pt => pt[axis]);
            const lo = a.b[axis], hi = lo + a.b[axis === 'x' ? 'width' : 'height'];
            return Math.min(hi, Math.max(...values)) - Math.max(lo, Math.min(...values))
                <= (axis === 'x' ? 1 : 2);
        });
    }
    const label = el => el.getAttribute('data-latex') || el.textContent.trim();
    const labels = visible('text, g[data-role="formula"]').filter(label).map(frame);
    const shapes = visible('ellipse[data-role="node"], circle[data-role="node"], polygon[data-role="box"], path[data-role="gate"]').map(frame);
    const rects = visible('rect[data-role="box"], rect[data-role="table_hdr"], rect[data-role="activation"]').map(frame);
    const wires = visible('path[data-role^="wire-"], line[data-role^="wire-"], polyline[data-role^="wire-"]')
        .filter(p => p.getAttribute('data-role') !== 'wire-grid');
    const errs = [];
    const order = new Map([...svg.querySelectorAll('*')].map((el,i) => [el,i]));
    const xy = p => [p.x,p.y];
    const quad = a => [0,2,3,1].map(i => xy(a.quad[i]));
    function outline(a) {
        const el = a.el, m = matrix(el);
        if (el.tagName === 'polygon') return [...el.points].map(p => xy(m.transformPoint(p)));
        if (el.tagName === 'rect' && !el.rx.baseVal.value && !el.ry.baseVal.value) return quad(a);
        const len = el.getTotalLength(), count = Math.min(2048, Math.max(64, Math.ceil(len/2)));
        return Array.from({length:count}, (_,i) => xy(m.transformPoint(el.getPointAtLength(i*len/count))));
    }
    function opaqueMask(el) {
        const css = getComputedStyle(el);
        if (css.fill === 'none') return false;
        let alpha = Number(css.fillOpacity);
        if (css.fill.startsWith('rgba(')) alpha *= parseFloat(css.fill.split(',').pop());
        for (; el && el !== svg; el = el.parentElement) alpha *= Number(getComputedStyle(el).opacity);
        return alpha >= .85;
    }
    const masks = visible('rect[data-role="pill"]').filter(opaqueMask)
        .map(el => [order.get(el), 'pill', outline(frame(el))]);
    const heads = visible('polygon[data-role="arrow-head"], polygon[data-role="curve-tip"]')
        .map(el => [order.get(el), 'arrow', outline(frame(el))]);
    for (const el of visible('path[data-marker-points]')) {
        const m = matrix(el);
        const points = el.getAttribute('data-marker-points').trim().split(/[ ,]+/).map(Number);
        for (let i=0; i+5<points.length; i+=6) {
            heads.push([order.get(el), 'arrow', [i,i+2,i+4].map(j =>
                xy(m.transformPoint({x:points[j], y:points[j+1]})))]);
        }
    }
    for (const [i,a] of labels.entries()) {
        const name = label(a.el);
        if (a.quad.some(p => p.x < vx || p.y < vy || p.x > vx+vw || p.y > vy+vh))
            errs.push('CLIP: ' + name);
        for (let j = 0; j < i; j++) {
            const b = labels[j];
            if (!separated(a,b) && !separated(b,a))
                errs.push('OVERLAP: ' + name + ' <-> ' + label(b.el));
        }
        for (const shape of shapes) {
            if (shape.contains(a.center) && a.corners(2,3).some(p => !shape.contains(p)))
                errs.push('OVERFLOW: ' + name + ' in ' + shape.el.tagName);
        }
        for (const r of rects) {
            if (!r.contains(a.center)) continue;
            const b = r.b;
            if (a.quad.map(p => r.inv.transformPoint(p)).some(p =>
                p.x < b.x-2 || p.x > b.x+b.width+2 || p.y < b.y-2 || p.y > b.y+b.height+2))
                errs.push('OVERFLOW: ' + name);
        }
        const pill = a.el.previousElementSibling;
        if (pill?.matches('rect[data-role="pill"]') && opaqueMask(pill) &&
            getComputedStyle(pill).visibility === 'visible' && pill.getClientRects().length)
            a.pill = frame(pill);
    }
    for (const p of wires) {
        const m = matrix(p), len = p.getTotalLength(), pts = [];
        const step = 3 / Math.max(1, Math.hypot(m.a,m.b), Math.hypot(m.c,m.d));
        for (let d = 0; d < len; d += step) pts.push(m.transformPoint(p.getPointAtLength(d)));
        pts.push(m.transformPoint(p.getPointAtLength(len)));
        for (const attr of ['data-tip-end', 'data-tip-start']) {
            const v = p.getAttribute(attr);
            if (v) {
                const [x,y] = v.split(',').map(Number);
                const tip = m.transformPoint({x,y});
                pts.push(tip);
                if (!p.hasAttribute('data-marker-points'))
                    heads.push([order.get(p), 'arrow', [xy(tip)]]);
            }
        }
        for (const a of labels) {
            const cover = a.pill && (p.compareDocumentPosition(a.pill.el) & Node.DOCUMENT_POSITION_FOLLOWING);
            const b = a.b;
            if (pts.some(pt => {
                const {x,y} = a.inv.transformPoint(pt);
                return x >= b.x+1.5 && x <= b.x+b.width-1.5 && y >= b.y+2 && y <= b.y+b.height-2
                    && !(cover && a.pill.contains(pt));
            })) errs.push('WIRE-TXT: ' + p.getAttribute('data-role') + ' hits ' + label(a.el));
        }
    }
    return {errs, masks, heads,
        labels: labels.map(a => [order.get(a.el), label(a.el), quad(a)]),
        nodes: [...shapes,...rects].map(a => [order.get(a.el), a.el.dataset.role, outline(a)])};
}"""


@contextmanager
def browser_session():
    """Share launch options between optional font measurement and export."""
    try:
        from playwright.sync_api import sync_playwright
    except ImportError as exc:
        raise RenderUnavailable(
            "Playwright is not installed. Run `pip install playwright` (uses local Chrome/Edge, no browser download needed)."
        ) from exc

    executable = _find_browser()
    # Avoid RGB subpixel fringes on monochrome labels in exported PNGs.
    launch_kwargs = {"headless": True, "args": ["--disable-lcd-text"]}
    if executable:
        launch_kwargs["executable_path"] = executable

    with sync_playwright() as pw:
        try:
            browser = pw.chromium.launch(**launch_kwargs)
        except Exception as exc:
            raise RenderUnavailable(
                f"Could not launch browser: {str(exc).splitlines()[0]}"
            ) from exc
        try:
            yield browser
        finally:
            browser.close()


def render_batch(
    svg_items, scale=2, check_dom=True, allow_overlap=False,
    export_pdf=False, export_gray=False, auto_fit=False, fit_pad=18.0, in_place=False,
    *, _stage_dir=None,
):
    """Render SVGs to PNG (and optional PDF / grayscale PNG) with real DOM verification."""
    if scale <= 0 or fit_pad < 0:
        raise ValueError("Use positive --scale and nonnegative --pad.")
    issues = []
    outputs = []
    with browser_session() as browser, ExitStack() as cleanup:
        context = browser.new_context(device_scale_factor=scale)
        page = context.new_page()
        for item in svg_items:
            if isinstance(item, (tuple, list)):
                svg_p, w, h = Path(item[0]).resolve(), int(round(item[1])), int(round(item[2]))
            else:
                svg_p = Path(item).resolve()
                w, h = _svg_dimensions(svg_p)

            page.set_viewport_size({"width": w, "height": h})
            page.goto(svg_p.as_uri(), wait_until="load")
            page.evaluate("document.fonts.ready")

            # check.py stages the entire output set until the static audit passes.
            output = svg_p if _stage_dir is None else _stage_dir / svg_p.name
            content_bb = page.evaluate(_CONTENT_BBOX_JS)
            if auto_fit and not content_bb:
                raise ValueError(f"Cannot fit {svg_p.name}: no measurable content")
            if content_bb:
                if auto_fit:
                    output = fit_path(output, in_place)
                    # Load the candidate beside the source, preserving relative references.
                    with NamedTemporaryFile(dir=svg_p.parent, suffix=".svg", delete=False) as tmp:
                        fitted = Path(tmp.name)
                    cleanup.callback(fitted.unlink, missing_ok=True)
                    w, h = _rewrite_svg_fit(svg_p, fitted, content_bb, pad=fit_pad)
                    svg_p = fitted
                    page.set_viewport_size({"width": w, "height": h})
                    page.goto(svg_p.as_uri(), wait_until="load")
                    page.evaluate("document.fonts.ready")
                    print(f"[FIT] {output.name} -> {w}x{h} (pad={fit_pad:g}px)")
                else:
                    sug_h = int(math.ceil(content_bb["y"] + content_bb["height"] + fit_pad))
                    if h - sug_h > 40:
                        print(f"[HINT] {svg_p.name}: excess bottom whitespace (~{h - sug_h}px); consider height={sug_h} or --fit")

            if check_dom:
                review = page.evaluate(_DOM_CHECK_JS)
                problems = review.pop("errs") + occlusion_errors(**review)
                if problems:
                    issues.append(f"{output.name}: " + "; ".join(problems))
                    if not allow_overlap and _stage_dir is None:
                        continue

            if auto_fit:
                fitted.replace(output)
            svg_p = output
            png_p = svg_p.with_suffix(".png")
            page.screenshot(path=str(png_p))
            outputs.append(png_p)
            print(f"[PNG] {png_p.name if _stage_dir else png_p} ({w}x{h} @{scale}x)")

            if export_pdf:
                pdf_p = svg_p.with_suffix(".pdf")
                page.pdf(
                    path=str(pdf_p),
                    width=f"{w}px",
                    height=f"{h}px",
                    print_background=True,
                    margin={"top": "0px", "right": "0px", "bottom": "0px", "left": "0px"},
                )
                outputs.append(pdf_p)
                print(f"[PDF] {pdf_p.name if _stage_dir else pdf_p} ({w}x{h}px, embedded fonts)")

            if export_gray:
                gray_p = svg_p.with_name(svg_p.stem + "_gray.png")
                page.evaluate("document.documentElement.style.filter = 'grayscale(1)'")
                page.screenshot(path=str(gray_p))
                outputs.append(gray_p)
                print(f"[GRAY] {gray_p.name if _stage_dir else gray_p}")

        context.close()
    if issues:
        msg = "DOM font-metrics review flags:\n  " + "\n  ".join(issues)
        if allow_overlap:
            print("[WARN] " + msg)
        else:
            raise DomCheckError(msg)
    return outputs


def main():
    ap = argparse.ArgumentParser(description="Render SVG files to PNG/PDF/Grayscale and verify real browser text boxes.")
    ap.add_argument("files", nargs="+", help="One or more .svg files")
    ap.add_argument("--scale", type=float, default=2.0, help="PNG device scale factor (default: 2.0)")
    ap.add_argument("--pdf", action="store_true", help="Also export embedded-font vector .pdf for LaTeX/Overleaf")
    ap.add_argument("--gray", action="store_true", help="Also export a grayscale preview (*_gray.png)")
    ap.add_argument("--fit", action="store_true", help="Auto-crop SVG width/height/viewBox tightly around rendered content")
    ap.add_argument("--in-place", action="store_true", help="With --fit, update the source instead of writing *_fit.svg")
    ap.add_argument("--pad", type=float, default=18.0, help="Outer padding in px used with --fit (default: 18)")
    ap.add_argument("--no-check", action="store_true", help="Skip browser getBBox() DOM verification")
    ap.add_argument("--allow-overlap", action="store_true", help="Warn instead of failing on DOM flags")
    args = ap.parse_args()
    try:
        render_batch(
            args.files, scale=args.scale, check_dom=not args.no_check, allow_overlap=args.allow_overlap,
            export_pdf=args.pdf, export_gray=args.gray, auto_fit=args.fit, fit_pad=args.pad, in_place=args.in_place,
        )
    except (ValueError, RuntimeError, OSError, ET.ParseError) as exc:
        print(str(exc), file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    configure_output()
    main()
