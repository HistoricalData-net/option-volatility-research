"""Generate the status chart from aggregate counts with Python 3.10+."""
import json
from pathlib import Path
from html import escape

HERE = Path(__file__).resolve().parent


def render(book):
    spy = book["SPY"]
    missing = spy["fitted_only"] + spy["neither"]
    title = "When midpoint IV is missing"
    desc = f"SPY, July to December 2022. Fitted IV is present on {spy['fitted_only']:,} of {missing:,} rows without midpoint IV."
    ink, slate, teal, line = "#132f46", "#405d70", "#00796e", "#deeaee"
    out = ['<svg xmlns="http://www.w3.org/2000/svg" width="960" height="554" viewBox="0 0 960 554" role="img" aria-labelledby="t d">',
           f'<title id="t">{title}</title><desc id="d">{desc}</desc>',
           '<rect width="960" height="554" rx="16" fill="#f7fafb"/>',
           '<g font-family="Arial, Helvetica, sans-serif">']

    def text(x, y, value, size=19, color=ink, weight=400, anchor="start"):
        out.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" font-weight="{weight}" text-anchor="{anchor}">{escape(str(value))}</text>')

    def bar(x, y, width, a, b, h):
        for w, color in ((width, line), (width*a/b, teal)):
            out.append(f'<rect x="{x}" y="{y}" width="{w:.3f}" height="{h}" rx="3" fill="{color}"/>')

    text(36, 38, "HISTORICALDATA.NET     /     SPY OPTIONS     /     JUL–DEC 2022", 15, teal, 700)
    text(36, 88, title, 36, ink, 700)
    text(36, 125, f"Fitted IV is available on {spy['fitted_only']:,} of {missing:,} contract-days without midpoint IV.", 21)
    bar(36, 151, 888, spy["fitted_only"], missing, 14)
    text(36, 193, f"{spy['fitted_only']/missing:.1%}   Fitted IV only", 18, teal, 700)
    text(924, 193, f"{spy['neither']/missing:.1%}   Neither IV", 18, slate, 700, "end")
    for x, heading, anchor in [(36, "iv_flag", "start"), (119, "Midpoint status", "start"), (453, "Fitted IV available", "start"), (924, "Rows with fit / total", "end")]:
        text(x, 249, heading, 16, slate, 700, anchor)
    for i,f in enumerate("2356"):
        obj = spy["by_flag"][f]
        a, b = obj["fitted_only"], obj["rows"]
        y = 293 + i*55
        text(54, y, f, 20, ink, 700)
        text(119, y, obj["status"])
        bar(453, y-14, 174, a, b, 14)
        text(710, y, f"{a/b:.1%}", 19, teal, 700, "end")
        text(924, y, f"{a:,} / {b:,}", 19, ink, 400, "end")
    text(36, 504, "Each row uses its own status count as the denominator. Flag 5 has only 57 observations.", 17, slate)
    text(36, 531, "The fit is a model estimate. Its presence says nothing about execution or forecast accuracy.", 17, slate)
    return "\n".join(out+["</g></svg>"])+"\n"


if __name__ == "__main__":
    stats = json.loads((HERE / "iv-flags.json").read_bytes())
    (HERE / "availability.svg").write_bytes(render(stats).encode())
