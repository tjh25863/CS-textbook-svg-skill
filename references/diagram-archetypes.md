# Diagram Layouts

Start with the relationship the reader needs to understand. Follow relevant conventions from the field or the supplied materials. Use the ideas below independently or combine them. Choose placement, orientation, detail and emphasis to fit the subject. The [drawing helpers](api.md) are optional.

## Combining views in a complex figure

Decide which relationships the reader needs to see together. A shared position, path or symbol can connect two views without another paragraph of labels. If independent questions compete for attention, give them separate figures.

- **Structure and behavior.** Use the structure as a frame for the action. Let an object's outline, compartments and connection points reveal its function. Show the change where it happens. Keep the rest of the structure visible as context.
- **Following one object across a figure.** Carry a distinctive cue from the relevant part of a label through a port or path to its destination. When two views show the same object, matching its position or appearance can establish identity without implying a transfer.
- **Part and whole.** Expand a selected region beside its source, linking the boundaries to show exactly what the detail covers. Repeat for deeper levels while keeping the parent visible.
- **Multiple paths to one object.** Draw a shared object once. Put distinct references or indexes on separate sides and give each traversal a clear lane. Keep object identity stable when a pointer changes.
- **Address translation.** Align each field with the lookup it controls. Trace the selected entry through successive levels and carry unchanged fields directly to the result.
- **Changes over time.** Keep the same coordinates for unchanged objects across snapshots. Isolate the move, update or ownership transfer. In a sequence, separate alternative paths with short guards and make any return to a shared path explicit.

## 1. Structural comparisons and transformations

Keep corresponding objects aligned across views so readers can spot a changed edge, a new subtree or a moved element. When motion matters, preserve identities while positions change. Use an arrow between views only when it represents a transition. In a monochrome comparison, `bw_old`, `bw_del` and `bw_new` can distinguish edge roles. See the [graph comparison](../assets/demo-bw-graph.png) and [drawing script](../examples/demo_bw_graph.py) for consistent vertex placement.

## 2. Lookup tables and selection logic

Expose how the key selects an entry and which conditions validate the result. Align the relevant fields of a `bit_row` with the table and the logic that uses them. Highlight the selected entries when they matter. A selected entry may still miss. Show comparison, validity checks and refill only where the implementation uses them. See the [lookup data path](../assets/demo-color-tlb.png) and [drawing script](../examples/demo_color_arch.py) for ways to connect fields to logic.

## 3. State machines and directed graphs

Group states by function or arrange them along the common transition path. Give exceptional paths and loops enough space for clear direction and short guards. For opposite transitions between circular nodes, reversing the endpoints with the same signed `bend` separates the two curves. Use `self_loop` for a transition back to the same state.

## 4. Execution timelines and pipelines

Align simultaneous events on a shared time axis. A compact stage grid works well for occupancy. When the question is how a dependency is resolved, consider drawing the functional units along each instruction's path. Leave room between units for ordinary connections and reserve clear lanes across rows for dependencies.

Connect the point where a value becomes available to the input that consumes it, at the relevant times. Carry the same cue through the operands and the path. Anchor a stall or redirect at its cause, then show which work waits, is discarded or resumes. Distinguish the cycle of the decision from when its effects become visible. Use half-cell shading only for meaningful subintervals.

The existing [pipeline preview](../assets/pipeline-hazard.png) and [drawing script](../examples/demo_semantic_pipeline.py) combine a time axis with hardware symbols, operand highlighting and forwarding paths. Adapt the techniques to the actual stages, ports and timing.

## 5. System architecture and data paths

Organize components around the operation readers should trace. Use containment for hierarchy and ports for connectivity. Keep independent signals separate or label a bundle clearly. A junction dot implies a shared connection. Match each signal's style to its role along the whole path.

In the [CPU overview](../assets/demo-cpu-datapath.png), the main path runs left to right. Long feedback paths have separate lanes above and below it. The [script](../examples/demo_cpu_datapath.py) targets a wide 400 mm figure. For a narrower page, regroup the stages, simplify secondary signals or expand a dense region separately as needed.

## 6. Memory layouts, bit fields and protocol frames

Preserve ordering, field boundaries and address direction. Use proportional widths when comparing sizes matters. Mark compressed ranges with a break. For a detail view, connect guides to the exact region being enlarged. When labels need to move, keep ticks at the true boundaries and use short leaders.

The [disk and inode layout](../assets/demo-disk-inode-layout.png) follows one selection across scales. Its [script](../examples/demo_disk_inode_layout.py) uses schematic widths for disk regions, equal slots within a block and proportional byte widths within the inode. The bracket groups direct addresses without extra prose.

## 7. Arrays, matrices and algorithm traces

Align indices with their entries. Distinguish the current position, candidate range or predecessor cells according to the operation being explained. When showing several steps, preserve unchanged entries and make the update easy to locate. Use `array_strip` or `matrix` when a regular grid helps.

## 8. Sequence diagrams and message exchanges

Align participants on lifelines with time running downward. For network messages where sending and receiving are distinct events, use descending arrows with `seq_msg(..., y2=...)`. In a TCP handshake, place each local state change at the corresponding event. Keep only relevant flags and sequence numbers on the arrows.

When only order matters, horizontal messages or `seq_flow` can be clearer. Use activation bars for actual processing intervals. Keep equivalent messages visually consistent and place short state labels beside their lifelines.

## 9. Control flow and decisions

Let the common path guide the reading order. Keep each condition close to its branch and make return paths easy to follow to their reentry points. Conventional process boxes and decision diamonds work well when readers need to distinguish operations from tests. Show only the steps needed to explain the behavior.

## 10. Layered systems and protocol stacks

Use adjacency for neighboring layers and align peers for comparison. Distinguish a logical peer relationship from the actual path through the stack. Give layers space in proportion to the interfaces or behavior that need to be visible. Use `layer_stack` when repeated geometry helps.
