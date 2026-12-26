# `svg_kit.py` API & CLI Cheatsheet

Use this cheatsheet to call [svg_kit.py](../scripts/svg_kit.py) directly without reading its full source.

---

## 1. Constructor & Export

```python
doc = SvgDoc(
    width=780, height=340, title="", desc="",
    print_mm=150,           # target placement width in mm (used for font calibration & audit)
    mode="color",           # "color" | "bw" | "semantic"
    font_profile="sans",    # "sans" / "slides" (YaHei/PingFang) | "thesis" (Times New Roman + SimSun)
)
doc.save(path)              # -> (Path, width, height)
doc.to_svg()                # -> str
```

- With `auto_scale=True`, small text is raised to about 6.05 pt at the specified placement width (`print_mm`), allowing for rounding above the 6 pt audit threshold. Choose an initial canvas `width` close to the content rather than relying on `--fit` to shrink an oversized canvas, and recheck after fitting. `--min-pt` changes the audit threshold only. `print_mm` calibrates text for embedding and does not set the PDF page width.
- `mode="bw"` converts supported solid paint attributes to grayscale on export, including markers and patterns. The kit recognizes `#rgb`, `#rrggbb`, opaque `rgb()` and common color names. Check other paints and custom CSS separately. `"color"` and `"semantic"` are style conventions applied explicitly via palette tokens and wire/block kinds (`mode` itself does not assign accents).

---

## 2. Exported Color Constants & Wire Kinds

- **Neutral**: `PAPER` (`#ffffff`), `INK` (`#111111`), `TEXT` (`#262626`), `MUTED` (`#525252`), `SUBTLE` (`#94a3b8`), `BORDER` (`#cbd5e1`), `GRID` (`#cbd5e1`), `SURFACE` (`#fafafa`), `SURFACE_ALT` (`#f4f4f5`), `HDR_BG` (`#e5e7eb`), `HDR_DARK` (`#3f3f46`)
- **`bw` (B&W)**: `BW_INK` (`#161616`), `BW_MID` (`#666666`), `BW_LIGHT` (`#bdbdbd`), `BW_SOFT` (`#e4e4e4`), `BW_GRID` (`#a4a4a4`)
- **`color` (Dual-Accent)**: `BLUE` (`#1d4ed8`), `BLUE_SOFT` (`#f8faff`), `BLUE_TINT` (`#e8f0fe`), `BLUE_MID` (`#dbeafe`), `RED` (`#b91c1c`), `RED_SOFT` (`#fef2f2`), `RED_MID` (`#fecaca`)
- **`semantic` (Cross-Modal)**: `GREEN` (`#15803d`), `GREEN_SOFT` (`#dcf3e5`), `CYAN` (`#0e7490`), `CYAN_SOFT` (`#dcf2f6`), `AMBER` (`#b45309`), `AMBER_SOFT` (`#fef0c7`), `VOID_BG` (`#f4f4f5`), `VOID_BR` (`#64748b`), `VOID_TXT` (`#475569`)
- **Wire `kind` values**: `"heavy"`, `"data"`, `"ctrl"` (blue dashed), `"blue"`, `"fwd"` (red dash-dot), `"red"`, `"green"`, `"cyan"`, `"amber"`, `"bw"`, `"bw_new"` (bold), `"bw_dash"`, `"bw_mid"`, `"bw_del"` (mid dashed), `"bw_old"` (light solid), `"bw_ref"` (light dotted), `"aux"`, `"grid"`

---

## 3. Method Signatures & Return Values

### Typography
For `thesis`, ordinary labels and messages default to 400, module titles to 600, table headers and emphasized values to 700. Explicit `txt(weight=...)`, `edge(label_weight=...)` and `seq_msg(weight=...)` take precedence. Numeric weights, numeric strings, `"normal"` and `"bold"` work for both layout and rendering.

