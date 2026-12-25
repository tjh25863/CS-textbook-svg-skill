# Diagram Layouts

Use these layouts as starting points. Follow the subject's visual conventions and any supplied reference. Adapt, combine or replace the suggested components from [svg_kit.py](../scripts/svg_kit.py) when another shape makes the diagram easier to read.

---

## Archetype 1 — Multi-Panel Morph / Structural Diff (`color`)
**Use for**: Algorithm transformations, graph/tree traversals, local-search operators, data-structure mutations (insert/delete/rotate), problem formulation pipelines.

**Visual Formula**:
- Group stages of one transformation or views meant for direct comparison. Arrange them left to right when space allows, with short `panel_header(cx, 24, "...")` labels as needed.
- Join sequential stages with minimalist `panel_arrow(mid_x, cy)`.
- **Comparisons** work best with stable node positions unless movement itself illustrates the change.
- Highlight the root, start or pivot with `graph_node(..., style="blue")`.
- For a traversal and its return, pair opposing `edge(..., bend=0.18)` paths with the same signed bend.
- Keep unchanged edges neutral. Use `blue` for chosen or added edges and `red` for removed edges when both changes matter.
- For a requested monochrome comparison, use `bw_del`, `bw_old` and `bw_new` for removed, unchanged and added edges.

---

## Archetype 2 — Bitfield + Table + Logic Hybrid (`color`)
**Use for**: BTB / Branch Predictor, TLB / Page Table translation, Direct/Set-Associative Cache, Hash Table lookup, Router FIB / ACL lookup.

**Visual Formula**:
- **Top-left**: `bit_row(...)` splitting the key/address into proportional fields (`Tag | Index | Offset`), shading the index field `BLUE_SOFT` to visually link with the dashed blue index wire.
- **Middle-left**: `table_block(...)` with solid-black header row (`INK` fill, white text), muted `⋮` on white, and **one highlighted active row** (`highlight_rows={idx: (BLUE_SOFT, BLUE)}`).
- **Right**: Crisp domain logic (`cmp_circle(..., "==")`, `and_gate(...)`, `adder(...)`, `mux(...)`).
- **3-Channel Orthogonal Wiring**:
  - Data/address path (`data`/`heavy` black solid): input key → table tag/value → comparator/MUX → output.
  - Control/index/valid path (`ctrl` blue dashed): index → active row, valid/flag bits → AND gate → MUX select.
  - Update/writeback path (`fwd` red dash-dot): external resolution/update port entering bottom/side of the table.

---

## Archetype 3 — Finite State Machine / Directed State Graph (`color`)
**Use for**: Saturating counters, OS process/thread lifecycle, TCP state machine, cache coherence (MESI/MSI), lexer/protocol FSM, Markov chains.

**Visual Formula**:
- **Spatial partitioning**: Group states symmetrically (e.g., left vs. right split by a thin vertical dashed `divider` line with concise partition headers like `Cnt[1] = 0 · 预测顺序 (NT)` vs `Cnt[1] = 1 · 预测跳转 (T)`).
- Use `BLUE_SOFT` for the active state. Reserve `BLUE_MID` for a distinct level in an ordered set of states.
- **Opposing transitions** use the same signed bend in both directions. Swapping the endpoints already reverses the normal. Try `bend=0.22` on both edges, with `trim1=r+1.5` and `trim2=r+2.5` for equal radii.
- **Self-loops**: Use `self_loop(cx, cy, r, angle_deg=90, ...)` anchored neatly on the outer perimeter (top or bottom).
- **Initial state**: Short incoming horizontal `reset` / `start` arrow from the outer margin.
- **Compact top-right `legend_bar`**: Include only when 2+ edge types carry distinct semantics.

---

## Archetype 4 — Space-Time / Execution Timeline (`semantic`)
**Use for**: CPU instruction pipelines, data forwarding & Load-use stalls, OS process/thread scheduling, mutex contention, distributed RPC/pipeline stages.

**Visual Formula**:
- **Top**: `time_grid(...)` showing timeline arrow (`时钟周期 →`), column headers (`C1..Cn` or `T1..Tn`), and light vertical dashed boundaries.
- **Left column**: `rich_txt(...)` displaying each instruction/task with **color-linked operands** (producer bold in track hue; consumer bold + **underlined** in the same track hue).
- **Main grid**: Iconic stage cells (`stage_box`, `split_cell` with left=write / right=read shading, notched `alu`, dashed gray `Bubble` / `Flush`) linked horizontally by thin black stage connectors on the `wires` layer.
- **Overlay dependency arrows**: Drawn on `fg_wires` (`ortho_wire(..., fg=True, start_dot=True)`) in the matching track ink (`green`, `cyan`, `amber`), routing cleanly through inter-column gaps.
- **Labels**: Short 1-token wire labels (`WB→EX(R9)`) with `pill=True` over dashed gridlines, plus aligned 1-token bottom status tags per critical cycle (`0 拍前递`, `data_stall=1`, `ex_valid=0`).

