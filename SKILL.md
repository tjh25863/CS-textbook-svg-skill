---
name: textbook-svg-diagram
description: >-
  Plan, draw or revise editable textbook-style SVG diagrams for computer science
  course reports and design project papers. Use for architecture diagrams, data paths,
  flowcharts, state machines (FSMs), sequence diagrams, pipelines, memory layouts
  and data structures. 适用于教材风格插图、课程报告配图、课设论文配图、技术示意图、算法图、架构图、流程图、状态机、消息时序图、流水线图。
  For requests specifically for Mermaid source, statistical plots or native CAD/EDA files,
  use tools suited to the requested format.
---

# Textbook-style SVG diagrams

## Plan the figure

- For a specific figure, work from the requested subject, source material and format. Respect the language, dimensions and details the user wants to preserve.
- For a report, use the available code, template and assignment requirements to choose which mechanisms and structures benefit from illustration. Decide how many figures are useful and give each a distinct purpose, level of detail and place in the text. If the user asks to review a plan first, give each figure's purpose, proposed location and visual approach, then wait for approval.
- **Choose the level of abstraction.** Isolate the key mechanism in a conceptual diagram. For a project, show verified behavior and structure, group details by function and distinguish proposals or assumptions from implemented features.
- **Let the figure and prose work together.** Keep what readers need to trace the logic. Usually leave definitions, defaults, derivations and commentary to the surrounding text. Add context when the figure needs to stand alone.

## Design the composition

**Think through the design before drawing.** What should the reader be able to see, trace or compare at a glance? Decide where the eye should land and what it should follow. For complex subjects, compare different ways to represent the mechanism, considering clarity, visual balance and appeal. Show alternatives only when helpful or requested.

- **Choose a form that reveals the mechanism.** Use domain symbols, shapes, ports and connections to show how things work. Consider a change of scale, an exploded view, aligned comparisons or a trajectory. Show changes in state or timing directly on the structure involved when that makes them easier to follow. Combine components freely or design a new form.
- **Let the subject set the complexity.** Draw a detailed, interconnected figure when readers need to trace several parts working together. Usually separate panels with no connections between them. Keep them together when a direct comparison or shared axis clarifies the relationship.
- **Compose paths and shapes together.** Reserve space for important connections early. Use alignment, proximity and whitespace to group related parts. Add enclosing frames where the boundary itself conveys information. Avoid turning every concept into a separate card.
- **Shape the visual hierarchy.** Balance size, spacing and contrast to guide the eye through dense regions. Judge colored area, saturation, stroke width and bold type together. Let supporting details recede when they compete with the main path.
- Give arrows clear sources and targets. Label objects and links directly. A label background may cover a grid or lifeline. Keep signals, junctions, outlines, activations and arrowheads visible.
- Choose color, line pattern and weight independently. Prefer solid lines unless a different pattern conveys meaning or follows convention. Across a series, coordinate type size, strokes, arrowheads, colors and symbols at placement size. Let each figure have its own composition.

**Learn from relevant figures.** Start with project figures and user references. Explore [layouts](references/diagram-archetypes.md), [previews](assets/) or [scripts](examples/) as useful. Identify what makes the mechanism easy to see. Adapt that idea freely, choosing a composition, density and scale suited to this figure.

**Online references are optional.** When search and image viewing are available, consult reliable textbooks or technical sources as needed. Verify details against the project. Proceed with local materials if no useful reference is available.

## Core textbook style

Use these six defaults. Adapt a specific rule when the user, a reference, a domain convention or the clarity of the explanation calls for it.

1. Omit the visible figure title. Short panel headings and SVG title metadata are fine.
2. Keep short labels, branch conditions and key values where readers need them. Use a compact legend only when the visual encoding needs one. Omit side notes, explanatory boxes and summaries that repeat the figure.
3. Keep the white canvas, textbook palette and restrained strokes. Adapt outlines and proportions for clarity and visual balance.
4. Prefer orthogonal wiring for structural connections. Use sloped guides for enlargements, diagonal messages for transit time or curved transitions when they clarify the relationship.
5. In wiring diagrams and data paths, mark junctions of three or more branches with solid dots. Leave unconnected crossings unmarked. Follow domain conventions for other diagrams.
6. Match the typeface and apparent size of repeated labels, including mixed scripts. Smaller secondary labels are fine if legible at reading size.

