"""Write electricity_dashboard.html: one self-contained file that works offline.

Run:  .venv/bin/python build_html.py
"""
import json
from html import escape

from plotly.offline import get_plotlyjs

import electricity_dashboard as d

OUTPUT = d.HERE / "electricity_dashboard.html"

SCRIPT = r"""
const DATA = JSON.parse(document.getElementById("data").textContent);
const $ = id => document.getElementById(id);
const CONFIG = {displayModeBar: false, responsive: true};
const fmt = v => Math.round(v).toLocaleString("en-US");

// The hourly rows have no gaps, so each row's date and hour follow from its position
const START = Date.UTC(2017, 0, 1);
const ROWS = DATA.hourly.map((values, i) => {
  const t = new Date(START + i * 3600e3);
  return {values, month: t.getUTCMonth() + 1, day: (t.getUTCDay() + 6) % 7, hour: t.getUTCHours(), date: t.toISOString().slice(0, 10)};
});

// Average of value(row) for each key(row), in order of first appearance
function averageBy(rows, key, value) {
  const groups = new Map();
  for (const row of rows) {
    const k = key(row), g = groups.get(k) || [0, 0];
    g[0] += value(row); g[1] += 1;
    groups.set(k, g);
  }
  return new Map([...groups].map(([k, [total, n]]) => [k, total / n]));
}
const average = (rows, value) => averageBy(rows, () => 0, value).get(0);
const highest = map => [...map].reduce((a, b) => b[1] > a[1] ? b : a);
const lowest = map => [...map].reduce((a, b) => b[1] < a[1] ? b : a);

function kpis(rows, total, picked) {
  if (!picked.length) return DATA.kpiLabels.map(() => ["–", "Select a zone"]);
  const byHour = averageBy(rows, r => r.hour, total);
  const [topHour, topValue] = highest(byHour), [lowHour, lowValue] = lowest(byHour);
  const [topDate, dateValue] = highest(averageBy(rows, r => r.date, total));
  const change = average(rows.filter(r => r.day === 6), total) / average(rows.filter(r => r.day !== 6), total) - 1;
  const [, m, day] = topDate.split("-").map(Number);
  return [
    [fmt(average(rows, total)), "kWh per reading"],
    [DATA.hourLabels[topHour], fmt(topValue) + " kWh on average"],
    [DATA.hourLabels[lowHour], fmt(lowValue) + " kWh on average"],
    [DATA.months[m - 1].slice(0, 3) + " " + day, fmt(dateValue) + " kWh on average"],
    [(change < 0 ? "−" : "+") + Math.abs(change * 100).toFixed(1) + "%", "difference in average use"],
  ];
}

function fillTable(id, headers, rows) {
  const table = document.createElement("table");
  const head = table.createTHead().insertRow();
  headers.forEach(h => { const th = document.createElement("th"); th.textContent = h; head.append(th); });
  const body = table.createTBody();
  rows.forEach(row => { const tr = body.insertRow(); row.forEach(c => { tr.insertCell().textContent = c; }); });
  $(id).replaceChildren(table);
}

// Start from the figure built in Python and swap in new data for each trace
function draw(key, change, xaxis) {
  const source = DATA.figures[key];
  const layout = structuredClone(source.layout);
  Object.assign(layout.xaxis, xaxis);
  Plotly.react("chart-" + key, source.data.map((trace, i) => ({...trace, ...change(trace, i)})), layout, CONFIG);
}

function render() {
  const a = +$("first").value, b = +$("last").value;
  const first = Math.min(a, b), last = Math.max(a, b), single = first === last;
  const picked = DATA.zones.map((_, i) => i).filter(i => document.querySelectorAll("#zones input")[i].checked);
  const rows = ROWS.filter(r => r.month >= first && r.month <= last);
  const total = r => picked.reduce((sum, i) => sum + r.values[i], 0);
  const series = [...DATA.zones.map((_, i) => r => r.values[i]), total];  // same order as the traces
  const shown = i => i < DATA.zones.length ? picked.includes(i) : picked.length > 0;

  kpis(rows, total, picked).forEach(([value, note], i) => {
    $("kpi-" + i).textContent = value;
    $("kpi-note-" + i).textContent = note;
  });

  const daily = series.map(value => averageBy(rows, r => r.date, value));
  const dates = [...daily[0].keys()];
  const x = single ? rows.map(r => `${r.date} ${String(r.hour).padStart(2, "0")}:00`) : dates;
  draw("trend", (_, i) => ({x, y: single ? rows.map(series[i]) : [...daily[i].values()], visible: shown(i)}),
    {hoverformat: single ? "%a %b %-d, %-I %p" : "%a %b %-d"});

  const cells = averageBy(rows, r => r.day * 24 + r.hour, total);
  const grid = DATA.days.map((_, day) => DATA.hourLabels.map((_, hour) => cells.get(day * 24 + hour)));
  draw("heatmap", () => ({z: picked.length ? grid : []}));

  draw("profile", (_, i) => ({y: [...averageBy(rows, r => r.hour, series[i]).values()], visible: shown(i)}));

  draw("monthly", (trace, i) => ({
    visible: shown(i),
    marker: {...trace.marker, opacity: DATA.months.map((_, m) => m + 1 >= first && m + 1 <= last ? 1 : 0.3)},
  }));

  if (!picked.length) {
    $("table-heatmap").replaceChildren();
    $("table-daily").replaceChildren();
    return;
  }
  fillTable("table-heatmap", ["Day", ...DATA.hourLabels], grid.map((row, day) => [DATA.days[day], ...row.map(fmt)]));
  const columns = [...picked, DATA.zones.length];
  fillTable("table-daily", ["Date", ...picked.map(i => DATA.zones[i]), "Total"],
    dates.map(date => [date, ...columns.map(i => fmt(daily[i].get(date)))]));
}

document.querySelector(".filters").addEventListener("change", render);
render();
"""


