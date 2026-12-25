"""SPY midpoint vs fitted IV by time to expiry. Python 3.10+, standard library."""

import argparse
import csv
import hashlib
import io
import json
from collections import Counter, defaultdict
from datetime import date
from decimal import Decimal as D
from pathlib import Path
from statistics import median
from zipfile import ZipFile

SOURCE = "https://historicaldata.net/file/us_options_sample_2022H2.zip"
SHA256 = "8b502cce5d47ab28168547d1b0a750a075204bda7d233bb2c4ddfff58c3f9ac5"
BANDS = ("0", "1-7", "8-29", "30-60", "61-180", "181+")
AVAILABILITY = ("both", "midpoint_only", "fitted_only", "neither")
HERE = Path(__file__).resolve().parent


def band(days):
    if days < 0:
        raise ValueError("Expiration before quote date")
    for limit, label in zip((0, 7, 29, 60, 180), BANDS):
        if days <= limit:
            return label
    return BANDS[-1]


def near_spot(strike, close):
    """Inclusive 2% band, using decimal arithmetic at the boundaries."""
    if not close:
        return False
    spot = D(close)
    return spot > 0 and abs(D(strike) - spot) <= D("0.02") * spot


def classify(mid, fit, flag):
    # The flag belongs to the midpoint calculation only.
    if flag not in range(8) or bool(mid) != (flag in (0, 1)):
        raise ValueError("Unexpected midpoint availability for iv_flag")
    if mid and fit:
        return "both", 100 * abs(D(mid) - D(fit))
    if mid:
        return "midpoint_only", None
    return ("fitted_only" if fit else "neither"), None


def quantile(ordered, fraction):
    """Linear interpolation at (n - 1) * fraction. Input must be sorted."""
    if not ordered:
        return None
    index = (len(ordered) - 1) * D(fraction)
    i = int(index)
    if i == len(ordered) - 1:
        return ordered[i]
    return ordered[i] + (index - i) * (ordered[i + 1] - ordered[i])


def number(value):
    return None if value is None else float(round(value, 6))


class Bucket:
    def __init__(self):
        self.counts = Counter()
        self.gaps = []

    def add(self, kind, gap):
        self.counts[kind] += 1
        if gap is not None:
            self.gaps.append(gap)

    def summary(self):
        ordered = sorted(self.gaps)
        return {
            "rows": sum(self.counts.values()),
            **{k: self.counts[k] for k in AVAILABILITY},
            "median_pp": number(quantile(ordered, "0.5")),
            "p90_pp": number(quantile(ordered, "0.9")),
        }


def verified_sessions(archive):
    digest = hashlib.sha256()
    with open(archive, "rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    if digest.hexdigest() != SHA256:
        raise ValueError("Sample ZIP changed. Check the source and version before comparing.")
    with ZipFile(archive) as source:
        manifest = json.loads(source.read("day_by_date/manifest.json"))
        files = manifest["files"]
        if len({entry["name"] for entry in files}) != len(files) or len(files) != 127:
            raise ValueError("Expected 127 distinct daily files")
        for entry in files:
            raw = source.read("day_by_date/" + entry["name"])
            if len(raw) != entry["bytes"] or hashlib.sha256(raw).hexdigest() != entry["sha256"]:
                raise ValueError(f"Invalid member: {entry['name']}")
            reader = csv.reader(io.StringIO(raw.decode("utf-8-sig")))
            if next(reader) != manifest["columns"]:
                raise ValueError(f"Invalid header: {entry['name']}")
            yield entry, manifest["columns"], reader


def compare_days(differences):
    return {
        "matched_sessions": len(differences),
        "short_larger": sum(x > 0 for x in differences),
        "tied": sum(x == 0 for x in differences),
        "long_larger": sum(x < 0 for x in differences),
        "median_short_minus_long_pp": number(median(differences)) if differences else None,
    }


def analyze(archive):
    all_spy = Bucket()
    pooled = {scope: {b: Bucket() for b in BANDS} for scope in ("all_strikes", "near_spot")}
    days = []
    differences = []
    flags = Counter()
    scanned = missing_spot = 0
    for entry, fields, reader in verified_sessions(archive):
        ticker, quoted, expires, strike, close, mid, fit, flag = map(fields.index, (
            "underlying", "quote_date", "expiration", "strike", "underlying_close",
            "iv", "iv_surface", "iv_flag"
        ))
        stamp = entry["name"][:10]
        trade_day = date.fromisoformat(stamp)
        days.append(stamp)
        expirations = {}
        by_day = defaultdict(list)
        n = 0
        for n, row in enumerate(reader, 1):
            if row[ticker] != "SPY":
                continue
            if row[quoted] != stamp:
                raise ValueError("Quote date differs from file date")
            expiry = row[expires]
            if expiry not in expirations:
                expirations[expiry] = band((date.fromisoformat(expiry) - trade_day).days)
            label = expirations[expiry]
            flags[row[flag]] += 1
            kind, gap = classify(row[mid].strip(), row[fit].strip(), int(row[flag]))
            all_spy.add(kind, gap)
            pooled["all_strikes"][label].add(kind, gap)
            if not row[close] or D(row[close]) <= 0:
                missing_spot += 1
            elif near_spot(row[strike], row[close]):
                pooled["near_spot"][label].add(kind, gap)
                if gap is not None and label in ("1-7", "30-60"):
                    by_day[label].append(gap)
        if n != entry["rows"]:
            raise ValueError(f"Wrong row count for {stamp}")
        scanned += n
        if by_day["1-7"] and by_day["30-60"]:
            differences.append(median(by_day["1-7"]) - median(by_day["30-60"]))
    return {
        "source": SOURCE, "sha256": SHA256, "underlying": "SPY",
        "first": min(days), "last": max(days), "sessions": len(days),
        "file_rows_all_underlyings": scanned, "spy": all_spy.summary(),
        "spy_without_valid_spot": missing_spot, "spy_iv_flags": dict(sorted(flags.items())),
        "gap_unit": "percentage points of annualized IV",
        "near_spot_definition": "abs(strike / underlying_close - 1) <= 0.02",
        "calendar_days_to_expiration": {
            key: {b: bucket.summary() for b, bucket in groups.items()}
            for key, groups in pooled.items()
        },
        "near_spot_daily_medians_1_7_vs_30_60": compare_days(differences),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("--write", action="store_true", help="Regenerate results.json and figure.svg")
    args = parser.parse_args()
    result = analyze(args.archive)
    from chart import render
    artifacts = {"results.json": json.dumps(result, indent=2) + "\n", "figure.svg": render(result)}
    for name, text in artifacts.items():
        if args.write:
            (HERE / name).write_bytes(text.encode("utf-8"))
        elif text != (HERE / name).read_text(encoding="utf-8"):
            raise SystemExit(f"Mismatch in {name}")
    print("Wrote" if args.write else "Verified", ", ".join(artifacts))
    print(result["near_spot_daily_medians_1_7_vs_30_60"])


if __name__ == "__main__":
    main()
