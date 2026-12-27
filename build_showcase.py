"""Build index.html, the project showcase page.

Run:  .venv/bin/python build_showcase.py

Code and outputs come from Electricity_Consumption_Analysis.ipynb and chart data from the CSV,
so re-running this keeps the page in step with the project. Design files are in showcase/.
To use your own logo, save it as showcase/logo.png; it replaces the drawn one.
"""
import base64
import calendar
import html
import io
import json
import re

import pandas as pd
from PIL import Image
from pygments import highlight
from pygments.formatters import HtmlFormatter
from pygments.lexers import PythonLexer

from electricity_dashboard import HERE, HOURLY, ZONES

SRC = HERE / "showcase"
NAV = [("brief", "Brief"), ("dataset", "Dataset"), ("objective-1", "Objective 1"), ("objective-2", "Objective 2"),
       ("objective-3", "Objective 3"), ("dashboard", "Dashboard"), ("answer", "Answer")]
SAMPLES = ["2017-01-02 01:00", "2017-07-25 20:00", "2017-01-01 00:00", "2017-12-01 06:00"]
IMAGE_ALT = {
    "2.3": "Notebook chart: stacked hourly consumption by zone in January 2017",
    "3.2": "Notebook heatmap with the days shown as integers 0 to 6",
    "3.3": "Notebook heatmap with the days shown by name, Monday to Sunday",
}
# Task wording as given in the project; the notebook section holds its code and output
TASKS = {
    1: [
        ("1.1", "Read in 4 columns from the powerconsumption.csv file and cast 'Datetime' as a datetime datatype.",
         "<code>usecols</code> loads only what the analysis needs, and <code>parse_dates</code> converts the timestamp on the way in. I then checked for missing values, duplicates and gaps before calculating anything. There were none."),
        ("1.2", "Create a 'total_consumption' column which represents the sum of the three 'PowerConsumption' columns.",
         "Adding across the three zone columns with <code>axis=1</code> gives one total for every 10-minute reading."),
        ("1.3", "Create two columns by extracting the dateparts from the 'Datetime' column.",
         "The heatmap needs a day and an hour. Days run from 0 (Monday) to 6 (Sunday), and hours from 0 to 23."),
    ],
    2: [
        ("2.1", "Resample the data into 1 hour increments.",
         "Each hour holds six readings. I averaged them so this chart stays on the same scale as the heatmap. Using <code>.sum()</code> instead would give hourly totals, six times larger with the same shape."),
        ("2.2", "Filter the data down to the month of January 2017.",
         "With the timestamp as the index, <code>.loc[\"2017-01\"]</code> selects the whole month: 31 days, 744 hours."),
        ("2.3", "Create a stacked line chart using the 'PowerConsumption' columns.",
         "Stacking the zones shows each one’s share and the total at the same time. Weekly Monday ticks make the seven-day pattern easy to follow."),
    ],
    3: [
        ("3.1", "Create a pivot table where the rows are day of week, the columns are the hour of day, and the values represent the average total consumption.",
         "This uses the two dateparts from Objective 1 and condenses 52,416 readings into a 7 by 24 table."),
        ("3.2", "Create a heatmap using the pivot table.",
         "I wrapped the plot in a function so the challenge could reuse it. It uses a single-color scale, where darker means more."),
        ("3.4", "What trends or patterns do you notice in power consumption?", None),
        ("3.3", "Challenge: Instead of integers, use the names for each day of the week.",
         "<code>calendar.day_name</code> already lists the days from Monday to Sunday, the same order pandas uses. Renaming the index after pivoting keeps the rows in calendar order rather than alphabetical."),
    ],
}
FINDINGS = [
    ("f-evening", "Every day peaks at 8 PM", "Average use at 8 PM is almost twice the 6 AM low. A smaller rise comes around midday.", "Average consumption by hour: 50,190 kWh at 6 AM and 98,037 kWh at 8 PM"),
    ("f-sunday", "Sunday starts slowly", "Use is about 15% below other days at 8 AM. By 8 PM the gap is only 3%.", "Line chart of average use by hour, Sunday below Monday to Saturday through the morning and afternoon"),
    ("f-friday", "Friday dips at noon", "From 11 AM to noon, use rises on every other day but falls on Friday. The data doesn’t say why.", "Change in average consumption from 11 AM to noon by day. Friday falls by 369 kWh and every other day rises"),
    ("f-summer", "Summer is the high season", "July averages 38% more than December. Zone 3 drives much of it, at 2.6 times its December level.", "Average consumption by month, stacked by zone, highest in July"),
]


