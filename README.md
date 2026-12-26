# SPY options: midpoint IV vs fitted IV by time to expiration

For SPY options with **1–7 calendar days** to expiration, the median absolute gap between midpoint IV and fitted IV was **0.1512 percentage points** across 75,292 paired contract-days. Among the 13,414 pairs with strikes within 2% of spot, the median was **0.0510 points**. Both results use the same 127 sessions, July 1–December 30, 2022.

**[When midpoint IV is missing](iv-fields/README.md)** · See how `iv_flag` relates to fitted IV availability for 1,086,492 SPY contract-days.

[![Open in Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/HistoricalData-net/option-volatility-research/blob/v1.1.0/spx-surface.ipynb) [Build an SPX volatility surface with Python](spx-surface.ipynb). Choose **Runtime → Run all**. The notebook reads the free samples directly. No local installation or data API key is required.

[Cite this release](CITATION.md) · [BibTeX](citation.bib) · [Version 1.1.0](https://github.com/HistoricalData-net/option-volatility-research/releases/tag/v1.1.0) · [DOI 10.5281/zenodo.25645672](https://doi.org/10.5281/zenodo.25645672)

[Explore strike filters in Jupyter](explore.ipynb) · [Download the free options ZIP](https://historicaldata.net/file/us_options_sample_2022H2.zip) · [Results in JSON](results.json) · [Reproduce the study](#reproduce-the-study)

![Median absolute IV gap across five expiry bands. Restricting strikes to within 2% of spot changes the short-dated median most.](figure.svg)

## Why check strike selection?

A backtest that swaps one IV field for the other can change **which contracts qualify** as well as the numerical input to a model. Start with identical contract-days when comparing values. Run a separate comparison if you also want to admit contracts with only a fitted value.

In the [HistoricalData.net options sample](https://historicaldata.net/samples.html), `iv` is the annualized IV implied by the contract's quoted midpoint. `iv_surface` is a fitted estimate at the strike and expiration. `iv_flag` describes the midpoint calculation only. The [field guide](https://historicaldata.net/midpoint-iv-vs-fitted-iv.html) explains how to use each field.

## Results

One row represents one contract on one quote date. The two strike selections overlap. Counts show **paired rows / eligible rows** before dropping missing IVs. P90 is the 90th percentile of the absolute gap. All gaps are in percentage points of annualized volatility.

| Days left | All strikes, pairs / rows | Median | P90 | Within 2%, pairs / rows | Median | P90 |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 0 | 0 / 28,216 | — | — | 0 / 2,890 | — | — |
| 1–7 | 75,292 / 131,354 | 0.1512 | 4.2253 | 13,414 / 13,554 | 0.0510 | 0.3228 |
| 8–29 | 226,813 / 271,510 | 0.0631 | 0.9690 | 31,698 / 31,698 | 0.0412 | 0.1295 |
| 30–60 | 136,914 / 153,552 | 0.0504 | 0.5391 | 17,208 / 17,244 | 0.0382 | 0.1274 |
| 61–180 | 196,049 / 224,392 | 0.0810 | 0.6843 | 13,116 / 13,116 | 0.0851 | 0.2135 |
| 181+ | 256,052 / 277,468 | 0.2727 | 1.5436 | 15,138 / 15,138 | 0.2661 | 0.5718 |

**The strike filter matters most at the short end in this sample.** For expirations of 181 days or more, the median changed only from 0.2727 to 0.2661. For 61–180 days, it rose slightly. The largest pooled median occurred in the longest band under both selections.

**What if each day gets one vote?** For each session, subtract the 30–60 day near-spot median from the 1–7 day near-spot median. The short-dated median was larger in 72 of 127 sessions and smaller in 55. The median daily difference was +0.0088 points. The pooled medians above give more weight to sessions with more eligible pairs.

## Check the denominator

The script scanned 4,294,301 rows in 127 daily files. Of the 1,086,492 SPY rows, 891,120 had both values, 2,914 had midpoint IV only, 115,346 had fitted IV only and 77,112 had neither. The pooled paired median was **0.1149** and P90 was **1.1794**. All 28,216 expiration-day SPY rows lacked a pair under this archive's daily convention. Their gap is undefined.

1. Select `underlying == "SPY"`, pooling calls and puts. Subtract `quote_date` from `expiration` in calendar days.
2. Keep all strikes in one panel. In the other, require a positive `underlying_close` and `abs(strike / underlying_close − 1) ≤ 0.02`. All SPY rows had a valid underlying close. This is a spot-based filter and does not use a forward price or option delta.
3. Count each IV field independently. For paired observations compute `100 × abs(iv_surface − iv)`. For example, 0.205 versus 0.200 gives 0.5 percentage points. Preserve blanks as missing and numeric zeros as observed.
4. Sort the paired gaps in each group and interpolate linearly at zero-based position `(n − 1) × p` for `p = 0.5` and `0.9`. Round only after aggregation.

The comparison covers one ETF and six months. Contract-days can repeat the same strike or contract across dates. Liquidity, strike composition and availability all vary across groups. These descriptive gaps cannot rank pricing accuracy, show executable prices or establish which input improves strategy returns.

## Reproduce the study

Use Python 3.10+ with the standard library. Download this repository and the [250 MB sample](https://historicaldata.net/file/us_options_sample_2022H2.zip). From the repository directory, pass the path to the unopened ZIP.

```bash
python -m unittest -v
python study.py us_options_sample_2022H2.zip
```

[study.py](study.py) verifies the archive SHA-256, member hashes, headers and row counts. It recomputes [results.json](results.json) and [figure.svg](figure.svg) in memory and checks both against the published files. Add `--write` to regenerate them locally. A changed archive fails the version check. The expected SHA-256 is recorded in the JSON and the script.

The [notebook](explore.ipynb) runs independently. It repeats the 1–7 day calculation at 1%, 2%, 5% and 10% from spot. If the ZIP is absent it downloads it into memory and verifies its hash.

**Source and reuse.** Data from [HistoricalData.net](https://historicaldata.net/options.html), US options sample, July–December 2022. See [citation metadata](CITATION.cff). The [MIT license](LICENSE) covers the code. The data are available separately under the [data license](https://historicaldata.net/terms.html#license). No raw quotes are included.
