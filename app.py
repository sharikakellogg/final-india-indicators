import streamlit as st
import pandas as pd
import requests
from datetime import datetime, timezone
import plotly.express as px

st.set_page_config(page_title="India Macro Intelligence", page_icon="🇮🇳", layout="wide")
st.markdown("""
<style>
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
</style>""", unsafe_allow_html=True)

INDICATORS = {
 "GDP growth": ("NY.GDP.MKTP.KD.ZG", "Annual real GDP growth (%)", "Growth & Prices", "%", "annual"),
 "Inflation": ("FP.CPI.TOTL.ZG", "Annual consumer price inflation (%)", "Growth & Prices", "%", "annual"),
 "USD/INR": ("daily", "Official exchange rate (INR per USD)", "Currency & External Resilience", "INR/USD", "daily"),
 "FX reserves": ("FI.RES.TOTL.CD", "Total reserves including gold (US$)", "Currency & External Resilience", "US$", "annual"),
 "Current account": ("BN.CAB.XOKA.CD", "Current account balance (US$)", "Currency & External Resilience", "US$", "annual"),
 "UPI transactions": ("NPCI", "Monthly UPI transaction volume (billions)", "Digital Economy & Trade", "Billions of transactions", "checkpoint"),
 "Services exports": ("BX.GSR.NFSV.CD", "Services exports (current US$)", "Digital Economy & Trade", "US$", "annual"),
}

@st.cache_data(ttl=3600, show_spinner=False)
def fetch_world_bank(code):
    url=f"https://api.worldbank.org/v2/country/IND/indicator/{code}?format=json&per_page=1000"
    r=requests.get(url,timeout=25); r.raise_for_status(); p=r.json()
    if not isinstance(p,list) or len(p)<2 or p[1] is None: raise ValueError("World Bank returned no observations")
    rows=[{"Year":int(x["date"]),"Value":x["value"]} for x in p[1] if x.get("value") is not None]
    df=pd.DataFrame(rows).sort_values("Year")
    if df.empty: raise ValueError("No non-null observations")
    return df

@st.cache_data(ttl=3600, show_spinner=False)
def fetch_fx():
    url="https://api.frankfurter.dev/v1/2000-01-01..2026-11-26?base=USD&symbols=INR"
    r=requests.get(url,timeout=25); r.raise_for_status(); p=r.json()
    df=pd.DataFrame([{"Date":pd.to_datetime(d),"Year":pd.to_datetime(d).year,"Value":v.get("INR")} for d,v in p.get("rates",{}).items() if v.get("INR") is not None])
    if df.empty: raise ValueError("No USD/INR observations")
    return df.sort_values("Date")

# Official-source-derived historical checkpoint series. These are explicitly labelled as checkpoints,
# not continuous monthly or daily datasets.
@st.cache_data(ttl=3600, show_spinner=False)
def load_data():
    data, errors = {}, {}
    for name, (code, desc, section, unit, freq) in INDICATORS.items():
        if name == "UPI transactions": continue
        try: data[name]=fetch_fx() if name=="USD/INR" else fetch_world_bank(code)
        except Exception as e: errors[name]=str(e)
    data["UPI transactions"] = pd.DataFrame({"Year":[2020,2021,2022,2023,2024,2025,2026],"Date":pd.to_datetime(["2020-06-30","2021-06-30","2022-06-30","2023-06-30","2024-06-30","2025-06-30","2026-10-31"]),"Value":[1.34,2.80,6.30,9.30,13.90,18.40,25.47]})
    return data, errors

def fmt(name,val):
    if val is None or pd.isna(val): return "—"
    if name in ("GDP growth","Inflation"): return f"{val:,.2f}%"
    if name=="UPI transactions": return f"{val:,.2f}B"
    if name=="USD/INR": return f"₹{val:,.2f}"
    if name=="FX reserves": return f"${val/1e9:,.1f}B"
    if name=="Current account": return f"${val/1e9:,.1f}B"
    if name in ("Remittances","Services exports"): return f"${val/1e9:,.1f}B"
    return f"{val:,.2f}"

def compact_delta(name, val):
    if name in ("FX reserves", "Current account", "Services exports"):
        return f"${val/1e9:+,.1f}B"
    if name in ("GDP growth", "Inflation"):
        return f"{val:+,.2f} pp"
    if name == "UPI transactions":
        return f"{val:+,.2f}B"
    if name == "USD/INR":
        return f"₹{val:+,.2f}"
    return f"{val:+,.2f}"

st.markdown("""<div class="hero"><div class="eyebrow">INDIA · COUNTRY MONITOR</div><h1>India Macro Intelligence</h1><p>Growth, prices, currency, external resilience and India's structural economy.</p></div>""",unsafe_allow_html=True)
with st.spinner("Retrieving latest available public data…"):
    datasets, errors=load_data()
if not datasets:
    st.error("Unable to retrieve data. Check your connection and retry."); st.stop()

