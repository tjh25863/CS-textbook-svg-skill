# Diagram Layouts

Use these layouts as starting points. Adapt, combine or skip them to match the content, audience and any supplied reference. The named components come from [svg_kit.py](../scripts/svg_kit.py).

---

## Archetype 1 — Multi-Panel Morph / Structural Diff (`bw`)
**Use for**: Algorithm transformations, graph/tree traversals, local-search operators, data-structure mutations (insert/delete/rotate), problem formulation pipelines.

**Visual Formula**:
- Arrange 2–4 borderless sub-panels left to right, each topped by a short floating `panel_header(cx, 24, "...")` (no enclosing boxes, no outer title).
- Join sequential stages with minimalist `panel_arrow(mid_x, cy)`.
- **Comparisons** work best with stable node positions unless movement itself illustrates the change.
- Highlight the root/start/pivot vertex with inverted black fill (`graph_node(..., style="filled")`).
- For bidirectional traversal on trees/graphs, pair opposing `edge(..., bend=0.18)` in `bw` (forward) and `bw_mid` (return).
- For structural diffs (e.g., 2-opt, tree rotation), apply the **3-tier B&W diff**: deleted = `bw_del` (mid-gray dashed), unchanged = `bw_old` (light gray), added = `bw_new` (bold black).

---

## Archetype 2 — Bitfield + Table + Logic Hybrid (`color`)
**Use for**: BTB / Branch Predictor, TLB / Page Table translation, Direct/Set-Associative Cache, Hash Table lookup, Router FIB / ACL lookup.

**Visual Formula**:
- **Top-left**: `bit_row(...)` splitting the key/address into proportional fields (`Tag | Index | Offset`), shading the index field `BLUE_SOFT` to visually link with the dashed blue index wire.
- **Middle-left**: `table_block(...)` with solid-black header row (`INK` fill, white text), muted `⋮` on white, and **one highlighted active row** (`highlight_rows={idx: (BLUE_MID, BLUE)}`).
- **Right**: Crisp domain logic (`cmp_circle(..., "==")`, `and_gate(...)`, `adder(...)`, `mux(...)`).
- **3-Channel Orthogonal Wiring**:
  - Data/address path (`data`/`heavy` black solid): input key → table tag/value → comparator/MUX → output.
  - Control/index/valid path (`ctrl` blue dashed): index → active row, valid/flag bits → AND gate → MUX select.
  - Update/writeback path (`fwd` red dash-dot): external resolution/update port entering bottom/side of the table.

---

## Archetype 3 — Finite State Machine / Directed State Graph (`color` or `bw`)
**Use for**: Saturating counters, OS process/thread lifecycle, TCP state machine, cache coherence (MESI/MSI), lexer/protocol FSM, Markov chains.

**Visual Formula**:
- **Spatial partitioning**: Group states symmetrically (e.g., left vs. right split by a thin vertical dashed `divider` line with concise partition headers like `Cnt[1] = 0 · 预测顺序 (NT)` vs `Cnt[1] = 1 · 预测跳转 (T)`).
- **Progressive fill saturation**: Encode state intensity or grouping via fill progression (`SURFACE_ALT` → `PAPER` → `BLUE_SOFT` → `BLUE_MID`).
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

## Archetype 6 — Memory Layout / Bit-Field / Protocol Frame (`color` or `bw`)
**Use for**: Virtual address space, stack/heap layout, ELF sections, TCP/IP/UART packets, binary frame formats, instruction encodings.

**Visual Formula**:
- Use proportional `bit_row(...)` strips with bit indices above (`31:6`, `5:2`, `1:0`) and field names inside.
- For large uniform regions (e.g., 200-byte payload or unmapped virtual gap), compress visually using `break_mark(...)` / `break_mark_v(...)` diagonal double-slashes instead of distorting scale silently.
- Annotate checksum scopes, header lengths, or alignment spans with clean `span_bracket(x1, x2, y, label, above=...)`.

---

## Archetype 7 — Array / Matrix / DP / Pointer Trace (`bw`)
**Use for**: Dynamic programming (Kadane, knapsack, edit distance), divide-and-conquer split/merge, sliding windows, adjacency/distance matrices, sorting partitions.

**Visual Formula**:
- Draw arrays with `array_strip(..., indices=...)` highlighting the active/pivot elements via `soft` (`#e4e4e4`) or `inv` (`#161616` + white text).
- Draw matrices with `matrix(..., shade_pred=...)` highlighting special entries (`+\infty`, unreachable, diagonal) via soft gray fill.
- Show candidate vs. chosen subarrays/transitions using `span_bracket` (bold solid `#161616` for chosen vs. thin gray `#666666` for rejected) or bold vs. light arrows.

---

## Archetype 8 — Sequence / Message-Exchange Diagram (`color`)
**Use for**: TCP 3-way handshake & teardown, HTTP/TLS negotiation, RPC/IPC request-reply, distributed consensus (Raft/Paxos), mutex acquire/release.

**Visual Formula**:
- Align participants across the top. Time runs downward. Choose the arrow geometry according to what the reader needs to compare.
- When transmission time matters, place the arrow tail at the send time and the tip lower at the receive time. Use `edge(...)` between the two time axes. For a TCP handshake, align each state change with its local event. Keep flags and sequence numbers near the arrows and leave the protocol explanation to the accompanying text.
- When only message order matters, use `lifeline(...)` and horizontal `seq_msg(...)` arrows. Use `activation_bar(...)` for actual processing intervals. Pass lifeline centers to `seq_msg` to meet the facing edges of the bars.
- Keep line styles consistent unless they encode a distinction the reader can identify. Place short state labels alongside the corresponding lifeline.

---

## Archetype 9 — Program / Control Flowchart (`color` or `bw`)
**Use for**: OS interrupt handling, page-fault handler, scheduling decision loop, compiler pass control flow, algorithm branch structure.

**Visual Formula**:
- Keep a clear primary spine (top-to-bottom or left-to-right) with rectangular action steps (`block`) and decision diamonds (`diamond(..., kind="ctrl")`).
- Label outgoing branches directly next to the exit edge with short tokens (`是 / 否`, `命中 / 缺失`, `Y / N`).
- Route loop-back / retry edges cleanly along a dedicated outer return lane (`≥ 18 px` from all boxes, `≥ 14 px` straight lead-in before arrowheads).

---

## Archetype 10 — Layered Architecture Stack (`color` or `bw`)
**Use for**: OSI / TCP-IP network stack, OS user/kernel/HAL layers, storage/cache hierarchy, deep-learning or compiler stage stacks.

**Visual Formula**:
- Build vertical stacks with `layer_stack(x, y, w, layers, layer_h=40, gap=6)` — alternate `hw` / `reg` / `ctrl` kinds sparingly to distinguish privilege boundaries (e.g., User Space vs. Kernel Space separated by a thin horizontal dashed divider).
- For peer-to-peer protocol stacks (Host A vs. Host B), align two symmetric `layer_stack(...)` columns at identical Y coordinates and join peer layers with light dashed horizontal peer arrows (`ctrl` / `bw_del`) plus solid physical data path along the bottom.
