from datetime import date, timedelta
from html import escape
from html.parser import HTMLParser
from pathlib import Path
import argparse
import xml.etree.ElementTree as ET

class Calendar(HTMLParser):
    def __init__(self):
        super().__init__()
        self.cells = {}
        self.tooltips = {}
        self.active = None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "td" and "data-date" in attrs:
            self.cells[attrs["id"]] = (date.fromisoformat(attrs["data-date"]), int(attrs["data-level"]))
        if tag == "tool-tip" and attrs.get("for", "").startswith("contribution-day-component-"):
            self.active = attrs["for"]
            self.tooltips[self.active] = ""

    def handle_endtag(self, tag):
        if tag == "tool-tip":
            self.active = None

    def handle_data(self, data):
        if self.active:
            self.tooltips[self.active] += data

parser = argparse.ArgumentParser(description="Render a GitHub contribution calendar as an SVG.")
parser.add_argument("calendar", type=Path)
parser.add_argument("output", type=Path)
args = parser.parse_args()

calendar = Calendar()
calendar.feed(args.calendar.read_text(encoding="utf-8"))
entries = sorted((day, level, " ".join(calendar.tooltips[key].split())) for key, (day, level) in calendar.cells.items())
if not 360 <= len(entries) <= 371:
    raise ValueError(f"Expected a one-year contribution calendar, found {len(entries)} daily cells")
start, end = entries[0][0], entries[-1][0]
base = start - timedelta(days=(start.weekday() + 1) % 7)
palette = ["#24383b", "#275e59", "#258479", "#26ac98", "#72e5cb"]
def short(day):
    return f"{day.day} {day:%b %Y}"

def label(x, y, content, size=13, color="#a9c9c5", anchor="start"):
    return f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" text-anchor="{anchor}">{escape(content)}</text>'

svg = [
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 216" width="800" height="216" role="img" aria-labelledby="title description">',
    '<title id="title">Pavan67u public GitHub contributions</title>',
    f'<desc id="description">Daily GitHub contribution levels from {short(start)} to {short(end)}. Brighter squares indicate more contributions.</desc>',
    '<rect width="800" height="216" rx="12" fill="#0f2027"/>',
    '<g font-family="system-ui, sans-serif">',
    label(24, 34, "Public GitHub contributions", 19, "#e4f5f1"),
    label(24, 55, f"{short(start)} – {short(end)}", 12),
]
for offset, name in ((1,"Mon"),(3,"Wed"),(5,"Fri")):
    svg.append(label(24, 97 + 13 * offset, name, 11))
for day, level, tooltip in entries:
    week, row = divmod((day-base).days, 7)
    x, y = 68 + 13 * week, 88 + 13 * row
    if day.day == 1:
        svg.append(label(x, 79, day.strftime("%b"), 11))
    svg.append(f'<rect x="{x}" y="{y}" width="10" height="10" rx="2" fill="{palette[level]}"><title>{escape(tooltip)}</title></rect>')
svg.append(label(608, 193, "Less", 11))
for index, color in enumerate(palette):
    svg.append(f'<rect x="{637+13*index}" y="184" width="10" height="10" rx="2" fill="{color}"/>')
svg.extend([label(706, 193, "More", 11), '</g>', '</svg>'])
rendered = "\n".join(svg) + "\n"
ET.fromstring(rendered)
args.output.write_text(rendered, encoding="utf-8")
print(f"Validated {len(entries)} dated cells from {short(start)} to {short(end)}")