def sections():
    """Code cells of the notebook, grouped by the numbered heading above them."""
    groups, key = {}, "setup"
    for cell in json.loads((HERE / "Electricity_Consumption_Analysis.ipynb").read_text())["cells"]:
        source = "".join(cell["source"])
        if cell["cell_type"] == "code":
            groups.setdefault(key, []).append(cell)
        else:
            for line in source.splitlines():
                if match := re.match(r"#{2,3} (\d\.\d|Final question)", line):
                    key = match[1]
    return groups


def data_uri(data, kind):
    return f"data:image/{kind};base64," + base64.b64encode(data).decode()


def file_uri(name, kind):
    return data_uri((SRC / name).read_bytes(), kind)


def code_panel(cell):
    body = highlight("".join(cell["source"]), PythonLexer(), HtmlFormatter(nowrap=True)).rstrip()
    return ('<div class="code"><header>Python<button class="copy" type="button">Copy</button></header>'
            f'<pre tabindex="0" aria-label="Python code">{body}</pre></div>')


def outputs(cell, key):
    parts = []
    for out in cell["outputs"]:
        data = out.get("data", {})
        if out["output_type"] == "stream":
            parts.append(f'<pre tabindex="0" aria-label="Output">{html.escape("".join(out["text"]).strip())}</pre>')
        elif "image/png" in data:
            image = Image.open(io.BytesIO(base64.b64decode(data["image/png"]))).convert("RGB")
            buffer = io.BytesIO()
            image.save(buffer, "WEBP", quality=88)
            parts.append(f'<img src="{data_uri(buffer.getvalue(), "webp")}" width="{image.width}" height="{image.height}" loading="lazy" alt="{IMAGE_ALT[key]}">')
        elif "text/html" in data:
            table = re.search(r"<table.*</table>", "".join(data["text/html"]), re.S)[0]
            parts.append(f'<div class="tbl" tabindex="0" role="region" aria-label="Output table">{re.sub(chr(32) + "(border|class|style)=.[^>]*?.(?=[ >])", "", table)}</div>')
    return f'<div class="out"><span>Output</span>{"".join(parts)}</div>' if parts else ""


def task(key, title, text, cells, setup=""):
    tick = ('<svg class="tick" viewBox="0 0 28 28" fill="none" aria-hidden="true"><circle cx="14" cy="14" r="13" stroke="#48747a" stroke-width="2"/>'
            '<path pathLength="1" d="M8 14.500l4 4 8-9" stroke="#dcc48d" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/></svg>')
    head = f'<div class="what"><div class="q">{tick}<h3>{html.escape(title, quote=False)}</h3></div>'
    panels = "".join(code_panel(c) + outputs(c, key) for c in cells)
    keys = '<p class="keys">' + "".join(f'<span><i class="dot" style="background:var(--z{n})"></i>Zone {n}</span>' for n in (1, 2, 3)) + "</p>"
    if text is None:  # the open question is answered with findings, then the code behind them
        cards = "".join(f'<div class="find"><h4>{t}</h4><p>{p}</p>{keys if i == "f-summer" else ""}<svg class="chart go" id="{i}" height="210" role="img" aria-label="{a}"></svg></div>' for i, t, p, a in FINDINGS)
        return (f'<article class="wide rv">{head}<p>On average, load peaks <b>from 7 to 9 PM every day of the week</b>. That peak is heaviest in July and August, and comes closer to 6 PM in November and December. Four patterns stood out.</p></div><div class="finds" style="margin-top:26px">{cards}</div>'
                f'<details class="more" style="margin-top:14px"><summary>Show the code behind these findings</summary><div class="how">{panels}</div></details></article>')
    return f'<article class="task rv">{head}<p>{text}</p></div><div class="how">{setup}{panels}</div></article>'


