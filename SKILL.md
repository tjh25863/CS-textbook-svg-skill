---
name: textbook-svg-diagram
description: >-
  Create or revise explanatory SVG diagrams for textbooks, reports, papers, notes and slides.
  Use for 教材插图、论文配图、技术示意图、架构图、算法图、流程图、状态机、消息时序图、流水线图
  and similar technical illustrations using the built-in textbook palettes.
  For statistical plots or native CAD/EDA project files, use tools suited to those formats.
---

# Textbook SVG diagrams

## Design principles

Aim for diagrams that are technically accurate, easy to understand and visually appealing. Use your judgment to suit the subject, audience and surrounding document.

Respect the user's content, language, dimensions and formats. For revisions, preserve what the user wants to keep.

- Identify the question the figure should answer. Let the figure show relationships and leave detailed explanations, reasoning and implications to the surrounding text.
- **Build the geometry and connections first.** Use grouping and nesting for hierarchy, alignment for comparison, and spacing or position for sequence. Connect related parts directly when the link matters. Use arrows for directed relationships, with clear sources and targets.
- **Choose shapes by meaning.** Start with familiar symbols from the subject area. When several forms work, choose the one that makes the relationships easiest to trace and gives labels and connections room. Keep similar roles visually consistent. Leave out a frame when alignment or spacing already groups the content clearly.
- **Compose the figure as a whole.** Use proportion, alignment and whitespace to balance dense and open areas. Coordinate typography, line weight and color so the eye moves naturally between related elements.
- If the reader needs a sentence to follow a relationship, revise the layout or reroute the connection first. Keep essential names, values, units and conditions near their subjects. Add a brief clarification only if ambiguity remains.
- Give line weights, dashes and other visual distinctions a consistent meaning. Remove distinctions the reader cannot interpret from context or a compact key.

## Core textbook style

Use these six defaults. Adapt a specific rule when the user, a reference, a domain convention or the clarity of the explanation calls for it.

1. Omit the visible figure title. Short panel headings and SVG title metadata are fine.
2. Keep labels short. Avoid paragraphs, explanation boxes, summary banners and sentences split across multiple labels.
3. Keep the white canvas, textbook palette and restrained strokes. Adapt outlines and proportions for clarity and visual balance.
4. Route architecture and structural diagrams orthogonally, with clear lanes and room for arrowheads.
5. Mark connected wire junctions with solid dots. Leave unconnected crossings unmarked.
6. Keep labels at least 6.5 pt at the final placement width, including after cropping.

## Choose shapes, colors and layout

- Treat components as starting points. Resize, reshape, combine or draw them from scratch as needed. Use `block(..., outline=...)` for custom polygons or compose primitives for curved and compound symbols. Connect to the actual contour or port, including on irregular shapes.
- Default to `color`. Use neutral ink for the structure, blue for focus or control, and red for feedback or alerts. Use `semantic` (green, cyan, amber) to trace linked events or dependencies. Use `bw` for a requested monochrome style.
- Choose named colors and styles from `svg_kit.py` first. Use only the accents that clarify the figure. Keep color meanings and shared positions consistent across comparisons. Follow a supplied palette or reference when specified.
- Use light fills and matching ink for highlights. For selected table rows use `BLUE_SOFT` with bold `BLUE` text. Preserve the palette and line styles across exports unless the user requests a change.
- Use `font_profile="thesis"` for Songti and Times New Roman. This changes typography only. Set `print_mm` when the document specifies a placement width.

See [Visual System](references/visual-system.md) for palettes, fonts and sizing. [Diagram Layouts](references/diagram-archetypes.md) offers starting points for common diagram families. Combine them or design a new layout when it communicates the idea more clearly.

## Build and check

For repeatable geometry, use [svg_kit.py](scripts/svg_kit.py) with the [API reference](references/api.md). Direct SVG is also fine. Add the skill's `scripts` directory to the Python import path and save to the path in `sys.argv[1]` when using [check.py](scripts/check.py). The existing [graph](examples/demo_bw_graph.py) and [architecture](examples/demo_color_arch.py) generators show the calling convention.

```powershell
python "<skill_dir>\scripts\check.py" my_diagram.py out.svg --scale 2
```

- This generates an SVG, checks it and renders a PNG. An existing SVG can replace both positional arguments. Add `--pdf` as needed. Use `--fit` for tight margins when the canvas is flexible. Existing SVGs get a separate `*_fit.svg` by default.
- Generation with the kit and static checks use Python's standard library. Rendering uses Playwright and a local Chrome, Edge or Playwright Chromium. Use `--skip-render` for static checks alone. If rendering is unavailable, report what was actually checked and which outputs are missing.

## Review from the reader's perspective

1. Ignore explanatory text and trace the main relationship using shapes, connectors and essential labels. If the path is unclear, revise the structure. Look for clusters of short lines that form a paragraph, even if the text audit passes. Move detailed explanations to the caption or body. Retain the context needed to read a standalone figure.
2. Cross-check the resulting interpretation against the source. Verify relevant units, direction, scale, totals, conditions, state transitions and message order. Automated geometry checks cannot establish technical correctness.
3. View the whole figure at its intended size. Does the composition feel balanced? Does the eye land on the right details? Refine awkward gaps, crowding or competing accents. Check legibility, clipping and arrow endpoints. Explain any unresolved limitation.

Deliver the requested formats. When unspecified, an editable SVG and a PNG preview are usually useful. Include the generator when reproducibility matters.
