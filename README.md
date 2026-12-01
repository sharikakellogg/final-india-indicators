# India Macro Intelligence — Final V3

Institutional-style India macro dashboard.

## Indicators
- GDP growth — World Bank
- Inflation — World Bank
- USD/INR — daily series via Frankfurter, chart cutoff 26 November 2026
- FX reserves — World Bank
- Current account — World Bank
- Government debt — IMF Fiscal Monitor DataMapper, general government gross debt (% GDP), current endpoint with legacy fallback

## Features
- Macro snapshot cards
- Three analytical sections
- Historical charts (10, 20, 30 years or full history)
- Exact date on USD/INR hover
- CSV download
- Source links and retrieval timestamp
- One-hour caching and error handling

## Run
`pip install -r requirements.txt` then `streamlit run app.py`.

The app retrieves data live when deployed. IMF values may include estimates or forecasts where the source dataset indicates them. All series are labeled with source and observation period.
