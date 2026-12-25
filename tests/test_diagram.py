"""Run with python -m unittest discover -s tests. Set SVG_BROWSER_TESTS=1 for DOM review."""

import math
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))

from audit_svg import audit_svg
from svg_kit import SvgDoc, BLUE, BLUE_SOFT, BLUE_TINT, HDR_BG, HDR_DARK, INK, MUTED, PAPER, _retract_path, distribute, route_ortho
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

    def test_legend_and_highlight(self):
        doc = SvgDoc(font_profile="thesis")
        doc.legend_bar([],show_cross=True,cross_label="Cross / Join")
        doc.table_block(10,40,[(80,"Key")],[["Value"]],highlight_rows={0:(BLUE_SOFT,BLUE)})
        root = ET.fromstring(doc.to_svg())
        labels = {e.text:e for e in root.findall("{*}text")}
        self.assertIn("Cross / Join", labels)
        self.assertEqual(labels["Value"].get("font-weight"), "700")
        self.assertEqual(labels["Value"].get("fill"), BLUE)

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
