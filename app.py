"""
Inflation Analytics Dashboard
==============================
Built with Plotly Dash + World Bank CPI inflation data + Prophet forecasting.

Features
--------
1. Compare inflation rates across multiple countries over a chosen year range.
2. Predict future inflation for a selected country using Facebook Prophet.

Run with:
    python app.py

Then open http://127.0.0.1:8050 in your browser.
"""

import dash
from dash import dcc, html, Input, Output, State
import dash_bootstrap_components as dbc
import plotly.graph_objects as go

from data_fetcher import fetch_inflation_data
from forecasting import forecast_inflation

# ---------------------------------------------------------------------------
# Data
# ---------------------------------------------------------------------------
print("Loading inflation data from the World Bank (first run may take a moment)...")
DATA = fetch_inflation_data()
ALL_COUNTRIES = sorted(DATA["country"].unique().tolist())
MIN_YEAR = int(DATA["year"].min())
MAX_YEAR = int(DATA["year"].max())

DARK_TEMPLATE = "plotly_dark"
PLOT_BG = "#0e1117"
PAPER_BG = "#0e1117"

# ---------------------------------------------------------------------------
# App setup
# ---------------------------------------------------------------------------
app = dash.Dash(
    __name__,
    external_stylesheets=[dbc.themes.CYBORG],
    title="Inflation Analytics Dashboard",
)
server = app.server  # exposed for WSGI deployment


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def kpi_card(title, value, subtitle=""):
    return dbc.Card(
        dbc.CardBody(
            [
                html.P(title, className="text-muted mb-1", style={"fontSize": "0.85rem"}),
                html.H3(value, className="mb-0"),
                html.P(subtitle, className="text-muted mt-1", style={"fontSize": "0.75rem"}),
            ]
        ),
        className="shadow-sm bg-dark border-secondary text-center h-100",
    )


def empty_figure(message):
    fig = go.Figure()
    fig.update_layout(
        template=DARK_TEMPLATE,
        plot_bgcolor=PLOT_BG,
        paper_bgcolor=PAPER_BG,
        annotations=[dict(text=message, showarrow=False, font=dict(size=16))],
        xaxis=dict(visible=False),
        yaxis=dict(visible=False),
    )
    return fig


# ---------------------------------------------------------------------------
# Layout
# ---------------------------------------------------------------------------
app.layout = dbc.Container(
    fluid=True,
    style={"backgroundColor": PLOT_BG, "minHeight": "100vh", "padding": "24px"},
    children=[
        dbc.Row(
            dbc.Col(
                [
                    html.H2("📊 Inflation Analytics Dashboard", className="text-light fw-bold"),
                    html.P(
                        "Consumer Price Inflation, annual % — Source: World Bank "
                        "(indicator FP.CPI.TOTL.ZG)",
                        className="text-muted",
                    ),
                ]
            ),
            className="mb-3",
        ),
        dbc.Tabs(
            [
                dbc.Tab(label="🌍 Compare Countries", tab_id="compare"),
                dbc.Tab(label="🔮 Forecast (Prophet)", tab_id="forecast"),
            ],
            id="tabs",
            active_tab="compare",
        ),
        html.Div(id="tab-content", className="mt-4"),
    ],
)


