# India Macro Monitor 🇮🇳

Four annual macroeconomic series for India from the World Bank Indicators API.

- Real GDP growth — `NY.GDP.MKTP.KD.ZG`
- CPI inflation — `FP.CPI.TOTL.ZG`
- Official exchange rate — `PA.NUS.FCRF` (INR per USD)
- Total reserves — `FI.RES.TOTL.CD` (current USD, displayed in billions)\n- Current account balance — `BN.CAB.XOKA.GD.ZS` (% of GDP)\n- Central government debt — `GC.DOD.TOTL.GD.ZS` (% of GDP)

## Run
```bash
pip install -r requirements.txt
streamlit run app.py
```

## Deploy
1. Push `app.py`, `requirements.txt`, and `README.md` to GitHub.
2. Visit https://share.streamlit.io/
3. Connect GitHub, select the repo and `app.py`, deploy.

The app fetches data at runtime and caches for one hour. A refresh button clears the cache. No extra CSV files or Actions workflow are needed.

## Sources and methodology
World Bank Indicators API. All four series are annual. The exchange rate is INR per USD; higher values indicate rupee depreciation. Reserves are current USD and include gold.

## Verification
Use the refresh button, record the displayed UTC retrieval timestamp, check each indicator API link/latest observation, and capture screenshots of the dashboard and API pages.
