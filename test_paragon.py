import json
import unittest
from xml.etree import ElementTree
import optimizer as ww
from planner import decode, select, source
from paragon import Board, search, verify


class TestPlanner(unittest.TestCase):
    def test_embedded_profiles_and_steps(self):
        for step in [[1], {"boards": [1]}]:
            payload = {
                "profiles": [
                    {"name": "Endgame", "paragon": {"steps": [{"data": step}]}}
                ]
            }
            for marker, data in [
                ('"plannerProfile":', payload),
                ('"d4planner-by-id":{"profile":', json.dumps(payload)),
            ]:
                parsed = decode(marker + json.dumps({"data": data}) + " trailing")
                self.assertEqual(select(parsed, 0, -1)[1], [1])

    def test_unknown_url(self):
        with self.assertRaises(ValueError):
            source("https://example.org/d4/planner/test")

    def test_presets(self):
        for name, o in ww.load("examples").items():
            ww.check(o["rows"], o["loss"])
            for k, v in ww.scores(o["rows"]).items():
                self.assertAlmostEqual(v, o["scores"][k])
            svg = ww.diagram(o["rows"])
            ElementTree.fromstring(svg)
            self.assertEqual(
                svg, (ww.ROOT / "maps" / (name + ".svg")).read_text(encoding="utf8")
            )


class TestGeneral(unittest.TestCase):
    def setUp(self):
        # A tiny board with a branch that can exchange armor for a core stat.
        n = [None] * 441
        for i, t in [
            (304, "StartNode"),
            (283, "Generic_Normal_Int"),
            (262, "Generic_Socket"),
            (261, "Generic_Normal_Int"),
            (241, "Generic_Normal_Int"),
            (220, "Generic_Normal_Int"),
            (199, "Generic_Normal_Int"),
            (178, "Generic_Normal_Int"),
            (157, "Generic_Normal_Int"),
            (136, "Generic_Magic_Armor"),
        ]:
            n[i] = t
        game = {
            "paragonBoards": {"x": {"width": 21, "nodes": n}},
            "paragonNodes": {
                k: {"attributes": v}
                for k, v in [
                    ("StartNode", []),
                    ("Generic_Normal_Int", [{"id": 10, "value": 5}]),
                    ("Generic_Socket", []),
                    ("Generic_Magic_Armor", [{"id": 483, "value": 0.015}]),
                ]
            },
            "paragonGlyphs": {"g": {"affixes": []}},
        }
        raw = dict(
            id="x",
            glyph="g",
            glyphLevel=100,
            rotation=0,
            position=dict(x=0, y=0),
            nodes=[283, 262, 241, 220, 199, 178, 157, 136],
        )
        self.b = Board(raw, game)

    def test_defense_limits(self):
        b = self.b
        for cap, gain in [(0, 0), (1.5, 5)]:
            sets, loc, _, glyphs = search([b], 2, 0, 1, True, cap)
            self.assertEqual(
                verify([b], sets, loc, 0, cap, glyphs)["Intelligence"], gain
            )
            if gain:
                with self.assertRaises(ValueError):
                    verify([b], sets, loc, 0)

    def test_corrupt_route(self):
        with self.assertRaises(ValueError):
            verify([self.b], [(self.b.y - {220}) | {261}], [(0, 0, 0)], 0)


if __name__ == "__main__":
    unittest.main()
