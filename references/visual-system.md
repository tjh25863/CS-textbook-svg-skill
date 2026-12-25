# Visual System Reference

## 1. Built-in palettes

Prefer the named colors and styles in [svg_kit.py](../scripts/svg_kit.py). Start with `color` and add accents where they help readers follow the diagram. Keep each color's meaning consistent. Use a different palette when the user or a supplied reference calls for it.

### `color` — Dual-Accent Textbook
Best for system/hardware architectures, microarchitecture, lookup tables + logic, OS/network subsystems, FSMs, flowcharts and protocol frames.

| Token | Hex | Visual Role |
| :--- | :--- | :--- |
| `PAPER` | `#ffffff` | Main open canvas and primary blocks |
| `INK` | `#111111` | Outer frames, primary borders, main data/address wires, optional pure-black header |
| `TEXT` | `#262626` | Standard body labels, crisp near-black table internal gridlines, optional deep-charcoal header |
| `MUTED` | `#525252` | Secondary annotations, bit ranges, MUX port indices, ellipsis `⋮` |
| `SUBTLE` | `#94a3b8` | Macro domain container borders, vertical phase dividers |
| `BORDER` / `GRID` | `#cbd5e1` | Subtle internal block dividers and dashed timeline grids |
| `SURFACE` / `SURFACE_ALT` | `#fafafa` / `#f4f4f5` | Peripheral side panels, neutral registers, secondary offset fields |
| `HDR_DARK` / `HDR_BG` | `#3f3f46` / `#e5e7eb` | Flexible table/register header fills: medium charcoal `HDR_DARK` (or `TEXT`/`INK`) for crisp hardware anchors; light gray `HDR_BG` for dense or multi-table layouts |
| `BLUE` / `BLUE_SOFT` / `BLUE_TINT` / `BLUE_MID` | `#1d4ed8` / `#f8faff` / `#e8f0fe` / `#dbeafe` | Two complementary roles: (1) focus/selection fills & borders, (2) dashed control/index wires (`ctrl`). Use whisper-light `BLUE_SOFT` for airy bordered focus blocks and panels; use `BLUE_TINT` when an unbordered highlight (selected table row, bitfield, overlap strip) needs clearer visibility; reserve `BLUE_MID` for a stronger step in an ordered scale |
| `RED` / `RED_SOFT` / `RED_MID` | `#b91c1c` / `#fef2f2` / `#fecaca` | Feedback/writeback/refill/redirect paths (`fwd` dash-dot), hazards, alerts or removed items. Prefer neutral ink for routine labels and MUX port indices. |

> Choose flexibly among `BLUE_SOFT` vs `BLUE_TINT` and `HDR_DARK`/`TEXT`/`INK` vs `HDR_BG` based on the figure’s density and visual weight; keep choices consistent within a figure and across sibling figures. Structural logic gates (`cmp_circle`, `and_gate`) and flowchart decisions (`diamond`) default to neutral (`kind="hw"`).

Use `blue` and `red` for solid accent wires. Reserve `ctrl` and `fwd` for the control and feedback roles below.

| Wire `kind` | Color | Stroke Width | Dash Pattern | Semantic Meaning |
| :--- | :--- | :--- | :--- | :--- |
| `"heavy"` | `#111111` | `2.15` | solid | Main data path / primary bus |
| `"data"` | `#111111` | `1.65` | solid | Secondary data / address / normal transition |
| `"ctrl"` | `#1d4ed8` | `1.55` | `6 4` | Control / enable / index / condition-true signal |
| `"fwd"` | `#b91c1c` | `1.75` | `9 3 2 3` | Writeback / feedback / refill / redirect (macro architecture) |
| `"aux"` | `#525252` | `1.35` | solid | Timeline axis / auxiliary pointer |
| `"grid"` | `#cbd5e1` | `0.95` | `3 3` | Background cycle/slot guide lines |

---

### `semantic` — Cross-Modal Semantic Color (Space-Time / Multi-Track Style)
Best for execution pipelines, multi-thread schedules, cache coherence, and hazard/dependency tracing. Use `semantic` tracks (green/cyan/amber) to trace distinct dependency chains in space-time diagrams, rather than mixing them with macro-architecture `fwd` red feedback wires.

