# -*- coding: utf-8 -*-
"""Example 4 (color + thesis — Hierarchical Storage Layout): 虚拟磁盘物理布局与 Inode 存储结构.

Demonstrates:
  - Four-level part-and-whole expansion: disk regions -> Inode block #4 -> 128 B dinode -> i_addr[0..12]
  - Thesis typography (`font_profile="thesis"`, Times New Roman + SimSun/Songti + monospace offsets)
  - Proportional byte layout with sub-field ticks, break marks, staggered callouts and `array_strip` + `span_bracket`
  - Single classic-blue focus accent (`BLUE` / `BLUE_TINT`) carrying the reader down every expansion level
"""

from pathlib import Path
import sys

SCRIPTS_DIR = Path(__file__).resolve().parent.parent / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

from svg_kit import (
    SvgDoc,
    BLUE,
    BLUE_SOFT,
    BLUE_TINT,
    INK,
    MUTED,
    PAPER,
    SUBTLE,
    SURFACE_ALT,
    TEXT,
)


def build_demo_disk_inode(out_svg):
    doc = SvgDoc(
        width=780,
        height=634,
        title="虚拟磁盘物理布局与 Inode 存储结构",
        desc="四级逐层展开 16 MiB 虚拟磁盘 6 分区、Inode 表块 #4 的 8 个槽位、Inode #12 的 128 B 字节布局及 i_addr[0..12]。",
        print_mm=150,
        mode="color",
        font_profile="thesis",
    )

    f_title = 17.5
    f_body = 16.0
    f_small = 14.5

    def guide(pts):
        d = "M " + " L ".join(f"{x:.1f} {y:.1f}" for x, y in pts)
        doc.path(doc.bg, d, stroke=BLUE, sw=1.2, dash="5 4", role="guide")

    # ==================== 第 1 层：虚拟磁盘 6 大物理分区 ====================
    parts = [
        (86,  "引导块",     "#0",          SURFACE_ALT, TEXT),
        (86,  "超级块",     "#1",          SURFACE_ALT, TEXT),
        (110, "Inode 位图", "#2",          SURFACE_ALT, TEXT),
        (140, "Inode 表",   None,          BLUE_SOFT,   BLUE),
        (126, "WAL 日志",   "#259–#322",   SURFACE_ALT, TEXT),
        (196, "数据块区",   "#323–#16383", SURFACE_ALT, TEXT),
    ]
    px = 18
    py, ph = 18, 60
    for pw, name, rng, bg, fg in parts:
        # 在表内定位块 #4，展开线只连接这个块的左右边界。
        title_h = ph if rng else ph / 2
        doc.rect(doc.nodes, px, py, pw, title_h, fill=bg, stroke=INK, sw=1.4, role="box")
        doc.txt(px + pw / 2, py + (24 if rng else 21), name, size=f_body, weight=700, color=fg, align="middle")
        if rng:
            doc.txt(px + pw / 2, py + 46, rng, size=f_small, color=MUTED, align="middle", mono=True)
        else:
            bx = px
            for width, number in [(32, "#3"), (34, "#4"), (26, "…"), (48, "#258")]:
                selected = number == "#4"
                if selected:
                    block_left, block_right = bx, bx + width
                doc.rect(doc.nodes, bx, py + title_h, width, ph - title_h,
                         fill=BLUE_TINT if selected else PAPER, stroke=INK, sw=1.4, role="box")
                doc.txt(bx + width / 2, py + 50, number, size=f_small, align="middle",
                        color=BLUE if selected else MUTED, weight=700 if selected else 400, mono=True)
                bx += width
        px += pw
    # 数据块区跨度最大，在上下边框以截断符示意非等比例压缩
    doc.break_mark(730, py, py + ph)

    # ==================== 第 2 层：Inode 表 块 #4（8 个 128 B 槽） ====================
    s_y, s_h = 146, 56
    s_x0, s_w = 26, 91  # 8 * 91 = 728 -> 26..754
    guide([(block_left, py + ph), (s_x0, s_y)])
    guide([(block_right, py + ph), (s_x0 + 8 * s_w, s_y)])
    doc.txt(390, 122, "块 #4（1024 B = 8 × 128 B）", size=f_title, weight=700, color=BLUE, align="middle")

    slot3_x1, slot3_x2 = 0, 0
    for i in range(8):
        sx = s_x0 + i * s_w
        is_hi = i == 3
        if is_hi:
            slot3_x1, slot3_x2 = sx, sx + s_w
        doc.rect(
            doc.nodes,
            sx,
            s_y,
            s_w,
            s_h,
            fill=BLUE_TINT if is_hi else PAPER,
            stroke=INK,
            sw=1.3,
            role="box",
        )
        doc.txt(
            sx + s_w / 2,
            s_y + 21,
            f"槽 {i}",
            size=f_small,
            weight=700 if is_hi else 400,
            color=BLUE if is_hi else MUTED,
            align="middle",
        )
        doc.txt(
            sx + s_w / 2,
            s_y + 43,
            f"#{i + 9}",
            size=f_body,
            weight=700,
            color=BLUE if is_hi else INK,
            align="middle",
            mono=True,
        )

    # ==================== 第 3 层：ufs_dinode_t（128 B 按字节比例展开） ====================
    b_x0, b_y, b_h = 70, 308, 54  # 128 * 5 = 640 -> 70..710
    # 投影虚线从左右外侧绕开 0 / 128 字节刻度
    guide([(slot3_x1, s_y + s_h), (b_x0 - 20, b_y - 26), (b_x0 - 20, b_y), (b_x0, b_y)])
    guide([(slot3_x2, s_y + s_h), (b_x0 + 660, b_y - 26), (b_x0 + 660, b_y), (b_x0 + 640, b_y)])
    doc.txt(390, 244, "ufs_dinode_t · Inode #12", size=f_title, weight=700, color=BLUE, align="middle")
    doc.txt(390, 267, "块内偏移 384 B · 结点大小 128 B", size=f_body, color=MUTED, align="middle")

    fields = [
        (0,   8,   "",                        SURFACE_ALT, TEXT),
        (8,   16,  "",                        SURFACE_ALT, TEXT),
        (16,  24,  "",                        SURFACE_ALT, TEXT),
        (24,  48,  "a/m/c 时间戳",             SURFACE_ALT, TEXT),
        (48,  100, "i_addr[0..12] (13 × 4 B)", BLUE_TINT,   BLUE),
        (100, 104, "",                        SURFACE_ALT, TEXT),
        (104, 128, "保留区 (24 B)",            SURFACE_ALT, MUTED),
    ]
    for a, b, lbl, bg, fg in fields:
        fx = b_x0 + a * 5
        fw = (b - a) * 5
        doc.rect(doc.nodes, fx, b_y, fw, b_h, fill=bg, stroke=INK, sw=1.4, role="box")
        if lbl:
            doc.txt(
                fx + fw / 2,
                b_y + b_h / 2 + f_body * 0.35,
                lbl,
                size=f_body,
                weight=700 if a == 48 else 600,
                color=fg,
                align="middle",
            )

    # 字段内部子刻度：mode/nlink/uid/gid (各 2 B)、i_blocks/i_flags (各 4 B) 与 3 组 8 B 时间戳
    for sub_b in (2, 4, 6, 20):
        lx = b_x0 + sub_b * 5
        doc.line(doc.nodes, lx, b_y, lx, b_y + b_h, stroke=SUBTLE, sw=0.95, role="divider")
    for sub_b in (32, 40):
        lx = b_x0 + sub_b * 5
        doc.line(doc.nodes, lx, b_y, lx, b_y + 10, stroke=SUBTLE, sw=0.95, role="divider")
        doc.line(doc.nodes, lx, b_y + b_h - 10, lx, b_y + b_h, stroke=SUBTLE, sw=0.95, role="divider")

    # 字节偏移刻度
    for tick in (0, 8, 16, 24, 48, 100, 104, 128):
        tx = b_x0 + tick * 5
        dx = {100: -10, 104: 10}.get(tick, 0)
        if dx:
            doc.line(doc.nodes, tx, b_y, tx + dx, b_y - 8, stroke=MUTED, sw=1, role="leader")
        doc.txt(
            tx + dx,
            b_y - (12 if dx else 9),
            str(tick),
            size=f_small,
            weight=700,
            color=INK,
            align="middle",
            mono=True,
        )

    # 窄字段阶梯引出标注
    callouts = [
        (b_x0 + 20,  454, "mode, nlink, uid, gid (各 2 B)"),
        (b_x0 + 60,  425, "i_size (8 B)"),
        (b_x0 + 100, 396, "i_blocks, i_flags (8 B)"),
        (b_x0 + 510, 396, "i_generation (4 B)"),
    ]
    for cx, cy, lbl in callouts:
        doc.path(doc.wires, f"M{cx:.1f} {b_y + b_h:.1f} V{cy:.1f} H{cx + 16:.1f}", stroke=INK, sw=1.15, role="leader")
        doc.txt(cx + 21, cy + f_small * 0.35, lbl, size=f_small, color=TEXT, align="start")

    # ==================== 第 4 层：i_addr[0..12] 10+1+1+1 混合索引数组 ====================
    a_x0, a_y, a_w, a_h = 26, 514, 56, 42  # 13 * 56 = 728 -> 26..754
    turn_y = 484
    ia_x1 = b_x0 + 48 * 5
    ia_x2 = b_x0 + 100 * 5
    a_x1 = a_x0 + 13 * a_w
    # 正交展开线从引出标注之间的空白通道穿过，避免斜线穿插文字
    guide([(ia_x1, b_y + b_h), (ia_x1, 376), (402, 376), (402, turn_y), (a_x0, turn_y), (a_x0, a_y)])
    guide([(ia_x2, b_y + b_h), (ia_x2, turn_y), (a_x1, turn_y), (a_x1, a_y)])

    hi_map = {
        **{i: (PAPER, INK, INK, True) for i in range(10)},
        **{i: (BLUE_TINT, INK, BLUE, True) for i in (10, 11, 12)},
    }
    centers = doc.array_strip(
        a_x0,
        a_y,
        a_w,
        a_h,
        [f"[{i}]" for i in range(13)],
        highlight=hi_map,
        val_size=f_body,
    )

    doc.span_bracket(
        a_x0,
        a_x0 + 10 * a_w,
        a_y + a_h + 12,
        "直接物理块地址（10 项）",
        above=False,
        color=INK,
        size=f_body,
    )
    for idx, tag in [(10, "一次"), (11, "二次"), (12, "三次")]:
        cx = centers[idx]
        doc.line(doc.wires, cx, a_y + a_h, cx, a_y + a_h + 14, stroke=BLUE, sw=1.2, role="leader")
        doc.txt(cx, a_y + a_h + 34, tag, size=f_body, weight=700, color=BLUE, align="middle")
        doc.txt(cx, a_y + a_h + 56, "间接", size=f_body, weight=700, color=BLUE, align="middle")

    return doc.save(out_svg)


if __name__ == "__main__":
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("demo_disk_inode_layout.svg")
    build_demo_disk_inode(out)
    print(f"[OK] Wrote {out}")
