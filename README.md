# India Macro Intelligence

Institutional-style Streamlit dashboard with annual World Bank indicators, daily USD/INR, and sparse NPCI UPI-volume checkpoints.

## Run

```bash
pip install -r requirements.txt
streamlit run app.py
```

## Data and caveats
- GDP growth, inflation, reserves, current account: World Bank API.
- USD/INR: Frankfurter/ECB daily reference-rate series, intentionally capped at 26 Nov 2026 in the code.
- UPI: NPCI-derived sparse checkpoints (not a complete monthly series); observations are deliberately not represented as an automated full-monthly feed. The most recent included checkpoint is October 2026 (25.47 billion).
- Data sources and limits are shown in the app. API availability can change.

The app includes a CSV download and chart windows. No claim is made that UPI checkpoint data is a complete monthly time series.
