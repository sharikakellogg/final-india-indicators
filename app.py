import streamlit as st
import pandas as pd
import requests
import plotly.express as px
from datetime import datetime, timezone

st.set_page_config(page_title="India | Macro Monitor", page_icon="🇮🇳", layout="wide")
st.markdown("""<style>.block-container{padding-top:1.5rem;max-width:1250px}[data-testid="stMetric"]{background:rgba(128,128,128,.08);padding:16px;border-radius:12px;border:1px solid rgba(128,128,128,.15)}</style>""",unsafe_allow_html=True)

INDICATORS={"GDP growth":{"code":"NY.GDP.MKTP.KD.ZG","unit":"%","description":"Annual real GDP growth"},"Inflation":{"code":"FP.CPI.TOTL.ZG","unit":"%","description":"Annual consumer price inflation"},"USD/INR":{"code":"PA.NUS.FCRF","unit":"INR per USD","description":"Annual official exchange rate"},"FX reserves":{"code":"FI.RES.TOTL.CD","unit":"USD billions","description":"Total reserves, current USD, includes gold"},"Current account":{"code":"BN.CAB.XOKA.GD.ZS","unit":"% of GDP","description":"Current account balance as percentage of GDP"},"Government debt":{"code":"GC.DOD.TOTL.GD.ZS","unit":"% of GDP","description":"Central government debt as percentage of GDP"}}
API="https://api.worldbank.org/v2/country/IND/indicator/{code}?format=json&per_page=2000"

@st.cache_data(ttl=3600,show_spinner=False)
def fetch(code):
    r=requests.get(API.format(code=code),timeout=25);r.raise_for_status()
    payload=r.json()
    if not payload or len(payload)<2 or payload[1] is None: raise ValueError("No observations returned")
    rows=[{"year":int(x["date"]),"value":float(x["value"])} for x in payload[1] if x.get("value") is not None]
    df=pd.DataFrame(rows).sort_values("year")
    if df.empty: raise ValueError("No usable observations")
    return df

st.title("🇮🇳 India Macro Monitor")
st.markdown("### Growth · Prices · Currency · External resilience")
st.markdown("An interactive macroeconomic dashboard using public World Bank data.")
with st.sidebar:
    st.header("Dashboard controls")
    period=st.selectbox("Historical window",["10 years","20 years","30 years","All available"],index=2)
    start={"10 years":2014,"20 years":2004,"30 years":1994,"All available":0}[period]
    st.caption("API data are cached for one hour.")
    if st.button("↻ Refresh data now",use_container_width=True): fetch.clear();st.rerun()
    st.divider()
    st.markdown("[World Bank API](https://api.worldbank.org/)")

data={};errors={}
with st.spinner("Retrieving latest available data..."):
    for name,meta in INDICATORS.items():
        try:
            df=fetch(meta["code"])
            data[name]=df[df.year>=start] if start else df
        except Exception as e: errors[name]=str(e)

cols=st.columns(4)
for col,name in zip(cols,INDICATORS):
    if name in data and not data[name].empty:
        last=data[name].iloc[-1];val=last.value/1e9 if name=="FX reserves" else last.value
        col.metric(name,f"{val:,.2f} {INDICATORS[name]['unit']}")
        col.caption(f"Latest observation: {int(last.year)}")
    else: col.metric(name,"Unavailable");col.caption(errors.get(name,"No data"))
st.divider()

for key,title,ylabel in [("GDP growth","Real GDP growth","Annual growth (%)"),("Inflation","Consumer price inflation","Annual inflation (%)"),("USD/INR","Exchange rate: INR per USD","INR per USD"),("FX reserves","Foreign exchange reserves","USD billions"),("Current account","Current account balance","% of GDP"),("Government debt","Central government debt","% of GDP")]:
    if key not in data or data[key].empty:
        st.error(f"{title}: data unavailable. {errors.get(key,'')}");continue
    df=data[key].copy()
    if key=="FX reserves":df["value"]=df.value/1e9
    fig=px.line(df,x="year",y="value",title=title,markers=True)
    fig.update_traces(line_width=3,marker_size=5)
    fig.update_layout(height=330,margin=dict(l=10,r=10,t=50,b=10),xaxis_title=None,yaxis_title=ylabel,hovermode="x unified",showlegend=False,title_font_size=18)
    fig.update_xaxes(dtick=5)
    st.plotly_chart(fig,use_container_width=True)

st.divider()
st.subheader("Data quality & methodology")
st.markdown("""- **Frequency:** Annual for all four indicators.
- **GDP:** Real GDP growth, annual percentage.
- **Inflation:** Annual CPI inflation, percentage.
- **USD/INR:** Annual official exchange rate, local currency per US dollar. Higher means rupee depreciation.
- **FX reserves:** Total reserves in current US dollars, shown in billions. This series includes gold.
- **Refresh:** API data fetched at runtime and cached for one hour. Use the refresh button to clear cache.
- **Latest observation:** The latest year returned per series; release dates may lag the current date.""")
st.caption("Source: World Bank Indicators API.")
with st.expander("Indicator codes, API links and retrieval timestamp"):
    for name,meta in INDICATORS.items():
        st.markdown(f"**{name}** — `{meta['code']}`")
        st.markdown(f"[Open series API](https://api.worldbank.org/v2/country/IND/indicator/{meta['code']}?format=json)")
    st.markdown("**Dashboard retrieval time (UTC):** "+datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S"))
st.subheader("Download data")
for name,meta in INDICATORS.items():
    if name in data and not data[name].empty:
        st.download_button(f"Download {name} CSV",data[name].to_csv(index=False).encode(),file_name=f"{name.lower().replace('/','_').replace(' ','_')}.csv",mime="text/csv",key=name)
