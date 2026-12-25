# -*- coding: utf-8 -*-
"""Example 3 (semantic — Cross-Modal Space-Time): 五级流水线前递与 Load-Use 停顿.

Demonstrates:
  - Harmonized semantic tracks (GREEN / AMBER / VOID) with balanced pastel lightness
  - Cross-modal operand highlighting via `rich_txt` (producer bold, consumer bold + underlined)
  - Cleanly separated forwarding lanes off the cycle gridlines using `fg=True, start_dot=True`
  - Unified contour anchors (`stage_box`, `split_cell`, `alu`) and clean timeline axis
"""

from pathlib import Path
import sys

SCRIPTS_DIR = Path(__file__).resolve().parent.parent / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

from svg_kit import (
    SvgDoc, INK, MUTED,
    GREEN, GREEN_SOFT, AMBER, AMBER_SOFT, VOID_BG, VOID_BR, VOID_TXT,
)


def build_demo_pipeline(out_svg):
    doc = SvgDoc(width=1040, height=416, title="五级流水线前递与 Load-Use 停顿", print_mm=175, mode="semantic")

    x0 = 204
    col_w = 80
    n_cols = 10
    top_y = 48
    grid_h = 328

    doc.time_grid(x0, top_y, n_cols, col_w, grid_h, axis_label="时钟周期", axis_y=20)

    def cx(col):
        return x0 + (col - 0.5) * col_w

    row_ys = [84, 146, 220, 282, 344]

    instrs = [
        [("0x00  ", MUTED, False, False), ("MOV ", INK, True, False), ("R9", GREEN, True, False), (", #0x10000", INK, True, False)],
        [("0x04  ", MUTED, False, False), ("MOVW ", INK, True, False), ("R0", GREEN, True, False), (", #8475", INK, True, False)],
        [("0x08  ", MUTED, False, False), ("STR ", INK, True, False), ("R0", GREEN, True, True), (", [", INK, True, False), ("R9", GREEN, True, True), ("]", INK, True, False)],
        [("0x0C  ", MUTED, False, False), ("LDR ", AMBER, True, False), ("R1", AMBER, True, False), (", [R9]", INK, True, False)],
        [("0x10  ", MUTED, False, False), ("ADD ", INK, True, False), ("R2, ", INK, True, False), ("R1", AMBER, True, True), (", #75", INK, True, False)],
    ]
    for ry, spans in zip(row_ys, instrs):
        doc.rich_txt(16, ry + 4.5, spans, size=12.5, mono=True)

    bw, bh = 50, 32

    def link(a, b):
        doc.ortho_wire([a["right"], b["left"]], kind="data", arrow=False, sw=1.2)

    def link_alu(reg, alu):
        doc.ortho_wire([(reg["right"][0], alu["in1"][1]), alu["in1"]], kind="data", arrow=False, sw=1.2)
        doc.ortho_wire([(reg["right"][0], alu["in2"][1]), alu["in2"]], kind="data", arrow=False, sw=1.2)

    # Row 1: MOV R9 (C1..C5)
    r1_im = doc.stage_box(cx(1), row_ys[0], "Im", w=bw, h=bh)
    r1_reg = doc.split_cell(cx(2), row_ys[0], "Reg", shade="none", w=bw, h=bh)
    r1_alu = doc.alu(cx(3) - 24, row_ys[0] - 20, 48, 40)
    r1_dm = doc.stage_box(cx(4), row_ys[0], "Dm", w=bw, h=bh)
    r1_wb = doc.split_cell(cx(5), row_ys[0], "Reg", shade="left", shade_fill=GREEN_SOFT, w=bw, h=bh)
    link(r1_im, r1_reg)
    link_alu(r1_reg, r1_alu)
    link(r1_alu, r1_dm)
    link(r1_dm, r1_wb)

    # Row 2: MOVW R0 (C2..C6)
    r2_im = doc.stage_box(cx(2), row_ys[1], "Im", w=bw, h=bh)
    r2_reg = doc.split_cell(cx(3), row_ys[1], "Reg", shade="none", w=bw, h=bh)
    r2_alu = doc.alu(cx(4) - 24, row_ys[1] - 20, 48, 40)
    r2_dm = doc.stage_box(cx(5), row_ys[1], "Dm", w=bw, h=bh)
    r2_wb = doc.split_cell(cx(6), row_ys[1], "Reg", shade="none", w=bw, h=bh)
    link(r2_im, r2_reg)
    link_alu(r2_reg, r2_alu)
    link(r2_alu, r2_dm)
    link(r2_dm, r2_wb)

    # Row 3: STR R0, [R9] (C3..C7) — R9 supplies the address, R0 bypasses the ALU as store data
    r3_im = doc.stage_box(cx(3), row_ys[2], "Im", w=bw, h=bh)
    r3_reg = doc.split_cell(cx(4), row_ys[2], "Reg", shade="none", w=bw, h=bh)
    r3_alu = doc.alu(cx(5) - 24, row_ys[2] - 20, 48, 40)
    r3_dm = doc.stage_box(cx(6), row_ys[2], "Dm", w=bw, h=bh)
    r3_wb = doc.split_cell(cx(7), row_ys[2], "Reg", shade="none", w=bw, h=bh)
    link(r3_im, r3_reg)
    link(r3_alu, r3_dm)
    link(r3_dm, r3_wb)

    # Row 4: LDR R1, [R9] (C4..C8)
    r4_im = doc.stage_box(cx(4), row_ys[3], "Im", w=bw, h=bh)
    r4_reg = doc.split_cell(cx(5), row_ys[3], "Reg", shade="none", w=bw, h=bh)
    r4_alu = doc.alu(cx(6) - 24, row_ys[3] - 20, 48, 40)
    r4_dm = doc.stage_box(cx(7), row_ys[3], "Dm", w=bw, h=bh)
    r4_wb = doc.split_cell(cx(8), row_ys[3], "Reg", shade="left", shade_fill=AMBER_SOFT, w=bw, h=bh)
    link(r4_im, r4_reg)
    link_alu(r4_reg, r4_alu)
    link(r4_alu, r4_dm)
    link(r4_dm, r4_wb)

    # Row 5: ADD R2, R1, #75 (C5, C6, Bubble C7, ALU C8, Dm C9, Reg C10)
    r5_im = doc.stage_box(cx(5), row_ys[4], "Im", w=bw, h=bh)
    r5_reg = doc.split_cell(cx(6), row_ys[4], "Reg", shade="right", shade_fill=AMBER_SOFT, w=bw, h=bh)
    r5_bub = doc.stage_box(cx(7), row_ys[4], "Bubble", w=54, h=bh, fill=VOID_BG, stroke=VOID_BR, txt_color=VOID_TXT, dashed=True)
    r5_alu = doc.alu(cx(8) - 24, row_ys[4] - 20, 48, 40)
    r5_dm = doc.stage_box(cx(9), row_ys[4], "Dm", w=bw, h=bh)
    r5_wb = doc.split_cell(cx(10), row_ys[4], "Reg", shade="none", w=bw, h=bh)
    link(r5_im, r5_reg)
    link(r5_reg, r5_bub)
    doc.ortho_wire([(r5_bub["right"][0], r5_alu["in2"][1]), r5_alu["in2"]], kind="data", arrow=False, sw=1.2)
    link(r5_alu, r5_dm)
    link(r5_dm, r5_wb)

    # Separated forwarding lanes cleanly offset from the C4/C5 gridline (x = 524)
    lane_wb, lane_mem, lane_ld = 515, 532, 757
    doc.ortho_wire([(lane_wb, row_ys[0]), (lane_wb, r3_alu["in2"][1]), r3_alu["in2"]], kind="green", arrow=True, start_dot=True, fg=True)
    doc.txt(lane_wb - 6, 118, "WB→EX(R9)", size=11.5, weight=700, color=GREEN, align="end", mono=True, pill=True)

    # Forward R0 through the EX store-data path to the MEM write port.
    store_y = r3_dm["top"][1] - 18
    doc.ortho_wire([(lane_mem, row_ys[1]), (lane_mem, store_y),
                    (r3_dm["top"][0], store_y), r3_dm["top"]],
                   kind="green", arrow=True, start_dot=True, fg=True)
    doc.txt(cx(5) + 20, store_y - 7, "R0 写数据", size=12, weight=700,
            color=GREEN, align="middle", pill=True)

    doc.ortho_wire([(lane_ld, row_ys[3]), (lane_ld, r5_alu["in1"][1]), r5_alu["in1"]], kind="amber", arrow=True, start_dot=True, fg=True)
    doc.txt(lane_ld + 7, 314, "WB→EX(R1)", size=11.5, weight=700, color=AMBER, align="start", mono=True, pill=True)

    # Concise cycle status tags
    st_y = 396
    doc.txt(cx(5), st_y, "0 拍前递", size=12, weight=700, color=GREEN, align="middle")
    doc.txt(cx(6), st_y, "停顿 1 拍", size=12, weight=700, color=AMBER, align="middle")
    doc.txt(cx(7), st_y, "插入气泡", size=12, weight=600, color=VOID_TXT, align="middle")
    doc.txt(cx(8), st_y, "前递命中", size=12, weight=700, color=AMBER, align="middle")

    return doc.save(out_svg)


if __name__ == "__main__":
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("demo_semantic_pipeline.svg")
    build_demo_pipeline(out)
    print(f"[OK] Wrote {out}")
