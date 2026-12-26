---
name: textbook-svg-diagram
description: >-
  Create or revise editable SVG diagrams in the style of computer science textbooks,
  especially for course reports and design project papers.
  Use for 教材风格插图、课程报告配图、课设论文配图、技术示意图、架构图、算法图、流程图、状态机、消息时序图、流水线图
  and similar technical illustrations using the built-in textbook palettes.
  For statistical plots or native CAD/EDA project files, use tools suited to those formats.
---

# Textbook-style SVG diagrams

## Design principles

**Think through the design before drawing.** Understand the subject and its underlying logic. Seek a clear, intuitive, visually appealing way to express it. Decide what the reader should notice first, what to leave out and how the eye should move through the figure. Plan the visual form, composition, spatial relationships and connections together. For complex subjects, compare plausible layouts mentally for clarity, use of space and visual appeal. Use components creatively and invent new forms or layouts when helpful. Show alternatives only when useful or requested.

Keep the diagram technically accurate and suited to its audience and surrounding document. Respect the user's content, language, dimensions and formats. For revisions, preserve what the user wants to keep.

- Identify the reader’s question and the relationships that answer it. **Assume readers have the surrounding text.** Leave symbol definitions, default settings, derivations and commentary to the prose or caption. Add context for standalone reading only when requested.
- When planning figures for a report, use the available project code, report template and assignment requirements to spot what a diagram would clarify, especially how the system is structured and how it works. Choose the figure types, count and placement accordingly.
- **Let the subject set the complexity.** Draw a detailed, interconnected figure when readers need to trace how several parts work together. Use grouping and clear routing to keep the full path readable at the intended size.
- **Usually draw separate figures when no connectors run between panels.** Keep panels together when direct visual comparison or a shared axis makes the relationship clear. Draw only connections that exist in the subject.
- **Build the geometry and connections first.** Use grouping and nesting for hierarchy, alignment for comparison, and spacing or position for sequence. Connect related parts directly when the link matters. Use arrows for directed relationships, with clear sources and targets.
- **Choose shapes by meaning.** Start with familiar symbols from the subject area. When several forms work, choose the one that makes the relationships easiest to trace and gives labels and connections room. Keep similar roles visually consistent. Leave out a frame when alignment or spacing already groups the content clearly.
- **Compose the figure as a whole.** Choose a canvas shape that fits the content. Use position, scale, contrast and whitespace to guide the eye. Avoid stretching components or wires to fill space.
- If a relationship is hard to follow, revise the layout or routing first. Label the relevant object or connection directly. A label background may cover a grid or lifeline. Keep signals, junctions, node outlines, activations and arrowheads visible.
- Give emphasis, line weights and dashes a clear meaning. Across figures in one document, match the apparent type size, strokes, arrowheads, color meanings and repeated symbols at placement size. Let each figure have its own layout.

## Core textbook style

Use these six defaults. Adapt a specific rule when the user, a reference, a domain convention or the clarity of the explanation calls for it.

1. Omit the visible figure title. Short panel headings and SVG title metadata are fine.
2. Keep short labels, branch conditions and key values where readers need them. Use a compact legend only when the visual encoding needs one. Omit side notes, explanatory boxes and summaries that repeat the figure.
3. Keep the white canvas, textbook palette and restrained strokes. Adapt outlines and proportions for clarity and visual balance.
4. Route architecture and structural diagrams orthogonally, with clear lanes and room for arrowheads.
5. Mark junctions where three or more wire branches connect with solid dots. Leave unconnected crossings unmarked.
6. Fit type size to the visual hierarchy and density. Smaller secondary labels are fine if legible at reading size.

## Choose shapes, colors and layout

- **Online references are optional.** Start with the project materials and any diagrams the user provides. If you can search for and view diagrams online, you may consult textbooks, papers or official documentation for unfamiliar conventions or complex layouts. Verify details against the project. Otherwise, or if no useful reference turns up, proceed directly from the available materials.
- Connect wires to contour anchors or named ports. For circular nodes, pass centers and trim distances to `edge()`.
- Prefer the built-in palette. Start with neutral structure, blue for focus or control and red for feedback or alerts. For several dependencies, consider the `semantic` palette. Assign colors explicitly to suit the subject. Choose `bw` for monochrome.
- Follow the document's typography. The kit defaults to `sans`. Choose `thesis` for Songti and Times New Roman body text when available. Code labels can remain monospace.

See [Visual System](references/visual-system.md) for palettes, fonts and sizing. [Diagram Layouts](references/diagram-archetypes.md) offers starting points for common diagram families. Combine them or design a new layout when it communicates the idea more clearly.

## Build and check

Use [svg_kit.py](scripts/svg_kit.py) for repeatable geometry or draw SVG directly. See the [API reference](references/api.md) for layout helpers, optional font measurement and geometry checks. Tag custom shapes and wires with the appropriate `data-role` so the checker can identify them.

When using [check.py](scripts/check.py) with a Python generator, add the skill's `scripts` directory to the Python import path and write the SVG to `sys.argv[1]`. The [graph](examples/demo_bw_graph.py), [architecture](examples/demo_color_arch.py) and [pipeline](examples/demo_semantic_pipeline.py) scripts show the calling convention.

```powershell
python "<skill_dir>/scripts/check.py" my_diagram.py out.svg --scale 2
```

- This generates an SVG, checks it and renders a PNG. To check and render an existing SVG, pass just that single `.svg` path (with no second positional argument). Add `--pdf` as needed. Use `--fit` for tight margins when the canvas is flexible. Existing SVGs get a separate `*_fit.svg` by default.
- Ordinary SVG generation and static checks use Python's standard library. Rendering and optional `doc.font_metrics()` measurements use Playwright and a local Chrome, Edge or Playwright Chromium. Use `--skip-render` for static checks alone. If rendering is unavailable, report what was actually checked and which outputs are missing.
- Use editable SVG text and native sub/superscripts for simple labels. For complex math, see [optional LaTeX and text measurement](references/api.md#typography). Compile only trusted math source. Keep the generator for later edits.

## Review from the reader's perspective

1. **A passing audit still needs visual review.** Trace each path against the source. Verify the target of each arrow, any gap at its tip and which wire each label belongs to. Untagged or custom geometry may escape detection.
2. **Review the figure with its text.** Hide each annotation in turn. Omit it if the prose can convey its meaning without making the reader jump back and forth.
3. Verify relevant units, scale, totals, conditions, state transitions and message order. Automated geometry checks cannot establish technical correctness.
4. **Inspect the rendered PNG at several scales** when available. At thumbnail size, check balance, density and focus. At reading size, follow the intended path and check labels and emphasis. Zoom into busy junctions, arrow tips, table cells and message labels near activation bars. Fix issues and review the new render. Report any remaining limitations.

Deliver the requested formats. When unspecified, an editable SVG and a PNG preview are usually useful. Include the generator when reproducibility matters.
