# India Macro Intelligence — Final V3

Institutional-style macro monitor for India.

Indicators: GDP growth, inflation, daily USD/INR (through 26 Nov 2026), foreign-exchange reserves, current account, and gross fixed capital formation (% of GDP).

The Investment & Demand indicator uses the World Bank series `NE.GDI.FTOT.ZS` (Gross fixed capital formation, % of GDP). The dashboard retains substantive investment context if a feed is unavailable.

Run locally: `pip install -r requirements.txt` then `streamlit run app.py`. Deploy on Streamlit Community Cloud using these files.

Data availability depends on external API connectivity.
