# -*- coding: utf-8 -*-
"""Example 2 (color — Dual-Accent Textbook): 虚拟地址 → TLB 查表与物理地址转换结构.

Demonstrates:
  - Open white canvas, NO figure title, zero redundant explanation boxes
  - Consistent bit-field notation on both Virtual & Physical Address bars (bit ranges above)
  - Grayscale-safe soft blue tint (#e8efff) + dark-header TLB table + combinational logic
  - 3-channel dual-encoded wires with zero-crossing Miss refill & >= 18px straight arrow lead-ins
"""

from pathlib import Path
import sys

SCRIPTS_DIR = Path(__file__).resolve().parent.parent / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

from svg_kit import SvgDoc, PAPER, INK, MUTED, SURFACE_ALT, BLUE, BLUE_SOFT, BLUE_MID, RED


def build_demo_tlb(out_svg):
    doc = SvgDoc(width=800, height=410, title="TLB 虚拟地址转换原理结构", print_mm=150, mode="color")

    # 1. 虚拟地址 & 物理地址（同一基线、同一位域标注规范：位范围均标在格子上方）
    doc.txt(20, 24, "虚拟地址 [31:0]", size=13, weight=700, color=INK)
    doc.bit_row(
        20, 48, 38,
        [
            (172, "31:16 (16b)", "标记 Tag", "", PAPER),
            (84,  "15:12 (4b)",  "索引",     "", BLUE_SOFT),
            (116, "11:0 (12b)",  "页内偏移", "", SURFACE_ALT),
        ],
        bit_y_offset=-6, label_size=12,
    )

    doc.txt(612, 24, "物理地址 [31:0]", size=13, weight=700, color=INK)
    doc.bit_row(
        612, 48, 38,
        [
            (92, "31:12 (20b)", "PPN",  "", BLUE_SOFT),
            (76, "11:0 (12b)",  "偏移", "", SURFACE_ALT),
        ],
        bit_y_offset=-6, label_size=12,
    )

    # 2. TLB 查找表 (middle-left)
    tbl = doc.table_block(
        x=64, y=142,
        cols=[(38, "项"), (34, "V"), (116, "VPN 标记"), (126, "PPN[19:0]"), (48, "权限")],
        rows=[
            ("0",   "1", "0x0040",  "0x1A200", "R-X"),
            ("⋮",   "⋮", "⋮",       "⋮",       "⋮"),
            ("idx", "1", "tlb_tag", "tlb_ppn", "RW-"),
            ("⋮",   "⋮", "⋮",       "⋮",       "⋮"),
            ("15",  "0", "0x0000",  "0x00000", "---"),
        ],
        hdr_h=28, row_h=30,
        highlight_rows={2: (BLUE_MID, BLUE)},
    )
    idx_cy = tbl["row_cys"][2]
    tbl_bot = tbl["y"] + tbl["h"]

    # 索引 -> 命中行
    doc.ortho_wire([(234, 86), (234, 108), (28, 108), (28, idx_cy), (62, idx_cy)], kind="ctrl", arrow=True)
    doc.txt(34, 126, "idx", size=12, weight=700, color=BLUE, mono=True)

    # 页内偏移直通 -> 物理地址偏移 (与 VA[31:16] 通道分层错开，20px 直线引入段)
    doc.ortho_wire([(392, 67), (434, 67), (434, 108), (742, 108), (742, 88)], kind="heavy", arrow=True)
    doc.txt(536, 101, "VA[11:0]", size=12, weight=600, color=MUTED, align="middle", mono=True)

    # Tag 比较器 ==
    doc.cmp_circle(506, 188, r=18, sym="==", kind="ctrl")
    doc.ortho_wire([(106, 86), (106, 126), (506, 126), (506, 168)], kind="data", arrow=True)
    doc.txt(354, 119, "VA[31:16]", size=12, weight=600, color=MUTED, align="middle", mono=True)

    # 表内 Tag -> 比较器
    tag_x = sum(tbl["col_xs"][2]) / 2.0
    doc.ortho_wire([(tag_x, tbl_bot), (tag_x, 342), (456, 342), (456, 188), (486, 188)], kind="data", arrow=True)
    doc.txt(448, 334, "tlb_tag", size=12, weight=600, color=INK, align="end", mono=True)

    # 命中与门 (Tag == & Valid)
    doc.and_gate(574, 226, w=42, h=44, kind="ctrl")
    doc.ortho_wire([(524, 188), (550, 188), (550, 238), (572, 238)], kind="ctrl", arrow=True)
    v_x = sum(tbl["col_xs"][1]) / 2.0
    doc.ortho_wire([(v_x, tbl_bot), (v_x, 364), (550, 364), (550, 258), (572, 258)], kind="ctrl", arrow=True)
    doc.txt(448, 357, "tlb_valid", size=12, weight=600, color=BLUE, align="end", mono=True)

    # 命中信号输出
    doc.ortho_wire([(616, 248), (778, 248)], kind="ctrl", arrow=True)
    doc.txt(776, 239, "TLB 命中", size=12, weight=700, color=BLUE, align="end")

    # 表内 PPN -> 物理地址 PPN
    ppn_x = sum(tbl["col_xs"][3]) / 2.0
    doc.ortho_wire([(ppn_x, tbl_bot), (ppn_x, 384), (658, 384), (658, 88)], kind="heavy", arrow=True)
    doc.txt(536, 377, "tlb_ppn[19:0]", size=12, weight=600, color=INK, align="middle", mono=True)

    # TLB Miss 回填入口（对准首列中心，零交叉！）
    refill_x = sum(tbl["col_xs"][0]) / 2.0
    doc.ortho_wire([(refill_x, 376), (refill_x, tbl_bot + 2)], kind="fwd", arrow=True)
    doc.txt(refill_x, 394, "Miss 回填", size=12, weight=700, color=RED, align="middle")

    return doc.save(out_svg)


if __name__ == "__main__":
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("demo_color_arch.svg")
    build_demo_tlb(out)
    print(f"[OK] Wrote {out}")
