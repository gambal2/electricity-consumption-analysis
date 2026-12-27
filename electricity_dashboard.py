"""Electricity consumption dashboard (Python / Dash version).

Run:  .venv/bin/python electricity_dashboard.py   then open http://127.0.0.1:8050

build_html.py imports the data, text and charts below, so the HTML version matches.
"""
import calendar
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go

HERE = Path(__file__).resolve().parent
ZONE_COLORS = {"Zone 1": "#257de0", "Zone 2": "#f47230", "Zone 3": "#00b894"}
ZONES = list(ZONE_COLORS)
DAYS = list(calendar.day_name)
MONTHS = list(calendar.month_name)[1:]
HOURS = list(range(24))
HOUR_LABELS = [f"{h % 12 or 12} {'AM' if h < 12 else 'PM'}" for h in HOURS]
BLUES = ["#cce3fd", "#84b9f3", "#338ced", "#1b64be", "#0e3d7e"]
INK, MUTED, GRID = "#191919", "#666666", "#e7e7e7"

TITLE = "Electricity Consumption in 2017"
LEDE = (
    "Power use in three zones, recorded every 10 minutes. All values are average kilowatt-hours (kWh) "
    "per 10-minute reading, added across the zones you select."
)
# key: (title, description, spans full width)
CHARTS = {
    "trend": ("Consumption over time", "Hourly averages when one month is selected, daily averages for longer periods.", True),
    "heatmap": ("Consumption by day of week and hour of day", "Darker cells mean higher average consumption in the selected months and zones.", True),
    "profile": ("Average day by zone", "Average consumption at each hour of the day in the selected months.", False),
    "monthly": ("Average consumption by month", "All 12 months are shown for comparison. Months outside your selection are faded.", False),
}
KPI_LABELS = ["Average consumption", "Busiest hour of day", "Quietest hour of day", "Highest day", "Sunday vs Monday to Saturday"]
NOTES = (
    "Source: powerconsumption.csv, January 1 to December 30, 2017 (52,416 readings, none missing; December 31 is not in the file). "
    "Units follow the data dictionary, which gives consumption in kilowatt-hours."
)


def load_data():
    """Return hourly means. Every hour has six readings, so averages of these equal averages of the raw data."""
    columns = {f"PowerConsumption_{z.replace(' ', '')}": z for z in ZONES}
    power = pd.read_csv(HERE / "powerconsumption.csv", usecols=["Datetime", *columns], parse_dates=["Datetime"])
    hourly = power.rename(columns=columns).set_index("Datetime")[ZONES].resample("h").mean()
    hourly["month"] = hourly.index.month
    hourly["day"] = hourly.index.day_of_week
    hourly["hour"] = hourly.index.hour
    return hourly


HOURLY = load_data()


def select(zones, first, last):
    """Rows in the chosen months, with the total of the chosen zones."""
    rows = HOURLY[HOURLY["month"].between(first, last)]
    return rows.assign(total=rows[zones].sum(axis=1))


# ---------- Charts ----------

def base_layout(fig, height, **kwargs):
    fig.update_layout(
        height=height, margin=dict(l=8, r=8, t=12, b=8), showlegend=False,
        paper_bgcolor="white", plot_bgcolor="white",
        font=dict(family='system-ui, -apple-system, "Segoe UI", sans-serif', size=13, color=MUTED),
        hoverlabel=dict(bgcolor="white", bordercolor="#c2c2c2", font=dict(color=INK, size=13)),
        **kwargs,
    )
    axis = dict(gridcolor=GRID, linecolor="#c2c2c2", zeroline=False, automargin=True)
    fig.update_xaxes(**axis)
    fig.update_yaxes(**axis)
    return fig


