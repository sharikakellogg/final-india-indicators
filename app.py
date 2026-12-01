import streamlit as st
import pandas as pd
import requests
import plotly.express as px
from datetime import date

st.set_page_config(page_title="India Macro Monitor", page_icon="🇮🇳", layout="wide")

st.markdown("""
<style>
.block-container {max-width: 1200px; padding-top: 1.5rem; padding-bottom: 2rem;}
h1 {color:#102c45;}
[data-testid="stMetric"] {background:#f4f7fa;border:1px solid #e1e8ef;border-radius:12px;padding:14px;}
</style>
""", unsafe_allow_html=True)

CUTOFF = "2026-11-30"
WB = "https://api.worldbank.org/v2/country/IND/indicator/{}/?format=json&per_page=1000"

@st.cache_data(ttl=3600)
def wb_series(code):
    r=requests.get(WB.format(code), timeout=20)
    r.raise_for_status()
    payload=r.json()
    if len(payload)<2 or not payload[1]: return pd.DataFrame(columns=["date","value"])
    rows=[]
    for x in payload[1]:
        if x.get("value") is not None:
            rows.append({"date":pd.to_datetime(x["date"],format="%Y"),"value":float(x["value"])})
    df=pd.DataFrame(rows)
    if not df.empty:
        df=df.sort_values("date")
        df=df[df.date<=pd.Timestamp(CUTOFF)]
    return df

@st.cache_data(ttl=3600)
def fx_series():
    url="https://fred.stlouisfed.org/graph/fredgraph.csv?id=DEXINUS&cosd=1993-01-01"
    r=requests.get(url,timeout=20)
    r.raise_for_status()
    df=pd.read_csv(pd.io.common.StringIO(r.text))
    df.columns=["date","value"]
    df["date"]=pd.to_datetime(df["date"],errors="coerce")
    df["value"]=pd.to_numeric(df["value"],errors="coerce")
    df=df.dropna().sort_values("date")
    return df[df.date<=pd.Timestamp(CUTOFF)]

INDICATORS=[
    ("GDP growth","NY.GDP.MKTP.KD.ZG","Annual real GDP growth (%)","Growth"),
    ("Inflation","FP.CPI.TOTL.ZG","Annual CPI inflation (%)","Prices"),
    ("FX reserves","FI.RES.TOTL.CD","Foreign reserves incl. gold (US$)","External"),
    ("Current account","BN.CAB.XOKA.GD.ZS","Current account balance (% GDP)","External"),
    ("Government debt","GC.DOD.TOTL.GD.ZS","Central government debt (% GDP)","Fiscal"),
]

st.title("🇮🇳 India Macro Monitor")
st.caption("A concise country dashboard for institutional investors · Data cutoff: 30 November 2026")
st.markdown("Monitor growth, price stability, external resilience, currency risk and sovereign balance-sheet context.")

if st.button("↻ Refresh data"):
    wb_series.clear(); fx_series.clear(); st.rerun()

# Fetch independently so one provider/indicator failure cannot crash the page.
data={}
errors={}
for label,code,unit,group in INDICATORS:
    try: data[label]=wb_series(code)
    except Exception as e: errors[label]=str(e)
try: data["USD/INR"]=fx_series()
except Exception as e: errors["USD/INR"]=str(e)

# KPI row: keep simple, let cards wrap on smaller screens.
kpis=[
 ("GDP growth","GDP growth","%"),
 ("Inflation","Inflation","%"),
 ("USD/INR","USD/INR","₹"),
 ("FX reserves","FX reserves","US$"),
 ("Current account","Current account","%"),
 ("Government debt","Government debt","%"),
]
cols=st.columns(3)
for i,(title,key,unit) in enumerate(kpis):
    df=data.get(key,pd.DataFrame())
    with cols[i%3]:
        if not df.empty:
            v=df.iloc[-1]["value"]
            dt=df.iloc[-1]["date"]
            if key=="FX reserves": val=f"${v/1e9:,.0f}B"
            elif key=="USD/INR": val=f"₹{v:,.2f}"
            else: val=f"{v:,.2f}%"
            st.metric(title,val)
            st.caption(f"Latest observation: {dt:%Y}")
        else:
            st.metric(title,"Unavailable")
            st.caption("No data returned")

st.divider()
st.subheader("Economic indicators")
descriptions={
"GDP growth":"Real GDP growth: a broad measure of economic momentum.",
"Inflation":"Consumer-price inflation: pressure on purchasing power and monetary policy.",
"USD/INR":"Rupees per US dollar. A rising series indicates rupee depreciation.",
"FX reserves":"Official foreign-exchange reserves including gold: external liquidity buffer.",
"Current account":"Current-account balance as a share of GDP: external financing context.",
"Government debt":"Central-government debt as a share of GDP: sovereign balance-sheet context."
}
for label,code,unit,group in INDICATORS:
    pass
# Plot all six in a straightforward stacked layout.
chart_order=["GDP growth","Inflation","USD/INR","FX reserves","Current account","Government debt"]
for label in chart_order:
    df=data.get(label,pd.DataFrame())
    with st.container(border=True):
        st.markdown(f"**{label}**")
        st.caption(descriptions[label])
        if df.empty:
            st.warning(f"{label} data are currently unavailable from the source. The rest of the dashboard remains available.")
            if label in errors: st.caption(errors[label][:300])
        else:
            d=df.copy()
            d["date"]=pd.to_datetime(d["date"])
            if label=="FX reserves": d["value"]=d["value"]/1e9; ytitle="US$ billions"
            elif label=="USD/INR": ytitle="INR per US dollar"
            else: ytitle="Percent"
            fig=px.line(d,x="date",y="value",markers=False)
            fig.update_layout(height=300,margin=dict(l=10,r=10,t=20,b=10),yaxis_title=ytitle,xaxis_title="",showlegend=False)
            fig.update_xaxes(rangeslider_visible=True)
            st.plotly_chart(fig,use_container_width=True)
            st.caption(f"Source: World Bank · Latest observation: {d.iloc[-1].date:%Y}" if label!="USD/INR" else f"Source: FRED (Federal Reserve H.10) · Latest observation: {d.iloc[-1].date:%Y-%m-%d}")
            st.download_button(f"Download {label} data (CSV)",d.to_csv(index=False).encode(),file_name=f"{label.lower().replace('/','-').replace(' ','_')}.csv",key=f"dl_{label}")

st.divider()
st.subheader("Sources and methodology")
st.markdown("""
- **World Bank World Development Indicators:** real GDP growth, CPI inflation, reserves, current account and central-government debt. These are annual series and may have publication lags.
- **FRED / Federal Reserve H.10:** daily USD/INR exchange-rate series.
- Charts use the latest observations available from the source, not a fabricated value at the dashboard cutoff.
- The dashboard fetches each series independently; an unavailable source does not prevent the other charts from loading.
- This is an informational monitoring dashboard, not investment advice.
""")
st.caption("Data are cached for one hour. Select Refresh data to clear the cache.")