# ---------------------------------------------------------------------------
# Tab layouts
# ---------------------------------------------------------------------------
def compare_tab():
    default_countries = [
        c for c in ["United States", "India", "China", "United Kingdom"] if c in ALL_COUNTRIES
    ]
    return html.Div(
        [
            dbc.Row(
                [
                    dbc.Col(
                        [
                            html.Label("Select countries to compare", className="text-light"),
                            dcc.Dropdown(
                                id="compare-countries",
                                options=[{"label": c, "value": c} for c in ALL_COUNTRIES],
                                value=default_countries,
                                multi=True,
                                className="text-dark",
                            ),
                        ],
                        width=12,
                        lg=8,
                    ),
                    dbc.Col(
                        [
                            html.Label("Year range", className="text-light"),
                            dcc.RangeSlider(
                                id="compare-year-range",
                                min=MIN_YEAR,
                                max=MAX_YEAR,
                                step=1,
                                value=[max(MIN_YEAR, MAX_YEAR - 25), MAX_YEAR],
                                marks={y: str(y) for y in range(MIN_YEAR, MAX_YEAR + 1, 10)},
                                tooltip={"placement": "bottom", "always_visible": False},
                            ),
                        ],
                        width=12,
                        lg=4,
                        className="mt-3 mt-lg-0",
                    ),
                ],
                className="mb-4",
            ),
            dcc.Loading(dcc.Graph(id="compare-graph"), type="circle"),
            html.Div(id="compare-kpis", className="mt-4"),
        ]
    )


def forecast_tab():
    return html.Div(
        [
            dbc.Row(
                [
                    dbc.Col(
                        [
                            html.Label("Select a country", className="text-light"),
                            dcc.Dropdown(
                                id="forecast-country",
                                options=[{"label": c, "value": c} for c in ALL_COUNTRIES],
                                value="India" if "India" in ALL_COUNTRIES else ALL_COUNTRIES[0],
                                className="text-dark",
                            ),
                        ],
                        width=12,
                        md=6,
                    ),
                    dbc.Col(
                        [
                            html.Label("Years to forecast", className="text-light"),
                            dcc.Slider(
                                id="forecast-periods",
                                min=1,
                                max=15,
                                step=1,
                                value=5,
                                marks={i: str(i) for i in range(1, 16, 2)},
                            ),
                        ],
                        width=12,
                        md=4,
                        className="mt-3 mt-md-0",
                    ),
                    dbc.Col(
                        [
                            html.Br(className="d-none d-md-block"),
                            dbc.Button(
                                "Predict", id="forecast-button", color="primary",
                                className="mt-3 mt-md-1 w-100",
                            ),
                        ],
                        width=12,
                        md=2,
                    ),
                ],
                className="mb-4",
            ),
            dcc.Loading(dcc.Graph(id="forecast-graph"), type="circle"),
            html.Div(id="forecast-kpis", className="mt-4"),
            html.Div(
                "Note: Prophet forecasts are based purely on historical CPI inflation "
                "trends and do not account for policy changes, shocks, or other "
                "macroeconomic events. Use as an exploratory tool, not financial advice.",
                className="text-muted mt-3",
                style={"fontSize": "0.8rem"},
            ),
        ]
    )


@app.callback(Output("tab-content", "children"), Input("tabs", "active_tab"))
def render_tab(active_tab):
    if active_tab == "forecast":
        return forecast_tab()
    return compare_tab()


# ---------------------------------------------------------------------------
# Compare callback
# ---------------------------------------------------------------------------
@app.callback(
    Output("compare-graph", "figure"),
    Output("compare-kpis", "children"),
    Input("compare-countries", "value"),
    Input("compare-year-range", "value"),
)
def update_compare(countries, year_range):
    if not countries:
        return empty_figure("Select at least one country to compare."), []

    start, end = year_range
    subset = DATA[
        (DATA["country"].isin(countries)) & (DATA["year"] >= start) & (DATA["year"] <= end)
    ]

    fig = go.Figure()
    for country in countries:
        c_data = subset[subset["country"] == country].sort_values("year")
        fig.add_trace(
            go.Scatter(
                x=c_data["year"],
                y=c_data["inflation"],
                mode="lines+markers",
                name=country,
            )
        )

    fig.update_layout(
        template=DARK_TEMPLATE,
        plot_bgcolor=PLOT_BG,
        paper_bgcolor=PAPER_BG,
        title=f"Inflation Rate (%) — {start} to {end}",
        xaxis_title="Year",
        yaxis_title="Inflation (annual %)",
        legend_title="Country",
        hovermode="x unified",
    )

    # KPI cards: latest available inflation reading per country
    kpi_cols = []
    for country in countries:
        c_data = subset[subset["country"] == country].sort_values("year")
        if c_data.empty:
            continue
        latest = c_data.iloc[-1]
        kpi_cols.append(
            dbc.Col(
                kpi_card(country, f"{latest['inflation']:.2f}%", f"as of {int(latest['year'])}"),
                width=6,
                md=3,
                className="mb-3",
            )
        )

    return fig, dbc.Row(kpi_cols)


