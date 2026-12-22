"""Compare explicitly paired, fictional or user-supplied futures fills locally.

Educational arithmetic only: no signals, broker connection, market data, or orders.
"""
import argparse
import csv
import re
import sys
from decimal import Decimal, InvalidOperation
from pathlib import Path

FIELDS = ("fill_id", "symbol", "side", "expected_price", "actual_price", "contracts")
OUTPUT_FIELDS = ("fill_id", "symbol", "side", "adverse_ticks", "adverse_dollars")
TICK = Decimal("0.25")
FILL_ID = re.compile(r"[A-Za-z0-9_][A-Za-z0-9_.:/-]{0,127}")
DOLLARS_PER_POINT = {"MNQ": Decimal("2"), "NQ": Decimal("20")}


def _price(value):
    """Return a finite, positive outright-contract quarter-point price."""
    try:
        price = Decimal(value)
        if price.is_finite() and 0 < price <= 1_000_000 and price % TICK == 0:
            return price
    except (InvalidOperation, TypeError, ValueError):
        pass
    raise ValueError("Prices must be positive quarter-point prices up to 1,000,000.")


def compare(rows):
    """Return one signed price discrepancy per already-matched input row."""
    seen = set()
    results = []
    for line, row in enumerate(rows, start=2):
        try:
            if None in row or any(
                not isinstance(row.get(field), str) or not row[field].strip()
                for field in FIELDS
            ):
                raise ValueError("Missing required values or extra unlabelled columns.")
            key = row["fill_id"].strip()
            # Restrict exported identifiers to plain, spreadsheet-safe characters.
            # Never silently rewrite an ID to make unsafe input acceptable.
            if not FILL_ID.fullmatch(key):
                raise ValueError("fill_id must be 1–128 safe ASCII characters (letters, "
                                 "digits, underscore, dot, colon, slash, or hyphen), "
                                 "starting with a letter, digit, or underscore.")
            side = row["side"].strip().lower()
            symbol = row["symbol"].strip().upper()
            if key in seen:
                raise ValueError("Duplicate fill_id.")
            if side not in ("buy", "sell") or symbol not in DOLLARS_PER_POINT:
                raise ValueError("Side must be buy/sell and symbol must be MNQ/NQ.")

            expected = _price(row["expected_price"])
            actual = _price(row["actual_price"])
            try:
                quantity = int(row["contracts"])
            except ValueError:
                raise ValueError("Contracts must be a whole number from 1 to 10,000.")
            if not 1 <= quantity <= 10_000:
                raise ValueError("Contracts must be a whole number from 1 to 10,000.")

            adverse_points = actual - expected if side == "buy" else expected - actual
            adverse_ticks = int(adverse_points / TICK)
            adverse_dollars = Decimal(adverse_ticks) * TICK * quantity * DOLLARS_PER_POINT[symbol]
            results.append({
                "fill_id": key,
                "symbol": symbol,
                "side": side,
                "adverse_ticks": str(adverse_ticks),
                "adverse_dollars": f"{adverse_dollars:.2f}",
            })
            seen.add(key)
        except ValueError as exc:
            raise ValueError(f"Data row {line - 1}: {exc}") from None
    return results


def read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as source:
        reader = csv.DictReader(source, strict=True)
        headers = reader.fieldnames or []
        if len(headers) != len(set(headers)):
            raise ValueError("Duplicate CSV column names.")
        missing = [field for field in FIELDS if field not in headers]
        if missing:
            raise ValueError("Missing CSV columns: " + ", ".join(missing))
        return compare(reader)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv_path", type=Path, help="Local CSV of already-matched fills")
    args = parser.parse_args(argv)
    try:
        results = read_csv(args.csv_path)
    except (OSError, UnicodeError, csv.Error, ValueError) as exc:
        parser.exit(2, f"Input error: {exc}\n")
    # Validate every row before writing anything to stdout.
    writer = csv.DictWriter(sys.stdout, fieldnames=OUTPUT_FIELDS)
    writer.writeheader()
    writer.writerows(results)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