- `doc.txt(x, y, s, size=13, weight=400, color=TEXT, align="start", mono=False, math=False, cls="", layer=None, pill=False, pill_fill=PAPER, pill_opacity=0.94, auto_scale=True)`
- `doc.rich_txt(x, y, spans, size=12, align="start", mono=True, layer=None, auto_scale=True)` — `spans`: list of `(text, color, bold, underline[, shift])`. The optional `shift` is `"sub"` or `"sup"`. These remain editable SVG text.
- `doc.measure_text(s, size=13, weight=400, mono=False, math=False, auto_scale=True)` returns `(advance, ascent, descent)` in drawing units. Estimates are the default. For real local font measurements, use `with doc.font_metrics():` around layout and export. This optional context uses Playwright and a browser, caches repeated measurements and applies them to automatic widths and label backgrounds.

#### Optional LaTeX math

- `doc.latex(x, y, source, size=16, color=TEXT, align="start", *, valign="baseline", display=True, engine="latex", preamble="", auto_scale=True, layer=None)` returns the ink bounds `x, y, w, h` and `baseline` in a dict. Horizontal alignment accepts `start`, `middle` or `end`. Vertical alignment accepts `baseline`, `top`, `middle` or `bottom`.
- `doc.measure_latex(source, size=16, *, display=True, engine="latex", preamble="", auto_scale=True)` returns `(width, ascent, descent)`. Measurements and placement reuse the same in-memory outlines across sizes and colors.
- Install `latex` or `xelatex`, `amsmath`, `amssymb` and `dvisvgm` locally. Use a math expression without outer delimiters. For multiple lines use a math-mode environment such as `aligned`. Set `display=False` for inline style. Choose `engine="xelatex"` for Unicode with suitable installed fonts. Use `preamble` for trusted package declarations and macros.
- Only compile reviewed source and preambles. TeX runs locally with shell escape disabled and a timeout. This does not sandbox arbitrary TeX. Avoid commands that need external programs, document-level layout or driver specials. Missing tools or compilation failures are reported explicitly.
- Each formula is a self-contained vector group. Its `data-latex`, `data-engine`, `data-display` and optional `data-preamble` retain the source settings. Edit the generator and regenerate to change symbols. Editing metadata alone does not redraw paths. The group moves and scales as a unit. Static checks use its stored bounds and nominal size, while the browser measures the rendered paths. Viewing and exporting a finished SVG require no TeX installation.

### Anchors and optional layout helpers

`block`, `table_block`, `matrix`, `mux`, `alu`, `adder`, `pipe_reg`, `cmp_circle`, `and_gate`, `graph_node`, `fsm_node`, `stage_box`, `split_cell` and `diamond` all return a dict containing **both** bounding-box fields (`x`, `y`, `w`, `h`) and contour anchor points (`left`, `right`, `top`, `bottom` as `(x, y)` tuples). Each anchor lies on the contour along the corresponding centerline. The ALU’s `left` lands in its notch; use `in1` and `in2` for its operands, as for an adder or AND gate. A MUX provides `out` and numbered inputs (`in1`, `in2`, ...) in supplied order. Register fields provide `in1`/`out1`, etc. Note that `lifeline` returns scalar y-coordinates `{"cx", "top", "bot"}` rather than `(x, y)` tuples, and `edge()` takes circle **centers** with `trim1`/`trim2` rather than contour anchors.

Import these optional functions from `svg_kit`. They return coordinates without drawing anything.

- `distribute(start, end, sizes)` returns leading positions along either axis with equal gaps. A single item is centered.
- `route_ortho(start, end, obstacles=(), gap=8)` returns points for `doc.ortho_wire`. It tries up to two bends first, then searches along padded obstacle boundaries for routes with more turns. Supply intermediate `(x, y, w, h)` rectangles for nodes, text, arrowheads or reserved wire lanes. Exclude endpoint nodes. Check canvas limits, port directions and arrow lead-in yourself.
- `label_position(points, width, height, obstacles=(), gap=4, *, above_only=False)` returns a label **center** beside an orthogonal run. It tries both sides and slides along the line, avoiding the other segments and supplied rectangles. Include any mask in the dimensions. For centered text without a mask, add `(ascent - descent) / 2` to the returned y for the baseline. Both helpers raise `ValueError` when no position fits.

