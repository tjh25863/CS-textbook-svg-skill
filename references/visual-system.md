# Visual System Reference (Color, B&W, Strokes, Typography & Print Calibration)

This reference defines the exact visual tokens and print-calibration math used by [svg_kit.py](../scripts/svg_kit.py) and [audit_svg.py](../scripts/audit_svg.py).

---

## 1. The Three Visual Modes

Use these as starting palettes. Adapt colors and line styles to the audience, medium or existing figures. Keep equivalent concepts consistent and distinguish them without relying on hue alone.

### `bw` — Pure B&W Monochrome (CLRS / Algorithm Textbook Style)
Best for algorithms, graphs, trees, matrices, arrays, DP, mathematical structures, and monochrome printing.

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

### `color` — Dual-Accent Textbook (Hennessy & Patterson Style)
Best for system/hardware architectures, microarchitecture, lookup tables + logic, OS/network subsystems, FSMs, and protocol frames.

| Token | Hex | Visual Role |
| :--- | :--- | :--- |
| `PAPER` | `#ffffff` | Main open canvas and primary datapath blocks |
| `INK` | `#111111` | Primary block borders, main data/address wires, dark table/register headers |
| `TEXT` | `#262626` | Standard body labels |
| `MUTED` | `#525252` | Secondary annotations, bit ranges, ellipsis `⋮` |
| `SUBTLE` | `#94a3b8` | Macro domain container borders, vertical phase dividers |
| `BORDER` / `GRID` | `#d4d4d8` / `#cbd5e1` | Internal dividers and subtle dashed grids |
| `SURFACE` / `SURFACE_ALT` | `#fafafa` / `#eceef2` | Peripheral side panels, pipeline registers, neutral state fills (luminance `93.3%`, B&W-safe) |
| `BLUE` / `BLUE_SOFT` / `BLUE_MID` | `#1d4ed8` / `#e8efff` / `#cfe2ff` | Use `BLUE` for dashed control wires, `BLUE_SOFT` for fields and `BLUE_MID` for highlighted rows. Keep ellipsis rows white with muted text. |
| `RED` / `RED_SOFT` / `RED_MID` | `#b91c1c` / `#fde8e8` / `#fecaca` | Feedback/writeback/redirect wires (dash-dot), hazards/alerts, input port labels & MUX indices (soft fill luminance `92.7%`) |

**Dual-Encoding Wire Rules (B&W-Print Safe)**:

| Wire `kind` | Color | Stroke Width | Dash Pattern | Semantic Meaning |
| :--- | :--- | :--- | :--- | :--- |
| `"heavy"` | `#111111` | `2.15` | solid | Main data path / primary bus |
| `"data"` | `#111111` | `1.65` | solid | Secondary data / address / normal transition |
| `"ctrl"` | `#1d4ed8` | `1.55` | `6 4` | Control / enable / index / "taken" transition |
| `"fwd"` | `#b91c1c` | `1.75` | `9 3 2 3` | Writeback / feedback / forwarding / redirect |
| `"aux"` | `#525252` | `1.35` | solid | Timeline axis / auxiliary pointer |
| `"grid"` | `#cbd5e1` | `0.95` | `3 3` | Background cycle/slot guide lines |

---

### `semantic` — Cross-Modal Semantic Color (Space-Time / Multi-Track Style)
Best for execution pipelines, multi-thread schedules, cache coherence, and hazard/dependency tracing.

A typical cell uses a **crisp `#111111` outline** (`sw=1.2–1.35`), filled with a **low-saturation pastel** paired with a **high-contrast dark ink** for arrows and cross-linked text tokens:

| Track | Pastel Fill | Matching Dark Ink | Semantic Role |
| :--- | :--- | :--- | :--- |
| **Pine Green** | `#ccebd7` (`GREEN_SOFT`) | `#15803d` (`GREEN`) | 0-stall forwarding, hit, parallel safe, write half-cell, valid target |
| **Sky Cyan** | `#dbeafe` (`CYAN_SOFT`) | `#0369a1` (`CYAN`) | Read half-cell, bypass/redirect, control flow, thread B |
| **Warm Amber** | `#fbeab5` (`AMBER_SOFT`) | `#a16207` (`AMBER`) | Stall/wait dependency (e.g., Load-use), miss, contention |
| **Neutral Void** | `#eceef2` (`VOID_BG`) | `#475569` (`VOID_TXT`), border `#64748b` dashed | Bubble, Flush, idle slot, evicted/invalid entry |

**Cross-Modal Linking Technique**:
In the left instruction/event column, use `doc.rich_txt(...)` to color the **producer** register/variable in the track's dark ink (bold), and color + **underline** the **consumer** operand in the same dark ink. Use the exact same color for the forwarding arrow, shaded cell half, and 1-token bottom cycle status (`0 拍前递`, `data_stall=1`).

---

## 2. Typography & Print-Width Calibration

Report figures are usually embedded at a fixed physical column width. Calibrate SVG canvas width `W` and font pixel size `px` to the target print width (`data-print-mm`):

$$\text{Printed Size (pt)} = \text{font\_px} \times \frac{\text{print\_mm} \times 72 / 25.4}{W}$$

| Target Layout | `data-print-mm` | Column Width (pt) | Recommended Canvas `W` | Min Label `px` (≥ 6.5 pt) | Body Label `px` (7.1–7.8 pt) | Panel Header `px` |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| Standard A4 full text width | `150` | `425.2 pt` | `720–820 px` | `12 px` | `13–14 px` | `14.5–16 px` |
| Compact single-column / FSM | `150` | `425.2 pt` | `640–720 px` | `11.5 px` | `12.5–13.5 px` | `14–15 px` |
| Half-column / side-by-side | `75` | `212.6 pt` | `380–440 px` | `12.5 px` | `13.5–14.5 px` | `15 px` |
| Wide landscape / A3 fold-out | `360–400` | `1020–1134 pt` | `1800–2000 px` | `11.5 px` | `12.5–14 px` | `15–16 px` |

### Font Profiles & Language Adaptation Discipline
Pass `font_profile` to `SvgDoc(...)` according to the target medium:

| `font_profile` | Body Font Stack | Monospace Stack | Best For |
| :--- | :--- | :--- | :--- |
| `"sans"` / `"slides"` *(default)* | `"Microsoft YaHei", "PingFang SC", "Noto Sans CJK SC", sans-serif` | `Consolas, "Cascadia Mono", "JetBrains Mono", monospace` | Course reports, slides (PPT), web/Markdown notes |
| `"thesis"` | `"Times New Roman", "SimSun", "Songti SC", "Noto Serif CJK SC", serif` | `Consolas, "Courier New", "SimSun", monospace` | Academic theses & journal/university templates requiring 宋体 + Times New Roman |

- With `thesis`, use weight 400 for ordinary labels, messages, secondary text and bit ranges, 600 for module names and 700 for table headers and emphasized values. Keep explicit emphasis where it carries meaning.
- **Math Italic** (`math=True`): `"Times New Roman", Georgia, Cambria, serif; font-style: italic` — standalone scalar variables (`L`, `x`, `n`, `clk`).
- **Grayscale Print Verification**: Verify color figures with `--gray` (`*_gray.png`) when monochrome printing is expected; `audit_svg.py` warns via `[LOW-CONTRAST]` if a recognized semantic fill is less than `5.5%` darker than white.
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
