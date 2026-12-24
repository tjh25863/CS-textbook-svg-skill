# -*- coding: utf-8 -*-
"""Render SVG diagrams to high-DPI PNG (plus optional grayscale PNG & embedded-font vector PDF)
via headless Chrome/Edge + Playwright, with real post-shaping DOM bbox & wire-occlusion checks
and optional automatic tight canvas cropping (--fit).

Usage:
  python render_svg.py fig1.svg [fig2.svg ...] [--scale 2] [--pdf] [--gray] [--fit] [--pad 18]
"""

import argparse
import math
from pathlib import Path
import sys
from tempfile import NamedTemporaryFile
import xml.etree.ElementTree as ET


class RenderUnavailable(RuntimeError):
    """Browser support is missing, so static checks can still run."""


class DomCheckError(ValueError):
    """Rendering finished, but the browser found layout issues."""


def fit_path(src, in_place=False):
    return src if in_place else src.with_name(src.stem + "_fit.svg")


def _find_browser():
    candidates = (
        Path("C:/Program Files/Google/Chrome/Application/chrome.exe"),
        Path("C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe"),
        Path("C:/Program Files/Microsoft/Edge/Application/msedge.exe"),
        Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"),
        Path("/usr/bin/google-chrome"),
        Path("/usr/bin/chromium"),
        Path("/usr/bin/chromium-browser"),
    )
    for p in candidates:
        if p.is_file():
            return str(p)
    return None


def _svg_dimensions(svg_path):
    root = ET.parse(svg_path).getroot()
    w = root.attrib.get("width")
    h = root.attrib.get("height")
    if w and h:
        try:
            return round(float(w.removesuffix("px"))), round(float(h.removesuffix("px")))
        except ValueError:
            pass  # Dimensions with physical units may have a usable viewBox.
    vb = root.attrib.get("viewBox", "").split()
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
    tmp = NamedTemporaryFile(dir=dest.parent, delete=False)
    staged = Path(tmp.name)
    try:
        with tmp:
            tree.write(tmp, encoding="utf-8", xml_declaration=False)
        staged.replace(dest)
    finally:
        staged.unlink(missing_ok=True)
    return vw, vh


_CONTENT_BBOX_JS = """() => {
    const svg = document.querySelector('svg');
    if (!svg) return null;
    const els = [...svg.children].filter(el => {
        const tag = el.tagName.toLowerCase();
        if (['defs', 'style', 'title', 'desc'].includes(tag)) return false;
        if (tag === 'rect' && el.getAttribute('data-role') === 'canvas-bg') return false;
        return typeof el.getBBox === 'function';
    });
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
    if (!isFinite(minX)) return null;
    return { x: minX, y: minY, width: maxX - minX, height: maxY - minY };
}"""


