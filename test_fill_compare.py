"""Standard-library tests for the educational fill comparison utility."""
import csv
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from fill_compare import compare, read_csv

HERE = Path(__file__).resolve().parent
BASE = {"fill_id": "a", "symbol": "MNQ", "side": "buy",
        "expected_price": "20000", "actual_price": "20000.50", "contracts": "2"}


class ComparisonTests(unittest.TestCase):
    def one(self, **changes):
        return compare([dict(BASE, **changes)])[0]

    def test_original_synthetic_examples(self):
        result = read_csv(HERE / "synthetic_fills.csv")
        self.assertEqual([(r["adverse_ticks"], r["adverse_dollars"]) for r in result],
                         [("2", "2.00"), ("1", "5.00"), ("-1", "-0.50")])

    def test_favorable_buy(self):
        self.assertEqual(self.one(actual_price="19999.75")["adverse_dollars"], "-1.00")

    def test_unchanged_fill(self):
        self.assertEqual(self.one(actual_price="20000")["adverse_dollars"], "0.00")

    def test_nq_contract_multiple(self):
        self.assertEqual(self.one(symbol="NQ", side="sell", contracts="3")["adverse_dollars"], "-30.00")

    def test_normalizes_case(self):
        self.assertEqual(self.one(symbol=" mnq ", side=" BUY ")["symbol"], "MNQ")

    def test_quantity_limits(self):
        for qty in ("0", "-1", "10001", "1.5", "NaN"):
            with self.subTest(qty=qty), self.assertRaises(ValueError):
                self.one(contracts=qty)

    def test_price_limits(self):
        for price in ("NaN", "Infinity", "-0.25", "0", "20000.01", "1000000.25", "abc"):
            with self.subTest(price=price), self.assertRaises(ValueError):
                self.one(actual_price=price)

    def test_safe_fill_id_is_preserved(self):
        result = self.one(fill_id="  ref_01:MNQ/2026-12.22  ")
        self.assertEqual(result["fill_id"], "ref_01:MNQ/2026-12.22")

    def test_unsafe_fill_ids_are_rejected(self):
        for key in ("=1+1", "+1", "-1", "@SUM", "＝1+1", "\t=1+1",
                    "a,b", "a\nb", 'a"b', "a" * 129):
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, "fill_id"):
                self.one(fill_id=key)

    def test_cli_fictional_output(self):
        result = subprocess.run([sys.executable, str(HERE / "fill_compare.py"),
                                 str(HERE / "synthetic_fills.csv")],
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "fill_id,symbol,side,adverse_ticks,adverse_dollars\n"
                         "fictional-A,MNQ,buy,2,2.00\n"
                         "fictional-B,NQ,sell,1,5.00\n"
                         "fictional-C,MNQ,sell,-1,-0.50\n")

    def test_duplicate_ids(self):
        with self.assertRaisesRegex(ValueError, "Duplicate fill_id"):
            compare([BASE, dict(BASE)])

    def test_missing_values(self):
        for field in BASE:
            with self.subTest(field=field), self.assertRaises(ValueError):
                self.one(**{field: ""})

    def test_invalid_symbol_and_side(self):
        for change in ({"symbol": "ES"}, {"side": "hold"}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                self.one(**change)

    def test_invalid_csv_has_no_partial_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "invalid.csv"
            p.write_text("fill_id,symbol,side,expected_price,actual_price,contracts\n"
                         "a,MNQ,buy,20000,20000.5,2\n"
                         "b,NQ,buy,20000,20000.5,0\n", encoding="utf-8")
            result = subprocess.run([sys.executable, str(HERE / "fill_compare.py"), str(p)],
                                    capture_output=True, text=True)
            self.assertEqual(result.returncode, 2)
            self.assertEqual(result.stdout, "")
            self.assertIn("Data row 2", result.stderr)

    def test_missing_headers(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "bad.csv"
            p.write_text("symbol,side\nMNQ,buy\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "Missing CSV columns"):
                read_csv(p)

    def test_extra_unlabelled_value(self):
        row = dict(BASE)
        row[None] = ["unexpected"]
        with self.assertRaises(ValueError):
            compare([row])

    def test_duplicate_csv_headers(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "duplicate.csv"
            p.write_text(",".join(list(BASE) + ["fill_id"]) + "\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "Duplicate CSV"):
                read_csv(p)


if __name__ == "__main__":
    unittest.main()
