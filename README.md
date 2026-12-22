# Charts to Alpha — Fill Comparison

**Did your modeled trade get the same price as the actual fill?**

Fill Comparison is a small, free-to-run Python utility for learning how to compare a modeled fill with another explicitly matched execution. It helps you spot price discrepancies on MNQ and NQ futures without requiring a statistics background or any paid software. The included records are entirely fictional.

## Start here

1. Install Python 3.10 or newer if you do not already have it.
2. Download or clone the repository, then open a terminal in its folder.
3. Run:

```bash
python fill_compare.py synthetic_fills.csv
```

On Windows, use `py -3 fill_compare.py synthetic_fills.csv` if the Python launcher is installed. On systems where Python is named `python3`, substitute that command. Nothing needs to be installed from a package registry.

## Understand the result

Imagine your modeled buy price was 20,000, but your matched actual fill was 20,000.50. You paid an extra half point. For two MNQ contracts, the extra cost is $2.

| Fictional pair | Symbol | Side | Expected | Actual | Contracts | Adverse ticks per contract | Adverse dollars total |
|---|---|---|---:|---:|---:|---:|---:|
| A | MNQ | Buy | 20,000 | 20,000.50 | 2 | 2 | $2.00 |
| B | NQ | Sell | 20,000 | 19,999.75 | 1 | 1 | $5.00 |
| C | MNQ | Sell | 20,000 | 20,000.25 | 1 | -1 | -$0.50 |

**Positive values mean worse prices relative to the modeled reference. Negative values mean better prices.** A sell at a higher price has a favorable discrepancy, which explains the negative value in row C. These are differences in execution price, not trade profits or losses.

Try changing only the contract quantity in a copy of the fictional CSV. Ticks per contract should stay the same while total dollars change.

## Apply it to already-matched records

The CSV requires the following columns:

| Column | Meaning |
|---|---|
| `fill_id` | Unique, safe text ID for a pair you have already matched |
| `symbol` | MNQ or NQ |
| `side` | buy or sell |
| `expected_price` | Reference fill price |
| `actual_price` | Matched comparison fill price |
| `contracts` | Same whole-contract quantity on both sides, 1–10,000 |

Fill IDs must contain 1–128 ASCII letters, digits, underscores, dots, colons, slashes or hyphens after trimming surrounding whitespace. Start each ID with a letter, digit or underscore. Formula-like or otherwise unsafe identifiers are rejected; if your broker IDs do not fit this format, assign your own unique, safe IDs to already-matched pairs and keep the mapping locally.

Prices must be positive whole multiples of a quarter point and at most 1,000,000. Provide a CSV saved locally; other named columns are ignored. Do not upload real brokerage logs to GitHub. If an order is missing or the matched quantities differ, investigate separately rather than forcing it into the comparison.

Save output to a **different** filename if desired. If you open the output in a spreadsheet, import fill IDs as plain text to preserve identifiers such as leading zeros. This tool validates accepted IDs but does not sanitize arbitrary brokerage logs or guarantee safety in every spreadsheet application:

```bash
python fill_compare.py synthetic_fills.csv > comparison.csv
```

## Investigate the method

- Buy discrepancy in points = actual minus expected.
- Sell discrepancy in points = expected minus actual.
- Adverse ticks per contract = discrepancy in points divided by 0.25.
- Total adverse dollars = adverse ticks × dollars per tick × contracts.

For the outright futures contracts, CME lists these specifications:

| Contract | Dollar value per point | Dollar value per tick |
|---|---:|---:|
| MNQ | $2 | $0.50 |
| NQ | $20 | $5 |

Sources: [CME MNQ specifications](https://www.cmegroup.com/markets/equities/nasdaq/micro-e-mini-nasdaq-100/specs) and [CME NQ specifications](https://www.cmegroup.com/markets/equities/nasdaq/e-mini-nasdaq-100/specs). Reviewed December 22, 2026; recheck before use. Calendar spreads and other products are outside scope.

Test the arithmetic and input handling:

```bash
python -m unittest -v
```

## Limitations

This is a narrow educational reconciliation example, not a trading strategy or a complete backtest audit. It compares only pairs you have already matched and excludes fees, missing or unmatched orders, latency, market depth, queue position and other execution assumptions. Discrepancies do not by themselves diagnose lookahead bias, measure profitability or establish a trading edge. No strategy signals, broker connection, live market data or order execution are included.

For more free plain-language resources, visit [Charts to Alpha](https://chartstoalpha.com/).

Educational use only; no personalized investment advice or performance guarantees.

## License

The Fill Comparison utility and accompanying files in this repository are available under the [MIT License](LICENSE). This license does not apply to separate Charts to Alpha products, website content, or proprietary research not included in this repository.

**Charts to Alpha** — Built by a trader. For everyday traders.
