import unittest
from dataclasses import replace
import mechanics as m
import optimizer as w


class TestCombat(unittest.TestCase):
    def test_no_double_count(self):
        self.assertEqual(m.Combat().report(True)["vulnerable"], 1)
        self.assertAlmostEqual(
            m.Combat(cry_interval=6).report(True)["vulnerable"], 13 / 15
        )
        self.assertAlmostEqual(
            m.Combat(cry_interval=6, exploit_interval=6).report(True)["vulnerable"],
            5 / 6,
        )

    def test_lock_and_floor(self):
        c = m.Combat(vulnerable_mod=False)
        self.assertFalse(c.legal(False))
        self.assertEqual(
            len(m.optimize(c, "balanced", endgame=True)["alternatives"]), 1
        )
        with self.assertRaises(ValueError):
            m.optimize(replace(c, min_vulnerable=0.7), "balanced", endgame=True)

    def test_effects_and_threshold(self):
        c = m.Combat(crit=0, cry_interval=8, wrath_uptime=0.5, charge=0.6)
        self.assertAlmostEqual(c.report(False)["berserk"], 0.75)
        self.assertEqual(c.report(False)["crusher_charge"], 0.3)
        self.assertEqual(
            replace(c, overpower_mod=False).report(True)["crusher_charge"], 0
        )
        self.assertEqual(c.factors({"愤怒"}, False)[1][288], 0)
        rows = m.original()
        rows[1]["nodes"] = []
        with self.assertRaises(ValueError):
            c.score(rows)

    def test_full_equivalence(self):
        for name, preset in w.load("examples").items():
            r = m.optimize(m.Combat(), name)
            for k, v in preset["scores"].items():
                self.assertAlmostEqual(r["gains"][k], v)

    def test_switch(self):
        c = m.Combat(cry_interval=6, crit=0.9, wrath_uptime=0.8, charge=0.5)
        self.assertTrue(m.has_exploit(m.optimize(c, "balanced")["rows"]))
        self.assertFalse(
            m.has_exploit(m.optimize(replace(c, cry_interval=5), "balanced")["rows"])
        )
        self.assertFalse(
            m.has_exploit(
                m.optimize(replace(c, vulnerable_factor=1.2), "balanced")["rows"]
            )
        )

    def test_imported_sources(self):
        d = {
            "items": {
                "1": {
                    "sockets": ["Rune_Condition_Bomb", "Rune_Effect_Barbarian_WarCry"]
                }
            }
        }
        p = {
            "items": {"4": 1},
            "skillTree": {"steps": [{"data": [474, 399, 706, 471, 796]}]},
            "skillBar": ["Barbarian_WarCry", "Barbarian_WrathoftheBerserker"],
        }
        self.assertTrue(all(m.detect(d, p).values()))
        p["skillTree"]["steps"][0]["data"].remove(706)
        self.assertFalse(m.detect(d, p)["vulnerable"])
