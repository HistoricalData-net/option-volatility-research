"""Count IV availability by midpoint status. Run with the current H2 2022 sample ZIP."""
import argparse
import json
from collections import Counter
from decimal import Decimal
from pathlib import Path

import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from study import verified_sessions, SHA256, SOURCE

HERE = Path(__file__).resolve().parent
LABELS = ("Parity forward", "Fallback forward", "No usable midpoint", "Below model bound",
          "Numerical failure", "Above 500% model price", "No time left", "Missing or unsupported inputs")
KINDS = ("both", "midpoint_only", "fitted_only", "neither")


def availability(iv, flag, surface):
    """CSV inputs are strings. A numeric zero is an observed value."""
    mid, fit = bool(iv.strip()), bool(surface.strip())
    if flag not in range(8) or mid != (flag in (0, 1)):
        raise ValueError("Check the midpoint field and status")
    if mid:
        return "both" if fit else "midpoint_only"
    return "fitted_only" if fit else "neither"


def summarize(counts):
    result = {}
    for flag, label in enumerate(LABELS):
        row = {key: counts[flag, key] for key in KINDS}
        result[str(flag)] = dict(status=label, rows=sum(row.values()), **row)
    totals = {k: sum(row[k] for row in result.values()) for k in KINDS}
    return dict(rows=sum(totals.values()), **totals, by_flag=result)


def audit(archive):
    counts = {k: Counter() for k in ("all", "SPY")}
    roots = Counter()
    dates = []
    comparable = outside = 0
    for entry, fields, rows in verified_sessions(archive):
        u, q, m, f, s, b, a = map(fields.index, (
            "underlying", "quote_date", "iv", "iv_flag", "iv_surface", "iv_bid", "iv_ask"))
        dates.append(entry["name"][:10])
        n = 0
        for n, row in enumerate(rows, 1):
            if row[q] != dates[-1]:
                raise ValueError("Unexpected quote date")
            root, flag = row[u], int(row[f])
            kind = availability(row[m], flag, row[s])
            counts["all"][flag, kind] += 1
            roots[root] += 1
            if root == "SPY":
                counts["SPY"][flag, kind] += 1
                if row[b] and row[a] and row[s]:
                    low, high, fit = Decimal(row[b]), Decimal(row[a]), Decimal(row[s])
                    if low <= high:
                        comparable += 1
                        outside += int(not low <= fit <= high)
        if n != entry["rows"]:
            raise ValueError("Wrong daily count")
    return dict(source=SOURCE, sha256=SHA256, first=min(dates), last=max(dates),
                sessions=len(dates), unit="contract-day", rows_by_root=dict(sorted(roots.items())),
                **{k: summarize(v) for k, v in counts.items()},
                SPY_fitted_vs_ordered_bid_ask_iv=dict(comparable=comparable, outside=outside))


def check_reference(report):
    study = json.loads((HERE.parent / "results.json").read_bytes())
    if any(report["SPY"][k] != study["spy"][k] for k in (*KINDS, "rows")):
        raise ValueError("Availability differs from study.py")
    if any(r["rows"] != study["spy_iv_flags"].get(k, 0) for k, r in report["SPY"]["by_flag"].items()):
        raise ValueError("Midpoint status totals differ from study.py")
    if report["all"]["rows"] != study["file_rows_all_underlyings"]:
        raise ValueError("Archive size mismatch")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("zipfile", type=Path)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    out = audit(args.zipfile)
    check_reference(out)
    dest = HERE / "iv-flags.json"
    if args.write:
        dest.write_bytes((json.dumps(out, indent=2) + "\n").encode())
    elif json.loads(dest.read_bytes()) != out:
        raise SystemExit("Counts differ from iv-flags.json")
    print(json.dumps(out["SPY"], indent=2))
    print(out["SPY_fitted_vs_ordered_bid_ask_iv"])
