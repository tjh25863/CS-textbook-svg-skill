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

- With `auto_scale=True`, text is sized for at least 6.55 pt at the specified placement width. Recheck after fitting. `print_mm` calibrates text for embedding and does not set the PDF page width.
- `mode="bw"` converts hex paint attributes to grayscale on export, including markers and patterns. Custom CSS and named colors need separate review. For the default `color` and for `semantic`, apply the built-in styles explicitly. The mode alone does not assign accents.

---

## 2. Exported Color Constants & Wire Kinds

- **Neutral**: `PAPER` (`#ffffff`), `INK` (`#111111`), `TEXT` (`#262626`), `MUTED` (`#525252`), `SUBTLE` (`#94a3b8`), `BORDER` (`#d4d4d8`), `GRID` (`#cbd5e1`), `SURFACE` (`#fafafa`), `SURFACE_ALT` (`#f3f4f6`), `HDR_BG` (`#e5e7eb`)
- **`bw` (B&W)**: `BW_INK` (`#161616`), `BW_MID` (`#666666`), `BW_LIGHT` (`#bdbdbd`), `BW_SOFT` (`#e4e4e4`), `BW_GRID` (`#a4a4a4`)
- **`color` (Dual-Accent)**: `BLUE` (`#1d4ed8`), `BLUE_SOFT` (`#f8faff`), `BLUE_MID` (`#dbeafe`), `RED` (`#b91c1c`), `RED_SOFT` (`#fef2f2`), `RED_MID` (`#fecaca`)
- **`semantic` (Cross-Modal)**: `GREEN` (`#15803d`), `GREEN_SOFT` (`#ccebd7`), `CYAN` (`#0369a1`), `CYAN_SOFT` (`#dbeafe`), `AMBER` (`#a16207`), `AMBER_SOFT` (`#fef3c7`), `VOID_BG` (`#f3f4f6`), `VOID_BR` (`#64748b`), `VOID_TXT` (`#475569`)
- **Wire `kind` values**: `"heavy"`, `"data"`, `"ctrl"` (blue dashed), `"blue"`, `"fwd"` (red dash-dot), `"red"`, `"green"`, `"cyan"`, `"amber"`, `"bw"`, `"bw_new"` (bold), `"bw_dash"`, `"bw_mid"`, `"bw_del"` (mid dashed), `"bw_old"` (light solid), `"bw_ref"` (light dotted), `"aux"`, `"grid"`

---

## 3. Method Signatures & Return Values

### Typography
For `thesis`, ordinary labels and messages default to 400, module titles to 600, table headers and emphasized values to 700. Explicit `txt(weight=...)`, `edge(label_weight=...)` and `seq_msg(weight=...)` take precedence.

- `doc.txt(x, y, s, size=13, weight=400, color=TEXT, align="start", mono=False, math=False, cls="", layer=None, pill=False, pill_fill=PAPER, pill_opacity=0.94, auto_scale=True)`
- `doc.rich_txt(x, y, spans, size=12, align="start", mono=True, layer=None, auto_scale=True)` — `spans`: list of `(text, color, bold, underline)`

### Routing, Edges & Arrows (auto-retracted sharp tips!)
- `doc.wire(d, kind="data", arrow=True, arrow_start=False, sw=None, dash=None, layer=None, fg=False, role=None)` — `d`: SVG path (`M/L/H/V/Q/C`)
- `doc.ortho_wire(pts, kind="data", arrow=True, arrow_start=False, start_dot=False, sw=None, fg=False)` — `pts`: `[(x, y), ...]`
- `doc.dot(x, y, kind="data", r=3.0, tap=False)` — `tap=True` marks a forwarding source tap (`tap-dot`) instead of a 3-way junction (`dot`)
- `doc.edge(p1, p2, kind="bw", arrow=True, arrow_start=False, trim1=0.0, trim2=0.0, bend=0.0, sw=None, dash=None, fg=False, label=None, label_offset=(0, 0), label_size=12, label_color=None, label_weight=None, label_mono=False, label_math=False, label_pill=False)`
- `doc.self_loop(cx, cy, r, angle_deg=90, spread_deg=26, loop_size=46, kind="data", arrow=True, sw=None, label=None, label_gap=16, label_size=12, label_color=None, label_mono=True)`
- `doc.panel_arrow(cx, cy, length=24, kind="bw_mid")`

