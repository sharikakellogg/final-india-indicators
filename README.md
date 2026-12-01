# India Macro Intelligence

Streamlit dashboard with six macro indicators, charts, download buttons and rule-based investor interpretation.

## Deploy
1. Upload `app.py`, `requirements.txt` to a GitHub repository.
2. In Streamlit Community Cloud, deploy `app.py` from the repository.

## Frequencies and sources
GDP and government debt: annual World Bank indicators. FX: daily FRED. CPI, reserves and current-account series attempt higher-frequency feeds and fall back to annual World Bank data where configured. The app labels the frequency and the latest observation date. Data feeds are not live-tested in this package; cross-check latest releases with RBI/MoSPI.
