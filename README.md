# India Macro Monitor

Single-file Streamlit dashboard. Six indicators: CPI inflation, RBI repo rate, real policy rate (derived), real GDP growth, industrial production (IIP), USD/INR.

## Run
```bash
pip install -r requirements.txt
streamlit run app.py
```
To publish: put these three files in a GitHub repo and deploy `app.py` on Streamlit Community Cloud. No API keys, no other files.

## How data and refresh work
- **Live, pulled when the page opens (cached one hour):** USD/INR from ECB reference rates (Frankfurter), with the Federal Reserve H.10 rate via FRED's public CSV as fallback. CPI is attempted from the MoSPI API.
- **Release-driven, logged by hand:** repo rate, GDP, IIP, and CPI months the API does not return. They sit in `SEED_ROWS` at the top of `app.py`, each with its official source URL and the date it was checked. After a release, add one line.
- The page shows the last successful live refresh time separately from each series' latest observation date. A failed pull is flagged on the page and never updates its timestamp. "Refresh data now" forces a new pull.

## Verification
The "Sources and verification" tab lists every logged figure with its source link. Check one value per series against its source and one USD/INR day against the ECB page, and cite that in your submission.

## Limits
CPI uses MoSPI's new 2024 base from January 2026, so only about ten months of y/y history exist. Latest CPI and IIP are provisional. USD/INR is an ECB reference rate, not the RBI/FBIL rate. Educational only, not investment advice.
