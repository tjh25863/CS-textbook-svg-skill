# -*- coding: utf-8 -*-
"""Example 5 (color — Complex CPU Datapath & SoC Architecture): ARMv8-A A32 五级流水线 CPU 总体结构.

Demonstrates:
  - Full-scale 5-stage pipelined processor architecture with on-chip Harvard memories & MMIO peripherals
  - Open white canvas, no visible outer figure title, compact inline top legend (`legend_bar`)
  - Dual-accent textbook encoding: neutral ink datapath (`heavy`/`data`), classic blue control (`ctrl`),
    and textbook red feedback/forwarding/redirect paths (`fwd`)
  - Reusable kit primitives: `domain_panel`, `pipe_reg`, `block`, `mux`, `adder`, `alu`, `and_gate`, `chevron`
"""

from pathlib import Path
import sys

SCRIPTS_DIR = Path(__file__).resolve().parent.parent / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

from svg_kit import (
    SvgDoc,
    BLUE,
    BLUE_SOFT,
    BORDER,
    HDR_DARK,
    INK,
    MUTED,
    PAPER,
    RED,
    SURFACE_ALT,
    TEXT,
)


def build_demo_cpu_datapath(out_svg):
    w_doc, h_doc = 2080, 1094
    panel_top, panel_bot = 44, 1036
    panel_h = panel_bot - panel_top

    doc = SvgDoc(
        width=w_doc,
        height=h_doc,
        title="ARMv8-A A32 五级流水线 CPU 总体结构设计图",
        desc="PC、同步指令 ROM、四组流水段寄存器、两级译码、四读双写寄存器堆、前递选择、执行单元、同步数据 RAM、分支预测、冒险控制与统一编址外设。",
        print_mm=400,
        mode="color",
        font_profile="sans",
    )

    def label(x, y, s, color=TEXT, size=11.5, align="middle", mono=True, weight=600, pill=False):
        doc.txt(x, y, s, size=size, weight=weight, color=color, align=align, mono=mono, pill=pill)

    # ==========================================================================
    # 1. 顶部紧凑图例（省略可见外标题，保留 SVG title 元数据）
    # ==========================================================================
    doc.legend_bar(
        [
            ("heavy", "数据 / 地址通路"),
            ("ctrl", "控制 / 状态"),
            ("fwd", "前递 / 写回 / 重定向"),
        ],
        y=22,
        right_x=2056,
        show_cross=True,
    )

    # ==========================================================================
    # 2. 双栏领域面板：处理器核与片上存储 + 片上外设与板级接口
    # ==========================================================================
    doc.domain_panel(24, panel_top, 1820, panel_h, title="处理器核与片上存储", tag="clk25", tone="white")
    doc.domain_panel(1860, panel_top, 196, panel_h, title="片上外设与板级接口", tone="side")

    # 右侧外设栏 4 个模块
    clk_blk = doc.block(
        1874, 96, 168, 152,
        "时钟与输入同步", sub="ego1_clock_reset",
        lines=[("MMCM + BUFG", TEXT, True), ("100 MHz → 25 MHz", TEXT, False)],
        kind="hw", title_size=13.5, sub_size=11.5, line_size=11.5,
    )
    mmio_blk = doc.block(
        1874, 404, 168, 188,
        "统一编址外设 (MMIO)", sub="0x4000_0000",
        lines=[
            ("dm_valid/ready/fault", BLUE, True),
            ("switches[7:0]", TEXT, True),
            ("性能计数器", TEXT, False),
        ],
        kind="hw", title_size=12.5, sub_size=11.5, line_size=11.2,
    )
    io_blk = doc.block(
        1874, 646, 168, 166,
        "显示与串口外设",
        lines=[
            ("led[15:0]", TEXT, True),
            ("seg0 · seg1 · digit", MUTED, True),
            ("uart_txd / uart_rxd", MUTED, True),
        ],
        kind="hw", title_size=13.5, line_size=11.2,
    )
    # 提交观测口（虚线边框表示验证/观测接口）
    commit_x, commit_y, commit_w, commit_h = 1874, 864, 168, 148
    doc.rect(doc.nodes, commit_x, commit_y, commit_w, commit_h, fill=PAPER, stroke=INK, sw=1.5, dash="6 4", role="box")
    doc.txt(commit_x + commit_w / 2, commit_y + 28, "提交接口 commit_*", size=13, weight=700, color=INK, align="middle")
    doc.line(doc.nodes, commit_x + 10, commit_y + 42, commit_x + commit_w - 10, commit_y + 42, stroke=BORDER, sw=0.9, role="divider")
    doc.txt(commit_x + commit_w / 2, commit_y + 72, "valid / pc / ins", size=11.5, weight=600, color=TEXT, align="middle", mono=True)
    doc.txt(commit_x + commit_w / 2, commit_y + 100, "we / rd / data / flags", size=11.2, weight=600, color=TEXT, align="middle", mono=True)
    doc.txt(commit_x + commit_w / 2, commit_y + 128, "commit_second_*", size=11.2, weight=600, color=TEXT, align="middle", mono=True)

    # 右栏连线
    doc.ortho_wire([clk_blk["left"], (1804, clk_blk["left"][1])], kind="ctrl", arrow=True)
    label(1836, clk_blk["left"][1] - 9, "clk25 / reset", color=BLUE, size=11.2, align="end")
    doc.ortho_wire([(1950, mmio_blk["bottom"][1]), (1950, io_blk["top"][1])], kind="data", arrow=True)
    doc.ortho_wire([(1966, io_blk["top"][1]), (1966, mmio_blk["bottom"][1])], kind="data", arrow=True)

    # ==========================================================================
    # 3. 核心五级流水线：IF / ID / EX / MEM / WB
    # ==========================================================================
    pipe_y, pipe_h = 286, 524

    # ---------------- [IF 阶段] ----------------
    pc_mux = doc.mux(76, 480, 34, 92, inputs=[(504, "0"), (546, "1")], lbl_size=11.5)
    label(pc_mux["bottom"][0], pc_mux["bottom"][1] + 15, "PC_MUX", color=TEXT, size=11.5, align="middle", weight=700)
    pc_blk = doc.block(
        140, 464, 58, 124,
        "PC", sub="[31:0]", kind="hw", clk=True, title_size=17, sub_size=11.5,
    )
    doc.ortho_wire([pc_mux["out"], pc_blk["left"]], kind="heavy", arrow=True)

    pc_add = doc.adder(254, 348, 38, 58, label="+")
    label(231, pc_add["in2"][1] + 4, "4", color=INK, size=12, align="end", weight=700)
    doc.ortho_wire([(235, pc_add["in2"][1]), pc_add["in2"]], kind="data", arrow=True)

    btb_blk = doc.block(
        212, 158, 200, 102,
        "分支预测器 BTB", sub="a32_predictor",
        lines=[("16 项 · 2 bit", TEXT, False)],
        kind="ctrl", rx=6, title_size=14, sub_size=11.5, line_size=11.5,
    )

    # 同步指令 ROM（保留具名端口，中性文字避免杂乱红蓝）
    rom_x, rom_y, rom_w, rom_h = 246, 476, 132, 168
    doc.rect(doc.nodes, rom_x, rom_y, rom_w, rom_h, fill=PAPER, stroke=INK, sw=1.8, role="box")
    doc.txt(rom_x + 8, rom_y + 28, "im_addr", size=11.5, weight=600, color=TEXT, mono=True)
    doc.txt(rom_x + 8, rom_y + 68, "im_en", size=11.5, weight=600, color=BLUE, mono=True)
    doc.txt(rom_x + rom_w - 8, rom_y + 92, "im_data[31:0]", size=11.2, weight=600, color=TEXT, align="end", mono=True)
    doc.txt(rom_x + rom_w / 2, rom_y + 125, "同步指令 ROM", size=14, weight=700, color=INK, align="middle")
    doc.txt(rom_x + rom_w / 2, rom_y + 148, "16 KiB", size=11.5, color=MUTED, align="middle", mono=True)
    doc.clk_tick(rom_x + rom_w / 2, rom_y + rom_h, size=6)
    rom_im_addr = (rom_x, rom_y + 24)
    rom_im_en = (rom_x, rom_y + 64)
    rom_im_data = (rom_x + rom_w, rom_y + 88)

    # IF/ID 流水段寄存器（紧凑高度，im_data[31:0] 从其下方送入 ID）
    if_id = doc.pipe_reg(
        394, pipe_y, 52, 238, "IF/ID",
        fields=[
            (340, "id_pc"),
            (422, ("id_", "pred_pc")),
            (486, ("id_", "valid")),
        ],
        hdr_size=12.5, field_size=11.2, header_fill=HDR_DARK,
    )

    # PC 输出走线
    pc_tap_x = 216
    doc.ortho_wire([(pc_blk["right"][0], rom_im_addr[1]), rom_im_addr], kind="heavy", arrow=True)
    doc.dot(pc_tap_x, rom_im_addr[1])
    label(169, pc_blk["y"] - 8, "if_pc", color=TEXT, size=11.5)

    doc.ortho_wire([(pc_tap_x, rom_im_addr[1]), (pc_tap_x, btb_blk["bottom"][1])], kind="data", arrow=True)
    doc.dot(pc_tap_x, pc_add["in1"][1])
    doc.ortho_wire([(pc_tap_x, pc_add["in1"][1]), pc_add["in1"]], kind="data", arrow=True)
    doc.dot(pc_tap_x, if_id["in1"][1])
    doc.ortho_wire([(pc_tap_x, if_id["in1"][1]), if_id["in1"]], kind="data", arrow=True)

    doc.ortho_wire([pc_add["right"], (334, pc_add["right"][1]), (334, btb_blk["bottom"][1])], kind="data", arrow=True)
    label(313, pc_add["right"][1] - 9, "pc+4", color=TEXT, size=11.2)

    # BTB 预测地址 -> PC_MUX[0] 与 IF/ID
    pred_x = 56
    doc.ortho_wire([btb_blk["left"], (pred_x, btb_blk["left"][1]), (pred_x, pc_mux["in1"][1]), pc_mux["in1"]], kind="data", arrow=True)
    label(134, btb_blk["left"][1] - 9, "if_next_pc", color=BLUE, size=11.5)
    doc.dot(pred_x, if_id["in2"][1])
    doc.ortho_wire([(pred_x, if_id["in2"][1]), if_id["in2"]], kind="data", arrow=True)

    # ---------------- [ID 阶段] ----------------
    dec_blk = doc.block(
        516, 158, 232, 102,
        "ID 指令译码", sub="a32_decode · dec_d",
        kind="ctrl", rx=8, title_size=14.5, sub_size=11.5,
    )

    # 通用寄存器堆（加宽至 198 px，标题置顶/底部居中、左右端口宽松排列）
    rf_x, rf_y, rf_w, rf_h = 556, 420, 198, 258
    doc.rect(doc.nodes, rf_x, rf_y, rf_w, rf_h, fill=PAPER, stroke=INK, sw=1.8, role="box")
    doc.txt(rf_x + rf_w / 2, rf_y + 24, "通用寄存器堆", size=14, weight=700, color=INK, align="middle")
    doc.txt(rf_x + rf_w / 2, rf_y + 42, "R0–R14 · 四读双写", size=11.2, color=MUTED, align="middle")
    doc.line(doc.nodes, rf_x + 10, rf_y + 52, rf_x + rf_w - 10, rf_y + 52, stroke=BORDER, sw=0.9, role="divider")

    rf_ra = (rf_x, rf_y + 72)
    rf_rb = (rf_x, rf_y + 100)
    rf_rc = (rf_x, rf_y + 128)
    rf_pc = (rf_x, rf_y + 158)
    rf_wrd = (rf_x, rf_y + 188)
    rf_wwe = (rf_x, rf_y + 210)
    rf_wda = (rf_x, rf_y + 232)
    rf_out_a = (rf_x + rf_w, rf_y + 78)
    rf_out_b = (rf_x + rf_w, rf_y + 132)
    rf_out_c = (rf_x + rf_w, rf_y + 186)

    for pt, name, col in [
        (rf_ra,  "ra [3:0]", TEXT),
        (rf_rb,  "rb [3:0]", TEXT),
        (rf_rc,  "rc / re",  TEXT),
        (rf_pc,  "id_pc",    TEXT),
        (rf_wrd, "wb_rd",    RED),
        (rf_wwe, "wb_write", BLUE),
        (rf_wda, "wb_data",  RED),
    ]:
        doc.txt(pt[0] + 8, pt[1] + 4, name, size=11.5, weight=600, color=col, mono=True)
    for pt, name in [
        (rf_out_a, "id_reg_a"),
        (rf_out_b, "id_reg_b"),
        (rf_out_c, "id_reg_c/e"),
    ]:
        doc.txt(pt[0] - 8, pt[1] + 4, name, size=11.5, weight=600, color=TEXT, align="end", mono=True)
    doc.txt(rf_x + rf_w - 8, rf_y + rf_h - 16, "R15 = PC+8", size=11.2, color=MUTED, align="end", mono=True)
    doc.clk_tick(rf_x + rf_w / 2, rf_y + rf_h, size=6)

    # ID/EX 流水段寄存器
    id_ex = doc.pipe_reg(
        786, pipe_y, 52, pipe_h, "ID/EX",
        fields=[
            (340, "ex_pc"),
            (422, ("ex_", "pred_pc")),
            (rf_out_a[1], ("ex_", "reg_a")),
            (rf_out_b[1], ("ex_", "reg_b")),
            (rf_out_c[1], ("ex_reg", "c / e")),
            (694, ("ex_", "valid")),
            (748, "ex_ins"),
        ],
        hdr_size=12.5, field_size=11.2, header_fill=HDR_DARK,
    )

    # im_data[31:0] 主干在 x=472 上下分叉：上入译码器，下入 ID/EX.ex_ins
    im_split_x = 472
    doc.ortho_wire([rom_im_data, (im_split_x, rom_im_data[1])], kind="heavy", arrow=False)
    doc.dot(im_split_x, rom_im_data[1])
    doc.ortho_wire([(im_split_x, rom_im_data[1]), (im_split_x, dec_blk["left"][1]), dec_blk["left"]], kind="heavy", arrow=True)
    doc.ortho_wire([(im_split_x, rom_im_data[1]), (im_split_x, id_ex["in7"][1]), id_ex["in7"]], kind="data", arrow=True)

    # 译码器四路读地址 -> 寄存器堆
    dec_out_x = 564
    ra_bus_x = 514
    doc.ortho_wire(
        [(dec_out_x, dec_blk["bottom"][1]), (dec_out_x, 384), (ra_bus_x, 384), (ra_bus_x, rf_rc[1]), rf_rc],
        kind="data", arrow=True,
    )
    doc.dot(ra_bus_x, rf_ra[1])
    doc.ortho_wire([(ra_bus_x, rf_ra[1]), rf_ra], kind="data", arrow=True)
    doc.dot(ra_bus_x, rf_rb[1])
    doc.ortho_wire([(ra_bus_x, rf_rb[1]), rf_rb], kind="data", arrow=True)
    label(574, 376, "id_ra / id_rb / id_rc / id_re", color=TEXT, size=11.2, align="start")

    # id_pc -> ID/EX + 寄存器堆
    doc.ortho_wire([if_id["out1"], id_ex["in1"]], kind="data", arrow=True)
    doc.dot(536, if_id["out1"][1])
    doc.ortho_wire([(536, if_id["out1"][1]), (536, rf_pc[1]), rf_pc], kind="data", arrow=True)

    # id_pred_pc -> ID/EX（从寄存器堆上方绕过）
    doc.ortho_wire([if_id["out2"], (458, 422), (458, 404), (768, 404), (768, 422), id_ex["in2"]], kind="data", arrow=True)

    # id_valid -> ID/EX（控制虚线绕过寄存器堆下方）
    doc.ortho_wire([if_id["out3"], (490, 486), (490, 708), (768, 708), (768, id_ex["in6"][1]), id_ex["in6"]], kind="ctrl", arrow=True)

    # 寄存器堆读出 -> ID/EX
    doc.ortho_wire([rf_out_a, id_ex["in3"]], kind="heavy", arrow=True)
    doc.ortho_wire([rf_out_b, id_ex["in4"]], kind="heavy", arrow=True)
    doc.ortho_wire([rf_out_c, id_ex["in5"]], kind="heavy", arrow=True)

    # ---------------- [EX 阶段] ----------------
    # 对齐 ALU 的 in1 (y=474) 与 in2 (y=550) 形成笔直水平数据通路
    alu_blk = doc.alu(1090, 436, 86, 152, title="ALU", sub="地址计算")
    shf_blk = doc.block(
        986, alu_blk["in2"][1] - 29, 84, 58,
        "桶形移位器", sub="a32_shifter", kind="hw", title_size=12.5, sub_size=11.2,
    )

    mux_a = doc.mux(900, alu_blk["in1"][1] - 27, 32, 54, title="MUX_A")
    mux_b = doc.mux(900, alu_blk["in2"][1] - 27, 32, 54, title="MUX_B")
    mux_c = doc.mux(900, 608, 32, 54, title="C/E")

    # ID/EX -> MUX_A / MUX_B / C/E（留足 >= 16 px 水平入线）
    doc.ortho_wire([id_ex["out3"], (852, id_ex["out3"][1]), (852, mux_a["y"] + 14), (mux_a["x"], mux_a["y"] + 14)], kind="data", arrow=True)
    doc.ortho_wire([id_ex["out4"], (852, id_ex["out4"][1]), (852, mux_b["y"] + 14), (mux_b["x"], mux_b["y"] + 14)], kind="data", arrow=True)
    doc.ortho_wire([id_ex["out5"], (852, id_ex["out5"][1]), (852, mux_c["y"] + 14), (mux_c["x"], mux_c["y"] + 14)], kind="data", arrow=True)

    # 条件判断与分支解析单元 + NZCV 标志块
    br_blk = doc.block(
        1040, 294, 194, 94,
        "条件与分支",
        lines=[("ex_predicted_next_pc", BLUE, True), ("≠ ex_actual_next_pc", BLUE, True)],
        kind="hw", title_size=13.5, line_size=11.2,
    )
    nzcv_blk = doc.block(1102, 404, 62, 22, "NZCV", kind="ctrl", rx=3, title_size=11.5)
    doc.ortho_wire([nzcv_blk["top"], (nzcv_blk["top"][0], br_blk["bottom"][1])], kind="ctrl", arrow=True)
    doc.ortho_wire([(alu_blk["top"][0], alu_blk["top"][1]), nzcv_blk["bottom"]], kind="ctrl", arrow=True)

    # 迭代乘除器
    md_blk = doc.block(
        1028, 676, 154, 94,
        "迭代乘除器", sub="a32_muldiv",
        lines=[("start / busy / done", BLUE, True)],
        kind="hw", clk=True, title_size=13.5, sub_size=11.2, line_size=11.2,
    )

    # EX 结果选择 MUX
    ex_mux = doc.mux(1206, 490, 28, 80)

    # EX 内部数据走线
    doc.ortho_wire([mux_a["out"], alu_blk["in1"]], kind="heavy", arrow=True)
    label(1012, mux_a["out"][1] - 9, "ex_operand_a", color=TEXT, size=11.2)
    doc.dot(956, mux_a["out"][1])
    doc.ortho_wire([(956, mux_a["out"][1]), (956, 700), (md_blk["x"], 700)], kind="data", arrow=True)

    doc.ortho_wire([mux_b["out"], shf_blk["left"]], kind="heavy", arrow=True)
    doc.dot(944, mux_b["out"][1])
    doc.ortho_wire([(944, mux_b["out"][1]), (944, 722), (md_blk["x"], 722)], kind="data", arrow=True)
    doc.ortho_wire([shf_blk["right"], alu_blk["in2"]], kind="heavy", arrow=True)

    # ex_ins -> 桶形移位器（移位量与译码字段 dec_x）
    doc.ortho_wire([id_ex["out7"], (968, id_ex["out7"][1]), (968, shf_blk["y"] + 46), (shf_blk["x"], shf_blk["y"] + 46)], kind="data", arrow=True)
    label(926, id_ex["out7"][1] + 18, "ex_ins · dec_x", color=MUTED, size=11.2, align="start")

    # C/E -> 乘除器 + 同步 RAM 写数据总线
    wdata_bus_x = 1244
    doc.ortho_wire([mux_c["out"], (wdata_bus_x, mux_c["out"][1])], kind="heavy", arrow=False)
    doc.dot(998, mux_c["out"][1])
    doc.ortho_wire([(998, mux_c["out"][1]), (998, 744), (md_blk["x"], 744)], kind="data", arrow=True)
    label(1118, mux_c["out"][1] - 9, "ex_operand_c", color=TEXT, size=11.2)

    # EX 当前 PC 与预测地址 -> 分支判定
    doc.ortho_wire([id_ex["out1"], (br_blk["x"], id_ex["out1"][1])], kind="data", arrow=True)
    doc.ortho_wire([id_ex["out2"], (1016, id_ex["out2"][1]), (1016, 368), (br_blk["x"], 368)], kind="data", arrow=True)

    # ALU / 乘除器 -> EX_MUX -> EX/MEM
    doc.ortho_wire([alu_blk["right"], (ex_mux["x"], alu_blk["right"][1])], kind="heavy", arrow=True)
    doc.ortho_wire([md_blk["right"], (1190, md_blk["right"][1]), (1190, 550), (ex_mux["x"], 550)], kind="heavy", arrow=True)

    # 顶部 3 条分支反馈轨道（重定向用 fwd 红色点划线，控制与 BTB 训练用 ctrl 蓝色虚线）
    doc.ortho_wire([(1172, br_blk["top"][1]), (1172, 92), (42, 92), (42, pc_mux["in2"][1]), pc_mux["in2"]], kind="fwd", arrow=True)
    label(680, 84, "ex_actual_next_pc[31:0]", color=RED, size=11.5)

    doc.ortho_wire([(1130, br_blk["top"][1]), (1130, 114), (pc_mux["top"][0], 114), pc_mux["top"]], kind="ctrl", arrow=True)
    label(408, 106, "ex_redirect", color=BLUE, size=11.2)

    doc.ortho_wire([(1088, br_blk["top"][1]), (1088, 136), (368, 136), (368, btb_blk["top"][1])], kind="ctrl", arrow=True)
    label(738, 128, "BTB 更新: ex_pc / ex_branch_target / taken", color=BLUE, size=11.2, mono=False)

    # ---------------- [流水段寄存器 3：EX/MEM] ----------------
    ex_mem = doc.pipe_reg(
        1272, pipe_y, 52, pipe_h, "EX/MEM",
        fields=[
            (374, ("mem_", "address")),
            (ex_mux["out"][1], ("mem_ex_", "result")),
            (656, "mem_rd"),
            (712, ("mem_", "read")),
            (758, ("mem_", "valid")),
        ],
        hdr_size=12.5, field_size=11.2, header_fill=HDR_DARK,
    )

    doc.ortho_wire([ex_mux["out"], ex_mem["in2"]], kind="heavy", arrow=True)
    dm_addr_tap_x = 1254
    doc.dot(dm_addr_tap_x, ex_mux["out"][1])

    # ---------------- [MEM 阶段] ----------------
    ram_x, ram_y, ram_w, ram_h = 1364, 404, 128, 188
    doc.rect(doc.nodes, ram_x, ram_y, ram_w, ram_h, fill=PAPER, stroke=INK, sw=1.8, role="box")
    doc.txt(ram_x + 8, ram_y + 34, "dm_addr", size=11.5, weight=600, color=TEXT, mono=True)
    doc.txt(ram_x + 8, ram_y + 66, "dm_wdata", size=11.5, weight=600, color=TEXT, mono=True)
    doc.txt(ram_x + 8, ram_y + 114, "dm_wstrb / we", size=11.2, weight=600, color=BLUE, mono=True)
    doc.txt(ram_x + ram_w - 8, ram_y + 92, "dm_rdata", size=11.5, weight=600, color=TEXT, align="end", mono=True)
    doc.txt(ram_x + ram_w / 2, ram_y + 146, "同步数据 RAM", size=13.5, weight=700, color=INK, align="middle")
    doc.txt(ram_x + ram_w / 2, ram_y + 168, "16 KiB", size=11.5, color=MUTED, align="middle", mono=True)
    doc.clk_tick(ram_x + ram_w / 2, ram_y + ram_h, size=6)
    ram_addr = (ram_x, ram_y + 30)
    ram_wdata = (ram_x, ram_y + 62)
    ram_rdata = (ram_x + ram_w, ram_y + 88)

    # EX 末发起同步访存请求（绕过 EX/MEM 顶部进入同步 RAM，同时锁存 mem_address）
    doc.ortho_wire([(dm_addr_tap_x, ex_mux["out"][1]), (dm_addr_tap_x, 268), (1340, 268), (1340, ram_addr[1]), ram_addr], kind="heavy", arrow=True)
    doc.dot(dm_addr_tap_x, ex_mem["in1"][1])
    doc.ortho_wire([(dm_addr_tap_x, ex_mem["in1"][1]), ex_mem["in1"]], kind="data", arrow=True)
    label(1296, 246, "EX 发起访存", color=INK, size=11.5, weight=700, mono=False)

    doc.ortho_wire([(wdata_bus_x, mux_c["out"][1]), (wdata_bus_x, 256), (1348, 256), (1348, ram_wdata[1]), ram_wdata], kind="data", arrow=True)

    # 数据 RAM <-> MMIO 外设总线（跨过 MEM/WB 上方）
    doc.ortho_wire([(1414, ram_y), (1414, 256), (1824, 256), (1824, 444), (mmio_blk["x"], 444)], kind="data", arrow=True)
    doc.ortho_wire([(mmio_blk["x"], 498), (1814, 498), (1814, 270), (1440, 270), (1440, ram_y)], kind="ctrl", arrow=True)
    label(1624, 246, "MMIO 请求 / 就绪", color=TEXT, size=11.5, mono=False)

    # 字节/半字对齐扩展器
    align_blk = doc.block(
        1514, ram_rdata[1] - 28, 82, 56,
        "字节/半字", sub="对齐扩展", kind="hw", title_size=12, sub_size=11.5,
    )
    doc.ortho_wire([ram_rdata, align_blk["left"]], kind="heavy", arrow=True)
    doc.ortho_wire([ex_mem["out1"], (align_blk["top"][0], ex_mem["out1"][1]), align_blk["top"]], kind="data", arrow=True)

    # MEM 写回选择 MUX
    mem_mux = doc.mux(1622, 474, 28, 84, inputs=[(492, "1"), (540, "0")], lbl_size=11.5)
    doc.ortho_wire([align_blk["right"], mem_mux["in1"]], kind="heavy", arrow=True)

    # mem_ex_result 旁路 RAM -> MEM_MUX[0]
    doc.ortho_wire([ex_mem["out2"], (1332, ex_mem["out2"][1]), (1332, 624), (1606, 624), (1606, mem_mux["in2"][1]), mem_mux["in2"]], kind="heavy", arrow=True)
    label(1468, 615, "mem_ex_result", color=TEXT, size=11.5)

    # mem_read 控制 MEM_MUX
    doc.ortho_wire([ex_mem["out4"], (mem_mux["bottom"][0], ex_mem["out4"][1]), mem_mux["bottom"]], kind="ctrl", arrow=True)
    label(1558, ex_mem["out4"][1] - 9, "mem_read", color=BLUE, size=11.5)

    # ---------------- [流水段寄存器 4：MEM/WB] ----------------
    mem_wb = doc.pipe_reg(
        1678, pipe_y, 52, pipe_h, "MEM/WB",
        fields=[
            (mem_mux["out"][1], ("wb_", "data")),
            (656, "wb_rd"),
            (696, ("wb_reg_", "write")),
            (758, ("wb_", "valid")),
        ],
        hdr_size=12.5, field_size=11.2, header_fill=HDR_DARK,
    )

    doc.ortho_wire([mem_mux["out"], mem_wb["in1"]], kind="heavy", arrow=True)
    mem_fwd_x = 1664
    doc.dot(mem_fwd_x, mem_mux["out"][1])

    # 目标寄存器号与有效位送至 MEM/WB
    doc.ortho_wire([ex_mem["out3"], mem_wb["in2"]], kind="data", arrow=True)
    label(1534, ex_mem["out3"][1] - 9, "mem_rd / mem_second_rd", color=TEXT, size=11.2)
    doc.ortho_wire([ex_mem["out5"], mem_wb["in4"]], kind="data", arrow=True)
    label(1534, ex_mem["out5"][1] - 9, "mem_valid", color=MUTED, size=11.2)

    # ---------------- [WB 阶段] ----------------
    wb_data_x = 1744
    doc.ortho_wire([mem_wb["out1"], (wb_data_x, mem_wb["out1"][1])], kind="heavy", arrow=False)
    doc.ortho_wire([(mem_wb["right"][0], 390), (1834, 390), (1834, 938), (commit_x, 938)], kind="data", arrow=True)
    label(1782, 381, "commit_*", color=TEXT, size=11.2)

    # WB 写使能与门（wb_reg_write && wb_valid）
    wb_and = doc.and_gate(1778, 708, w=34, h=34, kind="ctrl")
    doc.ortho_wire([mem_wb["out3"], (1762, mem_wb["out3"][1]), (1762, wb_and["in1"][1]), wb_and["in1"]], kind="ctrl", arrow=True)
    doc.ortho_wire([mem_wb["out4"], (1762, mem_wb["out4"][1]), (1762, wb_and["in2"][1]), wb_and["in2"]], kind="ctrl", arrow=True)

    # ==========================================================================
    # 4. 前递、写回反馈总线（fwd 红点划线）与冒险控制（ctrl 蓝虚线）
    # ==========================================================================
    haz_blk = doc.block(
        860, 960, 650, 64,
        "前递与冒险控制   ·   a32_hazard / a32_core",
        kind="ctrl", rx=8, title_size=14.5,
    )

    # 轨道 1：MEM 级优先前递（fwd 红色点划线）
    t1_y = 842
    mem_mux_x = 868
    doc.ortho_wire([(mem_fwd_x, mem_mux["out"][1]), (mem_fwd_x, t1_y), (mem_mux_x, t1_y), (mem_mux_x, mux_a["y"] + 27), (mux_a["x"], mux_a["y"] + 27)], kind="fwd", arrow=True)
    doc.dot(mem_mux_x, mux_b["y"] + 27, kind="fwd")
    doc.ortho_wire([(mem_mux_x, mux_b["y"] + 27), (mux_b["x"], mux_b["y"] + 27)], kind="fwd", arrow=True)
    doc.dot(mem_mux_x, mux_c["y"] + 27, kind="fwd")
    doc.ortho_wire([(mem_mux_x, mux_c["y"] + 27), (mux_c["x"], mux_c["y"] + 27)], kind="fwd", arrow=True)
    label(1283, t1_y - 9, "mem_forward_data / mem_second_data", color=RED, size=11.5)

    # 轨道 2：WB 级写回与次优前递（fwd 红色点划线）
    t2_y = 874
    wb_mux_x = 884
    doc.ortho_wire([(wb_data_x, mem_wb["out1"][1]), (wb_data_x, t2_y), (506, t2_y), (506, rf_wda[1]), rf_wda], kind="fwd", arrow=True)
    doc.dot(wb_mux_x, t2_y, kind="fwd")
    doc.ortho_wire([(wb_mux_x, t2_y), (wb_mux_x, mux_a["y"] + 40), (mux_a["x"], mux_a["y"] + 40)], kind="fwd", arrow=True)
    doc.dot(wb_mux_x, mux_b["y"] + 40, kind="fwd")
    doc.ortho_wire([(wb_mux_x, mux_b["y"] + 40), (mux_b["x"], mux_b["y"] + 40)], kind="fwd", arrow=True)
    doc.dot(wb_mux_x, mux_c["y"] + 40, kind="fwd")
    doc.ortho_wire([(wb_mux_x, mux_c["y"] + 40), (mux_c["x"], mux_c["y"] + 40)], kind="fwd", arrow=True)
    label(1283, t2_y - 9, "wb_write_data / wb_second_data", color=RED, size=11.5)

    # 轨道 3：写回目标寄存器号（fwd 红色点划线）
    t3_y = 906
    wb_rd_x = 1752
    doc.ortho_wire([mem_wb["out2"], (wb_rd_x, mem_wb["out2"][1]), (wb_rd_x, t3_y), (522, t3_y), (522, rf_wrd[1]), rf_wrd], kind="fwd", arrow=True)
    label(1283, t3_y - 9, "wb_rd / wb_second_rd", color=RED, size=11.5)

    # 轨道 4：写回使能（ctrl 蓝色虚线）
    t4_y = 934
    doc.ortho_wire([wb_and["right"], (1822, wb_and["right"][1]), (1822, t4_y), (540, t4_y), (540, rf_wwe[1]), rf_wwe], kind="ctrl", arrow=True)
    label(1283, t4_y - 8, "wb_valid && wb_reg_write", color=BLUE, size=11.2)

    # MEM / WB 目标号送入冒险控制
    doc.dot(1456, t3_y, kind="fwd")
    doc.ortho_wire([(1456, t3_y), (1456, haz_blk["top"][1])], kind="ctrl", arrow=True)
    doc.dot(1424, ex_mem["out3"][1])
    doc.ortho_wire([(1424, ex_mem["out3"][1]), (1424, haz_blk["top"][1])], kind="ctrl", arrow=True)

    # 冒险控制输出：前递选择、乘除阻塞、前端冲刷/停顿
    doc.ortho_wire([(mux_c["bottom"][0], haz_blk["top"][1]), mux_c["bottom"]], kind="ctrl", arrow=True)
    label(mux_c["bottom"][0] + 8, 952, "前递选择", color=BLUE, size=11.2, align="start", mono=False)

    doc.ortho_wire([(1142, md_blk["bottom"][1]), (1142, haz_blk["top"][1])], kind="ctrl", arrow=True)
    label(1150, 816, "ex_muldiv_stall", color=BLUE, size=11.2, align="start")

    stall_y = 990
    doc.ortho_wire([(haz_blk["x"], stall_y), (154, stall_y), (154, pc_blk["bottom"][1])], kind="ctrl", arrow=True)
    doc.dot(800, stall_y, kind="ctrl")
    doc.ortho_wire([(800, stall_y), (800, id_ex["bottom"][1])], kind="ctrl", arrow=True)
    doc.dot(408, stall_y, kind="ctrl")
    doc.ortho_wire([(408, stall_y), (408, if_id["bottom"][1])], kind="ctrl", arrow=True)
    doc.dot(228, stall_y, kind="ctrl")
    doc.ortho_wire([(228, stall_y), (228, rom_im_en[1]), rom_im_en], kind="ctrl", arrow=True)
    label(604, stall_y - 9, "data_hazard_stall · ex_stall · flush_frontend", color=BLUE, size=11.5)

    # ==========================================================================
    # 5. 底部经典五级流水阶段标尺
    # ==========================================================================
    ruler_y, ruler_h = panel_bot + 12, 28
    stages = [
        (36,   352, "IF  取指", True),
        (452,  328, "ID  译码", False),
        (844,  418, "EX  执行", False),
        (1326, 346, "MEM 访存", False),
        (1736, 108, "WB 写回",  False),
    ]
    for sx, sw, sname, is_first in stages:
        doc.chevron(sx, ruler_y, sw, ruler_h, sname, first=is_first, fill=SURFACE_ALT, stroke=INK, sw=1.3, title_size=12.5)

    return doc.save(out_svg)


if __name__ == "__main__":
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("demo_cpu_datapath.svg")
    build_demo_cpu_datapath(out)
    print(f"[OK] Wrote {out}")