A typical cell uses a **crisp `#111111` outline** (`sw=1.2–1.35`), filled with a **balanced low-saturation pastel** paired with a **high-contrast dark ink** for arrows and cross-linked text tokens:

| Track | Pastel Fill | Matching Dark Ink | Semantic Role |
| :--- | :--- | :--- | :--- |
| **Pine Green** | `#dcf3e5` (`GREEN_SOFT`) | `#15803d` (`GREEN`) | 0-stall forwarding, hit, parallel safe, write half-cell, valid target |
| **Teal Cyan** | `#dcf2f6` (`CYAN_SOFT`) | `#0e7490` (`CYAN`) | Read half-cell, secondary bypass/stream, thread B (distinct from `BLUE`) |
| **Warm Amber** | `#fef0c7` (`AMBER_SOFT`) | `#b45309` (`AMBER`) | Stall/wait dependency (e.g., load-use), miss, contention |
| **Neutral Void** | `#f4f4f5` (`VOID_BG`) | `#475569` (`VOID_TXT`), border `#64748b` dashed | Bubble, flush, idle slot, evicted/invalid entry |

**Cross-Modal Linking Technique**:
In the left instruction/event column, use `doc.rich_txt(...)` to color the **producer** register/variable in the track's dark ink (bold), and color + **underline** the **consumer** operand in the same dark ink. Use the exact same color for the dependency arrow, shaded cell half, and any concise bottom cycle tag.

---

### `bw` — Pure B&W Monochrome Textbook
Use when a monochrome figure is requested or when matching an existing black-and-white series.

| Token | Hex | Visual Role |
| :--- | :--- | :--- |
| `PAPER` | `#ffffff` | Open canvas background, normal nodes/cells |
| `BW_INK` | `#161616` | Primary edges, node strokes, active values, **inverted focus/root node fill** |
| `BW_MID` | `#666666` | Matrix row/col indices, return arrows, deleted edges (dashed), inter-panel `→` |
| `BW_LIGHT` | `#bdbdbd` | Demoted unchanged context edges in diff views, dotted unused reference edges |
| `BW_SOFT` | `#e4e4e4` | Shaded special cells (e.g., `+\infty`, active subarray/element highlight) |
| `BW_GRID` | `#a4a4a4` | Subtle matrix/table cell borders |

**3-Tier Monochrome Diff Encoding** (e.g., comparing baseline vs. mutated graph/tree):
- **Deleted edge (`bw_del`)**: `#666666`, dashed `5 3.5`, width `1.25`
- **Unchanged edge (`bw_old`)**: `#bdbdbd`, solid, width `1.35`
- **Newly added / chosen edge (`bw_new`)**: `#161616`, solid, width `2.25`
- **Root / start / focus node (`style="filled"`)**: solid `#161616` fill + `#ffffff` bold text

---

## 2. Typography & Placement Width

The kit uses the placement width (`data-print-mm`, default 150 mm) and SVG width `W` to estimate label size. Set the width if the document specifies one.

$$\text{Label Size (pt)} = \text{font\_px} \times \frac{\text{print\_mm} \times 72 / 25.4}{W}$$

Aim for at least 6.5 pt for ordinary labels. Short secondary labels can use 6 pt when legible. The pixel sizes below are starting points for the suggested canvas widths.

| Target Layout | `data-print-mm` | Column Width (pt) | Recommended Canvas `W` | Small Label `px` | Body Label `px` | Panel Header `px` |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| Standard A4 full text width | `150` | `425.2 pt` | `720–820 px` | `12 px` | `13–14 px` | `14.5–16 px` |
| Compact single-column / FSM | `150` | `425.2 pt` | `640–720 px` | `11.5 px` | `12.5–13.5 px` | `14–15 px` |
| Half-column / side-by-side | `75` | `212.6 pt` | `380–440 px` | `12.5 px` | `13.5–14.5 px` | `15 px` |
| Wide landscape / A3 fold-out | `360–400` | `1020–1134 pt` | `1800–2000 px` | `11.5 px` | `12.5–14 px` | `15–16 px` |