_DOM_CHECK_JS = """() => {
    const svg = document.querySelector('svg');
    const vb = (svg.getAttribute('viewBox') || `0 0 ${innerWidth} ${innerHeight}`).split(/\\s+/).map(Number);
    const [vx, vy, vw, vh] = vb.length === 4 ? vb : [0, 0, innerWidth, innerHeight];

    const els = [...document.querySelectorAll('text')]
        .filter(t => (t.textContent || '').trim().length > 0);
    const boxes = els.map(t => t.getBBox());
    // The kit paints a label's background immediately before the text.
    const pills = els.map(t => {
        const r = t.previousElementSibling;
        return r?.matches('rect[data-role="pill"]') ? r : null;
    });
    const shapes = [...svg.querySelectorAll('circle[data-role="node"], polygon[data-role="box"]')];
    const rectBoxes = [...document.querySelectorAll('rect[data-role="box"], rect[data-role="table_hdr"], rect[data-role="activation"]')]
        .map(r => r.getBBox());
    const wires = [...document.querySelectorAll('path[data-role^="wire-"]')]
        .filter(p => p.getAttribute('data-role') !== 'wire-grid');

    const errs = [];
    for (let i = 0; i < boxes.length; i++) {
        const a = boxes[i];
        const la = els[i].textContent.trim();
        if (a.x < vx || a.y < vy || a.x + a.width > vx + vw || a.y + a.height > vy + vh) {
            errs.push('CLIP: ' + la);
        }
        for (let j = 0; j < i; j++) {
            const b = boxes[j];
            const ox = Math.min(a.x + a.width, b.x + b.width) - Math.max(a.x, b.x);
            const oy = Math.min(a.y + a.height, b.y + b.height) - Math.max(a.y, b.y);
            if (ox > 1.0 && oy > 2.0) {
                errs.push('OVERLAP: ' + la + ' <-> ' + els[j].textContent.trim());
            }
        }
        const tcx = a.x + a.width / 2, tcy = a.y + a.height / 2;
        for (const shape of shapes) {
            if (!shape.isPointInFill(new DOMPoint(tcx, tcy))) continue;
            // Allow modest font-metric slack at the corners.
            const dx = Math.max(0, a.width / 2 - 2), dy = Math.max(0, a.height / 2 - 3);
            if ([-dx, dx].some(x => [-dy, dy].some(y =>
                !shape.isPointInFill(new DOMPoint(tcx+x, tcy+y))))) {
                errs.push('OVERFLOW: ' + la + ' in ' + shape.tagName);
            }
        }
        const cands = rectBoxes.filter(rb =>
            rb.x <= tcx && tcx <= rb.x + rb.width && rb.y <= tcy && tcy <= rb.y + rb.height
        );
        if (cands.length > 0) {
            cands.sort((u, v) => u.width * u.height - v.width * v.height);
            const rb = cands[0];
            if (a.x < rb.x - 2.0 || a.x + a.width > rb.x + rb.width + 2.0 ||
                a.y < rb.y - 2.0 || a.y + a.height > rb.y + rb.height + 2.0) {
                errs.push('OVERFLOW: ' + la);
            }
        }
    }

    for (const p of wires) {
        const role = p.getAttribute('data-role') || 'wire';
        const len = p.getTotalLength();
        const pts = [];
        const step = 3.0;
        for (let d = 0; d <= len; d += step) pts.push(p.getPointAtLength(d));
        pts.push(p.getPointAtLength(len));
        for (const attr of ['data-tip-end', 'data-tip-start']) {
            const v = p.getAttribute(attr);
            if (v) {
                const [tx, ty] = v.split(',').map(Number);
                pts.push({x: tx, y: ty});
            }
        }
        for (let i = 0; i < boxes.length; i++) {
            const a = boxes[i];
            const pill = pills[i];
            const cover = pill && (p.compareDocumentPosition(pill) & Node.DOCUMENT_POSITION_FOLLOWING)
                && getComputedStyle(pill).fill !== 'none' && Number(getComputedStyle(pill).fillOpacity) >= 0.85;
            const x1 = a.x + 1.5, x2 = a.x + a.width - 1.5;
            const y1 = a.y + 2.0, y2 = a.y + a.height - 2.0;
            if (x2 <= x1 || y2 <= y1) continue;
            if (pts.some(pt => pt.x >= x1 && pt.x <= x2 && pt.y >= y1 && pt.y <= y2 &&
                !(cover && pill.isPointInFill(pt)))) {
                errs.push('WIRE-TXT: ' + role + ' hits ' + els[i].textContent.trim());
            }
        }
    }
    return errs;
}"""


def render_batch(
    svg_items, scale=2, check_dom=True, allow_overlap=False,
    export_pdf=False, export_gray=False, auto_fit=False, fit_pad=18.0, in_place=False,
):
    """Render SVGs to PNG (and optional PDF / grayscale PNG) with real DOM verification."""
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

    if scale <= 0 or fit_pad < 0:
        raise ValueError("Use positive --scale and nonnegative --pad.")
    issues = []
    outputs = []
    with sync_playwright() as pw:
        try:
            browser = pw.chromium.launch(**launch_kwargs)
        except Exception as exc:
            raise RenderUnavailable(
                "No local Chrome/Edge or Playwright Chromium browser found; skip rendering or install Chrome/Edge."
            ) from exc
        try:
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

                content_bb = page.evaluate(_CONTENT_BBOX_JS)
                if auto_fit and not content_bb:
                    raise ValueError(f"Cannot fit {svg_p.name}: no measurable content")
                if content_bb:
                    if auto_fit:
                        dest = fit_path(svg_p, in_place)
                        w, h = _rewrite_svg_fit(svg_p, dest, content_bb, pad=fit_pad)
                        svg_p = dest
                        page.set_viewport_size({"width": w, "height": h})
                        page.goto(svg_p.as_uri(), wait_until="load")
                        page.evaluate("document.fonts.ready")
                        print(f"[FIT] {svg_p.name} -> {w}x{h} (pad={fit_pad:g}px)")
                    else:
                        sug_h = int(math.ceil(content_bb["y"] + content_bb["height"] + fit_pad))
                        if h - sug_h > 40:
                            print(f"[HINT] {svg_p.name}: excess bottom whitespace (~{h - sug_h}px); consider height={sug_h} or --fit")

                if check_dom:
                    problems = page.evaluate(_DOM_CHECK_JS)
                    if problems:
                        issues.append(f"{svg_p.name}: " + "; ".join(problems))

                png_p = svg_p.with_suffix(".png")
                page.screenshot(path=str(png_p))
                outputs.append(png_p)
                print(f"[PNG] {png_p} ({w}x{h} @{scale}x)")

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
                    print(f"[PDF] {pdf_p} ({w}x{h}px, embedded fonts)")

                if export_gray:
                    gray_p = svg_p.with_name(svg_p.stem + "_gray.png")
                    page.evaluate("document.documentElement.style.filter = 'grayscale(1)'")
                    page.screenshot(path=str(gray_p))
                    outputs.append(gray_p)
                    print(f"[GRAY] {gray_p} (B&W print preview)")

            context.close()
        finally:
            browser.close()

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
    ap.add_argument("--gray", action="store_true", help="Also export *_gray.png to preview B&W printing")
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
    main()