# snapshot cards, excluding sparse checkpoint datasets from misleading change comparisons where appropriate
st.markdown('<div class="section">Macro snapshot</div>',unsafe_allow_html=True)
card_names=list(datasets.keys()); cols=st.columns(3)
for i,name in enumerate(card_names):
    df=datasets[name]; latest=df.iloc[-1]; prev=df.iloc[-2] if len(df)>1 else None
    if prev is not None:
        d=float(latest.Value)-float(prev.Value)
        delta=f"Change vs prior observation: {compact_delta(name,d)}"
    else: delta="No prior observation"
    obs=str(latest.Date.date()) if "Date" in df.columns else str(int(latest.Year))
    with cols[i%3]: st.markdown(f'<div class="metric-card"><div class="metric-label">{name.upper()}</div><div class="metric-value">{fmt(name,latest.Value)}</div><div class="metric-meta">Observation: {obs} · {delta}</div></div>',unsafe_allow_html=True)
    if i%3==2: cols=st.columns(3)

st.markdown('<div class="section">Macro analysis</div>',unsafe_allow_html=True)
sections=["Growth & Prices","Currency & External Resilience","Digital Economy & Trade"]
tabs=st.tabs(sections)
for tab,section in zip(tabs,sections):
 with tab:
  names=[n for n,m in INDICATORS.items() if m[2]==section and n in datasets]
  if not names: st.info("No data available in this section."); continue
  for name in names:
   df=datasets[name].copy(); code,desc,_,unit,freq=INDICATORS[name]
   dated="Date" in df.columns
   if dated: df["Year"]=df.Date.dt.year
   is_fx=name=="USD/INR"
   with st.expander(name,expanded=True):
    window=st.selectbox("Historical window",["10 years","20 years","30 years","Full history"],index=1,key="win_"+name)
    if window=="10 years": df=df[df.Year>=df.Year.max()-9]
    elif window=="20 years": df=df[df.Year>=df.Year.max()-19]
    elif window=="30 years": df=df[df.Year>=df.Year.max()-29]
    if is_fx: df=df.groupby("Date",as_index=False).agg({"Year":"first","Value":"mean"})
    x="Date" if dated else "Year"
    chart_df=df.copy()
    chart_unit=unit
    if name in ("FX reserves", "Current account", "Services exports"):
        chart_df["Value"] = chart_df["Value"] / 1e9
        chart_unit="US$ billions"
    fig=px.line(chart_df,x=x,y="Value",markers=True,title=desc)
    fig.update_layout(template="plotly_white",height=360,margin=dict(l=10,r=10,t=55,b=20),xaxis_title=None,yaxis_title=chart_unit,hovermode="closest")
    if dated: fig.update_xaxes(tickformat="%b %Y")
    if is_fx: fig.update_traces(hovertemplate="Date: %{x|%d %b %Y}<br>USD/INR: ₹%{y:.4f}<extra></extra>")
    else: fig.update_traces(hovertemplate=("Date: %{x|%d %b %Y}<br>Value: %{y:.3f}<extra></extra>" if dated else "Year: %{x}<br>Value: %{y:.3f}<extra></extra>"))
    st.plotly_chart(fig,use_container_width=True,config={"displayModeBar":False})
    latest=df.iloc[-1]; obs=str(latest.Date.date()) if dated else str(int(latest.Year)); st.markdown(f"**Latest in selected range:** {fmt(name,latest.Value)} ({obs})")
    v=datasets[name].Value.dropna(); lv=float(v.iloc[-1]); pv=float(v.iloc[-2]) if len(v)>1 else lv; delta=lv-pv
    # Indicator-specific interpretation, watchpoints and careful AI linkage.
    commentary={
     "GDP growth":("Real GDP growth is the broad measure of economic expansion. The headline can conceal differences across consumption, investment, exports and government spending.","Growth informs the earnings and demand backdrop, but sector composition and productivity matter more than the headline alone.","Watch growth composition, revisions, investment, private consumption and whether expansion translates into corporate earnings.","AI may affect productivity, investment and sectoral growth over time, but there is no single established AI-adjusted GDP-growth series. Avoid attributing changes in headline growth to AI without evidence."),
     "Inflation":("Inflation tracks changes in consumer prices. Food and fuel shocks can be particularly important in India and may influence household purchasing power and monetary policy.","Inflation affects real demand, rates, input costs, valuation multiples and policy expectations.","Watch food, fuel, core inflation, monsoon conditions, oil prices and RBI policy signals.","AI could improve forecasting, logistics and pricing efficiency, but AI is not currently a directly identifiable driver of headline CPI. Treat potential effects as indirect and unquantified."),
     "USD/INR":("USD/INR is the rupee price of one US dollar. A rising rate denotes rupee depreciation. It reflects external balances, capital flows, relative inflation, dollar strength and policy actions.","FX movements affect imported inflation, foreign investor returns translated into dollars, exporters and companies with foreign-currency exposures.","Watch oil, dollar strength, portfolio flows, trade balance, reserves and volatility.","AI's effect on the rupee is indirect through productivity, export competitiveness, capital flows and energy demand; do not infer causation from the exchange-rate chart."),
     "FX reserves":("Reserves provide a liquidity buffer and can help manage external shocks and disorderly market conditions. Adequacy is more informative when considered against imports and external debt.","Reserve buffers affect external-risk perception and the capacity to smooth volatility, but do not guarantee a currency level.","Watch valuation effects, import cover, short-term debt and intervention needs.","AI-related investment may influence future capital flows or energy imports, but reserve movements cannot be attributed to AI without specific evidence."),
     "Current account":("The current account combines trade in goods and services, income and transfers. Deficits need to be considered alongside financing composition and export capacity.","A manageable deficit funded by stable flows differs from one relying heavily on volatile capital. The balance can affect currency and external vulnerability.","Watch oil, merchandise trade, services exports, remittances and financing flows.","AI could reshape services trade and energy imports, but its net current-account effect depends on export gains, import demand, investment and other channels; it is not directly measurable from this series."),
     "UPI transactions":("UPI volume reflects the scale of digital payment usage and adoption. This sparse series is a set of historical checkpoints, not a full monthly dataset; volume alone does not measure transaction value or economic welfare.","Digital payment rails can reduce friction and support merchant digitisation, fintech activity and commerce, although not every payment is incremental economic activity.","Watch transaction value, merchant adoption, fraud, uptime, concentration and P2P/P2M mix.","AI may enhance fraud detection, customer support, credit underwriting and payment analytics, but AI's effect on aggregate UPI volume is not separately measured here. Digital payments infrastructure and AI are related but distinct trends."),
     "Services exports":("Services exports are a major source of foreign-exchange earnings for India, including software, business, financial, transport and other services. The World Bank aggregate is annual and broad.","Export performance supports external receipts and can be a source of growth, while concentration in particular markets or service categories creates exposure to global demand and technology shifts.","Watch service-category composition, major markets, exchange rates, global demand, outsourcing and official RBI BoP releases.","AI is a material potential structural factor for India's services exports: it can automate some routine tasks and threaten parts of traditional IT/BPO demand, while also raising productivity, creating new services and enabling higher-value work. India's Economic Survey 2025–26 discusses evidence of faster growth in AI-exposed services categories after AI diffusion, but this aggregate chart cannot isolate AI's causal contribution. Treat AI as a transition risk and opportunity, not a forecast."),
    }
    context,implication,watch,ai=commentary[name]
    st.markdown(f"**Economic context:** {context} Latest value {fmt(name,lv)}, versus {fmt(name,pv)} in the previous observation ({compact_delta(name,delta)}).")
    st.markdown(f"**Investor implications:** {implication}")
    st.markdown(f"**Watchpoints:** {watch}")
    st.markdown(f"**AI lens:** {ai}")
    sources={"USD/INR":"Frankfurter daily series","UPI transactions":"NPCI-derived checkpoint series","Services exports":"World Bank"}
    source=sources.get(name,"World Bank")
    st.caption(f"Source: {source} · Code/source: {code} · Frequency: {freq} · Observation: {obs}")

