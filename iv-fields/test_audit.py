"""Run python -m unittest discover -s iv-fields from the repository root."""
import json
import unittest
from xml.etree import ElementTree

import audit
from plot_flags import render


class Fields(unittest.TestCase):
    def test_distinct_inputs(self):
        self.assertEqual(audit.availability("0", 0, "0.2"), "both")
        self.assertEqual(audit.availability("0.25", 1, " "), "midpoint_only")
        for flag in range(2, 8):
            self.assertEqual(audit.availability("", flag, "0"), "fitted_only")
            self.assertEqual(audit.availability(" ", flag, ""), "neither")

    def test_inconsistent_flag(self):
        for iv, flag in [("", 0), ("", 1), ("0.1", 3), ("", 8), ("", -1)]:
            with self.assertRaises(ValueError):
                audit.availability(iv, flag, "")

    def test_totals_and_chart(self):
        d = json.loads((audit.HERE / "iv-flags.json").read_bytes())
        audit.check_reference(d)
        for name in ("SPY", "all"):
            t = d[name]
            self.assertEqual(t["rows"], sum(t[k] for k in audit.KINDS))
            for k in audit.KINDS:
                self.assertEqual(t[k], sum(r[k] for r in t["by_flag"].values()))
        self.assertEqual(sum(d["rows_by_root"].values()), d["all"]["rows"])
        self.assertEqual(d["SPY"]["fitted_only"] + d["SPY"]["neither"], 192458)
        svg = render(d)
        ElementTree.fromstring(svg)
        self.assertEqual((audit.HERE / "availability.svg").read_text(encoding="utf8"), svg)
