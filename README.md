# Inflation Analytics Dashboard

A dark-themed, interactive dashboard built with **Plotly Dash** that visualizes
real Consumer Price Inflation (CPI) data from the **World Bank** and forecasts
future inflation using **Facebook Prophet**.

## Features

- **Compare Countries** — pick any combination of countries and a year range
  to see their annual inflation rates side by side on a single chart, plus
  KPI cards showing each country's most recent inflation figure.
- **Forecast (Prophet)** — pick one country and a forecast horizon (1–15 years)
  to see a Prophet-based projection of future inflation, complete with an
  80% confidence interval band and KPI cards for the next predicted year and
  the final forecast year.
- Data is pulled from the official World Bank API (indicator
  `FP.CPI.TOTL.ZG` — Inflation, consumer prices, annual %) and cached locally
  to `data_cache/inflation_data.csv` so you don't re-download it every run.

## Project structure

```
inflation_dashboard/
├── app.py              # Dash app: layout, callbacks, charts
├── data_fetcher.py      # World Bank API fetching + local CSV cache
├── forecasting.py        # Prophet-based forecasting helper
├── requirements.txt
└── data_cache/           # created automatically on first run
```

## Setup

1. Create a virtual environment (recommended):

   ```bash
   python -m venv venv
   source venv/bin/activate   # on Windows: venv\Scripts\activate
   ```

2. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

   > **Note on Prophet:** Prophet depends on `cmdstanpy`, which downloads and
   > compiles a small Stan model the first time it's used. This can take a
   > couple of minutes on the very first run — that's expected and only
   > happens once.

3. Make sure you have an internet connection for the first run (to fetch
   World Bank data). Subsequent runs will use the local cache automatically.

## Running the dashboard

```bash
python app.py
```

Then open **http://127.0.0.1:8050** in your browser.

## Customizing

- **Add more countries**: edit the `COUNTRIES` dictionary in
  `data_fetcher.py` — add a country name and its ISO 3166-1 alpha-3 code
  (the World Bank API accepts these directly).
- **Refresh cached data**: delete `data_cache/inflation_data.csv` (or call
  `fetch_inflation_data(force_refresh=True)`), then re-run the app.
- **Change the forecasting model**: `forecasting.py` exposes a single
  function, `forecast_inflation(country_df, periods)`, which you can swap
  out or extend (e.g., add regressors, tune `changepoint_prior_scale`, etc.)
  without touching the dashboard layout code.

## Disclaimer

Forecasts are generated purely from historical CPI trends using Prophet and
do not account for policy changes, geopolitical events, or other
macroeconomic shocks. They are intended for exploratory/educational purposes
only and should not be used as financial advice.