st.markdown('<div class="section">Data & methodology</div>',unsafe_allow_html=True)
st.markdown("""<div class="note">World Bank annual indicators are retrieved through its API and cached for one hour. USD/INR uses a daily Frankfurter series, capped at 26 November 2026. UPI is a checkpoint series and is not a complete monthly dataset. Services exports use the annual World Bank series, a broad aggregate that can differ in definition or timing from RBI balance-of-payments releases. Snapshot changes are compared with the preceding observation in the series, not assumed to be month-on-month. Interpretations, including the AI commentary, are analytical framing and not forecasts or claims of causality. AI's impacts are discussed only where the transmission mechanism is relevant and evidence is qualified.""",unsafe_allow_html=True)
st.markdown("**Data sources**")
for name,(code,desc,section,unit,freq) in INDICATORS.items():
 if name not in datasets: continue
 if name=="USD/INR": url="https://api.frankfurter.dev/v1/2000-01-01..2026-11-26?base=USD&symbols=INR"
 elif name=="UPI transactions": url="https://www.npci.org.in/"
 else: url=f"https://api.worldbank.org/v2/country/IND/indicator/{code}?format=json"
 st.markdown(f"- **{name}:** [{desc}]({url}) · `{code}`")
st.caption(f"Retrieved / rendered: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}")
# Consolidated CSV (annual/date data aligned by calendar year; series may have differing frequencies)
combined=None
for name,df in datasets.items():
 s=df.groupby("Year",as_index=False)["Value"].mean().rename(columns={"Value":name})
 combined=s if combined is None else combined.merge(s,on="Year",how="outer")
if combined is not None:
 combined=combined.sort_values("Year")
 st.download_button("Download consolidated data (CSV)",combined.to_csv(index=False).encode("utf-8"),file_name="india_macro_indicators.csv",mime="text/csv")
if errors:
 with st.expander("Data retrieval issues"):
  for name,error in errors.items(): st.warning(f"{name}: {error}")
st.caption("Monitoring dashboard. Data availability, definitions, revisions and checkpoint series may affect interpretation.")
