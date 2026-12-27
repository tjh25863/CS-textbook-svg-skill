"""Run with python -m unittest discover -s tests. Set SVG_BROWSER_TESTS=1 for DOM review."""

import math
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import xml.etree.ElementTree as ET

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))

from audit_svg import audit_svg
from svg_kit import SvgDoc, BLUE, BLUE_SOFT, BLUE_TINT, HDR_BG, HDR_DARK, INK, MUTED, PAPER, _retract_path, distribute, label_position, route_ortho
from svg_path import commands, parse_path_subpaths


class PathTests(unittest.TestCase):
    def test_relative_and_smooth(self):
        result = commands("m1e1,-2 5 2 h5 v5 q5 5 10 0 t10 0 c5 5 10 5 15 0 s10-5 15 0")
        self.assertEqual(result[1], ("L", [(15,0)]))
        self.assertEqual(result[5], ("Q", [(35,0),(40,5)]))
        self.assertEqual(result[-1], ("C", [(60,0),(65,0),(70,5)]))

    def test_arc_sweep_and_retraction(self):
        for flag, sign in [(1,-1),(0,1)]:
            d = f"m0 0 a10 10 0 0{flag}20 0"
            segs = parse_path_subpaths(d)[0]
            self.assertTrue(any(abs(y-sign*10) < .01 for _,_,_,y in segs))
            cut, start, end, first, last = _retract_path(d, 4, 6)
            segs = parse_path_subpaths(cut)[0]
            self.assertAlmostEqual(math.dist(start,segs[0][:2]), 4, delta=.01)
            self.assertAlmostEqual(math.dist(end,segs[-1][2:]), 6, delta=.01)
            self.assertEqual(first[:2], (0,0))
            self.assertEqual(last[:2], (20,0))

    def test_short_curve_and_loop(self):
        for d in ("M0 0 C3 0 6 0 9 0", "M0 0 Q4.5 0 9 0"):
            cut = _retract_path(d, pull_end=6)[0]
            self.assertEqual(commands(cut)[-1][1][-1], (3,0))
        cut = _retract_path("M0 0 C100 0 -100 0 0 0", pull_end=6)[0]
        self.assertEqual(commands(cut)[-1][1][-1], (-6,0))

    def test_invalid_commands(self):
        for d in ("M0 0 X5 0", "M0 0 a1 1 0 4 1 2 0", "M0 0 S10 0", "M0 0Z7"):
            with self.subTest(d=d), self.assertRaises(ValueError):
                commands(d)

    def test_subpaths(self):
        paths = parse_path_subpaths("M10 10 h10 v5 z m5 5 l30 0")
        self.assertEqual(paths[0][-1], (20,15,10,10))
        self.assertEqual(paths[1], [(15,15,45,15)])


