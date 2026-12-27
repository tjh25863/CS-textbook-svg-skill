# Visual System Reference

## 1. Built-in palettes

Prefer the named colors and styles in [svg_kit.py](../scripts/svg_kit.py). The roles below are suggestions. Choose meanings to fit the mechanism and domain. Keep shared concepts consistent across related figures. A structural view may distinguish signal types while a timeline follows individual dependencies. Changing `mode` from `color` to `semantic` alone leaves the drawing unchanged. Assign colors and component styles explicitly. `bw` converts supported paints to grayscale on export.

Start with one accent for the main relationship. Repeat it at the source, along the path and at the destination where that helps tracing. Use the dark color for small text, contours and arrows. Check the combined effect of fill area, saturation, bold type and outlines. A single cue may be enough. Keep equivalent labels at a similar weight. Add another hue when readers need to distinguish a different relationship.

### `color` — Dual-Accent Textbook
Best for system/hardware architectures, microarchitecture, lookup tables + logic, OS/network subsystems, FSMs, flowcharts and protocol frames.

For emphasis in a limited palette such as black, blue and red, start with classic blue (`#1d4ed8`) on a near-white fill (`#f8faff`). Keep ordinary blocks neutral. Classic blue also works in a multicolor figure when it should draw the eye first. Consider balanced blue (`#24629c`) when classic blue competes with other accents. Choose the family for overall harmony and the shade for each surface. A large area alone need not change the family. Match existing figures when extending a series. Set [`blue` on the document](api.md#1-constructor--export) to coordinate labels, highlights, lines and arrows.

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
| `BLUE` / `BLUE_SOFT` / `BLUE_TINT` / `BLUE_MID` | `#1d4ed8` / `#f8faff` / `#e8f0fe` / `#dbeafe` | Classic blue (default). Use `BLUE` for emphasis, borders and control wires, `BLUE_SOFT` for bordered blocks, `BLUE_TINT` for selected rows and fields, and `BLUE_MID` for a stronger step in an ordered scale. |
| `BLUE_BALANCED` / `BLUE_SOFT` / `BLUE_BALANCED_TINT` / `BLUE_BALANCED_MID` | `#24629c` / `#f8faff` / `#e0edf8` / `#c8dff3` | The same roles with `blue="balanced"`. Both blues share the lightest panel fill. |
| `BLUE_SOLID` / `BLUE_BALANCED_SOLID` | `#3460dc` / `#3a72a6` | For headers and large areas that need a deep blue fill, prefer `BLUE_SOLID` with white text. In either blue family, this fill is slightly lighter than `BLUE`. Large panels can still use `BLUE_SOFT` with dark text. |
| `RED` / `RED_SOFT` / `RED_MID` | `#aa373e` / `#fdeeee` / `#f6d6d6` | Feedback/writeback/refill/redirect paths (`fwd` dash-dot), hazards, alerts or removed items. Prefer neutral ink for routine labels and MUX port indices. |

Logic gates, decisions and bit-field values default to neutral. Activation bars start blue and half-cell shading starts green. Adjust `fill` and `stroke` on activation bars or `shade_fill` on split cells if those colors already mean something else. Choose line patterns independently of hue. Prefer solid wires by default. Use `ctrl` and `fwd` when their dashed or dash-dot pattern carries a specific meaning.

| Wire `kind` | Color | Stroke Width | Dash Pattern | Possible use |
| :--- | :--- | :--- | :--- | :--- |
| `"heavy"` | `#111111` | `2.15` | solid | Main data path / primary bus |
| `"data"` | `#111111` | `1.65` | solid | Secondary data / address / normal transition |
| `"blue"` | `BLUE` or `BLUE_BALANCED` | `1.70` | solid | Highlighted connection |
| `"red"` | `RED` | `1.65` | solid | Highlighted return or exception |
| `"ctrl"` | `BLUE` or `BLUE_BALANCED` | `1.55` | `6 4` | Control / enable / index / condition-true signal |
| `"fwd"` | `#aa373e` | `1.75` | `9 3 2 3` | Writeback / feedback / refill / redirect (macro architecture) |
| `"aux"` | `#525252` | `1.35` | solid | Timeline axis / auxiliary pointer |
| `"grid"` | `#cbd5e1` | `0.95` | `3 3` | Background cycle/slot guide lines |

---

### `semantic` — Dependency and timeline colors

These hues can distinguish dependency chains, participants or event types. Give each hue a consistent meaning. Use dark ink for arrows and text, and a lighter fill of the same hue for related regions. Shape, position or line style can distinguish a second relationship without adding more colors.

| Track | Pastel Fill | Matching Dark Ink | Possible uses |
| :--- | :--- | :--- | :--- |
| **Pine Green** | `#e3f3e1` (`GREEN_SOFT`) | `#357343` (`GREEN`) | Forwarding, hit, valid entry |
| **Teal Cyan** | `#d9f2f3` (`CYAN_SOFT`) | `#007077` (`CYAN`) | Another stream, read phase |
| **Warm Amber** | `#fff0d1` (`AMBER_SOFT`) | `#9c550b` (`AMBER`) | Stall, miss, contention |
| **Neutral Void** | `#f4f4f5` (`VOID_BG`) | `#475569` (`VOID_TXT`), dashed border `#64748b` (`VOID_BR`) | Bubble, flush, idle slot, evicted/invalid entry |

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

- Let spacing reflect the relationships. Keep related items close, leave clearer gaps between groups and reserve space for bends, labels and arrowheads. In a grid, size symbols independently of the cell so that paths can pass between them.
- Check which elements attract attention first at reduced size. If headers, grids or repeated outlines dominate the main path, lighten them or remove unnecessary borders. Check compact cells for descenders and long names.
- Try moving a label or changing the route before adding a background. `pill=True` can keep a label legible over a grid or lifeline. Avoid hiding a signal, crossing, junction, activation or node boundary.
- For circular nodes, pass centers to `edge()` and start with each node's radius as its own trim distance. Adjust for the stroke and check the actual arrow tip. For structural blocks, use contour anchors or ports.
- A sharp bend with less than 14 drawing units of lead-in to the arrow tip can trigger an `ARROW-CRAMPED` warning, which fails `--strict`. A fallback head on a very short segment is an error.
- For custom SVG markers, use a butt line cap and allow for the distance from the marker reference point to its tip. The kit already retracts the shaft. Inspect curved approaches visually.
