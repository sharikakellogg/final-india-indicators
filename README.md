# India Macro Intelligence

An institutional-style macro dashboard for monitoring India's growth, inflation, policy, currency, external resilience and capital flows.

## Deploy
1. Upload `app.py`, `requirements.txt` and this README to your GitHub repository.
2. Deploy `app.py` using Streamlit Community Cloud.

## Historical data and refresh
- **USD/INR:** Daily Federal Reserve H.10 series via FRED public CSV, historical from 1993 (subject to available observations).
- **Long-run macro:** World Bank WDI API for annual GDP growth, inflation, reserves, current account, government debt, exports/imports and population growth.
- **Recent-release indicators:** recent CPI, repo, quarterly GDP and IIP are logged observations in this build and are not represented as long historical series.
- **FPI/DII:** attempts the NSE endpoint; if unavailable, links to NSE and NSDL are shown rather than fabricated data.
- Data cutoff is 30 November 2026. Each source's release lag means its latest observation may be earlier.
- Refresh clears caches; live pulls are cached for up to one hour.

## Caveats
World Bank series are annual, so they should not be mistaken for monthly or quarterly measures. FRED USD/INR is a daily reference series and is not necessarily the RBI/FBIL reference rate. Flow endpoint access can vary. This is an educational monitoring dashboard, not investment advice.