class ComponentTests(unittest.TestCase):
    def test_stage_typography_with_status(self):
        for profile in ("sans", "thesis"):
            doc = SvgDoc(640, 200, font_profile=profile)
            for row, draw in enumerate((doc.stage_box, doc.split_cell)):
                for i, label in enumerate(("ID", "ID 停", "IF", "IF 停", "MEM", "MEM 等待", "暂停")):
                    draw(45 + i*90, 30 + row*60, label, w=84)
                draw(45 + row*90, 150, "ID 停", w=84, label_size=14, mono=False)
            labels = ET.fromstring(doc.to_svg()).findall("{*}text")
            for t in labels:
                with self.subTest(profile=profile, label=t.text, x=t.get("x"), y=t.get("y")):
                    override = float(t.get("y")) > 120
                    self.assertEqual(float(t.get("font-size")), 14 if override else 12.5)
                    self.assertEqual(t.get("class") == "mono", not override and t.text != "暂停")

    def test_inset_outline_and_reserved_ports(self):
        doc = SvgDoc()
        for key in ("x", "y", "w", "h", "top", "bottom", "left", "right"):
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, "Reserved anchor"):
                doc.block(10, 20, 100, 60, "B", ports={key: ("right", .25)})
        self.assertFalse(doc.nodes or doc.texts)
        block = doc.block(10, 20, 100, 60, "B", ports={"out": ("right", .25)},
                          outline=[(.1, .1), (.7, .1), (.7, .9), (.1, .9)])
        self.assertEqual(tuple(block[k] for k in ("x", "y", "w", "h")), (20, 26, 60, 48))
        self.assertEqual(block["out"], (80, 38))
        self.assertEqual(block["top"], (50, 26))
        self.assertEqual(float(ET.fromstring(doc.to_svg()).find("{*}text").get("x")), 50)

    def test_thesis_weight_selection(self):
        doc = SvgDoc(font_profile="thesis")
        for i, weight in enumerate(("bold", "normal", "600", 700, 400)):
            doc.txt(10, 25 + 25*i, str(weight), weight=weight)
        doc.rich_txt(10, 160, [("重点", BLUE, True)], mono=False)
        doc.seq_msg(50, 300, 210, "ACK", weight="bold")
        root = ET.fromstring(doc.to_svg())
        labels = {el.text: el.get("class") for el in root.findall("{*}text")}
        for label in ("bold", "600", "700", "ACK"):
            self.assertEqual(labels[label], "hdr")
        for label in ("normal", "400"):
            self.assertIsNone(labels[label])
        self.assertEqual(root.find(".//{*}tspan").get("class"), "hdr")

    def test_anchors(self):
        doc = SvgDoc()
        self.assertEqual(doc.alu(100,30,100,80)["left"], (122,70))
        block = doc.block(10,20,100,80,"A", outline=[(0,0),(1,.25),(1,.75),(0,1)],
                          ports={"bus": ("top",.25)})
        self.assertEqual(block["bus"], (35,25))
        self.assertEqual(block["top"], (60,30))
        mux = doc.mux(10,10,80,60,[(30,"a"),(70,"b")],orient="down")
        self.assertEqual(mux["in2"], (70,10))
        self.assertEqual(mux["out"], (50,70))
        self.assertEqual(doc.and_gate(10,20)["right"], (48,38))
        self.assertEqual(doc.graph_node(80,50,20,"q")["bottom"], (80,70))
        self.assertEqual(doc.pipe_reg(40,20,40,90,"R",[(60,"x")])["out1"], (80,60))
        # Unified bbox + anchor keys across structural components
        auto_blk = doc.block(10, 20, None, None, "Auto")
        self.assertTrue({"x", "y", "w", "h", "left", "right", "top", "bottom"} <= auto_blk.keys())
        self.assertAlmostEqual(auto_blk["right"][0] - auto_blk["left"][0], auto_blk["w"])
        tbl = doc.table_block(10, 40, [(60, "Key")], [["Val"]], header_fill=HDR_BG)
        self.assertTrue({"x", "y", "w", "h", "left", "right", "top", "bottom"} <= tbl.keys())
        mat = doc.matrix(10, 120, 24, ["A"], ["B"], [["0"]])
        self.assertTrue({"x", "y", "w", "h", "left", "right", "top", "bottom"} <= mat.keys())

    def test_v2_aesthetics_and_defaults(self):
        # Neutral defaults on diamond/cmp_circle/and_gate/mux + auto-contrast table headers + thesis .hdr class
        doc = SvgDoc(font_profile="thesis")
        doc.table_block(10, 20, [(80, "键")], [["值"]], header_fill=HDR_DARK, highlight_rows={0: (BLUE_TINT, BLUE)})
        doc.table_block(110, 20, [(80, "浅头")], [["数据"]], header_fill=HDR_BG)
        doc.diamond(250, 50, 70, 40, "判断")
        doc.cmp_circle(330, 50, r=16)
        doc.and_gate(360, 34)
        doc.mux(420, 24, 34, 52, inputs=[(38, "0"), (62, "1")])
        root = ET.fromstring(doc.to_svg())
        labels = {e.text: e for e in root.findall("{*}text")}
        self.assertEqual(labels["键"].get("fill"), PAPER)
        self.assertEqual(labels["浅头"].get("fill"), INK)
        self.assertEqual(labels["判断"].get("fill"), INK)
        self.assertEqual(labels["=="].get("fill"), INK)
        self.assertEqual(labels["&"].get("fill"), INK)
        self.assertEqual(labels["0"].get("fill"), MUTED)
        self.assertEqual(labels["判断"].get("class"), "hdr")
        self.assertNotEqual(labels["值"].get("class"), "mono")

    def test_layout(self):
        self.assertEqual(distribute(10,110,[20,10,30]), [10,50,80])
        self.assertEqual(distribute(0,100,[20]), [40])
        self.assertEqual(route_ortho((0,0),(80,0)), [(0,0),(80,0)])
        pts = route_ortho((0,0),(80,0),[(30,-5,20,10)])
        self.assertEqual(len(pts), 4)
        self.assertEqual(abs(pts[1][1]), 13)
        with self.assertRaises(ValueError):
            route_ortho((0,0),(80,0),[(-20,-20,40,40)])

    def test_staggered_corridor_and_label_lanes(self):
        boxes = [(10,65,50,20), (180,15,40,20), (80,30,50,40)]
        path = route_ortho((30,50), (200,50), boxes, gap=5)
        self.assertEqual(path, [(30,50), (30,25), (175,25), (175,50), (200,50)])
        line = [(0,0), (180,0)]
        self.assertEqual(label_position(line, 50, 14), (90,-11))
        self.assertEqual(label_position(line, 50, 14, [(60,-22,60,22)]), (90,11))
        self.assertEqual(label_position([(0,0),(0,80)], 20,12), (-14,40))
        with self.assertRaises(ValueError):
            label_position(line, 180, 12)

    def test_zero_labels_and_omitted_fields(self):
        doc = SvgDoc(500, 320)
        doc.bit_row(20, 40, 48, [(80, 0, "V", 0), (80, "1", "D", "0"),
                                (80, None, "A", None), (80, "", "B", "")])
        def labels():
            return [el.text for el in ET.fromstring(doc.to_svg()).findall("{*}text")]
        self.assertEqual(labels(), ["0", "V", "0", "1", "D", "0", "A", "B"])
        doc.seq_msg(20, 180, 160, 0)
        doc.seq_flow([(20, 180, 0)], top=190)
        doc.pipe_reg(240, 120, 80, 120, "R", fields=[(180, 0)])
        doc.stage_box(400, 180, 0)
        doc.fsm_node(400, 250, 30, "S", label=0)
        self.assertEqual(labels().count("0"), 8)

    def test_bit_values_only_accented_when_requested(self):
        from svg_kit import TEXT, RED, BLUE_BALANCED
        doc = SvgDoc(blue="balanced")
        doc.bit_row(10, 40, 48, [(80, "0", "V", 0), (80, "1", "D", 1, BLUE_TINT, BLUE)])
        doc.bit_row(10, 120, 48, [(80, "2", "A", 2), (80, "3", "B", 3, PAPER, MUTED)],
                    val_color=RED)
        root = ET.fromstring(doc.to_svg())
        values = [el.get("fill") for el in root.findall("{*}text") if el.text in "0123"]
        self.assertEqual(values, [MUTED, TEXT, MUTED, BLUE_BALANCED, MUTED, RED, MUTED, MUTED])

    def test_gate_colors_and_style_fallback(self):
        from svg_kit import GREEN, GREEN_SOFT
        doc = SvgDoc(mode="semantic")
        doc.cmp_circle(40, 60, kind="green")
        doc.and_gate(90, 42, kind="green")
        doc.diamond(220, 60, 90, 52, "ok", kind="green")
        root = ET.fromstring(doc.to_svg())
        for tag in ("circle", "path", "polygon"):
            el = root.find("{*}" + tag)
            self.assertEqual((el.get("fill"), el.get("stroke")), (GREEN_SOFT, GREEN))
        with self.assertWarnsRegex(UserWarning, "Unknown block style 'bleu'"):
            doc.block(10, 120, 100, 60, "X", kind="bleu")
        with self.assertWarnsRegex(UserWarning, "Unknown wire style 'bleu'"):
            doc.wire("M110 150H180", kind="bleu")
        root = ET.fromstring(doc.to_svg())
        self.assertEqual(root.find("{*}rect[@data-role='box']").get("fill"), PAPER)
        self.assertEqual(root.find(".//*[@data-role='wire-data']").get("stroke"), INK)

    def test_optional_orthogonal_validation(self):
        doc = SvgDoc()
        with self.assertRaisesRegex(ValueError, "Diagonal segment"):
            doc.ortho_wire([(30,30), (90,30), (130,60)], start_dot=True, strict=True)
        self.assertFalse(doc.wires or doc.junctions)
        doc.ortho_wire(route_ortho((30,30), (130,60)), strict=True)
        doc.ortho_wire([(30,30), (130,60)])
        self.assertEqual(len(doc.wires), 2)

    def test_builtin_label_language(self):
        for lang, expected in (("zh", ("时钟周期", "无点交叉 / 实心相连")),
                               ("en", ("Clock cycle", "Crossing / Junction"))):
            doc = SvgDoc(lang=lang)
            doc.time_grid(100, 50, 3, 60, 100)
            doc.legend_bar([], show_cross=True)
            labels = [el.text for el in ET.fromstring(doc.to_svg()).findall("{*}text")]
            self.assertEqual(labels, [expected[0], "C1", "C2", "C3", expected[1]])
        doc = SvgDoc(lang="en")
        doc.time_grid(100, 50, 1, 60, 100, axis_label=None)
        doc.legend_bar([], show_cross=True, cross_label="Cross / Join")
        self.assertEqual([e.text for e in ET.fromstring(doc.to_svg()).findall("{*}text")],
                         ["C1", "Cross / Join"])
        with self.assertRaises(ValueError):
            SvgDoc(lang="unknown")

    def test_legend_and_highlight(self):
        doc = SvgDoc(font_profile="thesis")
        doc.legend_bar([],show_cross=True,cross_label="Cross / Join")
        doc.table_block(10,40,[(80,"Key")],[["Value"]],highlight_rows={0:(BLUE_SOFT,BLUE)})
        root = ET.fromstring(doc.to_svg())
        labels = {e.text:e for e in root.findall("{*}text")}
        self.assertIn("Cross / Join", labels)
        self.assertEqual(labels["Value"].get("font-weight"), "700")
        self.assertEqual(labels["Value"].get("fill"), BLUE)

    def test_blue_choice_is_local_to_each_document(self):
        from svg_kit import BLUE_MID, BLUE_CLASSIC, BLUE_BALANCED, RED

        def draw(**opts):
            doc = SvgDoc(title=BLUE, **opts)
            doc.table_block(10, 40, [(80, "Key")], [["Value"]], highlight_rows={0: (BLUE_TINT, BLUE)})
            doc.ortho_wire([(90, 83), (155, 83)], kind="ctrl", start_dot=True)
            doc.rect(doc.nodes, 155, 62, 60, 42, fill=BLUE_MID, stroke=RED)
            doc.block(260, 62, 100, 42, "Focus", kind="blue")
            return doc.to_svg()

        original = draw()
        self.assertEqual((BLUE, BLUE_CLASSIC, BLUE_BALANCED), ("#1d4ed8", "#1d4ed8", "#24629c"))
        for opts, ink, tint, mid, hatch in [
            ({}, BLUE_CLASSIC, "#e8f0fe", "#dbeafe", "#bfdbfe"),
            ({"blue": "balanced"}, BLUE_BALANCED, "#e0edf8", "#c8dff3", "#abcce8"),
        ]:
            root = ET.fromstring(draw(**opts))
            self.assertEqual(root.find("{*}title").text, BLUE)
            self.assertEqual(root.find(f"{{*}}rect[@stroke='{ink}']").get("fill"), "#f8faff")
            self.assertEqual(next(t for t in root.findall("{*}text") if t.text == "Value").get("fill"), ink)
            self.assertEqual(root.find(".//*[@data-role='box']").get("fill"), tint)
            self.assertEqual(root.find(f".//*[@stroke='{RED}']").get("fill"), mid)
            self.assertEqual(root.find(".//*[@data-role='wire-ctrl']").get("stroke"), ink)
            self.assertEqual(root.find(".//*[@data-role='tap-dot']").get("fill"), ink)
            for marker in ("arr-blue", "arr-blue-rev"):
                self.assertEqual(root.find(f".//*[@id='{marker}']/{{*}}path").get("fill"), ink)
            pattern = root.find(".//*[@id='hatch-blue']")
            self.assertEqual(pattern.find("{*}rect").get("fill"), BLUE_SOFT)
            self.assertEqual(pattern.find("{*}line").get("stroke"), hatch)
        self.assertEqual(original, draw(blue="classic"))
        self.assertEqual(draw(blue="balanced"), draw(blue="textbook"))
        self.assertEqual(draw(mode="bw"), draw(mode="bw", blue="balanced"))
        self.assertEqual(draw(blue="balanced"), draw(blue="balanced", mode="semantic"))
        with self.assertRaises(ValueError):
            SvgDoc(blue="unknown")

    def test_solid_blue_headers_keep_white_text_and_dark_accents(self):
        from svg_kit import BLUE_SOLID, BLUE_BALANCED, BLUE_BALANCED_SOLID, BLUE_BALANCED_TINT
        for family, solid, ink, tint in [
            ("classic", BLUE_SOLID, BLUE, BLUE_TINT),
            ("balanced", BLUE_BALANCED_SOLID, BLUE_BALANCED, BLUE_BALANCED_TINT),
        ]:
            with self.subTest(family=family):
                doc = SvgDoc(blue=family)
                doc.table_block(20, 20, [(100, "Key")], [["Item"]], header_fill=BLUE_SOLID,
                                highlight_rows={0: (BLUE_TINT, BLUE)})
                doc.pipe_reg(160, 20, 80, 120, "Reg", header_fill=BLUE_SOLID)
                root = ET.fromstring(doc.to_svg())
                headers = root.findall(".//*[@data-role='table_hdr']")
                self.assertEqual([h.get("fill") for h in headers], [solid, solid])
                self.assertEqual(root.find(".//*[@data-role='box']").get("fill"), tint)
                labels = {e.text: e.get("fill") for e in root.findall("{*}text")}
                self.assertEqual(labels, {"Key": PAPER, "Item": ink, "Reg": PAPER})
                self.assertNotEqual(solid, ink)

    def test_dark_component_labels_and_overrides(self):
        from svg_kit import BLUE_SOLID, BLUE_BALANCED_TINT, TEXT
        for family in ("classic", "balanced"):
            doc = SvgDoc(blue=family)
            doc.stage_box(55, 40, "ID", fill=BLUE_SOLID)
            doc.chevron(100, 20, 100, 50, "Fetch", "IF", fill=BLUE_SOLID)
            doc.alu(220, 20, 120, 70, sub="add", fill=BLUE_SOLID)
            doc.mux(360, 30, 60, 80, [(50, "0")], title="outside", fill=BLUE_SOLID)
            doc.mux(440, 30, 60, 80, title="inside", title_in=True, fill=BLUE_SOLID)
            doc.bit_row(20, 150, 60, [(120, "7:0", "field", "value", BLUE_SOLID)])
            doc.matrix(250, 150, 50, ["row"], ["col"], [["cell"]],
                       shade_pred=lambda *args: True, shade_fill=BLUE_SOLID)
            doc.stage_box(380, 190, "manual", fill=BLUE_SOLID, txt_color=BLUE_TINT)
            doc.alu(440, 150, 120, 80, title="custom", fill=BLUE_SOLID, tcol=BLUE_TINT)
            labels = {e.text: e.get("fill") for e in ET.fromstring(doc.to_svg()).findall("{*}text")}
            for name in ("ID", "Fetch", "IF", "ALU", "add", "0", "inside", "field", "value", "cell"):
                self.assertEqual(labels[name], PAPER, (family, name))
            self.assertEqual(labels["outside"], TEXT)
            self.assertEqual(labels["7:0"], MUTED)
            expected = BLUE_TINT if family == "classic" else BLUE_BALANCED_TINT
            self.assertEqual(labels["manual"], expected)
            self.assertEqual(labels["custom"], expected)

    def test_shared_array_edges_prefer_highlight(self):
        doc = SvgDoc()
        self.assertEqual(doc.array_strip(30, 30, 80, 40, [10, 20, 30], highlight={1: "blue"}),
                         [70, 150, 230])
        root = ET.fromstring(doc.to_svg())
        cells = root.findall(".//*[@data-role='box']")
        for x in (110, 190):
            touching = [c for c in cells if x - float(c.get("x")) in (0, 80)]
            self.assertEqual(touching[-1].get("stroke"), BLUE)
        self.assertEqual([e.text for e in root.findall("{*}text")], ["10", "20", "30"])

    def test_unknown_options_and_unsupported_arrowheads(self):
        with self.assertWarnsRegex(UserWarning, "mode.*blackwhite"):
            self.assertEqual(SvgDoc(mode="blackwhite").mode, "color")
        with self.assertWarnsRegex(UserWarning, "font_profile.*paper"):
            self.assertEqual(SvgDoc(font_profile="paper").font_profile, "sans")
        for kind in ("bw_ref", "grid"):
            doc = SvgDoc()
            with self.assertWarnsRegex(UserWarning, "no arrowheads"):
                doc.wire("M10 10 H90", kind=kind, arrow=True, arrow_start=True)
            self.assertNotIn("data-tip-", doc.wires[0])
            self.assertNotIn("marker-", doc.wires[0])

    def test_sequence_and_monochrome(self):
        doc = SvgDoc(mode="bw",font_profile="thesis")
        self.assertEqual(doc.lifeline(80,20,240,"A","Proxy")["top"], 64)
        doc.seq_msg(80,300,100,"HTTP",kind="blue")
        doc.activation_bar(300,80,130)
        raw = doc.to_svg()
        self.assertEqual(raw,doc.to_svg())
        self.assertNotIn(BLUE,raw)
        root = ET.fromstring(raw)
        self.assertEqual(root.find(".//*[@data-tip-end]").get("data-tip-end"), "294.00,100.00")
        self.assertEqual(next(e for e in root.findall("{*}text") if e.text=="HTTP").get("font-weight"), "400")


class AuditTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.svg = Path(temp.name) / "input.svg"

    def write(self, content, size='width="780px" height="180px"'):
        self.svg.write_text(f'<svg xmlns="http://www.w3.org/2000/svg" {size}>{content}</svg>',encoding="utf8")
        return audit_svg(self.svg)

    def check(self, *options):
        run = subprocess.run([sys.executable,str(SCRIPTS/"check.py"),str(self.svg),"--strict",
                              "--skip-render",*options],capture_output=True)
        return run.returncode,run.stdout

    def test_groups_and_units(self):
        errors, warnings, pt, _ = self.write(
            '<defs><text x="999" y="0">ignored</text></defs>'
            '<g style="font-size: 6pt" transform="translate(200 10)"><g transform="scale(.5)">'
            '<text x="80px" y="68">one</text><text x="1400" y="40">off</text></g></g>'
            '<text x="240" y="44" font-size="4px">two</text>')
        self.assertFalse(warnings)
        self.assertAlmostEqual(pt, 4*150*72/25.4/780)
        for code in ("TXT-TXT","PRINT-FONT","OUT-CANVAS"):
            self.assertIn(code, str(errors))
        self.assertNotIn("ignored", str(errors))
        self.assertEqual(self.check()[0], 1)

    def test_placement_font_floor(self):
        # At 127 mm and 720 user units, 12 px is exactly 6 pt.
        size = 'width="720" height="90" data-print-mm="127"'
        errors, _, pt, _ = self.write('<text x="30" y="40" font-size="12">x</text>', size)
        self.assertAlmostEqual(pt, 6.0)
        self.assertFalse(errors)
        self.assertEqual(self.check()[0], 0)
        self.assertIn(b"PRINT-FONT", self.check("--min-pt", "6.5")[1])
        errors = self.write('<text x="30" y="40" font-size="11.8">x</text>', size)[0]
        self.assertIn("PRINT-FONT", str(errors))

        doc = SvgDoc(width=720, print_mm=127)
        doc.txt(30, 40, "small", size=8)
        doc.txt(30, 80, "secondary", size=12.5)
        doc.txt(30, 120, "normal", size=14)
        self.svg.write_text(doc.to_svg(), encoding="utf8")
        self.assertFalse(audit_svg(self.svg)[0])
        sizes = [float(t.get("font-size")) / 2 for t in ET.parse(self.svg).findall("{*}text")]
        self.assertTrue(6.0 <= sizes[0] < 6.1)
        self.assertEqual(sizes[1:], [6.25, 7.0])

    def test_transformed_wire(self):
        errors, _, _, _ = self.write(
            '<g transform="translate(100 10) rotate(90)"><path d="m0 0h100" data-role="wire-data"/></g>'
            '<text x="80" y="70" font-size="16">Overlap</text>')
        self.assertIn("WIRE-TXT", str(errors))

    def test_rotated_labels(self):
        errors, warnings, *_ = self.write(
            '<g transform="rotate(30 100 60)" font-size="16">'
            '<text x="100" y="60">Overlapping bounds</text>'
            '<text x="100" y="84">Separate baselines</text></g>')
        self.assertFalse(errors or warnings)

    def test_wire_outside_rotated_label(self):
        errors, warnings, *_ = self.write(
            '<text x="100" y="60" font-size="16" transform="rotate(30 100 60)">Wide label</text>'
            '<path data-role="wire-data" d="M100 90h20" data-tip-end="126,90"/>')
        self.assertFalse(errors or warnings)

    def test_hidden_opacity(self):
        small = '<text x="20" y="40" font-size="3">small</text>'
        for value in ("0", "0.0", ".00", "0e0", "0%", "-0.1"):
            with self.subTest(value=value):
                errors, warnings, minimum, _ = self.write(f'<g opacity="{value}">{small}</g>')
                self.assertFalse(errors or warnings)
                self.assertEqual(minimum, 999)
        self.assertFalse(self.write(small.replace("<text ", '<text style="opacity: 0.0" '))[0])
        self.assertIn("PRINT-FONT", str(self.write(f'<g opacity="0.01">{small}</g>')[0]))

    def test_header_colors_and_contrast(self):
        for fill, expected in (("black", PAPER), ("NAVY", PAPER), ("rgb(0, 0, 0)", PAPER),
                               ("rgb(10% 10% 10%)", PAPER), ("#fff", INK), ("lightgrey", INK)):
            with self.subTest(fill=fill):
                doc = SvgDoc()
                doc.table_block(20, 20, [(80, "Key")], [["Value"]], header_fill=fill)
                doc.pipe_reg(150, 20, 80, 120, "Reg", header_fill=fill)
                doc.save(self.svg)
                labels = {e.text:e.get("fill") for e in ET.parse(self.svg).findall("{*}text")}
                self.assertEqual((labels["Key"], labels["Reg"]), (expected, expected))
                self.assertFalse(audit_svg(self.svg)[1])
        warnings = self.write('<rect x="10" y="10" width="150" height="80" fill="black" data-role="box"/>'
                              '<text x="40" y="50" fill="rgb(10,10,10)" font-size="14">X</text>')[1]
        self.assertIn("LOW-CONTRAST", str(warnings))

    def test_contrast_on_canvas_pill_and_circle(self):
        from svg_kit import BLUE_SOLID
        doc = SvgDoc(550, 180)
        doc.txt(40, 90, "canvas", color=PAPER)
        doc.circle(doc.nodes, 205, 86, 42, fill=BLUE_SOLID, role="node")
        doc.txt(205, 90, "circle", color=BLUE_SOLID, align="middle")
        doc.txt(298, 90, "mask", color=PAPER, pill=True)
        doc.stage_box(438, 86, "dark", fill=BLUE_SOLID, txt_color=INK)
        doc.save(self.svg)
        errors, warnings, *_ = audit_svg(self.svg)
        self.assertFalse(errors)
        self.assertEqual(len(warnings), 4)
        for label in ("canvas", "circle", "mask", "dark"):
            self.assertIn(f"[LOW-CONTRAST] '{label}'", str(warnings))
        self.assertEqual(self.check()[0], 1)

    def test_contrast_respects_paint_order_and_alpha(self):
        backdrop = '<rect width="780" height="180" fill="black" data-role="canvas-bg"/>'
        circle = '<g transform="translate(80 70)"><ellipse rx="60" ry="40" fill="#111" data-role="node"/></g>'
        mask = '<rect x="55" y="45" width="50" height="40" data-role="pill" fill="white" fill-opacity=".94"/>'
        label = '<text x="75" y="70" font-size="14" fill="#111">A</text>'
        self.assertIn("LOW-CONTRAST", str(self.write(backdrop + circle + label)[1]))
        self.assertFalse(self.write(backdrop + circle + mask + label)[1])
        self.assertIn("LOW-CONTRAST", str(self.write(backdrop + circle + mask.replace(".94", ".05") + label)[1]))
        self.assertFalse(self.write(backdrop + circle.replace("#111", "#fff") + label)[1])

    def test_contour_contrast(self):
        text = '<text x="80" y="64" font-size="16" fill="#222">A</text>'
        for shape in ('<rect rx="16" x="20" y="20" width="140" height="80"',
                      '<polygon points="90,10 170,60 90,110 10,60"'):
            with self.subTest(shape=shape):
                dark = shape + ' fill="#111" data-role="box"/>'
                errors, warnings, *_ = self.write(dark + text)
                self.assertFalse(errors)
                self.assertIn("LOW-CONTRAST", str(warnings))
                self.assertNotIn("LOW-CONTRAST", str(self.write(dark + text.replace("#222","#fff"))[1]))
        # The text center is in the bounding rectangle but outside the diamond.
        self.assertFalse(self.write(dark + text.replace('x="80" y="64"', 'x="20" y="30"'))[1])
        white = '<rect x="64" y="40" width="50" height="36" fill="#fff" data-role="box"/>'
        self.assertFalse(self.write(dark + white + text)[1])
        self.assertIn("LOW-CONTRAST", str(self.write(white + dark + text)[1]))

    def occlusion_cases(self):
        doc = SvgDoc(240,160)
        doc.activation_bar(120,20,77)
        doc.txt(120,86,"横跨",size=16,align="middle")
        yield "TXT-NODE", doc
        doc = SvgDoc(240,160)
        doc.activation_bar(120,20,100)
        doc.txt(129,65,"M",pill=True)
        yield "PILL-NODE", doc
        doc = SvgDoc(240,160)
        doc.wire("M20 60H120")
        doc.txt(122,65,"M",pill=True)
        yield "PILL-ARROW", doc
        doc = SvgDoc(240,160)
        doc.line(doc.grid,120,10,120,110,role="wire-grid")
        doc.txt(120,65,"M",pill=True)
        yield "grid", doc

    def test_partial_occlusion(self):
        for code, doc in self.occlusion_cases():
            with self.subTest(code=code):
                doc.save(self.svg)
                errors, warnings, *_ = audit_svg(self.svg)
                if code == "grid":
                    self.assertFalse(errors or warnings)
                else:
                    self.assertIn(f"[{code}]", str(errors))
                    self.assertEqual(self.check()[0], 1)

    def test_occlusion_contours_and_paint_order(self):
        box = '<rect data-role="box" x="50" y="40" width="80" height="60"/>'
        mask = '<rect data-role="pill" x="45" y="42" width="10" height="9" fill="white"/>'
        self.assertIn("PILL-NODE", str(self.write(box+mask)[0]))
        for content in (mask+box, box.replace("<rect", '<rect rx="30"')+mask,
                        box+mask.replace('x="45"', 'x="65"'),
                        box+mask.replace("white", "#ffffff00"),
                        box+mask.replace("white", "rgba(255,255,255,0.2)"),
                        box+'<g opacity=".2">'+mask+'</g>', box+mask.replace("white","none")):
            self.assertFalse(self.write(content)[0])
        label = '<text x="32" y="66" font-size="14">abc</text>'
        self.assertIn("TXT-NODE", str(self.write(
            '<g transform="rotate(30 80 60)">'+box+label+'</g>')[0]))
        # A narrow activation can pass through the text without touching its corners or center.
        self.assertIn("TXT-NODE", str(self.write(
            '<rect data-role="activation" x="46" y="5" width="3" height="120"/>'
            '<text x="30" y="70" font-size="16">abcdefghijk</text>')[0]))

    def test_arrowhead_mask_geometry(self):
        for path, start, x in (("M20 50H180", True, 20), ("M20 50Q100 10 180 50", False, 178)):
            doc = SvgDoc(240,160)
            doc.wire(path, arrow_start=start)
            doc.rect(doc.texts, x, 48, 5, 5, role="pill")
            doc.save(self.svg)
            self.assertEqual(str(audit_svg(self.svg)[0]).count("PILL-ARROW"), 1)
        # Cover just the wide base corner, clear of the shaft and tip.
        doc = SvgDoc(240,160)
        doc.wire("M20 50H180")
        doc.rect(doc.texts,172,51.5,2,2,role="pill")
        doc.save(self.svg)
        self.assertIn("PILL-ARROW", str(audit_svg(self.svg)[0]))

    def test_wire_crosses_arrow_base(self):
        for at_start, x in ((False, 174), (True, 26), (False, 180)):
            doc = SvgDoc(240, 160)
            doc.wire("M20 50H180", arrow_start=at_start)
            doc.wire(f"M{x} 20V110")
            doc.save(self.svg)
            self.assertIn("WIRE-ARROW", str(audit_svg(self.svg)[0]))
        doc = SvgDoc(240, 160)
        doc.wire("M20 50H180")
        doc.wire("M170 20V110")
        doc.wire("M174 20V110", kind="grid", arrow=False)
        doc.save(self.svg)
        self.assertFalse(audit_svg(self.svg)[0])

    def test_node_overlap_and_containment(self):
        doc = SvgDoc(300, 150)
        doc.block(20, 35, 140, 60, "A")
        doc.block(140, 35, 140, 60, "B")
        doc.save(self.svg)
        errors, warnings, *_ = audit_svg(self.svg)
        self.assertFalse(errors)
        self.assertIn("NODE-NODE", str(warnings))
        self.assertEqual(self.check()[0], 1)
        circle = '<circle data-role="node" cx="100" cy="60" r="30"/>'
        self.assertIn("NODE-NODE", str(self.write(circle +
            '<polygon data-role="box" points="110,50 180,20 180,80"/>')[1]))
        for body in (
            '<rect data-role="box" x="20" width="140" height="120"/>',
            '<rect data-role="box" x="130" width="60" height="120"/>',
            '<rect data-role="box" x="120" y="80" width="60" height="50" rx="20"/>',
            '<rect data-role="group" x="100" width="140" height="120"/>',
            '<rect data-role="activation" x="90" width="12" height="120"/>',
        ):
            self.assertNotIn("NODE-NODE", str(self.write(circle + body)[1]))
        doc = SvgDoc(300, 150)
        doc.table_block(20, 20, [(60, "A"), (60, "B")], [(0, 1), (2, 3)])
        doc.save(self.svg)
        self.assertEqual(audit_svg(self.svg)[:2], ([], []))

    def test_split_trunk_junction(self):
        for split in (True, False):
            doc = SvgDoc(300, 150)
            doc.block(10, 40, 60, 40, "A")
            doc.block(230, 40, 60, 40, "B")
            if split:
                doc.wire("M70 60H150", arrow=False)
                doc.wire("M150 60H230")
            else:
                doc.wire("M70 60H230")
            doc.wire("M150 60V120")
            doc.save(self.svg)
            self.assertEqual(str(audit_svg(self.svg)[0]).count("T-NO-DOT"), 1)
            doc.dot(150, 60)
            doc.save(self.svg)
            self.assertFalse(audit_svg(self.svg)[0])
        doc = SvgDoc(300, 150)
        doc.wire("M70 60H230")
        doc.wire("M150 20V120")
        doc.save(self.svg)
        self.assertFalse(audit_svg(self.svg)[0])

    def test_flowchart_merge_keeps_collision_checks(self):
        doc = SvgDoc(300, 150)
        doc.ortho_wire([(60, 60), (230, 60)], role="wire-flow")
        doc.ortho_wire([(150, 60), (150, 120)], role="wire-flow")
        doc.save(self.svg)
        self.assertEqual(audit_svg(self.svg)[:2], ([], []))
        doc.block(120, 80, 60, 30, "A")
        doc.save(self.svg)
        self.assertIn("WIRE-NODE", str(audit_svg(self.svg)[0]))

    def test_edge_label_auto_offset(self):
        for start, end, bend in (((40, 80), (260, 80), 0), ((260, 80), (40, 80), 0),
                                 ((40, 25), (260, 140), 0), ((130, 20), (130, 140), 0),
                                 ((40, 80), (260, 80), .25), ((40, 80), (260, 80), -.25),
                                 ((40, 8), (260, 8), 0)):
            doc = SvgDoc(300, 160)
            doc.edge(start, end, bend=bend, label="hit", label_pill=True)
            doc.save(self.svg)
            self.assertEqual(audit_svg(self.svg)[:2], ([], []), (start, end, bend))
        doc = SvgDoc(300, 160)
        doc.edge((40, 80), (260, 80), label=0)
        doc.save(self.svg)
        self.assertFalse(audit_svg(self.svg)[0])
        doc.edge((40, 120), (260, 120), label="X", label_offset=(0, 0))
        self.assertEqual(ET.fromstring(doc.texts[-1]).get("y"), "120.0")

    def test_parallel_arrowheads(self):
        for gap in (4, 8):
            doc = SvgDoc(240,160)
            doc.block(180,20,52,100,"X")
            for y in (50,50+gap):
                doc.wire(f"M20 {y}H180")
            doc.save(self.svg)
            errors = audit_svg(self.svg)[0]
            if gap == 4:
                self.assertIn("ARROW-OVERLAP", str(errors))
            else:
                self.assertFalse(errors)

    def test_mask_on_wire_warns_only_in_paint_order(self):
        doc = SvgDoc(340,160)
        doc.wire("M20 80H300")
        doc.txt(150,85,"数据",align="middle",pill=True)
        doc.save(self.svg)
        errors, warnings, *_ = audit_svg(self.svg)
        self.assertFalse(errors)
        self.assertIn("PILL-WIRE", str(warnings))
        self.assertEqual(self.check()[0], 1)
        mask = '<rect x="40" y="40" width="50" height="16" fill="white" data-role="pill"/>'
        wire = '<path d="M20 50H140" data-role="wire-data" data-tip-end="146,50"/>'
        for body in (mask+wire, wire.replace("wire-data","wire-grid")+mask,
                     wire+mask.replace("white","none"), wire+mask.replace('y="40"', 'y="50"')):
            self.assertEqual(self.write(body)[:2], ([], []))
        rotated = '<g transform="rotate(20 60 50)">'+wire+mask+'</g>'
        self.assertIn("PILL-WIRE", str(self.write(rotated)[1]))

    def test_connection_hints_are_nonblocking(self):
        doc = SvgDoc(440,260)
        doc.block(300,30,100,60,"B")
        doc.wire("M50 60H287")
        doc.rect(doc.nodes,90,105,100,50)
        doc.wire("M20 130H280")
        doc.ortho_wire([(40,210),(240,210)], start_dot=True)
        doc.save(self.svg)
        status, log = self.check()
        self.assertEqual(status, 0)
        for code in (b"ARROW-GAP", b"TAP-SOURCE", b"UNTAGGED"):
            self.assertIn(code, log)
        self.assertIn(b"warns=0, notes=3", log)

    def test_expected_endpoints_and_tap(self):
        doc = SvgDoc(440,260)
        doc.block(300,30,100,60,"B")
        doc.wire("M50 60H300")
        doc.ortho_wire([(100,60),(100,190)], start_dot=True)
        doc.domain_panel(150,20,260,180)
        doc.save(self.svg)
        self.assertEqual(audit_svg(self.svg)[:2], ([], []))

    def test_tight_clearance_is_warning(self):
        errors, warnings, *_ = self.write(
            '<rect data-role="box" x="40" y="40" width="120" height="60"/>'
            '<text x="41" y="60" font-size="16">X</text>'
            '<path d="M20 37H180" data-tip-end="186,37" data-role="wire-data"/>')
        self.assertFalse(errors)
        for code in ("TXT-EDGE", "WIRE-GAP"):
            self.assertIn(code, str(warnings))
        self.assertEqual(self.check()[0], 1)

    @unittest.skipUnless(os.getenv("SVG_BROWSER_TESTS") == "1", "optional Playwright test")
    def test_browser_occlusions(self):
        from render_svg import render_batch, DomCheckError
        paths = []
        for code, doc in self.occlusion_cases():
            paths.append(self.svg.with_name(code+".svg"))
            doc.save(paths[-1])
        with self.assertRaises(DomCheckError) as error:
            render_batch(paths)
        for code in ("TXT-NODE","PILL-NODE","PILL-ARROW"):
            self.assertIn(f"[{code}]", str(error.exception))
        self.assertNotIn("grid.svg", str(error.exception))

    def test_external_generator_imports_and_console_encoding(self):
        folder = self.svg.parent
        modules = folder / "shared modules"
        modules.mkdir()
        (modules / "project_labels.py").write_text('TITLE = "中文⋮∞"\n', encoding="utf8")
        script = folder / "绘图 script.py"
        script.write_text(
            "import sys\nfrom svg_kit import SvgDoc\nfrom project_labels import TITLE\n"
            "doc = SvgDoc()\ndoc.txt(40, 50, TITLE)\ndoc.save(sys.argv[1])\nprint(TITLE)\n",
            encoding="utf8")
        for codec in ("cp1252", "cp936", "utf-8"):
            env = dict(os.environ, PYTHONPATH=str(modules), PYTHONIOENCODING=codec+":strict")
            run = subprocess.run([sys.executable, str(SCRIPTS/"check.py"), str(script),
                                  str(self.svg), "--skip-render", "--strict"],
                                 cwd=folder, env=env, capture_output=True)
            self.assertEqual(run.returncode, 0, run.stderr)
            self.assertIn("中文⋮∞".encode(codec, errors="backslashreplace"), run.stdout)
            self.assertIn("中文⋮∞", self.svg.read_text(encoding="utf8"))
            self.svg.write_text('<svg><text x="0" y="0">中文⋮∞</text></svg>', encoding="utf8")
            run = subprocess.run([sys.executable, str(SCRIPTS/"audit_svg.py"), str(self.svg)],
                                 cwd=folder, env=env, capture_output=True)
            self.assertEqual(run.returncode, 1)
            self.assertIn(b"[OUT-CANVAS]", run.stdout)
            self.assertNotIn(b"UnicodeEncodeError", run.stderr)

    def test_browser_discovery(self):
        import render_svg
        base = self.svg.parent
        exe = base / "Google/Chrome/Application/chrome.exe"
        exe.parent.mkdir(parents=True)
        exe.touch(mode=0o755)
        folders = {"PROGRAMFILES": str(base / "system"), "PROGRAMFILES(X86)": str(base / "x86"),
                   "LOCALAPPDATA": str(base)}
        with patch.object(sys, "platform", "win32"), patch.dict(os.environ, folders):
            self.assertEqual(render_svg._find_browser(), str(exe))
        for platform in ("darwin", "linux"):
            with patch.object(sys, "platform", platform), patch.object(Path, "is_file", return_value=False), \
                    patch.object(render_svg.shutil, "which", side_effect=lambda name:
                                 "/opt/chromium" if name == "chromium" else None):
                self.assertEqual(render_svg._find_browser(), "/opt/chromium")

    def test_generator_publish_after_audit(self):
        script = self.svg.with_suffix(".py")
        self.svg.write_text("previous", encoding="utf8")
        cmd = [sys.executable, str(SCRIPTS/"check.py"), str(script), "--skip-render", "--strict"]
        for x, flags, code in ((800, [], 1), (10, ["--pdf"], 2), (10, [], 0)):
            script.write_text("import sys, pathlib\npathlib.Path(sys.argv[1]).write_text("
                              f"'<svg width=\"100\" height=\"80\"><text x=\"{x}\" y=\"40\">X</text></svg>')",
                              encoding="utf8")
            result = subprocess.run(cmd + flags, capture_output=True)
            self.assertEqual(result.returncode, code, result.stderr)
            self.assertEqual(self.svg.read_text() == "previous", code != 0)
        self.assertEqual(ET.parse(self.svg).getroot().tag, "svg")
        fresh = self.svg.with_name("fresh.svg")
        result = subprocess.run(cmd[:3] + [str(fresh), "--skip-render", "--pdf"], capture_output=True)
        self.assertEqual(result.returncode, 2)
        self.assertEqual(fresh.read_bytes(), self.svg.read_bytes())

    @unittest.skipUnless(os.getenv("SVG_BROWSER_TESTS") == "1", "optional Playwright test")
    def test_fit_hidden_and_protected_exports(self):
        from render_svg import render_batch
        self.write('<g transform="translate(20,5)"><rect width="140" height="60"/>'
                   '<g opacity="0.0"><path d="M550 10H650" data-marker-points="650,10 644,8 644,12"/></g>'
                   '<rect visibility="hidden" x="700" width="40" height="80"/></g>')
        render_batch([self.svg], auto_fit=True)
        fitted = self.svg.with_name("input_fit.svg")
        self.assertEqual(ET.parse(fitted).getroot().get("width"), "176")
        self.write('<text x="40" y="30">A</text><text x="40" y="30">B</text>')
        files = [self.svg, fitted]
        for svg in [self.svg, fitted]:
            for suffix in (".png", ".pdf"):
                out = svg.with_suffix(suffix)
                out.write_bytes(b"previous")
                files.append(out)
        original = {p: p.read_bytes() for p in files}
        for flags in ([], ["--in-place"]):
            result = subprocess.run([sys.executable, str(SCRIPTS/"check.py"), str(self.svg),
                                     "--fit", "--pdf", *flags], capture_output=True)
            self.assertEqual(result.returncode, 1, result.stdout)
            self.assertIn(b"FAIL-DOM", result.stderr)
            self.assertEqual({p: p.read_bytes() for p in files}, original)

    def test_bad_path_keeps_auditing(self):
        errors, _, minimum, _ = self.write(
            '<path id="broken" d="M0 0 X10 10"/><path d="M10 10 L20"/>'
            '<text x="50" y="50" font-size="3">tiny</text><path d="M0 10H800"/>')
        self.assertEqual(sum("INVALID-PATH" in e for e in errors),2)
        self.assertIn("broken",str(errors))
        self.assertIn("PRINT-FONT",str(errors))
        self.assertIn("OUT-CANVAS",str(errors))
        self.assertLess(minimum,6.0)
        status, output = self.check()
        self.assertEqual(status,1)
        self.assertIn(b"INVALID-PATH",output)
        self.assertIn(b"PRINT-FONT",output)

    def test_unresolved_layout(self):
        self.assertIn("SVG-LIMIT",str(self.write('<text x="20" y="20" font-size="1em">Label</text>')[1]))
        self.assertEqual(self.check()[0], 1)

    def test_editorial_notes_do_not_fail_strict(self):
        lines = ''.join(f'<text x="10" y="{y}" font-size="16">这是一段用于说明的文字</text>' for y in (20,42,64))
        _, notes, *_ = self.write(lines,'width="220" height="80"')
        self.assertIn("TEXT-PARAGRAPH",str(notes))
        self.assertIn("TEXT-DENSITY",str(notes))
        self.assertEqual(self.check()[0], 0)
        self.assertEqual(self.check("--pdf")[0], 2)
        mono = lines.replace("<text ", '<text class="mono" ')
        self.assertFalse(self.write(mono)[1])

    def test_arrow_tips(self):
        for shape in ("circle", "box", "gate", "polygon", "activation"):
            with self.subTest(shape=shape):
                doc = SvgDoc(400,160)
                if shape == "circle":
                    doc.graph_node(230,70,30,"A")
                elif shape == "gate":
                    doc.and_gate(200,52)
                elif shape == "polygon":
                    doc.diamond(240,70,80,60,"A")
                elif shape == "activation":
                    doc.activation_bar(206,30,110)
                else:
                    doc.block(200,30,100,80,"A")
                doc.wire("M40 70 H205")
                doc.save(self.svg)
                self.assertIn("WIRE-NODE", str(audit_svg(self.svg)[0]))
                doc.wires.clear()
                doc.wire("M40 70 H200")
                doc.save(self.svg)
                self.assertFalse(audit_svg(self.svg)[0])

    def test_non_text_bounds(self):
        for item in ('<path d="M30 30 A160 120 0 0 1 360 30"/>',
                     '<rect x="770" width="40" height="20"/>',
                     '<g transform="scale(2)"><circle cx="380" cy="50" r="20"/></g>',
                     '<line x1="10" y1="30" x2="800" y2="30"/>',
                     '<path data-role="wire-data" d="M10 30H777" data-tip-end="782,30"/>'):
            with self.subTest(item=item):
                self.assertIn("OUT-CANVAS", str(self.write(item)[0]))

    def test_rounded_ports(self):
        for radius in (30, 80, None):
            doc = SvgDoc(400,160)
            x, y = doc.block(200,40,140,80,"A",rx=radius,ports={"in":("left",.05)})["in"]
            doc.wire(f"M20 {y} H{x}")
            doc.save(self.svg)
            self.assertFalse(audit_svg(self.svg)[0],radius)
            doc.wires.clear()
            doc.wire(f"M20 {y} H{x+15}")
            doc.save(self.svg)
            self.assertIn("WIRE-NODE",str(audit_svg(self.svg)[0]))

    def test_marker_extent(self):
        for d, start in (("M20 1H120",False), ("M20 1V100",True)):
            doc = SvgDoc(200,130)
            doc.wire(d,arrow=not start,arrow_start=start)
            doc.save(self.svg)
            errors = str(audit_svg(self.svg)[0])
            if start:
                self.assertNotIn("OUT-CANVAS",errors)
            else:
                self.assertIn("OUT-CANVAS",errors)

    def test_caption_below_diagonal(self):
        for src, dst in ((80,300),(300,80)):
            doc = SvgDoc(400,180)
            doc.seq_msg(src,dst,80,"ACK",y2=114,label_offset=7,pill=False)
            doc.save(self.svg)
            self.assertFalse(audit_svg(self.svg)[0])

    def test_row_validation_before_drawing(self):
        doc = SvgDoc()
        for row in [("one",), ("one","two","three")]:
            with self.assertRaises(ValueError):
                doc.table_block(10,10,[(40,"A"),(40,"B")],[row])
        with self.assertRaises(ValueError):
            doc.matrix(10,10,24,["A"],["B"],[[1],[2]])
        self.assertFalse(doc.nodes or doc.texts)
        table = doc.table_block(10,10,[(None,"A")],[["abcdefghij"]],hdr_h=None,row_h=None)
        self.assertGreater(table["w"],60)

    def test_auto_height(self):
        for width, mm in [(1200,150),(780,90)]:
            doc = SvgDoc(width,280,print_mm=mm)
            self.assertGreater(doc.lifeline(150,15,240,"客户端","Proxy")["top"],59)
            doc.save(self.svg)
            self.assertFalse(audit_svg(self.svg)[0])

    def test_sequence_flow(self):
        doc = SvgDoc(520,340)
        doc.activation_bar(250,50,75)
        doc.activation_bar(50,20,305)
        doc.activation_bar(450,20,305)
        rows = doc.seq_flow([(50,450,"卸载旧盘"), (450,50,"OK")], top=40, size=18,
                            obstacles=[(120,105,100,42)])
        self.assertGreater(rows[1], 147+18)
        doc.save(self.svg)
        self.assertFalse(audit_svg(self.svg)[0])
        xml = ET.parse(self.svg)
        self.assertLess(abs(float(xml.find("{*}text").get("x"))-250), 100)
        self.assertGreater(abs(float(xml.find("{*}text").get("x"))-250), 40)
        self.assertIn("444.00",xml.find(".//*[@data-tip-end]").get("data-tip-end"))
        before = doc.to_svg()
        with self.assertRaisesRegex(ValueError, "Intermediate activation"):
            doc.seq_flow([(50,450,"blocked")], top=30)
        with self.assertRaises(ValueError):
            doc.seq_flow([(50,450,"first"),(50,58,"too wide")], top=150)
        self.assertEqual(doc.to_svg(), before)

    def test_sloping_messages(self):
        for left, right in [(80,300),(300,80)]:
            doc = SvgDoc(400,180)
            doc.seq_msg(left,right,40,"SYN",y2=110,pill=False)
            doc.activation_bar(left,30,50,w=10)
            doc.activation_bar(right,95,130,w=16)
            raw = doc.to_svg()
            el = ET.fromstring(raw).find(".//*[@data-tip-end]")
            direction = 1 if left < right else -1
            self.assertEqual(commands(el.get("d"))[0][1][0], (left+5*direction,40))
            self.assertEqual(el.get("data-tip-end"),f"{right-8*direction:.2f},110.00")
            self.assertEqual(raw,doc.to_svg())
            doc.save(self.svg)
            self.assertFalse(audit_svg(self.svg)[0])

    def test_native_scripts(self):
        doc = SvgDoc()
        doc.rich_txt(40,80,[("x",),("i",BLUE,False,False,"sub"),("2",BLUE,False,False,"sup")])
        doc.save(self.svg)
        spans = ET.parse(self.svg).findall(".//{*}tspan")
        self.assertEqual([span.get("baseline-shift") for span in spans],[None,"-25%","50%"])
        self.assertEqual(audit_svg(self.svg)[:2],([],[]))

    def test_optional_latex(self):
        from unittest.mock import patch
        import svg_latex
        svg_latex._tools.cache_clear()
        with patch("svg_latex.shutil.which",return_value=None):
            doc = SvgDoc()
            doc.txt(20,30,"x")
            self.assertIn(">x</text>",doc.to_svg())
            with self.assertRaisesRegex(ValueError, "dvisvgm"):
                doc.latex(20,70,"x+113")
            self.assertEqual(len(doc.texts),1)

    @unittest.skipUnless(os.getenv("SVG_TEX_TESTS") == "1", "optional TeX test")
    def test_latex_outlines(self):
        import svg_latex
        doc = SvgDoc(mode="bw")
        expr = r"\frac{\sum_{i=1}^n x_i}{n}\quad\begin{bmatrix}a&b\\c&d\end{bmatrix}"
        svg_latex._compile.cache_clear()
        w, up, down = doc.measure_latex(expr)
        box = doc.latex(200,80,expr,color=BLUE,align="middle")
        doc.latex(200,170,expr,size=22)
        self.assertEqual(svg_latex._compile.cache_info().misses,1)
        self.assertAlmostEqual(box["x"]+w/2,200)
        self.assertAlmostEqual(box["y"]+up,80)
        self.assertAlmostEqual(box["h"],up+down)
        doc.save(self.svg)
        self.assertEqual(audit_svg(self.svg)[:2],([],[]))
        groups = ET.parse(self.svg).findall('.//{*}g[@data-role="formula"]')
        for group in groups:
            self.assertEqual(group.get("data-latex"),expr)
            self.assertIsNotNone(group.find(".//{*}path"))
            self.assertIsNone(group.find(".//{*}use"))
            self.assertNotEqual(group.get("fill"),BLUE)
        doc.wire("M20 80 H380")
        doc.txt(210,80,"overlap")
        doc.latex(1,1,expr,align="end")
        doc.save(self.svg)
        errors = str(audit_svg(self.svg)[0])
        for code in ("WIRE-TXT","TXT-TXT","OUT-CANVAS"):
            self.assertIn(code,errors)

    @unittest.skipUnless(os.getenv("SVG_TEX_TESTS") == "1", "optional TeX test")
    def test_latex_failures_and_macros(self):
        doc = SvgDoc()
        with self.assertRaisesRegex(ValueError, "failed"):
            doc.latex(60,60,r"\unknowncommand")
        doc.latex(60,60,r"\custom{A}",preamble=r"\newcommand{\custom}[1]{\mathbf{#1}}")
        self.assertEqual(len(doc.texts),1)

    @unittest.skipUnless(os.getenv("SVG_BROWSER_TESTS") == "1", "optional Playwright test")
    def test_browser_measurement(self):
        doc = SvgDoc(font_profile="thesis")
        with doc.font_metrics():
            for css, numeric in (("bold", 700), ("normal", 400), ("600", 600)):
                self.assertEqual(doc.measure_text("文档 Mixed", weight=css),
                                 doc.measure_text("文档 Mixed", weight=numeric))
            self.assertGreater(doc.measure_text("WWW")[0],doc.measure_text("iii")[0])
            doc.block(30,30,None,None,"混合 Mixed",sub="Proxy")
            doc.seq_msg(50,300,110,"WiWi",y2=150)
            doc.seq_flow([(50,300,"中英 Mixed"),(300,50,"ACK")], top=165, size=18)
            measured = doc.to_svg()
        self.assertEqual(measured, doc.to_svg())
        doc.save(self.svg)
        self.assertFalse(audit_svg(self.svg)[0])

    @unittest.skipUnless(os.getenv("SVG_BROWSER_TESTS") == "1", "optional Playwright test")
    def test_browser_coordinates(self):
        from render_svg import DomCheckError, render_batch
        self.write('<text x="240" y="44" font-size="20">HELLO</text>'
                   '<g transform="translate(200 0)"><text x="40" y="44" font-size="20">HELLO</text></g>')
        arrow = self.svg.with_name("arrow.svg")
        doc = SvgDoc(180,100)
        doc.wire("M20 40H120",arrow_start=True)
        doc.save(arrow)
        with self.assertRaisesRegex(DomCheckError, "OVERLAP"):
            render_batch([self.svg, arrow],auto_fit=True,fit_pad=1)
        fitted = arrow.with_name("arrow_fit.svg")
        self.assertFalse(audit_svg(fitted)[0])
        self.assertGreaterEqual(float(ET.parse(fitted).getroot().get("width")),102)


if __name__ == "__main__":
    unittest.main()
