India Macro Intelligence — Final build

Included indicators:
- GDP growth
- Inflation
- Investment (gross capital formation as % GDP), replacing government debt
- USD/INR daily, capped at 26 November 2026
- FX reserves
- Current account

Snapshot comparison labels explicitly define changes:
- USD/INR: vs previous available daily observation
- Annual series: vs previous annual observation
- Percentage series: percentage-point difference

Install: pip install -r requirements.txt
Run: streamlit run app.py

Data: World Bank annual indicators and Frankfurter daily USD/INR series.
Live API and deployment were not tested in this environment.