### Containers, Blocks, Tables, Matrices, Arrays & Bit-Fields
- `doc.domain_panel(x, y, w, h, title=None, tag=None, tone="white", dash=None, rx=0, title_size=13, tag_size=12)` — `tone`: `"white"|"side"|"blue"|"bw"`
- `doc.panel_header(cx, y, title, size=14.5, color=None)`
- `doc.block(x, y, w, h, title, sub=None, lines=None, kind="hw", rx=0, clk=False, title_size=13, sub_size=12, line_size=12, *, outline=None)` — `kind`: `"hw"|"reg"|"ctrl"|"blue"|"red"|"green"|"amber"|"muted"|"bw"|"bw_alt"|"bw_inv"`. `lines` accepts strings or `(str, color, is_mono)` tuples.
  - Omit `outline` for a rectangle with corner radius `rx`. For a polygon, pass at least three distinct `(u, v)` vertices in perimeter order. Each coordinate ranges from 0 to 1 within the block, measured from the top left. The kit scales the outline to the block and closes it automatically.
  - Polygons retain the preset styling and centered text layout. The corner radius and internal divider apply only to rectangles. Leave space for labels and any bottom-center clock mark. For asymmetric label placement or curved symbols, compose `poly`, `path`, `circle` and `txt` directly.
- `doc.table_block(x, y, cols, rows, hdr_h=28, row_h=30, header_fill=INK, header_text=PAPER, highlight_rows=None, hdr_size=12, cell_size=12, mono=True)` — `cols`: `[(width, hdr)]`, `highlight_rows` maps each selected row to `(bg, fg)`. Use `(BLUE_SOFT, BLUE)` for a blue selection. Selected rows automatically use bold text (weight 700). Returns a dict with `x`, `y`, `w`, `h`, `row_cys` (row centers) and `col_xs` (column bounds as `(x1, x2)` pairs).
- `doc.matrix(x, y, cell_size, row_labels, col_labels, values, shade_pred=None, shade_fill=BW_SOFT, border_color=BW_GRID, label_color=BW_MID, text_size=13, label_size=13)` → returns a dict with `x`, `y`, `w`, `h`
- `doc.array_strip(x, y, cell_w, cell_h, values, indices=None, highlight=None, rx=0, gap=0, val_size=14, idx_size=12)` — `highlight`: `{idx: "inv"|"soft"|"blue"|"green"|"amber"|(fill,stroke,fg,bold)}` → **returns** `[cx_0, cx_1, ...]`
- `doc.bit_row(x, y, h, fields, bit_y_offset=-6, label_size=12.5, val_size=12)` — `fields`: `[(w, bits_str, name[, val[, fill]])]` → **returns** `[(x1, x2), ...]`
- `doc.chevron(x, y, w, h, title, sub=None, tip=10, first=False, fill=SURFACE_ALT, stroke=INK, ...)`
- `doc.span_bracket(x1, x2, y, label, above=True, color=INK, size=12, mono=False, sw=1.5)`
- `doc.break_mark(cx, y_top, y_bot, fill=PAPER, stroke=INK)` / `doc.break_mark_v(cy, x_left, x_right, fill=PAPER, stroke=INK)`

### Graphs & FSMs
- `doc.graph_node(cx, cy, r, label, style="white", sw=1.45, size=13, mono=False, bold=False)` — `style`: `"white"|"filled"|"gray"|"muted"|"blue"|"blue_mid"|"red"|"green"|"amber"`
- `doc.fsm_node(cx, cy, r, code, label=None, style="white", double=False, code_size=14.5, label_size=12)`