## Style and drawing choices

- Connect wires to contour anchors or named ports. For circular nodes, pass centers and trim distances to `edge()`.
- Prefer the built-in palette. Keep structure neutral. Let the subject determine color meanings and keep them consistent within the figure. Blue can mark focus or control, red feedback or alerts. Use green, cyan or amber where useful. Assign colors explicitly in both `color` and `semantic`. Choose `bw` for monochrome.
- Prefer classic blue for emphasis in a limited palette. Consider `blue="balanced"` when accents compete. Usually keep one blue family across a series.
- Within either family, pair `BLUE` text, outlines and arrows with near-white `BLUE_SOFT` on key blocks. Use `BLUE_TINT` for selected rows or fields. For headers or large areas that need a deep blue fill, prefer the slightly lighter `BLUE_SOLID` with white text.
- Match the document's language and typography. The kit defaults to `sans`. Choose `thesis` for Songti and Times New Roman body text when available. Code labels can remain monospace. Use `lang="en"` for English timeline and crossing labels.

See [Visual System](references/visual-system.md) for palettes, fonts and sizing.

## Build and check

Use [svg_kit.py](scripts/svg_kit.py) and its [drawing API](references/api.md) for repeatable geometry or write SVG directly. Tag custom shapes and wires with the appropriate `data-role`. Prefer editable text and native sub/superscripts. For complex formulas, consult [optional LaTeX math](references/latex-math.md) and compile only trusted source.

[check.py](scripts/check.py) makes `svg_kit` importable in the generator. Write the SVG to `sys.argv[1]`. Replace `<skill_dir>` with the folder containing this file.

```text
python "<skill_dir>/scripts/check.py" my_diagram.py out.svg --scale 2
```

- This generates and checks SVG and renders PNG. For existing SVGs, pass only the SVG path and flags. Add `--pdf` as needed. Use `--fit` for flexible margins. Existing SVGs get a separate `*_fit.svg` by default.
- Ordinary SVG generation and static checks (`--skip-render`) need only standard Python. Rendering and `doc.font_metrics()` need Playwright and Chrome, Edge or Playwright Chromium. Prefer measured fonts for dense tables, tight spacing or mixed scripts when available.
- Review warnings in normal mode. Use `--strict` when warnings should block export. Check the final status and `[SAVED]` paths, since failed checks preserve prior outputs. For flags, diagnostics or partial results, see [checks and export](references/audit-codes.md).

## Review from the reader's perspective

1. **Review the design even after a passing audit.** Open the rendered PNG when a viewer is available. At thumbnail size, check the focal point, balance and density. Do repeated frames, headers or bold labels draw more attention than the main relationship? At reading size, set aside your intended explanation. What do the positions, arrows, labels and emphasis actually imply? Check what triggers a change, what is affected and when the change takes effect.
2. **Reconsider the visual form.** If the reader must piece the mechanism together from labels, try a different grouping, path or composition before adding words. Keep the most direct, visually appealing design. Remove explanations the surrounding text already supplies.
3. Trace the result against the source. Check arrow directions and destinations, units, totals, scale, conditions, transitions and message order. For intricate behavior, an execution trace or independent calculation can help verify key relationships.
4. Zoom into dense labels, node boundaries, junctions, arrow tips and activation bars. Check for occlusion, gaps, unintended connections and ambiguous label placement. Custom geometry may escape detection.
5. Resolve genuine problems and review the new render. Use judgment with heuristic warnings. Preserve clear, intentional layouts. Report any remaining limitations, including unavailable rendering or visual inspection.

Deliver the requested formats. When unspecified, an editable SVG and a PNG preview are usually useful. Include the generator when reproducibility matters.
