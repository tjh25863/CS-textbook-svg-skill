# -*- coding: utf-8 -*-
"""Example 2 (color — Dual-Accent Textbook): 虚拟地址 → TLB 查表与物理地址转换结构.

Demonstrates:
  - Open white canvas, no outer figure title, single-language Chinese labels + ASCII signals
  - Charcoal table header (HDR_DARK) + crisp near-black internal gridlines + BLUE_TINT active row
  - BLUE_SOFT for the two hit-test gates, BLUE_TINT for the index and selected row
  - Direct contour-anchor connections without manual 2 px air gaps
"""

from pathlib import Path
import sys

SCRIPTS_DIR = Path(__file__).resolve().parent.parent / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

from svg_kit import SvgDoc, PAPER, INK, TEXT, SURFACE_ALT, BLUE, BLUE_TINT, RED


def build_demo_tlb(out_svg):
    doc = SvgDoc(width=800, height=428, title="TLB 虚拟地址转换原理结构", print_mm=150, mode="color")

    # 1. 虚拟地址 & 物理地址（同一基线、位范围均标在格子上方；索引格与候选行用 BLUE_TINT 关联）
    doc.txt(20, 24, "虚拟地址 [31:0]", size=13, weight=700, color=INK)
    va_spans = doc.bit_row(
        20, 48, 38,
        [
            (172, "31:16 (16b)", "标记",     "", PAPER),
            (84,  "15:12 (4b)",  "索引",     "", BLUE_TINT),
            (116, "11:0 (12b)",  "页内偏移", "", SURFACE_ALT),
        ],
        bit_y_offset=-6, label_size=12.5,
    )

    doc.txt(612, 24, "物理地址 [31:0]", size=13, weight=700, color=INK)
    pa_spans = doc.bit_row(
        612, 48, 38,
        [
            (96, "31:12 (20b)", "PPN",  "", PAPER),
            (72, "11:0 (12b)",  "偏移", "", SURFACE_ALT),
        ],
        bit_y_offset=-6, label_size=12.5,
    )

    # 2. TLB 查找表（默认中炭灰表头 HDR_DARK + 近黑内格线 + 清晰蓝底选中行）
    tbl = doc.table_block(
        x=64, y=144,
        cols=[(38, "项"), (34, "V"), (116, "VPN 标记"), (126, "PPN[19:0]"), (48, "权限")],
        rows=[
            ("0",   "1", "0x0040",  "0x1A200", "R-X"),
            ("⋮",   "⋮", "⋮",       "⋮",       "⋮"),
            ("idx", "1", "tlb_tag", "tlb_ppn", "RW-"),
            ("⋮",   "⋮", "⋮",       "⋮",       "⋮"),
            ("15",  "0", "0x0000",  "0x00000", "---"),
        ],
        hdr_h=28, row_h=30,
        highlight_rows={2: (BLUE_TINT, BLUE)},
    )
    idx_cy = tbl["row_cys"][2]
    tbl_bot = tbl["y"] + tbl["h"]

    # 索引选出候选行，标记匹配且有效才命中
    idx_x = sum(va_spans[1]) / 2.0
    doc.ortho_wire([(idx_x, 86), (idx_x, 108), (28, 108), (28, idx_cy), (tbl["x"], idx_cy)], kind="ctrl", arrow=True)
    doc.txt(34, 126, "idx", size=12, weight=700, color=BLUE, mono=True)

    # 页内偏移直通 -> 物理地址偏移
    pa_off_x = sum(pa_spans[1]) / 2.0
    doc.ortho_wire([(va_spans[2][1], 67), (434, 67), (434, 108), (pa_off_x, 108), (pa_off_x, 86)], kind="heavy", arrow=True)
    doc.txt(536, 101, "VA[11:0]", size=12, weight=600, color=TEXT, align="middle", mono=True)

    # 比较器和与门共同决定是否命中，沿用控制路径的蓝色和极浅蓝底
    cmp_node = doc.cmp_circle(506, 190, r=18, sym="==", kind="ctrl")
    va_tag_x = sum(va_spans[0]) / 2.0
    doc.ortho_wire([(va_tag_x, 86), (va_tag_x, 126), (506, 126), cmp_node["top"]], kind="data", arrow=True)
    doc.txt(354, 119, "VA[31:16]", size=12, weight=600, color=TEXT, align="middle", mono=True)

    # 表内 Tag -> 比较器
    tag_x = sum(tbl["col_xs"][2]) / 2.0
    doc.ortho_wire([(tag_x, tbl_bot), (tag_x, 344), (456, 344), (456, 190), cmp_node["left"]], kind="data", arrow=True)
    doc.txt(448, 336, "tlb_tag", size=12, weight=600, color=TEXT, align="end", mono=True)

    # 命中与门 (Tag == & Valid)
    gate = doc.and_gate(574, 228, w=42, h=44, kind="ctrl")
    doc.ortho_wire([cmp_node["right"], (550, 190), (550, gate["in1"][1]), gate["in1"]], kind="ctrl", arrow=True)
    v_x = sum(tbl["col_xs"][1]) / 2.0
    doc.ortho_wire([(v_x, tbl_bot), (v_x, 366), (550, 366), (550, gate["in2"][1]), gate["in2"]], kind="ctrl", arrow=True)
    doc.txt(448, 359, "tlb_valid", size=12, weight=600, color=BLUE, align="end", mono=True)

    # 命中信号输出
    doc.ortho_wire([gate["right"], (780, gate["right"][1])], kind="ctrl", arrow=True)
    doc.txt(778, gate["right"][1] - 9, "TLB 命中", size=12, weight=700, color=BLUE, align="end")

    # 表内 PPN -> 物理地址 PPN
    ppn_x = sum(tbl["col_xs"][3]) / 2.0
    pa_ppn_x = sum(pa_spans[0]) / 2.0
    doc.ortho_wire([(ppn_x, tbl_bot), (ppn_x, 386), (pa_ppn_x, 386), (pa_ppn_x, 86)], kind="heavy", arrow=True)
    doc.txt(536, 379, "tlb_ppn[19:0]", size=12, weight=600, color=TEXT, align="middle", mono=True)

    # TLB 缺失回填入口
    refill_x = sum(tbl["col_xs"][0]) / 2.0
    doc.ortho_wire([(refill_x, 378), (refill_x, tbl_bot)], kind="fwd", arrow=True)
    doc.txt(refill_x, 396, "缺失回填", size=12, weight=700, color=RED, align="middle")

    # 紧凑单行图例
    doc.legend_bar([("data", "数据"), ("ctrl", "控制 / 索引"), ("fwd", "缺失回填")], y=408, right_x=786)

    return doc.save(out_svg)


if __name__ == "__main__":
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("demo_color_arch.svg")
    build_demo_tlb(out)
    print(f"[OK] Wrote {out}")
