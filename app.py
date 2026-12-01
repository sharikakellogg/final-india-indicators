import streamlit as st
import pandas as pd
import requests
import time
from datetime import date
from datetime import datetime, timezone
import plotly.express as px

st.set_page_config(page_title="India Macro Intelligence", page_icon="🇮🇳", layout="wide")
st.markdown("""
<style>
:root { --navy:#10243a; --teal:#2a9d8f; }
.stApp { background:#f5f7fa; color:#15293d; }
[data-testid="stHeader"] {background:transparent;}
.block-container {padding-top:2rem; max-width:1450px;}
.hero {background:linear-gradient(120deg,#10243a,#183e58); padding:28px 32px; border-radius:16px; color:#fff; margin-bottom:20px;}
.hero .eyebrow {letter-spacing:2px; font-size:12px; color:#b8d4df; font-weight:700;}
.hero h1 {color:white; margin:8px 0 4px 0; font-size:36px;}
.hero p {color:#d7e4eb; font-size:16px; margin:0;}
.section {font-size:22px; font-weight:750; color:#10243a; padding:12px 0 3px 0;}
.metric-card {background:white; border:1px solid #e1e7ed; border-radius:14px; padding:17px 20px; min-height:130px;}
.metric-label {font-size:13px; font-weight:700; letter-spacing:.6px; color:#66798b;}
.metric-value {font-size:30px; font-weight:800; color:#10243a; margin:8px 0 4px;}
.metric-meta {font-size:12px; color:#708090;}
.note {background:#eaf2f6; padding:14px 18px; border-radius:10px; border-left:4px solid #2a9d8f;}
footer {visibility:hidden;}
</style>
""", unsafe_allow_html=True)

INDICATORS = {
 "GDP growth": ("NY.GDP.MKTP.KD.ZG", "Annual real GDP growth (%)", "Growth & Prices", "%"),
 "Inflation": ("FP.CPI.TOTL.ZG", "Annual consumer price inflation (%)", "Growth & Prices", "%"),
 "USD/INR": ("PA.NUS.FCRF", "Official exchange rate (INR per USD)", "Currency & External Resilience", "INR/USD"),
 "FX reserves": ("FI.RES.TOTL.CD", "Total reserves including gold (US$)", "Currency & External Resilience", "US$"),
 "Current account": ("BN.CAB.XOKA.CD", "Current account balance (US$)", "Currency & External Resilience", "US$"),
 "Government debt": ("GGXWDG_NGDP", "General government gross debt (% GDP)", "Fiscal Position", "% GDP"),
}

@st.cache_data(ttl=3600, show_spinner=False)
def fetch_series(code):
    if code == "GGXWDG_NGDP":
        # IMF Fiscal Monitor: general-government gross debt (% of GDP).
        # Try the current DataMapper v2 endpoint first, then v1 as a fallback.
        payload = None
        last_error = None
        for api_version in ("v2", "v1"):
            url=f"https://www.imf.org/external/datamapper/api/{api_version}/{code}/IND"
            try:
                r=requests.get(url,timeout=25,headers={"User-Agent":"IndiaMacroMonitor/1.0"})
                r.raise_for_status()
                payload=r.json()
                if payload: break
            except Exception as e:
                last_error=e
        if not payload:
            raise ValueError(f"IMF Fiscal Monitor retrieval failed: {last_error}")
        values = payload.get("values",{}).get(code,{}).get("IND",{}) if isinstance(payload,dict) else {}
        if not values and isinstance(payload,dict):
            # Some API responses nest country data differently.
            values=payload.get(code,{}).get("IND",{}) or payload.get("IND",{})
        rows=[{"Year":int(y),"Value":v} for y,v in values.items() if v is not None]
        df=pd.DataFrame(rows)
        if df.empty: raise ValueError("IMF Fiscal Monitor returned no debt observations")
        return df.sort_values("Year")
    url=f"https://api.worldbank.org/v2/country/IND/indicator/{code}?format=json&per_page=1000"
    r=requests.get(url,timeout=25)
    r.raise_for_status()
    payload=r.json()
    if not isinstance(payload,list) or len(payload)<2 or payload[1] is None:
        raise ValueError("World Bank returned no observations")
    rows=[{"Year":int(x["date"]), "Value":x["value"]} for x in payload[1] if x.get("value") is not None]
    df=pd.DataFrame(rows).sort_values("Year")
    if df.empty: raise ValueError("No non-null observations")
    return df

