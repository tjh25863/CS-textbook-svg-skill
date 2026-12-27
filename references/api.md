# SVG drawing API

When run through [check.py](../scripts/check.py), a generator can import directly from `svg_kit`. When running the generator on its own, put the skill’s `scripts` directory on the Python import path. See [export options and audit codes](audit-codes.md) for CLI usage and diagnostics.

---

## 1. Constructor & Export

```python
from svg_kit import SvgDoc

doc = SvgDoc(
    width=780, height=340, title="", desc="",
    print_mm=150,           # target placement width in mm (used for font calibration & audit)
    mode="color",           # "color" | "bw" | "semantic"
    font_profile="sans",    # "sans" / "slides" (YaHei/PingFang) | "thesis" (Times New Roman + SimSun)
    lang="zh",              # built-in axis and crossing labels only ("zh" or "en")
    blue="classic",         # "classic" / "balanced"
)
doc.save(path)              # -> (Path, width, height)
doc.to_svg()                # -> str
```

- With `auto_scale=True`, small text is raised to about 6.05 pt at the specified placement width (`print_mm`), allowing for rounding above the 6 pt audit threshold. Choose an initial canvas `width` close to the content rather than relying on `--fit` to shrink an oversized canvas, and recheck after fitting. `--min-pt` changes the audit threshold only. `print_mm` calibrates text for embedding and does not set the PDF page width.
- `mode="bw"` converts supported solid paint attributes to grayscale on export, including markers and patterns. The kit recognizes `#rgb`, `#rrggbb`, opaque `rgb()` and common color names. Check other paints and custom CSS separately. `"color"` and `"semantic"` are style conventions applied explicitly via palette tokens and wire/block kinds (`mode` itself does not assign accents).
- The default is classic blue. For balanced blue, set `blue="balanced"` and keep the usual `BLUE`, `BLUE_SOLID`, `BLUE_TINT`, `BLUE_MID` and component styles. On export, matching hex values in `fill`, `stroke` and `stop-color` switch together, including arrows and hatching. This also applies to identical literal hex colors. CSS and other color formats are untouched. `BLUE_SOFT` is shared. `bw` ignores the blue setting. The former `blue="textbook"` remains an alias for `"balanced"`.

---

## 2. Exported Color Constants & Wire Kinds