### Font Profiles & Language Adaptation Discipline
Pass `font_profile` to `SvgDoc(...)` according to the target medium:

| `font_profile` | Body Font Stack | Monospace Stack | Best For |
| :--- | :--- | :--- | :--- |
| `"sans"` / `"slides"` *(default)* | `"Microsoft YaHei", "PingFang SC", "Noto Sans SC", "Noto Sans CJK SC", sans-serif` | `Consolas, "Cascadia Mono", "JetBrains Mono", "Microsoft YaHei", monospace` | Course reports, slides (PPT), web/Markdown notes |
| `"thesis"` | Body (`400`): `"Times New Roman", "SimSun", "Songti SC", "Noto Serif SC", serif`; Headings (`>= 600`, `.hdr`): `"Times New Roman", "Noto Serif SC", "STZhongsong", "Songti SC", "SimHei", serif` | `Consolas, "Cascadia Mono", "Courier New", "Microsoft YaHei", monospace` | Academic theses & university templates requiring 宋体 + Times New Roman without blurry SimSun faux-bold |

- With `thesis`, ordinary labels, messages, secondary text and bit ranges use weight 400 (`SimSun` + `Times New Roman`). Non-monospace module names (600), table headers and emphasized values (700) use `.hdr` to prefer a separate heading face when installed. Code labels and bit ranges retain the monospace stack.
- **Math Italic** (`math=True`): `"Times New Roman", Georgia, Cambria, serif; font-style: italic` — standalone mathematical scalar variables (`L`, `x`, `n`). Hardware signals and code identifiers (such as `clk`, `rst_n`, `idx`) use `mono=True`, not math italic.
- **Matrix Scaffolding vs. Black Grid**: In `bw` matrices (`doc.matrix()`), gridlines (`BW_GRID = #a4a4a4`) and outer indices (`BW_MID = #666666`) are intentionally mid/light gray so inner numerical values pop forward; pass `border_color=BW_INK, label_color=BW_INK` if pure-black grid contrast is preferred.
- **Adaptive Language Selection**:
  - **Chinese report / textbook / slides**: Use concise Chinese for conceptual entities, section headers, states, and actions (`虚拟地址 [31:0]`, `物理地址`, `标记`, `索引`, `页内偏移`, `分支预测器`, `命中`, `回填`), while keeping genuine code/hardware identifiers, standard acronyms, registers, and signals in English monospace (`TLB`, `ALU`, `MUX`, `VA[31:16]`, `PPN[19:0]`, `tlb_tag`).
  - **English paper / documentation**: Use concise idiomatic English consistently across all labels.
  - Avoid cluttered bilingual labels (`虚拟地址 (Virtual Address)`) unless explicitly requested.

---

## 3. Spatial Rhythm & Geometric Clearances

- **Outer margin** around `14–24 px` around all content (avoid large empty white borders).
- **Parallel bus channel spacing** around `16–20 px` between adjacent parallel wires (wider if a wire carries an inline label).
- **Arrow straight lead-in** of 14–18 px is a useful starting point. Shorter bends trigger an advisory. Check the final arrow at its target size.
- **Label-to-wire gap**: place labels `6–9 px` cleanly above horizontal wires or to the side of vertical wires; use `pill=True` whenever a label must sit over a gridline or tight crossing.
- **Box inner padding** of about 10 px horizontally and 8 px vertically works well for spacious layouts. Compact tables may need less. Check padding visually. The audit estimates overflow.
- **Graph/FSM boundary trim**: set `trim1 = r + 1.5` (start) and `trim2 = r + 2.5` (arrow tip end) so arrowheads stop cleanly on the outer perimeter without piercing the node ring.
- **Arrow geometry**
  - Use `stroke-linecap="butt"` and anchor markers near their wide base. The kit uses `refX="2.5"` on a 0–10 viewBox and retracts the line to compensate. Curved endpoints are approximate. Check tight bends visually. The audit flags protruding caps or narrow marker anchors with `[ARROW-CAP]`.