---

## Archetype 5 — Macro Architecture / System Datapath (`color`)
**Use for**: Full CPU datapath, OS kernel subsystem architecture, compiler backend, network stack, hardware/software co-design.

**Visual Formula**:
- **Open white core + subtle peripheral sidebar**: Consider `domain_panel` frames for distinct regions (`white` for core, `side` `#fafafa` for peripherals/external interfaces).
- **Vertical stage separators** (for pipelines): Full-height `pipe_reg(...)` bars (`SURFACE_ALT` body, solid `INK` header, bottom `clk_tick`).
- **Dedicated feedback bus tracks**: Reserve explicit horizontal routing lanes at top and bottom spaced ≥ `18–20 px` apart with staggered non-colliding wire labels.
- **Crossing vs. junction rule**: A common convention is **no dot = crossing, solid dot = connected** (and include `show_cross=True` in the compact top-right `legend_bar` for dense schematics).
- **Bottom stage ruler**: Use a clean horizontal row of `chevron(...)` polygons (`IF 取指`, `ID 译码`, ...) instead of noisy vertical background stripes.

---

## Archetype 6 — Memory Layout / Bit-Field / Protocol Frame (`color`)
**Use for**: Virtual address space, stack/heap layout, ELF sections, TCP/IP/UART packets, binary frame formats, instruction encodings.

**Visual Formula**:
- Use proportional `bit_row(...)` strips with bit indices above (`31:6`, `5:2`, `1:0`) and field names inside.
- For large uniform regions (e.g., 200-byte payload or unmapped virtual gap), compress visually using `break_mark(...)` / `break_mark_v(...)` diagonal double-slashes instead of distorting scale silently.
- Annotate checksum scopes, header lengths, or alignment spans with clean `span_bracket(x1, x2, y, label, above=...)`.

---

## Archetype 7 — Array / Matrix / DP / Pointer Trace (`color`)
**Use for**: Dynamic programming (Kadane, knapsack, edit distance), divide-and-conquer split/merge, sliding windows, adjacency/distance matrices, sorting partitions.

**Visual Formula**:
- Use the `blue` highlight in `array_strip` for active or pivot elements.
- Use `matrix(..., shade_pred=..., shade_fill=BLUE_SOFT)` to call out selected entries.
- Keep candidates neutral and use `span_bracket(..., color=BLUE)` for a chosen range.

---

## Archetype 8 — Sequence / Message-Exchange Diagram (`color`)
**Use for**: TCP 3-way handshake & teardown, HTTP/TLS negotiation, RPC/IPC request-reply, distributed consensus (Raft/Paxos), mutex acquire/release.

**Visual Formula**:
- Align participants across the top. Time runs downward. Choose the arrow geometry according to what the reader needs to compare.
- When transmission time matters, place the arrow tail at the send time and the tip lower at the receive time. Use `seq_msg(..., y2=...)` to snap each end to the appropriate activation bar, or `edge(...)` for custom geometry. For a TCP handshake, align each state change with its local event. Keep flags and sequence numbers near the arrows and leave the protocol explanation to the accompanying text.
- When only message order matters, use `lifeline(...)` and horizontal `seq_msg(...)` arrows. Use `activation_bar(...)` for actual processing intervals. Pass lifeline centers to `seq_msg` to meet the facing edges of the bars.
- Keep equivalent messages in the same style. Use `BLUE` for the state or event the reader should track. Place short state labels alongside the corresponding lifeline.

---

## Archetype 9 — Program / Control Flowchart (`color`)
**Use for**: OS interrupt handling, page-fault handler, scheduling decision loop, compiler pass control flow, algorithm branch structure.

**Visual Formula**:
- Keep a clear primary spine (top-to-bottom or left-to-right) with rectangular action steps (`block`) and decision diamonds (`diamond(..., kind="ctrl")`).
- Label outgoing branches directly next to the exit edge with short tokens (`是 / 否`, `命中 / 缺失`, `Y / N`).
- Route loop-back / retry edges cleanly along a dedicated outer return lane (`≥ 18 px` from all boxes, `≥ 14 px` straight lead-in before arrowheads).

---

## Archetype 10 — Layered Architecture Stack (`color`)
**Use for**: OSI / TCP-IP network stack, OS user/kernel/HAL layers, storage/cache hierarchy, deep-learning or compiler stage stacks.

**Visual Formula**:
- Build vertical stacks with `layer_stack(x, y, w, layers, layer_h=40, gap=6)` — alternate `hw` / `reg` / `ctrl` kinds sparingly to distinguish privilege boundaries (e.g., User Space vs. Kernel Space separated by a thin horizontal dashed divider).
- For peer-to-peer protocol stacks (Host A vs. Host B), align two symmetric `layer_stack(...)` columns at identical Y coordinates and join peer layers with light dashed horizontal peer arrows (`ctrl` / `bw_del`) plus solid physical data path along the bottom.