### Routing, Edges & Arrows
- `doc.wire(d, kind="data", arrow=True, arrow_start=False, sw=None, dash=None, layer=None, fg=False, role=None)` — `d` accepts absolute and relative `M/L/H/V/Q/T/C/S/A` commands. Use open paths for arrows. Arcs are approximated by cubic segments. Curved tips use explicit triangles. Use `Z` only without arrows.
- `doc.ortho_wire(pts, kind="data", arrow=True, arrow_start=False, start_dot=False, sw=None, fg=False, *, strict=False)` joins the supplied `(x, y)` points in order, including diagonals. Use `route_ortho` to find bends or supply them yourself. Set `strict=True` to reject diagonal segments before drawing. This argument is independent of the CLI's `--strict`. `start_dot=True` draws a source tap. For a three-way junction use `doc.dot()`.
- `doc.dot(x, y, kind="data", r=3.0, tap=False)` — `tap=True` marks a forwarding source tap (`tap-dot`) rather than a junction of three or more branches (`dot`)
- `doc.edge(p1, p2, kind="bw", arrow=True, arrow_start=False, trim1=0.0, trim2=0.0, bend=0.0, sw=None, dash=None, fg=False, label=None, label_offset=(0, 0), label_size=12, label_color=None, label_weight=None, label_mono=False, label_math=False, label_pill=False)`
- `doc.self_loop(cx, cy, r, angle_deg=90, spread_deg=26, loop_size=46, kind="data", arrow=True, sw=None, label=None, label_gap=16, label_size=12, label_color=None, label_mono=True)`
- `doc.panel_arrow(cx, cy, length=24, kind="bw_mid")`

### Containers, Blocks, Tables, Matrices, Arrays & Bit-Fields
- `doc.domain_panel(x, y, w, h, title=None, tag=None, tone="white", dash=None, rx=0, title_size=13, tag_size=12)` — `tone`: `"white"|"side"|"blue"|"bw"`
- `doc.panel_header(cx, y, title, size=14.5, color=None)`
- `doc.block(x, y, w, h, title, sub=None, lines=None, kind="hw", rx=0, clk=False, title_size=13, sub_size=12, line_size=12, *, outline=None, ports=None)` — `kind`: `"hw"|"reg"|"ctrl"|"blue"|"red"|"green"|"cyan"|"amber"|"muted"|"bw"|"bw_alt"|"bw_inv"`. `lines` accepts strings or `(str, color, is_mono)` tuples. `sub` uses monospace automatically for pure ASCII and body font when it contains CJK.
  - Pass `None` for `w` or `h` to size that dimension from the labels. Check clearance for custom contours.
  - Optional `ports` maps an extra anchor name to `(side, fraction)`. The names `x`, `y`, `w`, `h`, `left`, `right`, `top` and `bottom` are reserved. Fractions run from 0 to 1, top to bottom on the left and right, left to right on the top and bottom. For a concave outline the outermost intersection from that side is used.
  - Omit `outline` for a rectangle with corner radius `rx`. For a polygon, pass at least three distinct `(u, v)` vertices in perimeter order. Each coordinate ranges from 0 to 1 within the block, measured from the top left. The kit scales the outline to the block and closes it automatically. The returned bounding box and ports use the actual polygon bounds, including for inset outlines.
  - Polygons retain the preset styling and centered text layout. The corner radius and internal divider apply only to rectangles. Leave space for labels and any bottom-center clock mark. For asymmetric label placement or curved symbols, compose `poly`, `path`, `circle` and `txt` directly.
