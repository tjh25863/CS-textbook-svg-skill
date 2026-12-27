# -*- coding: utf-8 -*-
"""One-command pipeline: generate SVG (from a Python script) -> audit -> render PNG/PDF/Gray.

Usage:
  python check.py my_diagram.py [out.svg] [--scale 2] [--pdf] [--gray] [--fit] [--pad 18] [--strict]
  python check.py existing.svg [--scale 2] [--pdf] [--gray] [--fit] [--strict]
"""

import argparse
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import xml.etree.ElementTree as ET

SCRIPTS_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPTS_DIR))

from audit_svg import audit_many
from svg_cli import configure_output, generator_env
from svg_units import DEFAULT_MIN_PT
from render_svg import DomCheckError, RenderUnavailable, fit_path, render_batch


def generate(src, staged):
    """A fresh destination prevents a previous run from satisfying this one."""
    subprocess.run([sys.executable, str(src), str(staged)], check=True, env=generator_env(SCRIPTS_DIR))
    if not staged.is_file() or ET.parse(staged).getroot().tag.split("}")[-1] != "svg":
        raise ValueError("Generator did not write the requested SVG")


def check_candidate(args, src, dest, work):
    generating = src.suffix.lower() == ".py"
    candidate = src
    if generating:
        print(f"=== GENERATE ({src.name} -> {dest.name}) ===", flush=True)
        candidate = work / dest.name
        generate(src, candidate)

    rendered = dom_failed = False
    exports = []
    partial = args.skip_render and (args.fit or args.pdf or args.gray)
    if partial:
        print("[SKIP-RENDER] --skip-render disables fitting and browser exports")
    if not args.skip_render:
        print(f"=== RENDER & DOM CHECK ({candidate.name}) ===")
        in_place = generating or args.in_place
        try:
            exports = render_batch(
                [candidate], scale=args.scale, check_dom=True, export_pdf=args.pdf,
                export_gray=args.gray, auto_fit=args.fit, fit_pad=args.pad, in_place=in_place,
                _stage_dir=work,
            )
            rendered = True
        except RenderUnavailable as exc:
            print(f"[SKIP-RENDER] {exc}")
            partial = True
        except DomCheckError as exc:
            print(f"[FAIL-DOM] {exc}", file=sys.stderr)
            dom_failed = rendered = True
        if rendered and args.fit:
            candidate = fit_path(work / candidate.name, in_place)

    print(f"=== AUDIT ({candidate.name}) ===")
    audit_errs = audit_many([candidate], min_print_pt=args.min_pt, strict=args.strict)
    status = "FAIL" if audit_errs or dom_failed else ("PARTIAL" if partial else "PASS")
    if status == "FAIL":
        print("[DISCARD] Checks failed. Existing outputs are unchanged.")
    elif status == "PARTIAL" and generating and dest.exists():
        print(f"[KEEP] Incomplete export. Preserved {dest}")
    else:
        # Publish only known outputs. The generator may leave unrelated files.
        if candidate != src:
            exports.append(candidate)
        for staged in exports:
            target = dest.parent / staged.name
            staged.replace(target)
            print(f"[SAVED] {target}")
    print(f"=== SUMMARY: {status} (audit_errs={audit_errs}, rendered={rendered}) ===")
    return {"PASS": 0, "FAIL": 1, "PARTIAL": 2}[status]


def main():
    ap = argparse.ArgumentParser(description="Generate (optional), audit, and render a textbook SVG diagram.")
    ap.add_argument("source", help="Generator .py script or an existing .svg file")
    ap.add_argument("output", nargs="?", help="Optional output .svg path (when source is a .py script)")
    ap.add_argument("--scale", type=float, default=2.0, help="PNG scale factor (default: 2.0)")
    ap.add_argument("--min-pt", type=float, default=DEFAULT_MIN_PT, help="Minimum label size in pt at placement width (default: %(default)s)")
    ap.add_argument("--strict", action="store_true", help="Fail on warnings, excluding review notes")
    ap.add_argument("--pdf", action="store_true", help="Also export embedded-font vector .pdf")
    ap.add_argument("--gray", action="store_true", help="Also export a grayscale preview (*_gray.png)")
    ap.add_argument("--fit", action="store_true", help="Auto-crop SVG viewBox tightly to rendered content")
    ap.add_argument("--in-place", action="store_true", help="With --fit, overwrite an existing SVG instead of writing *_fit.svg")
    ap.add_argument("--pad", type=float, default=18.0, help="Outer padding in px for --fit (default: 18)")
    ap.add_argument("--skip-render", action="store_true", help="Skip headless browser rendering")
    args = ap.parse_args()

    src = Path(args.source).resolve()
    if not src.is_file():
        print(f"[ERROR] File not found: {src}", file=sys.stderr)
        sys.exit(1)

    generating = src.suffix.lower() == ".py"
    if not generating and (src.suffix.lower() != ".svg" or args.output):
        ap.error("Use a .py generator with optional output.svg, or an existing .svg alone")
    svg_path = src.with_suffix(".svg") if generating else src
    if args.output:
        svg_path = Path(args.output).resolve()
    if svg_path.suffix.lower() != ".svg":
        ap.error("Output must have the .svg extension")
    if args.in_place and (generating or not args.fit):
        ap.error("--in-place is for fitting an existing SVG")

    try:
        if not generating and args.skip_render:
            return check_candidate(args, src, svg_path, None)
        svg_path.parent.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(dir=svg_path.parent) as work:
            return check_candidate(args, src, svg_path, Path(work))
    except (OSError, ValueError, ET.ParseError, subprocess.CalledProcessError) as exc:
        print(f"[FAIL] {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    configure_output()
    sys.exit(main())
