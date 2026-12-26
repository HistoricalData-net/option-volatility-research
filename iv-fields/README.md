# When midpoint IV is missing

**Of 192,458 SPY contract-days without midpoint IV, 115,346 (59.9%) had a fitted estimate.** The other 77,112 had neither. This counts field availability in the HistoricalData.net sample across 127 sessions from July 1 through December 30, 2022. It does not measure accuracy, liquidity or full-archive coverage.

[Run a single SPXW day in Colab](https://colab.research.google.com/github/HistoricalData-net/option-volatility-research/blob/v1.1.0/spx-surface.ipynb) · [Audit the 127 sessions](audit.py) · [Counts by flag (JSON)](iv-flags.json) · [Cite the study](../CITATION.md)

![SPY contract-days without midpoint IV. The fitted IV availability rate varies from 29.8% with no usable midpoint to 99.3% below the model bound.](availability.svg)

## Choose the field for the question

| Question | What to read | What to keep separate |
| --- | --- | --- |
| What volatility does this contract's quote imply? | Use `iv`, solved from the bid–ask midpoint. Retain flags 0 and 1 separately to see which forward was used. | A midpoint is a reference price. Check bid and ask directly when modeling fills. |
| Why is the value missing? | Read `iv_flag` before filtering. Compare the distribution of flags across dates or strikes. | The flag describes the midpoint solve only. It does not grade the surface. |
| How does volatility vary across strikes? | Use populated `iv_surface` values at a fixed root, date, expiry and settlement convention. | Keep fitted estimates labeled. A fitted IV does not recreate a missing midpoint, quote or Greek. |
| How different are the two inputs? | Require both fields. Compute `100 × abs(iv_surface − iv)` in volatility points. | Report the pair count. Dropping all rows with a blank midpoint changes which strikes you study. |

## Count before dropping blanks

Each row is one contract on one date, including calls, puts and expiration dates. The same contract can appear on several dates. The full file scan covered 4,294,301 rows across KO, SPX, SPXW, SPY and TSLA. All percentages below use the SPY subset.

| Midpoint | Fit | SPY contract-days | Share of 1,086,492 |
| --- | --- | ---: | ---: |
| Present | Present | 891,120 | 82.02% |
| Present | Missing | 2,914 | 0.27% |
| Missing | Present | 115,346 | 10.62% |
| Missing | Missing | 77,112 | 7.10% |

Percentages are rounded separately. A midpoint study has 894,034 available observations. A fitted-surface study has 1,006,466. For paired comparisons the eligible count falls to 891,120. Among those pairs the median absolute difference is 0.1149 volatility points. [See the expiry and strike breakdown](../README.md#check-the-denominator).

### What each midpoint status means

| `iv_flag` | Midpoint calculation | SPY rows | With `iv_surface` |
| ---: | --- | ---: | ---: |
| 0 | Solved with a parity forward | 894,034 | 891,120 |
| 1 | Solved with a fallback forward | 0 | 0 |
| 2 | No usable midpoint | 68,728 | 20,507 |
| 3 | Price below the model bound | 95,457 | 94,782 |
| 4 | Numerical failure | 0 | 0 |
| 5 | Price above the model value at 500% volatility | 57 | 57 |
| 6 | No remaining time under the daily convention | 28,216 | 0 |
| 7 | Missing or unsupported inputs | 0 | 0 |

**Why check both columns?** Of the SPY rows with flag 3, 99.3% have a fit. For flag 2 it is 29.8%. These conditional rates are specific to this sample. A zero-row group has no estimated rate. Even the flag 6 result is specific to SPY. Across all five roots, 1,787 of 97,666 flag 6 rows have a fit. For positive-time research, apply a separate time-to-expiry filter.

**Can I trade at the fit?** For 797,283 SPY observations with fitted IV and both bid and ask IVs in ascending or equal order, 139,741 (17.53%) had a fit strictly outside that interval. We compare the stored decimals directly, including endpoints inside the interval. The fitted estimate describes the chain and need not lie between the two quote-derived values. This check does not measure execution quality.

## Use the fields in Python

This function takes a CSV row from `csv.DictReader`. Both IVs are annualized decimals. A value of 0.20 means 20%. The example keeps the two estimates separate.

```python
def research_fields(row):
    flag = int(row["iv_flag"])
    mid = float(row["iv"]) if row["iv"].strip() else None
    fit = float(row["iv_surface"]) if row["iv_surface"].strip() else None
    if flag not in range(8) or (mid is not None) != (flag in (0, 1)):
        raise ValueError("Unexpected midpoint status")
    gap = None if mid is None or fit is None else 100 * abs(fit - mid)
    return {"midpoint": mid, "flag": flag, "fitted": fit, "gap_pp": gap}
```

## Reproduce the chart and counts

Download the [current US options sample](https://historicaldata.net/file/us_options_sample_2022H2.zip) and keep the ZIP intact. From the repository root, run these commands with Python 3.10+.

```bash
python -m unittest discover -s iv-fields -v
python iv-fields/audit.py us_options_sample_2022H2.zip
python iv-fields/plot_flags.py
```

The first command checks missing values, numeric zero, status consistency, totals and chart output. The second verifies the archive, member hashes, row counts, dates and schema, then checks the counts against [the recorded audit](iv-flags.json) and the parent study. Use `--write` to regenerate the audit. The last command draws the SVG from the aggregate counts. The separate [SPXW notebook](../spx-surface.ipynb) uses one session to illustrate the workflow, with its own denominators.

[IV methodology](https://historicaldata.net/methodology.html#iv-surface) · [Field definitions](https://historicaldata.net/options.html#iv-fields) · [Data license](https://historicaldata.net/terms.html#license)
