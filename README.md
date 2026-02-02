# Market Dashboard

A professional, interactive market analytics dashboard built with **Python** and **Streamlit**.  
Designed to be approachable for non-experts while still offering accurate, meaningful financial insights.

This project emphasizes clean architecture, rate-limited data access, and a clear user experience over raw trading complexity.

---

## Features

- Live market data via Polygon.io
- Candlestick price charts with volume
- Benchmark comparison (e.g., SPY overlay)
- Watchlist with snapshot sparklines
- Key performance metrics (price, returns, volatility)
- Intelligent caching to reduce API usage
- Built-in rate-limit handling and retries
- Clean, readable layout optimized for clarity
- Fully local and private by default

---

## Tech Stack

- Python 3.11
- Streamlit
- Pandas
- Plotly
- Polygon.io API

---

## Project Structure

```text
Market-Dashboard/
├── app/
│   └── dashboard.py
├── market_dashboard/
│   ├── config.py
│   ├── symbols.py
│   ├── metrics.py
│   ├── plotting.py
│   └── data/
│       ├── cache.py
│       ├── rate_limit.py
│       └── providers/
│           └── polygon.py
├── .streamlit/
│   └── secrets.toml.example
├── environment.yml
├── .gitignore
└── README.md