- `doc.table_block(x, y, cols, rows, hdr_h=28, row_h=30, header_fill=HDR_DARK, header_text=None, highlight_rows=None, hdr_size=12, cell_size=12, mono=None, grid_color=TEXT)` — `cols`: `[(width, hdr)]`. `header_fill` accepts dark charcoal (`HDR_DARK #3f3f46`, `TEXT #262626`, `INK #111111`) or light gray (`HDR_BG #e5e7eb`); `header_text=None` auto-selects white on dark fills and `INK` on light fills. `mono=None` uses monospace for ASCII cells and body font for CJK cells. `highlight_rows` maps each selected row to `(bg, fg)` (e.g., `(BLUE_TINT, BLUE)` or `(BLUE_SOFT, BLUE)`), using bold weight 700 automatically. A column width of `None` fits the header and cells; `hdr_h=None` and `row_h=None` use calibrated font sizes. Returns a dict with `x`, `y`, `w`, `h`, `left`, `right`, `top`, `bottom`, `row_cys` and `col_xs`.
- `doc.matrix(x, y, cell_size, row_labels, col_labels, values, shade_pred=None, shade_fill=BW_SOFT, border_color=BW_GRID, label_color=BW_MID, text_size=13, label_size=13)` → returns a dict with `x`, `y`, `w`, `h` and `left`, `right`, `top`, `bottom`
- `doc.array_strip(x, y, cell_w, cell_h, values, indices=None, highlight=None, rx=0, gap=0, val_size=14, idx_size=12)` — `highlight`: `{idx: "inv"|"soft"|"blue"|"red"|"green"|"cyan"|"amber"|(fill,stroke,fg,bold)}` → **returns** `[cx_0, cx_1, ...]`
- `doc.bit_row(x, y, h, fields, bit_y_offset=-6, label_size=12.5, val_size=12, bit_size=11.5, mono=None)` — `fields`: `[(w, bits, name[, val[, fill]])]`. Widths are drawing units. Numeric zero is shown in both indices and values. Use `None` or `""` to omit either. `mono=None` keeps bit ranges monospace and uses body font for CJK field names. Returns `[(x1, x2), ...]`.
- `doc.chevron(x, y, w, h, title, sub=None, tip=10, first=False, fill=SURFACE_ALT, stroke=INK, tcol=INK, scol=MUTED, sw=1.4, title_size=12.5, sub_size=11.5)`
- `doc.span_bracket(x1, x2, y, label, above=True, color=INK, size=12, mono=False, sw=1.5)`
- `doc.break_mark(cx, y_top, y_bot, fill=PAPER, stroke=INK)` / `doc.break_mark_v(cy, x_left, x_right, fill=PAPER, stroke=INK)`

### Graphs & FSMs
- `doc.graph_node(cx, cy, r, label, style="white", sw=1.45, size=13, mono=False, bold=False)` — `style`: `"white"|"filled"|"gray"|"muted"|"blue"|"blue_tint"|"blue_mid"|"red"|"green"|"cyan"|"amber"`
- `doc.fsm_node(cx, cy, r, code, label=None, style="white", double=False, code_size=14.5, label_size=12)`

### Sequence Diagrams, Flowcharts & Layered Stacks
- `doc.lifeline(cx, top_y, bot_y, title, sub=None, box_w=114, box_h=None, kind="hw")`
  - With `box_h=None`, the header starts at 44 px with a subtitle or 36 px without one and grows for larger calibrated text. Use `box_w=None` to fit the labels. Explicit dimensions take precedence.
  - Returns `{"cx": cx, "top": top_y + resolved_height, "bot": bot_y}`. Place messages below the returned `top`.
- `doc.activation_bar(cx, y1, y2, w=12, fill=BLUE_SOFT, stroke=BLUE)`
- `doc.seq_flow(messages, top, *, gap=12, size=12, mono=False, kind="data", pill=True, obstacles=())` stacks horizontal `(source_x, target_x, label)` messages below `top` and returns their arrow y coordinates. Use the lowest header edge as `top`. Set lifeline positions yourself and draw activation bars first. Supply reserved rectangles for phase headings or other content. Text metrics are estimated unless inside `doc.font_metrics()`. The helper accounts for the mask and slides captions clear of activations. If an intermediate bar blocks a message or the caption cannot fit, adjust the layout or use explicit coordinates. Check the last row against the lifeline ends.
- `doc.seq_msg(x1, x2, y, label, kind="data", arrow=True, label_offset=-7, size=12, mono=False, pill=True, *, y2=None, snap=True, weight=None, label_x=None)`
  - Supply lifeline centers, send time `y` and optional arrival time `y2`. Omit `y2` for a horizontal message. At export, each end snaps to the facing edge of the bar active at its own time, regardless of call order. A nonzero label offset allows for slope and label width. Set `label_x` to shift the caption along the arrow. Use `snap=False` for explicit endpoints.