def month_options(selected):
    return "".join(f'<option value="{i}"{" selected" if i == selected else ""}>{name}</option>'
                   for i, name in enumerate(d.MONTHS, 1))


def build():
    figures = {key: json.loads(fig.to_json()) for key, fig in d.build_figures().items()}
    data = {
        "figures": figures,
        "hourly": d.HOURLY[d.ZONES].round(6).to_numpy().tolist(),
        "zones": d.ZONES, "days": d.DAYS, "months": d.MONTHS, "hourLabels": d.HOUR_LABELS, "kpiLabels": d.KPI_LABELS,
    }
    # "<" is escaped so no data value can close the script tag
    payload = json.dumps(data, separators=(",", ":")).replace("<", "\\u003c")
    chips = "".join(
        f'<label><input type="checkbox" value="{escape(z)}" checked>'
        f'<span class="swatch" style="background:{color}"></span>{escape(z)}</label>'
        for z, color in d.ZONE_COLORS.items())
    kpis = "".join(
        f'<div class="kpi"><div class="kpi-label">{escape(label)}</div><div class="kpi-value" id="kpi-{i}"></div>'
        f'<div class="kpi-note" id="kpi-note-{i}"></div></div>'
        for i, label in enumerate(d.KPI_LABELS))
    cards = "".join(
        f'<section class="card{" wide" if wide else ""}"><h2>{escape(title)}</h2><p>{escape(text)}</p>'
        f'<div id="chart-{key}" style="height:{figures[key]["layout"]["height"]}px"></div></section>'
        for key, (title, text, wide) in d.CHARTS.items())
    page = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{escape(d.TITLE)}</title>
<style>{(d.HERE / "assets" / "style.css").read_text(encoding="utf-8")}</style>
</head>
<body>
<main class="page">
<h1>{escape(d.TITLE)}</h1>
<p class="lede">{escape(d.LEDE)}</p>
<div class="filters">
<div class="field"><label class="field-label" for="first">First month</label><select id="first" class="month">{month_options(1)}</select></div>
<div class="field"><label class="field-label" for="last">Last month</label><select id="last" class="month">{month_options(12)}</select></div>
<div class="field"><span class="field-label">Zones</span><div class="chips" id="zones">{chips}</div></div>
</div>
<div class="kpis">{kpis}</div>
<div class="grid">{cards}</div>
<details><summary>Table: day of week by hour of day</summary><div class="scroll" id="table-heatmap"></div></details>
<details><summary>Table: daily averages by zone</summary><div class="scroll" id="table-daily"></div></details>
<p class="notes">{escape(d.NOTES)}</p>
</main>
<script type="application/json" id="data">{payload}</script>
<script>{get_plotlyjs()}</script>
<script>{SCRIPT}</script>
</body>
</html>
"""
    OUTPUT.write_text(page, encoding="utf-8")
    print(f"Wrote {OUTPUT.name} ({OUTPUT.stat().st_size / 1e6:.1f} MB)")


if __name__ == "__main__":
    build()