def dataset():
    """Row preview, headline facts and column guide for the full CSV."""
    raw = pd.read_csv(HERE / "powerconsumption.csv", parse_dates=["Datetime"])
    guide = pd.read_csv(HERE / "powerconsumption_datadictionary.csv").set_index("Field")["Description"]
    used = {"Datetime", *(c for c in raw if c.startswith("PowerConsumption"))}
    breaks = lambda c: c.replace("PowerConsumption_", "Power<br>Consumption_<br>").replace("GeneralDiffuse", "General<br>Diffuse")
    tidy = lambda v: f"{v:,.0f}" if v >= 100 else f"{v:.1f}" if v >= 1 else f"{v:.3g}"
    mark = lambda c: ' class="used"' if c in used else ""

    def rows(part, name, hidden=""):
        body = "".join("<tr>" + "".join(f"<td{mark(c)}>{v:%Y-%m-%d %H:%M}</td>" if c == "Datetime" else f"<td{mark(c)}>{v:,.2f}</td>"
                                         for c, v in zip(raw, row)) + "</tr>" for row in part.itertuples(index=False))
        return f'<tbody id="{name}"{hidden}>{body}</tbody>'

    head = "".join(f"<th scope=\"col\"{mark(c)}>{breaks(c)}</th>" for c in raw)
    preview = f"<table><thead><tr>{head}</tr></thead>{rows(raw.head(6), 'rows-first')}{rows(raw.tail(6), 'rows-last', ' hidden')}</table>"

    facts = [(f"{len(raw):,}", "rows"), (str(raw.shape[1]), "columns"), ("10 min", "between readings"),
             (str(raw.isna().sum().sum()), "missing values")]
    monthly = raw.set_index("Datetime").groupby(lambda t: t.month).mean()

    def column(name):
        if name == "Datetime":
            span, spark = "Jan 1 to Dec 30, 2017", ""
        else:
            span = f"{tidy(raw[name].min())} to {tidy(raw[name].max())}"
            values = monthly[name]
            scaled = (values - values.min()) / (values.max() - values.min())
            points = "L".join(f"{4 + i * 112 / 11:.1f} {34 - v * 28:.1f}" for i, v in enumerate(scaled))
            spark = (f'<svg viewBox="0 0 120 40" fill="none" role="img" aria-label="Monthly average, highest in {calendar.month_name[values.idxmax()]}">'
                     f'<path pathLength="1" d="M{points}" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"/></svg>')
        return f'<li{mark(name)}><div><b class="mono">{name}</b><p>{html.escape(guide[name].strip())}</p></div><span>{span}</span>{spark or "<i></i>"}</li>'

    return {"preview": preview, "facts": "".join(f"<li><b>{v}</b>{t}</li>" for v, t in facts),
            "colsused": "".join(column(c) for c in raw if c in used), "colsother": "".join(column(c) for c in raw if c not in used)}


def chart_data():
    raw = pd.read_csv(HERE / "powerconsumption.csv", parse_dates=["Datetime"]).set_index("Datetime").iloc[:, -3:]
    total = HOURLY.assign(total=HOURLY[ZONES].sum(axis=1))
    return {
        "hours": HOURLY.groupby("hour")[ZONES].mean().round(2).to_numpy().tolist(),
        "january": HOURLY.loc["2017-01", ZONES].round(0).astype(int).to_numpy().tolist(),
        "pivot": total.pivot_table(index="day", columns="hour", values="total").round(2).to_numpy().tolist(),
        "months": HOURLY.groupby("month")[ZONES].mean().round(1).to_numpy().tolist(),
        "samples": [{"t": f"{t}:00", "z": raw.loc[t].tolist(), "d": pd.Timestamp(t).day_of_week, "h": pd.Timestamp(t).hour} for t in SAMPLES],
    }