- `doc.diamond(cx, cy, w, h, title, sub=None, kind="hw", title_size=12.5, sub_size=11.5)` → returns `x, y, w, h` and vertex coordinates `top`, `bottom`, `left`, `right`
- `doc.layer_stack(x, y, w, layers, layer_h=40, gap=6, title_size=13, sub_size=11.5)` — `layers`: `[(title[, sub[, kind]])]` → returns one dict per layer in a list. Each includes `x`, `y`, `w`, `h`, `cy` and the edge centers `left`, `right`, `top`, `bottom` as `(x, y)` tuples.

### Timelines & Hardware Symbols
- `doc.time_grid(x0, top_y, n_cols, col_w, grid_h, labels=None, axis_label="时钟周期", axis_y=18)`
- `doc.stage_box(cx, cy, label, w=48, h=32, fill=PAPER, stroke=INK, txt_color=INK, dashed=False, hatch=None)` → returns `x, y, w, h` and edge centers `left`, `right`, `top`, `bottom`
- `doc.split_cell(cx, cy, label="Reg", shade="none", shade_fill=GREEN_SOFT, w=48, h=32)` — `shade`: `"none"|"left"|"right"` → returns `x, y, w, h` and edge centers `left`, `right`, `top`, `bottom`
- `doc.pipe_reg(x, y, w, h, name, fields=None, hdr_size=12, field_size=11.5, header_fill=HDR_DARK, header_text=None)` accepts `fields` as `(absolute_y, label)` pairs. A list or tuple of lines makes a multiline label. Each y also sets the corresponding `in1`/`out1`, `in2`/`out2`, … port height.
- `doc.mux(x, y, w, h, inputs=None, title=None, title_in=False, orient="right", fill=PAPER, lbl_size=11.5, port_color=MUTED)` accepts `inputs` as `(position, label)` pairs in port order. Position is an absolute y coordinate for `right` or `left` and an absolute x coordinate for `up` or `down`. Keep positions within the input edge.
- `doc.alu(x, y, w, h, title="ALU", sub=None, fill=PAPER)`
- `doc.adder(x, y, w, h, label="+", sub=None)` / `doc.cmp_circle(cx, cy, r=18, sym="==", kind="hw")` / `doc.and_gate(x, y, w=38, h=36, kind="hw")` / `doc.clk_tick(cx, by, size=5.5, stroke=INK)`
- `doc.legend_bar(items, y=18, right_x=None, show_cross=False, *, cross_label="无点交叉 / 实心相连")` — `items` accepts `(wire_kind, label)` pairs. Set `cross_label` and `time_grid(axis_label=...)` in the figure’s language.

### Low-Level Primitives (pass explicit layer: `doc.bg`, `doc.grid`, `doc.wires`, `doc.nodes`, `doc.fg_wires`, `doc.junctions`, `doc.texts`)
Use `role="box"` for node rectangles and polygons, `role="node"` for circles, `role="group"` for outer containers and `role="wire-data"` for hand-drawn data lines or paths. Layer membership alone does not assign a role. Prefer `doc.wire` for arrows so the kit records the tip and triangle.

- `doc.rect(layer, x, y, w, h, fill=PAPER, stroke=INK, sw=1.5, rx=0, dash=None, role=None, opacity=None)`
- `doc.poly(layer, pts, fill=PAPER, stroke=INK, sw=1.5, dash=None, role=None, join="round")`
- `doc.path(layer, d, fill="none", stroke=INK, sw=1.5, dash=None, role=None)`
- `doc.circle(layer, cx, cy, r, fill=PAPER, stroke=INK, sw=1.5, dash=None, role=None)`
- `doc.line(layer, x1, y1, x2, y2, stroke=INK, sw=1.3, dash=None, role=None)`

---

## 4. CLI Tools & Audit Code Reference

