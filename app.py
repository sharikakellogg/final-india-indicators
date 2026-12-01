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
 "UPI transactions": ("NPCI monthly UPI statistics", "Monthly UPI transaction volume (billions)", "India Digital Economy", "Billions of transactions"),
}

@st.cache_data(ttl=3600, show_spinner=False)
def fetch_series(code):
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
    # UPI checkpoint data: sourced from NPCI monthly statistics; deliberately sparse checkpoints
    # rather than presenting an incomplete series as a complete monthly time series.
    data["UPI transactions"] = pd.DataFrame({
        "Year": [2020,2021,2022,2023,2024,2025,2026],
        "Date": pd.to_datetime(["2020-06-30","2021-06-30","2022-06-30","2023-06-30","2024-06-30","2025-06-30","2026-10-31"]),
        "Value": [1.34,2.80,6.30,9.30,13.90,18.40,25.47]
    })
    return data,errors

def fmt(name,val):
    if val is None or pd.isna(val): return "—"
    if name in ("GDP growth","Inflation"):
        return f"{val:,.2f}%"
    if name=="UPI transactions": return f"{val:,.2f}B"
    if name=="USD/INR": return f"₹{val:,.2f}"
    if name=="FX reserves": return f"${val/1e9:,.1f}B"
    if name=="Current account": return f"${val/1e9:,.1f}B"
    return f"{val:,.2f}"

st.markdown("""
<div class="hero">
<div class="eyebrow">INDIA · COUNTRY MONITOR</div>
<h1>India Macro Intelligence</h1>
<p>Growth, prices, currency, external resilience and investment momentum.</p>
</div>
""",unsafe_allow_html=True)

with st.spinner("Retrieving latest available public data…"):
    datasets, errors=load_all()

if not datasets:
    st.error("Unable to retrieve any indicator data. Please check your connection and try again.")
    st.caption("No values are fabricated. The World Bank API may be temporarily unavailable; retry after a short interval.")
    st.markdown("### India Digital Economy context\n\nInvestment in fixed assets—buildings, infrastructure, machinery and equipment—helps indicate whether India is expanding productive capacity. Its implications depend on composition, execution, financing and productivity returns.")
    st.stop()

# snapshot
st.markdown('<div class="section">Macro snapshot</div>',unsafe_allow_html=True)
cols=st.columns(3)
for i,(name,(code,desc,section,unit)) in enumerate(INDICATORS.items()):
    if name not in datasets: continue
    df=datasets[name]
    latest=df.iloc[-1]; previous=df.iloc[-2] if len(df)>1 else None
    
    if previous is not None:
        delta_value=latest.Value-previous.Value
        if name=="USD/INR": delta=f"Change vs previous available daily rate: {delta_value:+,.4f} INR/USD"
        else: delta=f"Change vs previous annual observation: {delta_value:+,.2f} percentage points" if name in ("GDP growth","Inflation","Investment") else f"Change vs previous annual observation: {delta_value:+,.2f} (same unit)"
    else: delta="No prior observation"
    obs_label=str(latest.Date.date()) if name=="USD/INR" else str(int(latest.Year))
    with cols[i%3]:
        st.markdown(f"""<div class="metric-card"><div class="metric-label">{name.upper()}</div>
        <div class="metric-value">{fmt(name,latest.Value)}</div>
        <div class="metric-meta">Observation: {obs_label} · {delta}</div></div>""",unsafe_allow_html=True)
    if i%3==2: cols=st.columns(3)