# ---------------------------------------------------------------------------
# Forecast callback
# ---------------------------------------------------------------------------
@app.callback(
    Output("forecast-graph", "figure"),
    Output("forecast-kpis", "children"),
    Input("forecast-button", "n_clicks"),
    Input("forecast-country", "value"),
    State("forecast-periods", "value"),
)
def update_forecast(n_clicks, country, periods):
    if not country:
        return empty_figure("Select a country to forecast."), []

    country_df = DATA[DATA["country"] == country].sort_values("year")
    if len(country_df) < 3:
        return empty_figure(f"Not enough historical data for {country}."), []

    try:
        forecast, _ = forecast_inflation(country_df, periods=periods or 5)
    except Exception as e:
        return empty_figure(f"Forecast failed: {e}"), []

    last_year = country_df["year"].max()

    fig = go.Figure()

    # Historical actuals
    fig.add_trace(
        go.Scatter(
            x=country_df["year"],
            y=country_df["inflation"],
            mode="lines+markers",
            name="Historical",
            line=dict(color="#00CC96"),
        )
    )

    forecast_years = forecast["ds"].dt.year

    # Forecast line
    fig.add_trace(
        go.Scatter(
            x=forecast_years,
            y=forecast["yhat"],
            mode="lines",
            name="Forecast",
            line=dict(color="#EF553B", dash="dash"),
        )
    )

    # Confidence interval band
    fig.add_trace(
        go.Scatter(
            x=list(forecast_years) + list(forecast_years[::-1]),
            y=list(forecast["yhat_upper"]) + list(forecast["yhat_lower"][::-1]),
            fill="toself",
            fillcolor="rgba(239,85,59,0.2)",
            line=dict(color="rgba(255,255,255,0)"),
            hoverinfo="skip",
            name="80% Confidence Interval",
        )
    )

    fig.update_layout(
        template=DARK_TEMPLATE,
        plot_bgcolor=PLOT_BG,
        paper_bgcolor=PAPER_BG,
        title=f"{country} — Inflation Forecast (Prophet)",
        xaxis_title="Year",
        yaxis_title="Inflation (annual %)",
        hovermode="x unified",
    )

    future_only = forecast[forecast["ds"].dt.year > last_year]
    last_actual = country_df.iloc[-1]

    kpis = [
        kpi_card(
            f"Latest actual ({int(last_actual['year'])})",
            f"{last_actual['inflation']:.2f}%",
        )
    ]

    if not future_only.empty:
        next_row = future_only.iloc[0]
        kpis.append(
            kpi_card(
                f"Predicted ({int(next_row['ds'].year)})",
                f"{next_row['yhat']:.2f}%",
                f"Range: {next_row['yhat_lower']:.2f}% to {next_row['yhat_upper']:.2f}%",
            )
        )
        last_row = future_only.iloc[-1]
        if len(future_only) > 1:
            kpis.append(
                kpi_card(
                    f"Predicted ({int(last_row['ds'].year)})",
                    f"{last_row['yhat']:.2f}%",
                    f"Range: {last_row['yhat_lower']:.2f}% to {last_row['yhat_upper']:.2f}%",
                )
            )

    kpi_row = dbc.Row([dbc.Col(k, width=6, md=4, className="mb-3") for k in kpis])

    return fig, kpi_row


if __name__ == "__main__":
    app.run(debug=True)
