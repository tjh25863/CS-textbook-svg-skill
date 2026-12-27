# SVG checks and export

Use these flags and diagnostics with the [drawing API](api.md) or existing SVG files.

## Unified Pipeline (`scripts/check.py`)
```text
python "<skill_dir>/scripts/check.py" my_fig.py [out.svg] [--scale 2] [--fit] [--pad 18] [--pdf] [--gray] [--strict] [--skip-render] [--min-pt 6.0]
```
- `--gray` adds a separate grayscale PNG only when requested. It leaves the original colors intact.
- `check.py` prepends its own `scripts` directory to the generator’s `PYTHONPATH` for that run. Write a self-contained SVG to `sys.argv[1]`, a temporary path. With `--fit`, the fitted SVG goes to the requested destination. Fitting ignores hidden elements and transparent groups.
- For existing SVGs, pass just the SVG path and flags. Both `check.py` and `render_svg.py` write a sibling `*_fit.svg` with matching exports when fitting. Use `--in-place` only for an intentional overwrite. Only `data-role="canvas-bg"` marks a resizable background.
- `check.py` stages the SVG and requested exports until checks finish. A failed check discards staged files, even with `--in-place`. A partial run can save a new, statically checked SVG if its destination is unused. Only `[SAVED]` lines confirm new files.
- `check.py` checks the final SVG after any fit. Exit 0 means PASS, 1 means failure, and 2 means PARTIAL for unavailable rendering or conflicting export requests. Invalid arguments also exit 2. Explicit `--skip-render` alone requests a static check.
- Static checks follow nested groups, SVG transform attributes, inherited font sizes, inline absolute lengths and common physical units. Browser checks measure shaped text in the root viewBox. Inspect complex CSS, relative units, positioned spans and reused symbols separately.
- For direct SVG, tag wires with `data-role="wire-data"` on a path, line or polyline. Use `box` on block rectangles and polygons, `group` on outer container/domain panels (so entering wires do not trigger `[WIRE-NODE]`), `node` on circles, `dot` for junctions with three or more connected branches and `tap-dot` for forwarding source taps. Untagged geometry has limited coverage.
- `--strict` promotes warnings to failures. Review notes and Python warnings from the generator are separate from audit warnings. Inspect them even on a passing run. Even a strict pass cannot confirm intended destinations, label ownership, untagged geometry or technical correctness. Run the regression suite from the skill root with `python -m unittest discover -s tests`. Set `SVG_BROWSER_TESTS=1` for browser verification and `SVG_TEX_TESTS=1` for local LaTeX tests.

## Individual Tools
- `audit_svg.py fig.svg [...] [--min-pt 6.0] [--strict]`
- `render_svg.py fig.svg [...] [--scale 2] [--fit] [--in-place] [--pad 18] [--pdf] [--gray] [--no-check] [--allow-overlap]`

## `audit_svg.py` Checks

Formulas participate in label checks as single groups. Static checks skip elements and groups with zero numeric or percentage opacity, including inline styles. Geometry checks approximate curves and do not include every stroke, marker or filter effect. Both passes check partial label overlap and painted masks using kit roles. For masks with at least 85% opacity, keep signal wires clear. The static audit checks shaft coverage in paint order and ignores `wire-grid` guides and lifelines. Arrowhead geometry comes from `data-marker-points` or explicit kit triangles. Check custom markers and ambiguous label ownership visually.

| Code | Severity | Meaning |
| :--- | :--- | :--- |
| `[TXT-TXT]` | Error | Two text elements overlap |
| `[TXT-NODE]` | Error | An outside label crosses a node outline or text overlaps an activation |
| `[PILL-NODE]` | Error | A mask hides a previously drawn node outline or activation |
| `[PILL-ARROW]` | Error | A mask covers part of an earlier arrowhead |
| `[PILL-WIRE]` | Warning | A later mask covers a signal wire. Check whether it obscures the connection |
| `[ARROW-GAP]` | Note | A node appears just ahead of an arrow tip. Check the intended destination |
| `[TAP-SOURCE]` | Note | A source tap has no nearby node or second wire |
| `[UNTAGGED]` | Note | A wire crosses an untagged stroked rectangle or polygon. Check the intended role |
| `[TXT-EDGE]` | Warning | An interior label has less than 1.5 units of clearance from a rectangular border |
| `[WIRE-GAP]` | Warning | A parallel wire runs 2 to under 4 units from a rectangular border for more than 8 units |
| `[WIRE-TXT]` | Error | Wire or arrowhead tip crosses un-pilled text |
| `[NODE-NODE]` | Warning | Two node outlines partly overlap. Check intent. Containment, shared borders and activation bars are excluded |
| `[WIRE-NODE]` | Error | Wire cuts through a node or an arrow tip lands inside a node or activation bar |
| `[WIRE-EDGE]` | Error | Wire merges collinearly with a box border (`> 8 px`) |
| `[WIRE-OVERLAP]` | Error | Two wires overlap collinearly (H, V, or diagonal) |
| `[ARROW-OVERLAP]` | Error | Arrowhead triangles overlap |
| `[WIRE-ARROW]` | Error | Another wire crosses a recorded arrowhead triangle, with a tip-distance fallback for unmeasured heads |
| `[DOT-BAD]` | Error | Junction dot has `< 3` outgoing rays, sits on arrowhead, or sits on box edge |
| `[T-NO-DOT]` | Error | Three or more wire branches meet at an endpoint without a dot, including split trunks. Use `wire-flow` for flowchart merges |
| `[WIRE-STUB]` | Error | Dangling non-arrow wire endpoint floating in space |
| `[CLK-HIT]` | Error | Non-control wire or text hits a clock triangle |
| `[OUT-CANVAS]` | Error | Label, formula, shape, path or recorded arrow tip extends outside the SVG `viewBox` |
| `[TXT-OVERFLOW]` | Error | Text overflows a box, header, circle or polygon |
| `[PRINT-FONT]` | Error | Label size at `data-print-mm` `< --min-pt` (default `6.0 pt`) |
| `[ARROW-CAP]` | Error | Arrowed wire uses `square`/`round` linecap or `refX` narrower than stroke |
| `[ARROW-CRAMPED]` | Mixed | Very short fallback arrow is an error. A bent lead-in below 14 px is a warning |
| `[LOW-CONTRAST]` | Warning | Estimated text contrast below 4∶1 at the label center. Checks solid canvas, panel, node, cell and label-mask fills in paint order, including circles, ellipses and polygons. Review mixed spans, patterns, gradients and partial coverage visually. |
| `[INVALID-PATH]` | Error | Malformed path data. The audit skips that path and continues checking other elements |
| `[SVG-LIMIT]` | Warning | Static review skipped or approximated unsupported layout features |
| `[PROSE-WARN]` | Note | Long prose or a note prefix |
| `[TEXT-PARAGRAPH]` | Note | Consecutive aligned labels may form a paragraph |
| `[TEXT-DENSITY]` | Note | Prose-like labels occupy a large share of the figure |