### Sequence Diagrams, Flowcharts & Layered Stacks
- `doc.lifeline(cx, top_y, bot_y, title, sub=None, box_w=114, box_h=None, kind="hw")`
  - With `box_h=None`, the header is 44 px tall with a subtitle and 36 px without one. An explicit height takes precedence. For mixed headers, use a shared height of 44 px to align their bottoms.
  - Returns `{"cx": cx, "top": top_y + resolved_height, "bot": bot_y}`. Place messages below the returned `top`.
- `doc.activation_bar(cx, y1, y2, w=12, fill=BLUE_SOFT, stroke=BLUE)`
- `doc.seq_msg(x1, x2, y, label, kind="data", arrow=True, label_offset=-7, size=12, mono=False, pill=True, *, snap=True, weight=None)`
  - Supply the two lifeline centers. At export, both endpoints stop at the facing edges of activation bars spanning `y`, in either direction and regardless of call order. Labels center on the visible line. Use `snap=False` for explicit endpoints.
- `doc.diamond(cx, cy, w, h, title, sub=None, kind="ctrl", title_size=12.5, sub_size=11.5)` → returns the vertex coordinates `{"top": (cx, cy-h/2), "bottom": (cx, cy+h/2), "left": (cx-w/2, cy), "right": (cx+w/2, cy)}`
- `doc.layer_stack(x, y, w, layers, layer_h=40, gap=6, title_size=13, sub_size=11.5)` — `layers`: `[(title[, sub[, kind]])]` → returns one dict per layer in a list. Each includes `x`, `y`, `w`, `h`, `cy` and the edge centers `left`, `right`, `top`, `bottom` as `(x, y)` tuples.

### Timelines & Hardware Symbols
- `doc.time_grid(x0, top_y, n_cols, col_w, grid_h, labels=None, axis_label="时钟周期 →", axis_y=18)`
- `doc.stage_box(cx, cy, label, w=48, h=32, fill=PAPER, stroke=INK, txt_color=INK, dashed=False, hatch=None)` → returns a dict mapping `left`, `right`, `top`, `bottom` to edge centers as `(x, y)` tuples
- `doc.split_cell(cx, cy, label="Reg", shade="none", shade_fill=GREEN_SOFT, w=48, h=32)` — `shade`: `"none"|"left"|"right"` → returns a dict mapping `left`, `right`, `top`, `bottom` to edge centers as `(x, y)` tuples
- `doc.pipe_reg(x, y, w, h, name, fields=None, hdr_size=12, field_size=11.5)`
- `doc.mux(x, y, w, h, inputs=None, title=None, title_in=False, orient="right", fill=PAPER, lbl_size=11.5)`
- `doc.alu(x, y, w, h, title="ALU", sub=None, fill=PAPER)` → returns a dict mapping `left`, `right`, `in1`, `in2` to `(x, y)` tuples
- `doc.adder(x, y, w, h, label="+", sub=None)` / `doc.cmp_circle(cx, cy, r=18, sym="==", kind="ctrl")` / `doc.and_gate(x, y, w=38, h=36, kind="ctrl")` / `doc.clk_tick(cx, by, size=5.5, stroke=INK)`
- `doc.legend_bar(items, y=18, right_x=None, show_cross=False)` — `items`: `[(wire_kind, label), ...]`

