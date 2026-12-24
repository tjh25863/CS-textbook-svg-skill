---
name: textbook-svg-diagram
description: >-
  Create or revise explanatory SVG diagrams for textbooks, reports, papers, notes and slides.
  Use for 教材插图、论文配图、技术示意图、架构图、算法图、流程图、状态机、消息时序图、流水线图
  and similar technical illustrations, including monochrome print and color versions.
  For statistical plots or native CAD/EDA project files, use tools suited to those formats.
---

# Textbook SVG diagrams

## Design priorities

**逻辑与可理解性 > 技术正确性 > 视觉清晰度 > 风格一致性 > 装饰性**

Respect the user's content, language, dimensions and formats. For revisions, preserve what the user wants to keep. Within those constraints, use this order to resolve trade-offs.

- Identify the question the figure should answer. In a paper or report, check what the surrounding text already explains. Let the figure show relationships and let the prose explain mechanisms, reasoning and implications.
- Make the logic visible through position, direction and structure first. Group related parts, align items for comparison and use arrow direction and endpoints to show how events unfold.
- When a relationship is hard to follow, revise the layout before adding words. Keep names, values, units and essential conditions close to their subjects. Add a short clarification only if ambiguity remains.
- Give line weights, dashes and other visual distinctions a consistent meaning. Remove distinctions the reader cannot interpret from context or a compact key.

## Core textbook style

Use these six defaults. Adapt a specific rule when the user, a reference, a domain convention or the clarity of the explanation calls for it.

1. Omit the visible figure title. Short panel headings and SVG title metadata are fine.
2. Put concise labels near their subjects. Leave explanation boxes, summary banners and prose notes out of the figure.
3. Use a white canvas, restrained colors and recognizable domain symbols. Avoid decorative cards and effects.
4. Route architecture and structural diagrams orthogonally, with clear lanes and room for arrowheads.
5. Mark connected wire junctions with solid dots. Leave unconnected crossings unmarked.
6. Keep every printed label at least 6.5 pt at the final placement width, including after cropping.

## Adapt the layout

- Keep shared positions stable across comparisons when helpful. Use symbols, line styles or labels alongside color so distinctions survive grayscale printing.
- Start with `bw` for monochrome comparisons, `color` for blue and red accents, or `semantic` for linked events. Adapt the palette to the subject and keep its meaning consistent across figures.
- Set `print_mm` to the intended print width. A typical starting point is 780 px at 150 mm. Use `font_profile="thesis"` for Songti and Times New Roman, or `"sans"` for general reports and slides.

See [Visual System](references/visual-system.md) for print sizing, fonts and palette details. [Diagram Layouts](references/diagram-archetypes.md) offers starting points for common diagram families. Combine them or design a new layout when it communicates the idea more clearly.

## Build and check

For repeatable geometry, use [svg_kit.py](scripts/svg_kit.py) with the [API reference](references/api.md). Add the skill's `scripts` directory to the Python import path and save to the path in `sys.argv[1]` when using [check.py](scripts/check.py). The existing [graph](examples/demo_bw_graph.py) and [architecture](examples/demo_color_arch.py) generators show the calling convention. Direct SVG edits or custom primitives are useful for small changes and unusual shapes.

```powershell
python "<skill_dir>\scripts\check.py" my_diagram.py out.svg --scale 2
```

- This generates an SVG, checks it and renders a PNG. An existing SVG can replace both positional arguments. Add `--pdf` or `--gray` as needed. Use `--fit` for tight margins when the canvas is flexible. Existing SVGs get a separate `*_fit.svg` by default.
- Generation with the kit and static checks use Python's standard library. Rendering uses Playwright and a local Chrome, Edge or Playwright Chromium. Use `--skip-render` for static checks alone. If rendering is unavailable, report what was actually checked and which outputs are missing.

## Review from the reader's perspective

1. Can the reader trace the main relationship from the geometry and essential labels? Check the figure alongside its caption and surrounding text when available. Remove duplicated explanations and verify that the text explains what the figure shows. For a standalone figure, retain the context needed to read it.
2. Cross-check the resulting interpretation against the source. Verify relevant units, direction, scale, totals, conditions, state transitions and message order. Automated geometry checks cannot establish technical correctness.
3. Inspect the rendered figure at its intended size. Check legibility, clipping, arrows and grayscale distinctions. Then check consistency across figures and remove distracting decoration. Explain any unresolved limitation.

Deliver the requested formats. When unspecified, an editable SVG and a PNG preview are usually useful. Include the generator when reproducibility matters.