def trend_chart(data, zones, single_month):
    series = data[[*ZONES, "total"]]
    if not single_month:
        series = series.resample("D").mean()
    x = series.index.strftime("%Y-%m-%d %H:%M" if single_month else "%Y-%m-%d").tolist()
    fig = go.Figure()
    for zone in ZONES:
        fig.add_scatter(
            x=x, y=series[zone].tolist(), name=zone, meta=zone, visible=zone in zones,
            stackgroup="all", mode="lines", line=dict(color="white", width=0.8), fillcolor=ZONE_COLORS[zone],
            hovertemplate="<b>%{y:,.0f}</b> " + zone + "<extra></extra>",
        )
    # Invisible line that adds the total to the hover box
    fig.add_scatter(
        x=x, y=series["total"].tolist(), name="Total", meta="total", mode="lines", visible=bool(zones),
        line=dict(color="rgba(0,0,0,0)", width=0), hovertemplate="<b>%{y:,.0f}</b> Total<extra></extra>",
    )
    base_layout(fig, 360, hovermode="x unified")
    fig.update_xaxes(showgrid=False, type="date", hoverformat="%a %b %-d, %-I %p" if single_month else "%a %b %-d")
    fig.update_yaxes(rangemode="tozero", tickformat="~s")
    return fig


def heatmap_chart(data, zones):
    pivot = data.pivot_table(index="day", columns="hour", values="total", aggfunc="mean")
    fig = go.Figure(go.Heatmap(
        x=HOUR_LABELS, y=DAYS, z=pivot.to_numpy().tolist() if zones else [], colorscale=BLUES, xgap=2, ygap=2,
        colorbar=dict(thickness=12, outlinewidth=0, tickformat="~s"),
        hovertemplate="<b>%{z:,.0f}</b><br>%{y}, %{x}<extra></extra>",
    ))
    base_layout(fig, 340, hovermode="closest")
    fig.update_xaxes(showgrid=False, showline=False, type="category", range=[-0.5, 23.5])
    fig.update_yaxes(showgrid=False, showline=False, type="category", range=[6.5, -0.5], ticksuffix=" ")
    return fig


def profile_chart(data, zones):
    means = data.groupby("hour")[ZONES].mean()
    fig = go.Figure()
    for zone in ZONES:
        fig.add_scatter(
            x=HOUR_LABELS, y=means[zone].tolist(), name=zone, meta=zone, visible=zone in zones,
            mode="lines", line=dict(color=ZONE_COLORS[zone], width=2),
            hovertemplate="<b>%{y:,.0f}</b> " + zone + "<extra></extra>",
        )
    base_layout(fig, 340, hovermode="x unified")
    fig.update_xaxes(showgrid=False, type="category", tickvals=HOUR_LABELS[::3], tickangle=0)
    fig.update_yaxes(rangemode="tozero", tickformat="~s")
    return fig


def monthly_chart(zones, first, last):
    means = HOURLY.groupby("month")[ZONES].mean()
    opacity = [1 if first <= m <= last else 0.3 for m in means.index]
    fig = go.Figure()
    for zone in ZONES:
        fig.add_bar(
            x=[m[:3] for m in MONTHS], y=means[zone].tolist(), name=zone, meta=zone, visible=zone in zones, width=0.5,
            marker=dict(color=ZONE_COLORS[zone], opacity=opacity, line=dict(color="white", width=1)),
            hovertemplate="<b>%{y:,.0f}</b> " + zone + "<extra></extra>",
        )
    base_layout(fig, 340, barmode="stack", hovermode="x unified")
    fig.update_xaxes(showgrid=False, type="category", tickangle=0)
    fig.update_yaxes(tickformat="~s")
    return fig


def build_figures(zones=ZONES, first=1, last=12):
    data = select(zones, first, last)
    return {
        "trend": trend_chart(data, zones, first == last),
        "heatmap": heatmap_chart(data, zones),
        "profile": profile_chart(data, zones),
        "monthly": monthly_chart(zones, first, last),
    }