### Low-Level Primitives (pass explicit layer: `doc.bg`, `doc.grid`, `doc.wires`, `doc.nodes`, `doc.fg_wires`, `doc.junctions`, `doc.texts`)
- `doc.rect(layer, x, y, w, h, fill=PAPER, stroke=INK, sw=1.5, rx=0, dash=None, role=None, opacity=None)`
- `doc.poly(layer, pts, fill=PAPER, stroke=INK, sw=1.5, dash=None, role=None, join="round")`
- `doc.path(layer, d, fill="none", stroke=INK, sw=1.5, dash=None, role=None)`
- `doc.circle(layer, cx, cy, r, fill=PAPER, stroke=INK, sw=1.5, dash=None, role=None)`
- `doc.line(layer, x1, y1, x2, y2, stroke=INK, sw=1.3, dash=None, role=None)`

---

## 4. CLI Tools & Audit Code Reference

### Unified Pipeline (`scripts/check.py`)
```powershell
python "<skill_dir>\scripts\check.py" my_fig.py [out.svg] [--scale 2] [--fit] [--pad 18] [--pdf] [--gray] [--strict] [--skip-render] [--min-pt 6.5]
```
- `--gray` adds a separate grayscale PNG only when requested. It leaves the original colors intact.
- A generator receives a temporary SVG path. Write a self-contained SVG there. The tool validates new output before replacing the destination. With `--fit`, it fits the generated file at the requested path.
- For existing SVGs, pass just the SVG path and flags. Both tools write a sibling `*_fit.svg` with matching exports when fitting. Use `--in-place` only for an intentional overwrite. Only `data-role="canvas-bg"` marks a resizable background.
- `check.py` checks the final SVG after any fit. Exit 0 means PASS, 1 means failure, and 2 means PARTIAL for unavailable rendering or conflicting export requests. Invalid arguments also exit 2. Explicit `--skip-render` alone requests a static check.
- Geometry checks work best with the kit's flat SVG, numeric coordinates and semantic roles. Inspect external files with groups, transforms, CSS or custom paths manually. Use `--strict` when every warning should fail the check.

### Individual Tools
- `audit_svg.py fig.svg [...] [--min-pt 6.5] [--strict]`
- `render_svg.py fig.svg [...] [--scale 2] [--fit] [--in-place] [--pad 18] [--pdf] [--gray] [--no-check] [--allow-overlap]`

### `audit_svg.py` Checks
| Code | Severity | Meaning |
| :--- | :--- | :--- |
| `[TXT-TXT]` | Error | Two text elements overlap |
| `[WIRE-TXT]` | Error | Wire or arrowhead tip crosses un-pilled text |
| `[WIRE-NODE]` | Error | Wire cuts through a node or an arrow tip lands inside an activation bar |
| `[WIRE-EDGE]` | Error | Wire merges collinearly with a box border (`> 8 px`) |
| `[WIRE-OVERLAP]` | Error | Two wires overlap collinearly (H, V, or diagonal) |
| `[WIRE-ARROW]` | Error | Another wire passes through / obscures an arrowhead |
| `[DOT-BAD]` | Error | Junction dot has `< 3` outgoing rays, sits on arrowhead, or sits on box edge |
| `[T-NO-DOT]` | Error | Non-arrow wire ends on interior of another wire without a dot |
| `[WIRE-STUB]` | Error | Dangling non-arrow wire endpoint floating in space |
| `[CLK-HIT]` | Error | Non-control wire or text hits a clock triangle |
| `[OUT-CANVAS]` | Error | Text extends outside the SVG `viewBox` |
| `[TXT-OVERFLOW]` | Error | Text overflows a box, header, circle or polygon |
| `[PRINT-FONT]` | Error | Label size at `data-print-mm` `< --min-pt` (default `6.5 pt`) |
| `[ARROW-CAP]` | Error | Arrowed wire uses `square`/`round` linecap or `refX` narrower than stroke |
| `[ARROW-CRAMPED]` | Mixed | Very short fallback arrow is an error. A bent lead-in below 14 px is a warning |
| `[LOW-CONTRAST]` | Warning | Similar hex text and box colors |
| `[PROSE-WARN]` | Warning | Verbose sentence or `注：`/`Note:` prefix inside diagram |