See [palettes and suggested roles](visual-system.md#1-built-in-palettes) for exact colors.

Unknown `mode` or `font_profile` values warn and fall back to `color` or `sans`, respectively. Style names depend on the component. Unknown presets for wires, panels, blocks, nodes, gates, decisions and array highlights produce a Python warning and use the component's fallback style. Check the generator output for these warnings even if the SVG passes inspection.

- **Neutral**: `PAPER`, `INK`, `TEXT`, `MUTED`, `SUBTLE`, `BORDER`, `GRID`, `SURFACE`, `SURFACE_ALT`, `HDR_BG`, `HDR_DARK`
- **`bw` (B&W)**: `BW_INK`, `BW_MID`, `BW_LIGHT`, `BW_SOFT`, `BW_GRID`
- **`color` (Dual-Accent)**: `BLUE`, `BLUE_SOLID`, `BLUE_SOFT`, `BLUE_TINT`, `BLUE_MID`, `RED`, `RED_SOFT`, `RED_MID`
- **Named blues**: `BLUE_CLASSIC`, `BLUE_CLASSIC_SOLID`, `BLUE_CLASSIC_TINT`, `BLUE_CLASSIC_MID` alias the defaults. `BLUE_BALANCED`, `BLUE_BALANCED_SOLID`, `BLUE_BALANCED_TINT`, `BLUE_BALANCED_MID` provide the alternate colors for individual paints or custom SVG.
- **`semantic` (Dependencies and timelines)**: `GREEN`, `GREEN_SOFT`, `CYAN`, `CYAN_SOFT`, `AMBER`, `AMBER_SOFT`, `VOID_BG`, `VOID_BR`, `VOID_TXT`
- **Wire `kind` values**: `"heavy"`, `"data"`, `"ctrl"` (blue dashed), `"blue"`, `"fwd"` (red dash-dot), `"red"`, `"green"`, `"cyan"`, `"amber"`, `"bw"`, `"bw_new"` (bold), `"bw_dash"`, `"bw_mid"`, `"bw_del"` (mid dashed), `"bw_old"` (light solid), `"bw_ref"` (light dotted), `"aux"`, `"grid"`

---

## 3. Method Signatures & Return Values

### Typography
For `thesis`, ordinary labels and messages default to 400, module titles to 600, table headers and emphasized values to 700. Explicit `txt(weight=...)`, `edge(label_weight=...)` and `seq_msg(weight=...)` take precedence. Numeric weights, numeric strings, `"normal"` and `"bold"` work for both layout and rendering.

- `doc.txt(x, y, s, size=13, weight=400, color=TEXT, align="start", mono=False, math=False, cls="", layer=None, pill=False, pill_fill=PAPER, pill_opacity=0.94, auto_scale=True)`
- `doc.rich_txt(x, y, spans, size=12, align="start", mono=True, layer=None, auto_scale=True)` — `spans`: list of `(text, color, bold, underline[, shift])`. The optional `shift` is `"sub"` or `"sup"`. These remain editable SVG text.
- `doc.measure_text(s, size=13, weight=400, mono=False, math=False, auto_scale=True)` returns `(advance, ascent, descent)` in drawing units. Estimates are the default. For real local font measurements, use `with doc.font_metrics():` around layout and export. This optional context uses Playwright and a browser, caches repeated measurements and applies them to automatic widths and label backgrounds.

See [optional LaTeX math](latex-math.md) for `doc.latex()` and `doc.measure_latex()`.

### Anchors and optional layout helpers

`block`, `table_block`, `matrix`, `mux`, `alu`, `adder`, `pipe_reg`, `cmp_circle`, `and_gate`, `graph_node`, `fsm_node`, `stage_box`, `split_cell` and `diamond` all return a dict containing **both** bounding-box fields (`x`, `y`, `w`, `h`) and contour anchor points (`left`, `right`, `top`, `bottom` as `(x, y)` tuples). Each anchor lies on the contour along the corresponding centerline. The ALU’s `left` lands in its notch; use `in1` and `in2` for its operands, as for an adder or AND gate. A MUX provides `out` and numbered inputs (`in1`, `in2`, ...) in supplied order. Register fields provide `in1`/`out1`, etc. Note that `lifeline` returns scalar y-coordinates `{"cx", "top", "bot"}` rather than `(x, y)` tuples, and `edge()` takes circle **centers** with `trim1`/`trim2` rather than contour anchors.

Import these optional functions from `svg_kit`. They return coordinates without drawing anything.

- `distribute(start, end, sizes)` returns leading positions along either axis with equal gaps. A single item is centered.
- `route_ortho(start, end, obstacles=(), gap=8)` returns points for `doc.ortho_wire`. It tries up to two bends first, then searches along padded obstacle boundaries for routes with more turns. Supply intermediate `(x, y, w, h)` rectangles for nodes, text, arrowheads or reserved wire lanes. Exclude endpoint nodes. Check canvas limits, port directions and arrow lead-in yourself.
- `label_position(points, width, height, obstacles=(), gap=4, *, above_only=False)` returns a label **center** beside an orthogonal run. It tries both sides and slides along the line, avoiding the other segments and supplied rectangles. Include any mask in the dimensions. For centered text without a mask, add `(ascent - descent) / 2` to the returned y for the baseline. Both helpers raise `ValueError` when no position fits.

### Routing, Edges & Arrows
- `doc.wire(d, kind="data", arrow=True, arrow_start=False, sw=None, dash=None, layer=None, fg=False, role=None)` — `d` accepts absolute and relative `M/L/H/V/Q/T/C/S/A` commands. Use open paths for arrows. The undirected styles `grid` and `bw_ref` ignore arrow requests with a Python warning. Pass `arrow=False` for these styles. Use `blue` or `red` for solid accent lines. Set `sw` and `dash` independently as needed (`dash=""` clears a preset pattern). Arcs are approximated by cubic segments. Curved tips use explicit triangles. Use `Z` only without arrows.
- `doc.ortho_wire(pts, kind="data", arrow=True, arrow_start=False, start_dot=False, sw=None, fg=False, *, strict=False, role=None)` joins the supplied `(x, y)` points in order, including diagonals. Use `route_ortho` to find bends or supply them yourself. Set `strict=True` to reject diagonal segments before drawing. This argument is independent of the CLI's `--strict`. `start_dot=True` draws a source tap. For a three-way wiring junction use `doc.dot()`. For flowchart paths whose merges conventionally omit dots, set `role="wire-flow"` on the paths with `wire` or `ortho_wire`. These paths still participate in collision checks.
- `doc.dot(x, y, kind="data", r=3.0, tap=False)` — `tap=True` marks a forwarding source tap (`tap-dot`) rather than a junction of three or more branches (`dot`)
- `doc.edge(p1, p2, kind="bw", arrow=True, arrow_start=False, trim1=0.0, trim2=0.0, bend=0.0, sw=None, dash=None, fg=False, label=None, label_offset=None, label_size=12, label_color=None, label_weight=None, label_mono=False, label_math=False, label_pill=False)`
  - With `label_offset=None`, the label sits beside the line or outside the bend, using the label size and optional mask. Check nearby objects and other edges yourself. An explicit `(dx, dy)` positions the text baseline relative to the edge midpoint. `(0, 0)` puts the baseline on the edge.
- `doc.self_loop(cx, cy, r, angle_deg=90, spread_deg=26, loop_size=46, kind="data", arrow=True, sw=None, label=None, label_gap=16, label_size=12, label_color=None, label_mono=True)`
- `doc.panel_arrow(cx, cy, length=24, kind="bw_mid")`

### Containers, Blocks, Tables, Matrices, Arrays & Bit-Fields

For solid fills, table and register headers, shaded matrix cells, bit fields, chevrons, stage boxes, MUX and ALU labels adapt to the background when their text color is `None`. They use white on dark fills and their usual dark ink on light fills. Explicit colors take precedence. Set text colors yourself for custom shapes, patterns and gradients.

- `doc.domain_panel(x, y, w, h, title=None, tag=None, tone="white", dash=None, rx=0, title_size=13, tag_size=12)` — `tone`: `"white"|"side"|"blue"|"bw"`
- `doc.panel_header(cx, y, title, size=14.5, color=None)`
- `doc.block(x, y, w, h, title, sub=None, lines=None, kind="hw", rx=0, clk=False, title_size=13, sub_size=12, line_size=12, *, outline=None, ports=None)` — `kind`: `"hw"|"reg"|"ctrl"|"blue"|"red"|"green"|"cyan"|"amber"|"muted"|"bw"|"bw_alt"|"bw_inv"`. `lines` accepts strings or `(str, color, is_mono)` tuples. `sub` uses monospace automatically for pure ASCII and body font when it contains CJK.
  - Pass `None` for `w` or `h` to size that dimension from the labels. Check clearance for custom contours.
  - Optional `ports` maps an extra anchor name to `(side, fraction)`. The names `x`, `y`, `w`, `h`, `left`, `right`, `top` and `bottom` are reserved. Fractions run from 0 to 1, top to bottom on the left and right, left to right on the top and bottom. For a concave outline the outermost intersection from that side is used.
  - Omit `outline` for a rectangle with corner radius `rx`. For a polygon, pass at least three distinct `(u, v)` vertices in perimeter order. Each coordinate ranges from 0 to 1 within the block, measured from the top left. The kit scales the outline to the block and closes it automatically. The returned bounding box and ports use the actual polygon bounds, including for inset outlines.
  - Polygons retain the preset styling and centered text layout. The corner radius and internal divider apply only to rectangles. Leave space for labels and any bottom-center clock mark. For asymmetric label placement or curved symbols, compose `poly`, `path`, `circle` and `txt` directly.
- `doc.table_block(x, y, cols, rows, hdr_h=28, row_h=30, header_fill=HDR_DARK, header_text=None, highlight_rows=None, hdr_size=12, cell_size=12, mono=None, grid_color=TEXT)` — `cols`: `[(width, hdr)]`. Use `header_fill=BLUE_SOLID` for a deep blue header with white text in tables or pipeline registers. The default header is charcoal. `header_text=None` selects white on dark fills and `INK` on light fills. `mono=None` uses monospace for ASCII cells and body font for CJK cells. `highlight_rows` maps each selected row to `(bg, fg)` (e.g., `(BLUE_TINT, BLUE)` or `(BLUE_SOFT, BLUE)`), using bold weight 700 automatically. A column width of `None` fits the header and cells; `hdr_h=None` and `row_h=None` use calibrated font sizes. Returns a dict with `x`, `y`, `w`, `h`, `left`, `right`, `top`, `bottom`, `row_cys` and `col_xs`.
- `doc.matrix(x, y, cell_size, row_labels, col_labels, values, shade_pred=None, shade_fill=BW_SOFT, border_color=BW_GRID, label_color=BW_MID, text_size=13, label_size=13, *, shade_text=None)` → returns a dict with `x`, `y`, `w`, `h` and `left`, `right`, `top`, `bottom`
- `doc.array_strip(x, y, cell_w, cell_h, values, indices=None, highlight=None, rx=0, gap=0, val_size=14, idx_size=12)` — `highlight`: `{idx: "inv"|"soft"|"blue"|"red"|"green"|"cyan"|"amber"|(fill,stroke,fg,bold)}` → **returns** `[cx_0, cx_1, ...]`. With no gap, highlighted cells paint over adjacent plain borders. Adjacent highlights share the border color of the later cell.
- `doc.bit_row(x, y, h, fields, bit_y_offset=-6, label_size=12.5, val_size=12, bit_size=11.5, mono=None, *, val_color=None, name_color=None)` accepts `(w, bits, name[, val[, fill[, value_color]]])` per field. Names and values default to `INK` and `TEXT` on light fields. Set `val_color=BLUE` for the former row-wide emphasis. A field’s sixth entry overrides the row color for that value. Widths are drawing units. Zero is visible. Use `None` or `""` to omit a bit range or value. `mono=None` keeps ranges monospace and uses body font for CJK field names. Returns `[(x1, x2), ...]`.
- `doc.chevron(x, y, w, h, title, sub=None, tip=10, first=False, fill=SURFACE_ALT, stroke=INK, tcol=None, scol=None, sw=1.4, title_size=12.5, sub_size=11.5)`
- `doc.span_bracket(x1, x2, y, label, above=True, color=INK, size=12, mono=False, sw=1.5)`
- `doc.break_mark(cx, y_top, y_bot, fill=PAPER, stroke=INK)` / `doc.break_mark_v(cy, x_left, x_right, fill=PAPER, stroke=INK)`

### Graphs & FSMs
- `doc.graph_node(cx, cy, r, label, style="white", sw=1.45, size=13, mono=False, bold=False)` — `style`: `"white"|"filled"|"gray"|"muted"|"blue"|"blue_tint"|"blue_mid"|"red"|"green"|"cyan"|"amber"`
- `doc.fsm_node(cx, cy, r, code, label=None, style="white", double=False, code_size=14.5, label_size=12)` accepts the graph node styles except `filled` and `muted`.

### Sequence Diagrams, Flowcharts & Layered Stacks
- `doc.lifeline(cx, top_y, bot_y, title, sub=None, box_w=114, box_h=None, kind="hw")`
  - With `box_h=None`, the header starts at 44 px with a subtitle or 36 px without one and grows for larger calibrated text. Use `box_w=None` to fit the labels. Explicit dimensions take precedence.
  - Returns `{"cx": cx, "top": top_y + resolved_height, "bot": bot_y}`. Place messages below the returned `top`.
- `doc.activation_bar(cx, y1, y2, w=12, fill=BLUE_SOFT, stroke=BLUE)`
- `doc.seq_flow(messages, top, *, gap=12, size=12, mono=False, kind="data", pill=True, obstacles=())` stacks horizontal `(source_x, target_x, label)` messages below `top` and returns their arrow y coordinates. Use the lowest header edge as `top`. Set lifeline positions yourself and draw activation bars first. Supply reserved rectangles for phase headings or other content. Text metrics are estimated unless inside `doc.font_metrics()`. The helper accounts for the mask and slides captions clear of activations. If an intermediate bar blocks a message or the caption cannot fit, adjust the layout or use explicit coordinates. Check the last row against the lifeline ends.
- `doc.seq_msg(x1, x2, y, label, kind="data", arrow=True, label_offset=-7, size=12, mono=False, pill=True, *, y2=None, snap=True, weight=None, label_x=None)`
  - Supply lifeline centers, send time `y` and optional arrival time `y2`. Omit `y2` for a horizontal message. At export, each end snaps to the facing edge of the bar active at its own time, regardless of call order. A nonzero label offset allows for slope and label width. Set `label_x` to shift the caption along the arrow. Use `snap=False` for explicit endpoints.
- `doc.diamond(cx, cy, w, h, title, sub=None, kind="hw", title_size=12.5, sub_size=11.5)` accepts the gate colors below plus `bw` and `bw_alt`. Returns `x, y, w, h` and vertex coordinates `top`, `bottom`, `left`, `right`.
- `doc.layer_stack(x, y, w, layers, layer_h=40, gap=6, title_size=13, sub_size=11.5)` — `layers`: `[(title[, sub[, kind]])]` → returns one dict per layer in a list. Each includes `x`, `y`, `w`, `h`, `cy` and the edge centers `left`, `right`, `top`, `bottom` as `(x, y)` tuples.

### Timelines & Hardware Symbols
- `doc.time_grid(x0, top_y, n_cols, col_w, grid_h, labels=None, axis_label=..., axis_y=18)` — Omitting `axis_label` uses the document’s `lang` setting. Pass `None` to omit the axis text.
- `doc.stage_box(cx, cy, label, w=48, h=32, fill=PAPER, stroke=INK, txt_color=None, dashed=False, hatch=None, *, label_size=12.5, mono=None)`
- `doc.split_cell(cx, cy, label="Reg", shade="none", shade_fill=GREEN_SOFT, w=48, h=32, *, label_size=12.5, mono=None)` accepts `"none"`, `"left"` or `"right"` for `shade`.
  Both use a common calibrated label size regardless of length. By default, Latin stage codes retain their monospace face alongside Chinese status text. Pure Chinese labels use the document profile. Set `mono` explicitly to override. Allow room for longer labels.
- `doc.pipe_reg(x, y, w, h, name, fields=None, hdr_size=12, field_size=11.5, header_fill=HDR_DARK, header_text=None)` accepts `fields` as `(absolute_y, label)` pairs. A list or tuple of lines makes a multiline label. Each y also sets the corresponding `in1`/`out1`, `in2`/`out2`, … port height.
- `doc.mux(x, y, w, h, inputs=None, title=None, title_in=False, orient="right", fill=PAPER, lbl_size=11.5, port_color=None, *, title_color=None)` accepts `inputs` as `(position, label)` pairs in port order. Position is an absolute y coordinate for `right` or `left` and an absolute x coordinate for `up` or `down`. Keep positions within the input edge.
- `doc.alu(x, y, w, h, title="ALU", sub=None, fill=PAPER, *, tcol=None, scol=None)`
- `doc.adder(x, y, w, h, label="+", sub=None)` / `doc.cmp_circle(cx, cy, r=18, sym="==", kind="hw")` / `doc.and_gate(x, y, w=38, h=36, kind="hw")` / `doc.clk_tick(cx, by, size=5.5, stroke=INK)`
  The comparator and AND gate support `hw` (neutral), `blue` or `ctrl`, `red` or `fwd`, `green`, `cyan` and `amber`. Set the wire style separately.
- `doc.legend_bar(items, y=18, right_x=None, show_cross=False, *, cross_label=...)` — `items` accepts `(wire_kind, label)` pairs. Omitting `cross_label` uses the document’s `lang` setting. Explicit labels take precedence in any language.

### Low-Level Primitives (pass explicit layer: `doc.bg`, `doc.grid`, `doc.wires`, `doc.nodes`, `doc.fg_wires`, `doc.junctions`, `doc.texts`)
Use `role="box"` for node rectangles and polygons, `role="node"` for circles, `role="group"` for outer containers and `role="wire-data"` for hand-drawn data lines or paths. Layer membership alone does not assign a role. Prefer `doc.wire` for arrows so the kit records the tip and triangle.

- `doc.rect(layer, x, y, w, h, fill=PAPER, stroke=INK, sw=1.5, rx=0, dash=None, role=None, opacity=None)`
- `doc.poly(layer, pts, fill=PAPER, stroke=INK, sw=1.5, dash=None, role=None, join="round")`
- `doc.path(layer, d, fill="none", stroke=INK, sw=1.5, dash=None, role=None)`
- `doc.circle(layer, cx, cy, r, fill=PAPER, stroke=INK, sw=1.5, dash=None, role=None)`
- `doc.line(layer, x1, y1, x2, y2, stroke=INK, sw=1.3, dash=None, role=None)`