### Unified Pipeline (`scripts/check.py`)
```powershell
python "<skill_dir>/scripts/check.py" my_fig.py [out.svg] [--scale 2] [--fit] [--pad 18] [--pdf] [--gray] [--strict] [--skip-render] [--min-pt 6.0]
```
- `--gray` adds a separate grayscale PNG only when requested. It leaves the original colors intact.
- A generator receives a temporary SVG path. Write a self-contained SVG there. The tool validates new output before replacing the destination. With `--fit`, it fits the generated file at the requested path.
- For existing SVGs, pass just the SVG path and flags. Both tools write a sibling `*_fit.svg` with matching exports when fitting. Use `--in-place` only for an intentional overwrite. Only `data-role="canvas-bg"` marks a resizable background.
- `check.py` checks the final SVG after any fit. Exit 0 means PASS, 1 means failure, and 2 means PARTIAL for unavailable rendering or conflicting export requests. Invalid arguments also exit 2. Explicit `--skip-render` alone requests a static check.
- Static checks follow nested groups, SVG transform attributes, inherited font sizes, inline absolute lengths and common physical units. Browser checks measure shaped text in the root viewBox. Inspect complex CSS, relative units, positioned spans and reused symbols separately.
- For direct SVG, tag wires with `data-role="wire-data"` on a path, line or polyline. Use `box` on block rectangles and polygons, `group` on outer container/domain panels (so entering wires do not trigger `[WIRE-NODE]`), `node` on circles, `dot` for junctions with three or more connected branches and `tap-dot` for forwarding source taps. Untagged geometry has limited coverage.
- `--strict` promotes warnings to failures. Review notes never fail a check. Even a strict pass cannot confirm intended destinations, label ownership, untagged geometry or technical correctness. Run the regression suite from the skill root with `python -m unittest discover -s tests`. Set `SVG_BROWSER_TESTS=1` for browser verification and `SVG_TEX_TESTS=1` for local LaTeX tests.

### Individual Tools
- `audit_svg.py fig.svg [...] [--min-pt 6.0] [--strict]`
- `render_svg.py fig.svg [...] [--scale 2] [--fit] [--in-place] [--pad 18] [--pdf] [--gray] [--no-check] [--allow-overlap]`

### `audit_svg.py` Checks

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
| `[WIRE-NODE]` | Error | Wire cuts through a node or an arrow tip lands inside a node or activation bar |
| `[WIRE-EDGE]` | Error | Wire merges collinearly with a box border (`> 8 px`) |
| `[WIRE-OVERLAP]` | Error | Two wires overlap collinearly (H, V, or diagonal) |
| `[ARROW-OVERLAP]` | Error | Arrowhead triangles overlap |
| `[WIRE-ARROW]` | Error | Another wire passes through / obscures an arrowhead |
| `[DOT-BAD]` | Error | Junction dot has `< 3` outgoing rays, sits on arrowhead, or sits on box edge |
| `[T-NO-DOT]` | Error | Non-arrow wire ends on interior of another wire without a dot |
| `[WIRE-STUB]` | Error | Dangling non-arrow wire endpoint floating in space |
| `[CLK-HIT]` | Error | Non-control wire or text hits a clock triangle |
| `[OUT-CANVAS]` | Error | Label, formula, shape, path or recorded arrow tip extends outside the SVG `viewBox` |
| `[TXT-OVERFLOW]` | Error | Text overflows a box, header, circle or polygon |
| `[PRINT-FONT]` | Error | Label size at `data-print-mm` `< --min-pt` (default `6.0 pt`) |
| `[ARROW-CAP]` | Error | Arrowed wire uses `square`/`round` linecap or `refX` narrower than stroke |
| `[ARROW-CRAMPED]` | Mixed | Very short fallback arrow is an error. A bent lead-in below 14 px is a warning |
| `[LOW-CONTRAST]` | Warning | Similar supported solid colors for text and the topmost filled rectangle, rounded rectangle or polygon behind its center |
| `[INVALID-PATH]` | Error | Malformed path data. The audit skips that path and continues checking other elements |
| `[SVG-LIMIT]` | Warning | Static review skipped or approximated unsupported layout features |
| `[PROSE-WARN]` | Note | Long prose or a note prefix |
| `[TEXT-PARAGRAPH]` | Note | Consecutive aligned labels may form a paragraph |
| `[TEXT-DENSITY]` | Note | Prose-like labels occupy a large share of the figure |
