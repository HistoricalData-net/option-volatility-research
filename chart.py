"""Render the published figure from aggregate statistics using only Python."""

from html import escape

INK = "#102b47"
FAINT = "#4f6678"
BLUE = "#12649d"
ORANGE = "#bc4b22"
GRID = "#d9e3ea"


class Figure:
    def __init__(self, title, summary):
        self.nodes = [
            '<svg xmlns="http://www.w3.org/2000/svg" width="980" height="550" '
            'viewBox="0 0 980 550" role="img" aria-labelledby="t d">',
            f'<title id="t">{escape(title)}</title><desc id="d">{escape(summary)}</desc>',
            '<rect width="980" height="550" rx="16" fill="#f7fafc"/>',
            '<g font-family="Arial, Helvetica, sans-serif">',
        ]

    def text(self, x, y, value, size=17, color=INK, weight=400, align="start"):
        self.nodes.append(
            f'<text x="{x}" y="{y}" font-size="{size}" text-anchor="{align}" '
            f'font-weight="{weight}" fill="{color}">{escape(str(value))}</text>'
        )

    def line(self, x1, y1, x2, y2, color=GRID, width=1):
        self.nodes.append(
            f'<path d="M{x1} {y1} L{x2} {y2}" stroke="{color}" stroke-width="{width}"/>'
        )

    def dot(self, x, y, color):
        self.nodes.append(f'<circle cx="{x}" cy="{y}" r="7" fill="{color}"/>')

    def square(self, x, y, color):
        self.nodes.append(f'<rect x="{x-6.5}" y="{y-6.5}" width="13" height="13" fill="{color}"/>')

    def finish(self):
        return "\n".join(self.nodes + ["</g>", "</svg>", ""])


def render(result):
    title = "Where do midpoint and fitted IV differ most?"
    f = Figure(title, "SPY median absolute IV gaps by days to expiration and strike selection.")
    f.text(36, 39, "HISTORICALDATA.NET    /    OPTIONS RESEARCH", 15, BLUE, 700)
    f.text(944, 39, "JUL – DEC 2022", 15, FAINT, 700, "end")
    f.text(36, 86, title, 32, INK, 700)
    f.text(36, 118, "SPY calls and puts  ·  Median absolute gap in percentage points of annualized IV", 19, FAINT)
    f.dot(43, 155, BLUE)
    f.text(60, 161, "All strikes", 17, BLUE, 700)
    f.square(208, 155, ORANGE)
    f.text(225, 161, "Strikes within 2% of spot", 17, ORANGE, 700)
    f.line(36, 181, 944, 181)
    f.text(36, 211, "Days left", 16, FAINT, 700)
    f.text(810, 211, "All", 16, BLUE, 700, "end")
    f.text(944, 211, "Near spot", 16, ORANGE, 700, "end")
    for tick in range(7):
        x = 170 + 86 * tick
        f.text(x, 211, f"{tick/20:.2f}", 15, FAINT, 400, "middle")
        f.line(x, 222, x, 452)
    groups = result["calendar_days_to_expiration"]
    for i, label in enumerate(("1-7", "8-29", "30-60", "61-180", "181+")):
        y = 244 + 46 * i
        a, b = (groups[scope][label]["median_pp"] for scope in ("all_strikes", "near_spot"))
        f.text(36, y + 6, label.replace("-", "–"), 18, INK, 700)
        for value, offset, mark, color, edge in (
            (a, -7, f.dot, BLUE, 810), (b, 7, f.square, ORANGE, 944)
        ):
            x = round(170 + value * 1720, 2)
            f.line(170, y + offset, x, y + offset, color, 3)
            mark(x, y + offset, color)
            f.text(edge, y + 6, f"{value:.4f}", 18, color, 700, "end")
    f.line(36, 469, 944, 469)
    f.text(36, 501, "Only rows with both IV values enter the medians. No expiration-day rows had a pair.", 17)
    f.text(36, 529, "Source: HistoricalData.net free options sample  /  127 sessions  /  891,120 paired SPY rows", 15, FAINT)
    return f.finish()