def kpi_values(zones=ZONES, first=1, last=12):
    """One (value, note) pair for each label in KPI_LABELS."""
    if not zones:
        return [("–", "Select a zone")] * len(KPI_LABELS)
    data = select(zones, first, last)
    by_hour = data.groupby("hour")["total"].mean()
    by_date = data["total"].resample("D").mean()
    sunday = data["day"] == 6
    change = data.loc[sunday, "total"].mean() / data.loc[~sunday, "total"].mean() - 1
    top = by_date.idxmax()
    return [
        (f"{data['total'].mean():,.0f}", "kWh per reading"),
        (HOUR_LABELS[by_hour.idxmax()], f"{by_hour.max():,.0f} kWh on average"),
        (HOUR_LABELS[by_hour.idxmin()], f"{by_hour.min():,.0f} kWh on average"),
        (f"{top:%b} {top.day}", f"{by_date.max():,.0f} kWh on average"),
        (f"{change:+.1%}".replace("-", "\u2212"), "difference in average use"),
    ]


# ---------- Dash app ----------

def create_app():
    from dash import Dash, Input, Output, dcc, html

    heights = {key: fig.layout.height for key, fig in build_figures().items()}
    month_options = [{"label": name, "value": i} for i, name in enumerate(MONTHS, 1)]
    app = Dash(__name__, title=TITLE, assets_folder=str(HERE / "assets"))

    def field(label, *children):
        return html.Div([html.Span(label, className="field-label"), *children], className="field")

    def table(headers, rows):
        return html.Table([
            html.Thead(html.Tr([html.Th(h) for h in headers])),
            html.Tbody([html.Tr([html.Td(c) for c in row]) for row in rows]),
        ])

    def month_select(name, value):
        return dcc.Dropdown(month_options, value, id=name, clearable=False, searchable=False, className="month")

    app.layout = html.Main(className="page", children=[
        html.H1(TITLE),
        html.P(LEDE, className="lede"),
        html.Div(className="filters", children=[
            field("First month", month_select("first", 1)),
            field("Last month", month_select("last", 12)),
            field("Zones", dcc.Checklist(
                id="zones", value=ZONES, className="chips",
                options=[{"value": z, "label": html.Span([
                    html.Span(className="swatch", style={"background": ZONE_COLORS[z]}), " " + z])} for z in ZONES])),
        ]),
        html.Div(id="kpis", className="kpis"),
        html.Div(className="grid", children=[
            html.Section(className="card wide" if wide else "card", children=[
                html.H2(title), html.P(text),
                dcc.Graph(id=f"chart-{key}", style={"height": heights[key]}, config={"displayModeBar": False, "responsive": True}),
            ]) for key, (title, text, wide) in CHARTS.items()
        ]),
        html.Details([html.Summary("Table: day of week by hour of day"), html.Div(id="table-heatmap", className="scroll")]),
        html.Details([html.Summary("Table: daily averages by zone"), html.Div(id="table-daily", className="scroll")]),
        html.P(NOTES, className="notes"),
    ])

    @app.callback(
        [Output("kpis", "children")] + [Output(f"chart-{key}", "figure") for key in CHARTS]
        + [Output("table-heatmap", "children"), Output("table-daily", "children")],
        Input("zones", "value"), Input("first", "value"), Input("last", "value"),
    )
    def update(zones, first, last):
        zones = [z for z in ZONES if z in (zones or [])]
        first, last = min(first, last), max(first, last)
        figures = build_figures(zones, first, last)
        kpis = [html.Div([html.Div(label, className="kpi-label"), html.Div(value, className="kpi-value"),
                          html.Div(note, className="kpi-note")], className="kpi")
                for label, (value, note) in zip(KPI_LABELS, kpi_values(zones, first, last))]
        if not zones:
            return [kpis, *figures.values(), None, None]
        data = select(zones, first, last)
        pivot = data.pivot_table(index="day", columns="hour", values="total", aggfunc="mean")
        daily = data[[*zones, "total"]].resample("D").mean()
        return [
            kpis, *figures.values(),
            table(["Day", *HOUR_LABELS], [[DAYS[d], *[f"{v:,.0f}" for v in row]] for d, row in pivot.iterrows()]),
            table(["Date", *zones, "Total"], [[f"{d:%Y-%m-%d}", *[f"{v:,.0f}" for v in row]] for d, row in daily.iterrows()]),
        ]

    return app


if __name__ == "__main__":
    create_app().run(debug=False, port=8050)
