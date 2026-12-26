# Visual System Reference

## 1. Built-in palettes

Prefer the named colors and styles in [svg_kit.py](../scripts/svg_kit.py). The roles below are suggestions. Choose meanings that fit the subject and keep them consistent across related figures. Set the colors and component styles explicitly. Changing `mode` from `color` to `semantic` alone leaves the drawing unchanged. `bw` converts supported paints to grayscale on export.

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

Use `blue` and `red` for solid accent wires. Use `ctrl` and `fwd` when a dashed or dash-dot stroke carries a specific meaning.

| Wire `kind` | Color | Stroke Width | Dash Pattern | Semantic Meaning |
| :--- | :--- | :--- | :--- | :--- |
| `"heavy"` | `#111111` | `2.15` | solid | Main data path / primary bus |
| `"data"` | `#111111` | `1.65` | solid | Secondary data / address / normal transition |
| `"ctrl"` | `#1d4ed8` | `1.55` | `6 4` | Control / enable / index / condition-true signal |
| `"fwd"` | `#b91c1c` | `1.75` | `9 3 2 3` | Writeback / feedback / refill / redirect (macro architecture) |
| `"aux"` | `#525252` | `1.35` | solid | Timeline axis / auxiliary pointer |
| `"grid"` | `#cbd5e1` | `0.95` | `3 3` | Background cycle/slot guide lines |

---

### `semantic` — Dependency and timeline colors

These hues can distinguish dependency chains, participants or event types. Choose one encoding per figure. Use dark ink for arrows and text, and a lighter fill of the same hue for related regions.

| Track | Pastel Fill | Matching Dark Ink | Possible uses |
| :--- | :--- | :--- | :--- |
| **Pine Green** | `#dcf3e5` (`GREEN_SOFT`) | `#15803d` (`GREEN`) | Forwarding, hit, valid entry |
| **Teal Cyan** | `#dcf2f6` (`CYAN_SOFT`) | `#0e7490` (`CYAN`) | Another stream, read phase |
| **Warm Amber** | `#fef0c7` (`AMBER_SOFT`) | `#b45309` (`AMBER`) | Stall, miss, contention |
| **Neutral Void** | `#f4f4f5` (`VOID_BG`) | `#475569` (`VOID_TXT`), border `#64748b` dashed | Bubble, flush, idle slot, evicted/invalid entry |

When readers need to match operands across instructions, `rich_txt` can emphasize the producer and underline its consumers. Keep the convention consistent and avoid assigning colors or text styles without a distinct meaning.

---

### `bw` — Monochrome textbook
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

## 2. Typography and reading size

Match the document's type and check the figure at its intended size. For dense figures, compact labels can work well. Keep secondary text legible and give related figures similar apparent type sizes.

The kit estimates type size from the viewBox width and `print_mm` (default 150 mm). Set that width if known. Automatic sizing runs before cropping, so choose a canvas close to the content. The audit defaults to a 6 pt minimum. See [sizing controls](api.md#1-constructor--export) for details.

### Font profiles and language

- `sans` is the default. It prefers Microsoft YaHei or PingFang SC for Chinese. `slides` currently uses the same font stacks.
- `thesis` prefers Times New Roman and SimSun for ordinary body text at weight 400. Non-monospace headings use a separate heading stack for heavier text. Module titles normally use 600, table headers and highlighted rows 700.
- Code and bit indices may use a monospace stack such as Consolas under either profile. Actual faces depend on installed fonts. For mixed scripts, check the rendered widths.
- Use `math=True` for italic scalar variables and `mono=True` for code identifiers or hardware signals where appropriate.
- Use the document's language for concepts, actions and states. Preserve genuine identifiers, acronyms and register names. Avoid bilingual duplication unless requested.

---

## 3. Spacing and connections

- Leave margins appropriate to the content and space between parallel lines for any labels, bends and arrowheads. Check compact cells for descenders and long names.
- Try moving a label or changing the route before adding a background. `pill=True` can keep a label legible over a grid or lifeline. Avoid hiding a signal, crossing, junction, activation or node boundary.
- For circular nodes, pass centers to `edge()` and start with each node's radius as its own trim distance. Adjust for the stroke and check the actual arrow tip. For structural blocks, use contour anchors or ports.
- A sharp bend with less than 14 drawing units of lead-in to the arrow tip can trigger an `ARROW-CRAMPED` warning, which fails `--strict`. A fallback head on a very short segment is an error.
- For custom SVG markers, use a butt line cap and allow for the distance from the marker reference point to its tip. The kit already retracts the shaft. Inspect curved approaches visually.
