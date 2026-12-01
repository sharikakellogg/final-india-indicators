# India Macro Intelligence — V3 Institutional-style redesign

A Streamlit dashboard for monitoring six India macro indicators using public World Bank data.

## Features
- Institutional-style navy interface and snapshot cards
- Six annual World Bank series: GDP growth, inflation, USD/INR, reserves, current account, central government debt
- Three analytical sections
- Historical charts (10, 20, 30 years or full history)
- Consolidated CSV export
- Source links, retrieval timestamp, cache (one hour), and graceful error handling

## Run locally
```bash
pip install -r requirements.txt
streamlit run app.py
```

## Deploy
Push `app.py`, `requirements.txt`, and this README to a GitHub repository, then deploy from Streamlit Community Cloud.

## Important methodology note
All indicators are annual World Bank series in this version. Annual series are not monthly/quarterly releases. The app displays latest available observation years and does not fabricate data.
