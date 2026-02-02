from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots


def candlestick_with_volume(df: pd.DataFrame, title: str = "") -> go.Figure:
    """
    Two-row chart:
      Row 1: candlestick price
      Row 2: volume bars
    This is much easier to read than overlaying volume on a secondary axis.
    """
    fig = make_subplots(
        rows=2,
        cols=1,
        shared_xaxes=True,
        vertical_spacing=0.08,
        row_heights=[0.72, 0.28],
    )

    fig.add_trace(
        go.Candlestick(
            x=df.index,
            open=df["open"],
            high=df["high"],
            low=df["low"],
            close=df["close"],
            name="Price",
        ),
        row=1,
        col=1,
    )

    if "volume" in df.columns:
        fig.add_trace(
            go.Bar(
                x=df.index,
                y=df["volume"],
                name="Volume",
                opacity=0.35,
            ),
            row=2,
            col=1,
        )

    fig.update_layout(
        template="plotly_dark",
        title=dict(text=title, x=0.0, xanchor="left", y=0.98, yanchor="top"),
        margin=dict(l=20, r=20, t=80, b=20),
        height=700,
        legend=dict(orientation="h", yanchor="top", y=0.93, xanchor="left", x=0.0),
        hovermode="x unified",
    )

    # Remove the default rangeslider to reduce clutter
    fig.update_xaxes(rangeslider_visible=False)

    fig.update_yaxes(title_text="Price", row=1, col=1)
    fig.update_yaxes(title_text="Volume", row=2, col=1)

    return fig


def line_chart(series_dict: dict[str, pd.Series], title: str = "", ytitle: str = "") -> go.Figure:
    fig = go.Figure()
    for name, s in series_dict.items():
        if s is None or s.empty:
            continue
        fig.add_trace(go.Scatter(x=s.index, y=s.values, mode="lines", name=name))

    fig.update_layout(
        template="plotly_dark",
        title=dict(text=title, x=0.0, xanchor="left", y=0.98, yanchor="top"),
        margin=dict(l=20, r=20, t=80, b=20),
        height=460,
        yaxis_title=ytitle,
        legend=dict(orientation="h", yanchor="top", y=0.93, xanchor="left", x=0.0),
        hovermode="x unified",
    )
    fig.update_xaxes(rangeslider_visible=False)
    return fig


def histogram(returns: pd.Series, title: str = "") -> go.Figure:
    fig = px.histogram(returns, nbins=60, template="plotly_dark")
    fig.update_layout(
        title=dict(text=title, x=0.0, xanchor="left", y=0.98, yanchor="top"),
        margin=dict(l=20, r=20, t=80, b=20),
        height=420,
        hovermode="x unified",
    )
    return fig


def correlation_heatmap(corr: pd.DataFrame, title: str = "Correlation") -> go.Figure:
    fig = px.imshow(
        corr,
        text_auto=True,
        color_continuous_scale="RdBu",
        zmin=-1,
        zmax=1,
        template="plotly_dark",
    )
    fig.update_layout(
        title=dict(text=title, x=0.0, xanchor="left", y=0.98, yanchor="top"),
        margin=dict(l=20, r=20, t=80, b=20),
        height=560,
    )
    return fig
