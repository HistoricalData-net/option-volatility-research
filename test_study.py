"""Offline tests. No market data or network calls required."""

import json
import tempfile
import unittest
from decimal import Decimal as D
from pathlib import Path
from xml.etree import ElementTree

import chart
import study


class TestVolatility(unittest.TestCase):
    def test_days_left(self):
        cases = {0: "0", 1: "1-7", 7: "1-7", 8: "8-29", 29: "8-29",
                 30: "30-60", 60: "30-60", 61: "61-180", 180: "61-180", 181: "181+"}
        for day, label in cases.items():
            self.assertEqual(study.band(day), label)
        with self.assertRaises(ValueError):
            study.band(-1)

    def test_inclusive_moneyness(self):
        self.assertTrue(study.near_spot("98", "100"))
        self.assertTrue(study.near_spot("102", "100"))
        self.assertFalse(study.near_spot("102.01", "100"))
        for close in ("", "0", "-10"):
            self.assertFalse(study.near_spot("100", close))

    def test_availability_and_units(self):
        self.assertEqual(study.classify("0.20", "0.211", 0), ("both", D("1.1")))
        self.assertEqual(study.classify("0", "0", 1), ("both", D("0")))
        self.assertEqual(study.classify("", "0.2", 2), ("fitted_only", None))
        self.assertEqual(study.classify("0.2", "", 0), ("midpoint_only", None))
        self.assertEqual(study.classify("", "", 6), ("neither", None))
        for args in [("", "", 0), ("0.2", "", 2), ("", "", 8)]:
            with self.assertRaises(ValueError):
                study.classify(*args)

    def test_quantiles(self):
        self.assertIsNone(study.quantile([], "0.5"))
        self.assertEqual(study.quantile([D(1)], "0.9"), D(1))
        self.assertEqual(study.quantile([D(1), D(4)], "0.9"), D("3.7"))
        self.assertEqual(study.quantile([D(1), D(4)], "0.5"), D("2.5"))

    def test_sessions_get_one_vote(self):
        result = study.compare_days([D("0.1"), D("-0.1"), D("0.2"), D("0")])
        self.assertEqual(result["short_larger"], 2)
        self.assertEqual(result["tied"], 1)
        self.assertEqual(result["median_short_minus_long_pp"], 0.05)

    def test_unrecognized_archive(self):
        with tempfile.TemporaryDirectory() as tmp:
            archive = Path(tmp) / "wrong.zip"
            archive.write_bytes(b"unverified")
            with self.assertRaisesRegex(ValueError, "Sample ZIP changed"):
                study.analyze(archive)

    def test_reference_accounting_and_chart(self):
        result = json.loads((study.HERE / "results.json").read_text())
        self.assertEqual(result["sha256"], study.SHA256)
        self.assertEqual(sum(result["spy_iv_flags"].values()), result["spy"]["rows"])
        groups = result["calendar_days_to_expiration"]
        for rows in groups.values():
            for row in rows.values():
                self.assertEqual(row["rows"], sum(row[k] for k in study.AVAILABILITY))
                if row["both"] == 0:
                    self.assertIsNone(row["median_pp"])
        for key in ("rows", *study.AVAILABILITY):
            self.assertEqual(sum(r[key] for r in groups["all_strikes"].values()), result["spy"][key])
        for band, row in groups["near_spot"].items():
            self.assertLessEqual(row["both"], groups["all_strikes"][band]["both"])
        figure = chart.render(result)
        ElementTree.fromstring(figure)
        self.assertEqual(figure, (study.HERE / "figure.svg").read_text(encoding="utf-8"))
