# India Macro Monitor

A simple Streamlit dashboard for institutional-investor monitoring of six India macro indicators.

## Indicators
1. Real GDP growth (annual, World Bank)
2. CPI inflation (annual, World Bank)
3. USD/INR (daily, FRED / Federal Reserve H.10)
4. Foreign-exchange reserves incl. gold (annual, World Bank)
5. Current-account balance (% GDP, annual, World Bank)
6. Central-government debt (% GDP, annual, World Bank)

Each series loads independently. A source failure in one indicator will not stop the rest of the dashboard.

## Run locally
```bash
pip install -r requirements.txt
streamlit run app.py
```

## Deploy
Upload `app.py`, `requirements.txt`, and `README.md` to a GitHub repository and deploy `app.py` using Streamlit Community Cloud.

Data refreshes hourly, or manually using the Refresh data button. Source data publication lags apply. The dashboard does not fabricate missing observations.
