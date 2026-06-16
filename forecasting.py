"""
forecasting.py
---------------
Uses Facebook/Meta Prophet to forecast future inflation rates for a country
based on historical World Bank CPI inflation data.
"""

import pandas as pd
from prophet import Prophet


def forecast_inflation(country_df, periods=5):
    """
    Forecast future inflation for a single country using Prophet.

    Parameters
    ----------
    country_df : pd.DataFrame
        Must contain columns 'year' and 'inflation' for ONE country
        (yearly data, any order).
    periods : int
        Number of future years to forecast.

    Returns
    -------
    forecast_df : pd.DataFrame
        Columns: ds, yhat, yhat_lower, yhat_upper (includes both the
        historical fitted values and the future predictions).
    model : Prophet
        The fitted Prophet model (useful for further inspection/plotting).
    """
    df = country_df[["year", "inflation"]].dropna().sort_values("year").copy()

    if len(df) < 3:
        raise ValueError(
            "Not enough data points to build a forecast (need at least 3 years)."
        )

    # Prophet requires columns named 'ds' (datestamp) and 'y' (value)
    df["ds"] = pd.to_datetime(df["year"], format="%Y")
    df["y"] = df["inflation"]
    prophet_df = df[["ds", "y"]]

    # Yearly data -> disable seasonality components that need sub-year resolution.
    model = Prophet(
        yearly_seasonality=False,
        weekly_seasonality=False,
        daily_seasonality=False,
        changepoint_prior_scale=0.5,
        interval_width=0.8,
    )
    model.fit(prophet_df)

    # Build a future dataframe extending `periods` years past the last
    # observed year, using year-start frequency.
    future = model.make_future_dataframe(periods=periods, freq="YS")
    forecast = model.predict(future)

    return forecast[["ds", "yhat", "yhat_lower", "yhat_upper"]], model