@st.cache_data(ttl=3600, show_spinner=False)
def fetch_usdinr_daily():
    # Daily USD/INR series, with the dashboard intentionally capped at 26 Nov 2026.
    start, end = "2000-01-01", "2026-11-26"
    url=f"https://api.frankfurter.dev/v1/{start}..{end}?base=USD&symbols=INR"
    r=requests.get(url,timeout=25)
    r.raise_for_status()
    payload=r.json()
    rows=[{"Year":pd.to_datetime(d).year,"Date":d,"Value":v.get("INR")} for d,v in payload.get("rates",{}).items() if v.get("INR") is not None]
    df=pd.DataFrame(rows)
    if df.empty: raise ValueError("Daily USD/INR API returned no observations")
    df["Date"]=pd.to_datetime(df["Date"])
    return df.sort_values("Date")

@st.cache_data(ttl=3600, show_spinner=False)
def load_all():
    data, errors = {}, {}
    for name,(code,desc,section,unit) in INDICATORS.items():
        try:
            data[name]=fetch_usdinr_daily() if name=="USD/INR" else fetch_series(code)
        except Exception as e: errors[name]=str(e)
    return data,errors

def fmt(name,val):
    if val is None or pd.isna(val): return "—"
    if name in ("GDP growth","Inflation","Government debt"): return f"{val:,.2f}%"
    if name=="USD/INR": return f"₹{val:,.2f}"
    if name=="FX reserves": return f"${val/1e9:,.1f}B"
    if name=="Current account": return f"${val/1e9:,.1f}B"
    return f"{val:,.2f}"

st.markdown("""
<div class="hero">
<div class="eyebrow">INDIA · COUNTRY MONITOR</div>
<h1>India Macro Intelligence</h1>
<p>Growth, prices, currency, external resilience and fiscal position.</p>
</div>
""",unsafe_allow_html=True)

with st.spinner("Retrieving latest available public data…"):
    datasets, errors=load_all()

if not datasets:
    st.error("Unable to retrieve any indicator data. Please check your connection and try again.")
    st.caption("No values are fabricated. Source: World Bank API.")
    st.stop()

# snapshot
st.markdown('<div class="section">Macro snapshot</div>',unsafe_allow_html=True)
cols=st.columns(3)
for i,(name,(code,desc,section,unit)) in enumerate(INDICATORS.items()):
    if name not in datasets: continue
    df=datasets[name]
    latest=df.iloc[-1]; previous=df.iloc[-2] if len(df)>1 else None
    delta=f"Change: {latest.Value-previous.Value:+,.2f}" if previous is not None else "No prior observation"
    obs_label=str(latest.Date.date()) if name=="USD/INR" else str(int(latest.Year))
    with cols[i%3]:
        st.markdown(f"""<div class="metric-card"><div class="metric-label">{name.upper()}</div>
        <div class="metric-value">{fmt(name,latest.Value)}</div>
        <div class="metric-meta">Observation: {obs_label} · {delta}</div></div>""",unsafe_allow_html=True)
    if i%3==2: cols=st.columns(3)

