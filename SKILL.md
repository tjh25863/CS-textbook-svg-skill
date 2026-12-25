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

**Think through the design before drawing.** Understand the subject and its underlying logic. Choose an intuitive, clear, visually appealing and expressive way to convey it. Decide what to include, which visual forms to use, where the eye should land first and how it should move through the figure. Plan the overall composition, spatial relationships and routing together. For complex subjects, mentally compare plausible layouts by how well they reveal the mechanism, guide reading, use space and balance the composition. Show alternatives only when useful or requested. Use the available components and layouts creatively, adapting or reinventing them to suit the content.

Keep the diagram technically accurate and suited to its audience and surrounding document. Respect the user's content, language, dimensions and formats. For revisions, preserve what the user wants to keep.

- Identify the reader’s question and the relationships that answer it. **Assume readers have the surrounding text.** Leave symbol definitions, default settings, derivations and commentary to the prose or caption. Add context for standalone reading only when requested.
- When planning figures for a report, use the available project code, report template and assignment requirements to spot what a diagram would clarify, especially how the system is structured and how it works. Choose the figure types, count and placement accordingly.
- **Let the subject set the complexity.** Draw a detailed, interconnected figure when readers need to trace how several parts work together. Use grouping and clear routing to keep the full path readable at the intended size.
- **Usually draw separate figures when no connectors run between panels.** Keep panels together when direct visual comparison or a shared axis makes the relationship clear. Draw only connections that exist in the subject.
- **Build the geometry and connections first.** Use grouping and nesting for hierarchy, alignment for comparison, and spacing or position for sequence. Connect related parts directly when the link matters. Use arrows for directed relationships, with clear sources and targets.
- **Choose shapes by meaning.** Start with familiar symbols from the subject area. When several forms work, choose the one that makes the relationships easiest to trace and gives labels and connections room. Keep similar roles visually consistent. Leave out a frame when alignment or spacing already groups the content clearly.
- **Compose the figure as a whole.** Choose a canvas shape that fits the content. Use position, scale, contrast and whitespace to guide the eye. Avoid stretching components or wires to fill space.
- If a relationship is hard to follow, revise the layout or routing first. Label the relevant object or connection directly. Prefer a clear name over shorthand that needs a separate key.
- Give emphasis, line weights and dashes a clear meaning. Across figures in one document, match the apparent type size, strokes, arrowheads, color meanings and repeated symbols at placement size. Let each figure have its own layout.

## Core textbook style

Use these six defaults. Adapt a specific rule when the user, a reference, a domain convention or the clarity of the explanation calls for it.

1. Omit the visible figure title. Short panel headings and SVG title metadata are fine.
2. Keep short labels, branch conditions and key values where readers need them. Use a compact legend only when the visual encoding needs one. Omit side notes, explanatory boxes and summaries that repeat the figure.
3. Keep the white canvas, textbook palette and restrained strokes. Adapt outlines and proportions for clarity and visual balance.
4. Route architecture and structural diagrams orthogonally, with clear lanes and room for arrowheads.
5. Mark junctions where three or more wire branches connect with solid dots. Leave unconnected crossings unmarked.
6. Aim for 6.5 pt or larger at final placement width. Short secondary labels may go down to 6 pt if still clear after cropping and scaling.

## Choose shapes, colors and layout

- **Online references are optional.** Start with the project materials and any diagrams the user provides. If you can search for and view diagrams online, you may consult textbooks, papers or official documentation for unfamiliar conventions or complex layouts. Verify details against the project. Otherwise, or if no useful reference turns up, proceed directly from the available materials.
- Use familiar shapes or adapt the primitives freely. Connect wires to contour anchors or named ports. For circular nodes, pass centers and trim distances to `edge()`.
- Default to `color` and the built-in palette. Keep ordinary structure neutral. Use blue for focus or control and red for feedback or alerts. Adapt to domain conventions and supplied references. Use `semantic` to trace dependencies and `bw` for monochrome.
- Use light fills for bordered blocks and a stronger tint when a highlight needs to stand out. Keep color meanings consistent across related figures.
- Use `font_profile="thesis"` for Songti and Times New Roman. Set `print_mm` to the placement width. Size the initial canvas close to its content because automatic font sizing runs before cropping.

See [Visual System](references/visual-system.md) for palettes, fonts and sizing. [Diagram Layouts](references/diagram-archetypes.md) offers starting points for common diagram families. Combine them or design a new layout when it communicates the idea more clearly.

## Build and check

For repeatable geometry, use [svg_kit.py](scripts/svg_kit.py) with the [API reference](references/api.md). Direct SVG is also fine. Use the kit’s `data-role` labels for geometry checks. For dense layouts, consider `route_ortho`, `label_position` or `seq_flow` and measure mixed fonts with `doc.font_metrics()`. Add the skill's `scripts` directory to the Python import path and save to the path in `sys.argv[1]` when using [check.py](scripts/check.py). The existing [graph](examples/demo_bw_graph.py), [architecture](examples/demo_color_arch.py) and [pipeline](examples/demo_semantic_pipeline.py) generators show the calling convention.

```powershell
python "<skill_dir>/scripts/check.py" my_diagram.py out.svg --scale 2
```

- This generates an SVG, checks it and renders a PNG. To check and render an existing SVG, pass just that single `.svg` path (with no second positional argument). Add `--pdf` as needed. Use `--fit` for tight margins when the canvas is flexible. Existing SVGs get a separate `*_fit.svg` by default.
- Ordinary SVG generation and static checks use Python's standard library. Rendering uses Playwright and a local Chrome, Edge or Playwright Chromium. Use `--skip-render` for static checks alone. If rendering is unavailable, report what was actually checked and which outputs are missing.
- Use editable SVG text and native sub/superscripts for simple labels. For complex math, see [optional LaTeX and text measurement](references/api.md#typography). Compile only trusted math source. Keep the generator for later edits.

## Review from the reader's perspective

1. Trace each key path from source to destination. Check direction, missing links, unintended gaps and unexplained branches against the source.
2. **Review the figure with its text.** Hide each annotation in turn. Omit it if the prose can convey its meaning without making the reader jump back and forth.
3. Verify relevant units, scale, totals, conditions, state transitions and message order. Automated geometry checks cannot establish technical correctness.
4. **Inspect the rendered PNG at several scales** when available, even after a clean audit. At thumbnail size, check balance, density and focus. At reading size, follow the intended path and check labels and emphasis. Zoom into busy junctions, arrow tips, table cells and message labels near activation bars. A label background may cover a grid or lifeline, but keep it clear of node outlines, activations and arrowheads. Fix issues and review the new render. Report any remaining limitations.

Deliver the requested formats. When unspecified, an editable SVG and a PNG preview are usually useful. Include the generator when reproducibility matters.