def build():
    cells = sections()
    setup = f'<details class="more"><summary>Imports and chart settings</summary>{code_panel(cells["setup"][0])}</details>'
    tasks = {n: "".join(task(key, title, text, cells[key], setup if key == "1.1" else "") for key, title, text in items) for n, items in TASKS.items()}
    logo = ((SRC / "logo.svg").read_text().strip().replace("<svg ", '<svg class="badge" role="img" aria-label="Electricity Consumption Analysis logo" ', 1))
    if (SRC / "logo.png").exists():
        logo = f'<img class="badge" src="{file_uri("logo.png", "png")}" width="272" height="272" alt="Electricity Consumption Analysis logo">'
    colors = ["var(--z1)", "var(--z2)", "var(--z3)"]
    wire = ('<div class="wire" aria-hidden="true"><svg viewBox="0 0 1600 150" preserveAspectRatio="xMidYMid slice" fill="none"><g stroke="#48747a" stroke-width="2">'
            + "".join(f'<path d="M{x - 15} 150l11-122h8l11 122M{x - 24} 36h48M{x - 19} 54h38M{x - 12} 118l22-30M{x + 12} 118l-22-30M{x - 9} 86l15-26M{x + 9} 86l-15-26"/>' for x in (200, 800, 1400)) + "</g>"
            + "".join(f'<path d="{d}" stroke="rgba(143,196,189,.4)" stroke-width="1.500"/><path class="pulse {c}" d="{d}" stroke="#f6ebcd" stroke-width="3" stroke-linecap="round"/>'
                      for d, c in [("M-400 36Q-100 104 200 36Q500 104 800 36Q1100 104 1400 36Q1700 104 2000 36", ""),
                                   ("M-400 54Q-100 126 200 54Q500 126 800 54Q1100 126 1400 54Q1700 126 2000 54", "b")]) + "</svg></div>")
    labels = ["Mon Jan 2, 1 AM", "Tue Jul 25, 8 PM", "Sun Jan 1, midnight", "Fri Dec 1, 6 AM"]
    values = dataset() | {
        "css": (SRC / "style.css").read_text(), "js": (SRC / "app.js").read_text(),
        "photo": file_uri("photo.jpg", "jpeg"), "python": file_uri("python.png", "png"), "seaborn": file_uri("seaborn.webp", "webp"),
        "dashboard": file_uri("dashboard.webp", "webp"), "logo": logo, "wire": wire,
        "nav": "".join(f'<li><a href="#{i}">{t}</a></li>' for i, t in NAV),
        "samples": "".join(f'<button class="chip" type="button">{t}</button>' for t in labels),
        "zonebars": "".join(f'<div class="zb"><span>Zone {i + 1}</span><i id="zb{i}" style="background:{c}"></i><b id="zv{i}"></b></div>' for i, c in enumerate(colors)),
        "zonechips": "".join(f'<button class="chip" type="button" aria-pressed="true"><i class="dot" style="background:{c}"></i>Zone {i + 1}</button>' for i, c in enumerate(colors)),
        "tasks1": tasks[1], "tasks2": tasks[2], "tasks3": tasks[3],
        "answer": "".join(code_panel(c) + outputs(c, "") for c in cells["Final question"]),
        "data": json.dumps(chart_data(), separators=(",", ":")).replace("<", "\\u003c"),
    }
    page = re.sub(r"\{\{(\w+)\}\}", lambda m: values[m[1]], (SRC / "template.html").read_text())
    (HERE / "index.html").write_text(page, encoding="utf-8")
    print(f"Wrote index.html ({len(page) / 1e3:,.0f} KB)")


if __name__ == "__main__":
    build()