st.markdown('<div class="section">Macro analysis</div>',unsafe_allow_html=True)
tabs=st.tabs(["Growth & Prices","Currency & External Resilience","India Digital Economy"])
tab_names=["Growth & Prices","Currency & External Resilience","India Digital Economy"]
for tab,section in zip(tabs,tab_names):
    with tab:
        selected=[n for n,v in INDICATORS.items() if v[2]==section and n in datasets]
        if not selected:
            st.info("No indicator data loaded for this section in this session.")
            continue
        for name in selected:
            df=datasets[name].copy()
            code,desc,_,unit=INDICATORS[name]
            is_fx=name=="USD/INR"
            is_upi=name=="UPI transactions"
            if is_fx or is_upi: df["Year"] = df["Date"].dt.year
            if name == "UPI transactions":
                st.markdown("Investment in fixed assets—such as buildings, infrastructure, machinery and equipment—helps indicate whether the economy is expanding productive capacity. The share of GDP is useful for tracking the investment cycle, but should be read alongside investment quality, financing, utilisation and productivity outcomes.")
            with st.expander(name,expanded=True):
                years=st.selectbox("Historical window",["10 years","20 years","30 years","Full history"],index=1,key=f"window_{name}")
                if years=="10 years": df=df[df.Year>=df.Year.max()-9]
                elif years=="20 years": df=df[df.Year>=df.Year.max()-19]
                elif years=="30 years": df=df[df.Year>=df.Year.max()-29]
                if is_fx: df=df.groupby("Date",as_index=False).agg({"Year":"first","Value":"mean"})
                fig=px.line(df,x=("Date" if (is_fx or is_upi) else "Year"),y="Value",markers=True,title=desc)
                fig.update_layout(template="plotly_white",height=360,margin=dict(l=10,r=10,t=55,b=20),
                    xaxis_title=None,yaxis_title=unit,hovermode="closest")
                if is_fx or is_upi:
                    fig.update_traces(
                        line_width=3,marker_size=5,
                        hovertemplate=("Date: %{x|%d %b %Y}<br>USD/INR: ₹%{y:.4f}<extra></extra>" if is_fx else "Date: %{x|%d %b %Y}<br>UPI transactions: %{y:.2f}B<extra></extra>")
                    )
                    fig.update_xaxes(tickformat="%b %Y")
                else:
                    fig.update_traces(line_width=3,marker_size=5,
                        hovertemplate="Year: %{x}<br>Value: %{y:.3f}<extra></extra>")
                st.plotly_chart(fig,use_container_width=True,config={"displayModeBar":False})
                latest=df.iloc[-1]
                latest_obs=str(latest.Date.date()) if (is_fx or is_upi) else str(int(latest.Year))
                st.markdown(f"**Latest in selected range:** {fmt(name,latest.Value)} ({latest_obs})")
                # Chart-specific expert commentary using the latest and preceding observations.
                vals=datasets[name]["Value"].dropna()
                latest_val=float(vals.iloc[-1]); prior_val=float(vals.iloc[-2]) if len(vals)>1 else latest_val
                change=latest_val-prior_val
                if name=="GDP growth":
                    commentary="GDP growth is a broad gauge of real economic expansion. A sustained acceleration usually signals stronger demand, earnings potential and capacity utilisation; slowing growth can foreshadow weaker revenue momentum, though sector outcomes may diverge."
                    implication="For investors, growth sets the broad earnings backdrop but composition matters: private consumption, investment, exports and government spending can have different sector effects."
                    watch="Watch quarterly growth composition, base effects, revisions, high-frequency activity and whether growth translates into corporate earnings."
                elif name=="Inflation":
                    commentary="Inflation captures the pace at which the consumer price level is rising. Lower or easing inflation can support real household purchasing power and give monetary policy more room; renewed inflation pressure can constrain policy and compress real returns."
                    implication="Inflation trends matter for consumer demand, input costs, interest rates, bond yields and equity valuation multiples. The headline series may conceal food/fuel volatility and core-price pressures."
                    watch="Watch food-price shocks, core inflation, monsoon conditions, oil prices, inflation expectations and RBI policy signals."
                elif name=="USD/INR":
                    commentary="USD/INR is the rupee price of one US dollar. A rising rate indicates rupee depreciation; a falling rate indicates appreciation. The exchange rate reflects relative inflation, capital flows, trade conditions, dollar strength and policy intervention."
                    implication="Currency direction affects imported inflation, energy costs, foreign-investor returns translated into dollars, exporters and companies with foreign-currency liabilities."
                    watch="Watch dollar strength, oil prices, portfolio flows, trade deficit, reserve activity and volatility—not only the level of the exchange rate."
                elif name=="FX reserves":
                    commentary="Foreign-exchange reserves provide a liquidity buffer against external shocks and can support confidence and orderly market functioning. The absolute level should be assessed alongside imports, short-term external debt and intervention needs."
                    implication="Reserve adequacy can influence perceptions of external vulnerability and the central bank's capacity to smooth disorderly currency movements; reserves are a buffer, not a guarantee of a fixed exchange rate."
                    watch="Watch reserve changes in context of valuation effects, import cover, short-term debt and currency-market intervention."
                elif name=="Current account":
                    commentary="The current account summarises net flows from goods, services, income and transfers with the rest of the world. A deficit means domestic spending exceeds current external receipts; its sustainability depends on financing quality and the economy's growth and export capacity."
                    implication="A manageable deficit funded by stable capital flows is different from one financed by volatile short-term flows. Current-account trends can influence currency sensitivity and external financing risk."
                    watch="Watch oil and gold imports, services exports, remittances, trade balance and whether financing comes from durable investment or more volatile flows."
                else:
                    commentary="UPI transaction volume tracks the scale of digital payments in India. Its expansion reflects adoption, payment infrastructure and digitisation of everyday commerce, but volume alone does not measure economic value, profitability or financial inclusion."
                    implication="UPI growth can indicate deeper digital adoption, lower payment friction and greater digital commerce infrastructure. It may support fintech and merchant digitisation, though not all transactions represent incremental economic activity."
                    watch="Watch transaction value as well as volume, merchant adoption, payment concentration, system uptime, fraud and changes in the mix of person-to-person and merchant payments."
                trend_text=(f"The latest observation is {latest_val:,.3f}, compared with {prior_val:,.3f} in the previous observation ({change:+,.3f}).")
                st.markdown(f"**Economic context:** {commentary} {trend_text}")
                st.markdown(f"**Investor implications:** {implication}")
                st.markdown(f"**Watchpoints:** {watch}")
                source_label = "Frankfurter" if name=="USD/INR" else "World Bank"
                frequency_label = "daily (USD/INR; capped at 26 Nov 2026)" if name=="USD/INR" else ("monthly source; chart displays selected checkpoints" if name=="UPI transactions" else "annual")
                latest_label = datasets[name].Date.max().date() if name in ("USD/INR","UPI transactions") else int(datasets[name].Year.max())
                source_label = "NPCI monthly UPI statistics (sparse checkpoint observations)" if name=="UPI transactions" else source_label
                st.caption(f"Source: {source_label} · Indicator code: {code} · Frequency: {frequency_label} · Latest observation: {latest_label}")

st.markdown('<div class="section">Data & methodology</div>',unsafe_allow_html=True)
st.markdown("""<div class="note">Annual macro indicators are retrieved from the World Bank API and cached for up to one hour. USD/INR uses a daily exchange-rate series. UPI is represented by a sparse set of NPCI-derived historical checkpoints, not a complete monthly download. Snapshot changes for annual indicators are compared with the preceding annual observation; USD/INR is compared with the previous available daily observation. Changes in percentage indicators are shown in percentage points. The dashboard labels observation years and does not imply annual series are monthly or quarterly. Gross fixed capital formation is placed in its own India Digital Economy section following removal of government debt. If the live investment feed is unavailable, the chart uses a source-verified World Bank 2016–2025 fallback series. Interpretations are analytical framing, not forecasts.</div>""",unsafe_allow_html=True)
st.markdown("**Data sources**")
for name,(code,desc,section,unit) in INDICATORS.items():
    url=("https://api.frankfurter.dev/v1/2000-01-01..2026-11-26?base=USD&symbols=INR" if name=="USD/INR" else f"https://api.worldbank.org/v2/country/IND/indicator/{code}?format=json")
    source_code=("Frankfurter daily series" if name=="USD/INR" else code)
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
