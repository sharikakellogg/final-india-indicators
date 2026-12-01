# India Macro Intelligence — Final build

Streamlit macro dashboard monitoring India's growth, inflation, FX, external resilience and investment.

## Indicators and sections
- GDP growth and inflation — Growth & Prices
- USD/INR (daily) and FX reserves — Currency & External Resilience
- Current account and gross capital formation (% of GDP) — external/investment analysis
- Government debt removed

## Dashboard features
- Macro snapshot with explicit comparison basis
- Historical chart windows: 10, 20, 30 years or full series
- Exact daily date hover for USD/INR
- Chart-specific economic context, investor implications and watchpoints
- CSV download, source links, timestamp and one-hour cache
- Graceful API error reporting

## Data sources
World Bank World Development Indicators for annual series; Frankfurter for the daily USD/INR series. Annual series are clearly labeled as annual.

## Run locally
```bash
pip install -r requirements.txt
streamlit run app.py
```