st.markdown('<div class="section">Macro analysis</div>',unsafe_allow_html=True)
tabs=st.tabs(["Growth & Prices","Currency & External Resilience","Fiscal Position"])
tab_names=["Growth & Prices","Currency & External Resilience","Fiscal Position"]
for tab,section in zip(tabs,tab_names):
    with tab:
        selected=[n for n,v in INDICATORS.items() if v[2]==section and n in datasets]
        if not selected:
            st.info("No data available for this section.")
            continue
        for name in selected:
            df=datasets[name].copy()
            code,desc,_,unit=INDICATORS[name]
            is_fx=name=="USD/INR"
            if is_fx: df["Year"] = df["Date"].dt.year
            with st.expander(name,expanded=True):
                years=st.selectbox("Historical window",["10 years","20 years","30 years","Full history"],index=1,key=f"window_{name}")
                if years=="10 years": df=df[df.Year>=df.Year.max()-9]
                elif years=="20 years": df=df[df.Year>=df.Year.max()-19]
                elif years=="30 years": df=df[df.Year>=df.Year.max()-29]
                if is_fx: df=df.groupby("Date",as_index=False).agg({"Year":"first","Value":"mean"})
                fig=px.line(df,x=("Date" if is_fx else "Year"),y="Value",markers=True,title=desc)
                fig.update_layout(template="plotly_white",height=360,margin=dict(l=10,r=10,t=55,b=20),
                    xaxis_title=None,yaxis_title=unit,hovermode="closest")
                if is_fx:
                    fig.update_traces(
                        line_width=3,marker_size=5,
                        hovertemplate="Date: %{x|%d %b %Y}<br>USD/INR: ₹%{y:.4f}<extra></extra>"
                    )
                    fig.update_xaxes(tickformat="%b %Y")
                else:
                    fig.update_traces(line_width=3,marker_size=5,
                        hovertemplate="Year: %{x}<br>Value: %{y:.3f}<extra></extra>")
                st.plotly_chart(fig,use_container_width=True,config={"displayModeBar":False})
                latest=df.iloc[-1]
                latest_obs=str(latest.Date.date()) if is_fx else str(int(latest.Year))
                st.markdown(f"**Latest in selected range:** {fmt(name,latest.Value)} ({latest_obs})")
                st.markdown(f"**Data interpretation:** The series shows the historical trajectory of {name.lower()}. Assess the latest reading against its own history, changes in direction, and the broader macro context; this indicator alone is not a complete assessment.")
                st.markdown(f"**Investor implications:** Monitor this series alongside growth, inflation, external financing conditions and policy responses when evaluating India's macro risk and opportunity profile.")
                st.markdown("**Watchpoints:** Subsequent data releases, revisions, policy actions and whether the trend persists.")
                st.caption(f"Source: {"IMF Fiscal Monitor" if name=="Government debt" else "Frankfurter" if name=="USD/INR" else "World Bank"} · Indicator code: {code} · Frequency: {"daily (USD/INR; capped at 26 Nov 2026)" if name=="USD/INR" else "annual"} · Latest observation: {datasets[name].Date.max().date() if name=="USD/INR" else int(datasets[name].Year.max())}")

st.markdown('<div class="section">Data & methodology</div>',unsafe_allow_html=True)
st.markdown("""<div class="note">Most indicators are retrieved from the World Bank API and cached for up to one hour. USD/INR uses a daily exchange-rate series. Government debt uses the IMF Fiscal Monitor general-government gross-debt series, including IMF estimates/forecasts where supplied. The dashboard labels observation years and does not imply that annual series provide monthly or quarterly readings. Interpretations are analytical framing, not forecasts.</div>""",unsafe_allow_html=True)
st.markdown("**Data sources**")
for name,(code,desc,section,unit) in INDICATORS.items():
    url=("https://api.frankfurter.dev/v1/2000-01-01..2026-11-26?base=USD&symbols=INR" if name=="USD/INR" else "https://www.imf.org/external/datamapper/api/v2/GGXWDG_NGDP/IND" if name=="Government debt" else f"https://api.worldbank.org/v2/country/IND/indicator/{code}?format=json")
    source_code=("Frankfurter daily series" if name=="USD/INR" else "IMF Fiscal Monitor (DataMapper API v2): GGXWDG_NGDP" if name=="Government debt" else code)
    st.markdown(f"- **{name}:** [{desc}]({url}) · `{source_code}`")
st.caption(f"Retrieved / rendered: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}")

combined=None
for name,df in datasets.items():
    series=(df.groupby("Year",as_index=False)["Value"].mean() if name=="USD/INR" else df[["Year","Value"]]).rename(columns={"Value":name})
    combined=series if combined is None else combined.merge(series,on="Year",how="outer")
if combined is not None:
    combined=combined.sort_values("Year")
    st.download_button("Download consolidated data (CSV)",combined.to_csv(index=False).encode("utf-8"),
        file_name="india_macro_indicators.csv",mime="text/csv")

if errors:
    with st.expander("Data retrieval issues"):
        for name,error in errors.items(): st.warning(f"{name}: {error}")
st.caption("This dashboard is a monitoring tool. Data availability, definitions and revisions may affect the latest observations.")
