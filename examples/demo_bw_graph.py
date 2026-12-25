# -*- coding: utf-8 -*-
"""Example 1 (bw — Pure B&W Monochrome): 3-panel graph-to-matrix-to-tour progression.

Demonstrates:
  - Open white canvas, no outer figure title, borderless floating panel headers
  - 4-level grayscale palette (BW_INK, BW_MID, BW_LIGHT, BW_SOFT)
  - Locked vertex coordinates across graph panels + inverted black start node
  - Pure SVG distance matrix with shaded +infinity cells & trimmed directed arrows
"""

from pathlib import Path
import sys

SCRIPTS_DIR = Path(__file__).resolve().parent.parent / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

from svg_kit import SvgDoc, BW_INK, BW_MID, BW_SOFT


def build_demo_bw(out_svg):
    doc = SvgDoc(width=760, height=224, title="稀疏图、边权矩阵与可行回路示意", print_mm=150, mode="bw")

    # Shared relative geometry for vertices A, B, C, D
    r = 15
    rel = {"A": (-56, -48), "B": (56, -48), "C": (56, 48), "D": (-56, 48)}
    cy = 128

    # ---- Panel 1: 稀疏输入 (center x=110) ----
    p1_cx = 110
    doc.panel_header(p1_cx, 26, "稀疏输入")
    pts1 = {k: (p1_cx + dx, cy + dy) for k, (dx, dy) in rel.items()}
    weights = [("A", "B", "2", (0, -11)), ("B", "C", "1", (13, 4)), ("C", "D", "3", (0, 17)),
               ("A", "D", "2", (-13, 4)), ("A", "C", "4", (-10, 14))]
    for u, v, w, off in weights:
        doc.edge(
            pts1[u], pts1[v], kind="bw", arrow=False,
            trim1=r, trim2=r, label=w, label_offset=off, label_size=12.5,
            label_color=BW_INK, label_weight=500,
        )
    for k, pt in pts1.items():
        doc.graph_node(*pt, r, k, style="white", size=13)

    # Inter-panel arrow 1 -> 2
    doc.panel_arrow(242, cy, length=26, kind="bw_mid")

    # ---- Panel 2: 边权矩阵 (center x=382) ----
    doc.panel_header(382, 26, "边权矩阵")
    vals = [
        ["0",  "2",  "4",  "2"],
        ["2",  "0",  "1",  "+∞"],
        ["4",  "1",  "0",  "3"],
        ["2",  "+∞", "3",  "0"],
    ]
    doc.matrix(
        x=316, y=62, cell_size=34,
        row_labels=list("ABCD"), col_labels=list("ABCD"),
        values=vals,
        shade_pred=lambda i, j, v: v == "+∞",
        shade_fill=BW_SOFT,
        text_size=13, label_size=13,
    )

    # Inter-panel arrow 2 -> 3
    doc.panel_arrow(512, cy, length=26, kind="bw_mid")

    # ---- Panel 3: 可行回路 (center x=646, exact locked relative coords!) ----
    p3_cx = 646
    doc.panel_header(p3_cx, 26, "可行回路")
    pts3 = {k: (p3_cx + dx, cy + dy) for k, (dx, dy) in rel.items()}
    # Unused diagonal demoted to dotted light gray
    doc.edge(pts3["A"], pts3["C"], kind="bw_ref", arrow=False, trim1=r + 1, trim2=r + 1)
    # Directed cycle A -> B -> C -> D -> A
    for u, v in [("A", "B"), ("B", "C"), ("C", "D"), ("D", "A")]:
        doc.edge(pts3[u], pts3[v], kind="bw", arrow=True, trim1=r + 1.5, trim2=r + 2.5)
    for k, pt in pts3.items():
        doc.graph_node(*pt, r, k, style="filled" if k == "A" else "white", size=13)
    # Minimal math annotation
    doc.txt(p3_cx - 4, cy - 20, "L", size=13.5, weight=500, color=BW_INK, align="end", math=True)
    doc.txt(p3_cx, cy - 20, "= 8", size=13, weight=500, color=BW_INK, align="start")

    return doc.save(out_svg)


if __name__ == "__main__":
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("demo_bw_graph.svg")
    build_demo_bw(out)
    print(f"[OK] Wrote {out}")
