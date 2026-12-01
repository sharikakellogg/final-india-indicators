import io, time
from datetime import datetime, timezone, date
import requests
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(page_title="India Macro Intelligence", page_icon="🇮🇳", layout="wide")
NAVY="#10243A"; BLUE="#3B82B7"; GREEN="#23977A"; AMBER="#D69A35"; RED="#C65B5B"; MUTED="#64748B"
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Manrope:wght@600;700;800&display=swap');
html,body,[class*="css"]{font-family:'DM Sans',sans-serif}
.block-container{max-width:1500px;padding:1.3rem 2.1rem 3rem}
.hero{padding:34px 38px;border-radius:22px;background:linear-gradient(125deg,#10243A,#20475E 65%,#26705F);color:white;margin-bottom:16px}
.hero .eyebrow{font-size:11px;letter-spacing:.18em;text-transform:uppercase;color:#B9D1DF;font-weight:700}
.hero h1{font-family:Manrope,sans-serif;font-size:35px;line-height:1.2;margin:8px 0;color:white}
.hero p{color:#E2EDF3;max-width:1100px;font-size:16px;line-height:1.6;margin-bottom:0}
.metricbox{border:1px solid #DCE5EC;background:linear-gradient(180deg,#FFFFFF,#F8FAFC);border-radius:16px;padding:17px 20px;min-height:124px;margin-bottom:8px}
.metric-label{color:#52667A;font-size:12px;font-weight:700;letter-spacing:.07em;text-transform:uppercase}
.metric-value{font-family:Manrope,sans-serif;font-size:29px;font-weight:800;color:#10243A;margin:8px 0 3px;line-height:1.25;overflow-wrap:anywhere}
.metric-sub{color:#738397;font-size:12px;line-height:1.4}
.sectiontitle{font-family:Manrope,sans-serif;font-size:23px;font-weight:800;color:#10243A;margin:18px 0 3px}
.subtitle{font-size:13px;color:#738397;margin-bottom:14px}
.sourcebox{border:1px solid #E0E7EF;border-radius:14px;background:#F8FAFC;padding:15px 18px;color:#40556A;font-size:13px}
div[data-testid="stMetric"]{border:1px solid #DCE5EC;border-radius:16px;padding:14px 16px;background:#FAFCFE}
div[data-testid="stMetricValue"]{font-family:Manrope,sans-serif}
div[data-testid="stTabs"] button{font-weight:600}
</style>
""",unsafe_allow_html=True)

UA={"User-Agent":"IndiaMacroIntelligence/1.0 academic dashboard"}
CUTOFF=pd.Timestamp("2026-11-30")
@st.cache_data(ttl=3600, show_spinner=False)
def wb_series(code):
    url=f"https://api.worldbank.org/v2/country/IND/indicator/{code}"
    r=requests.get(url,params={"format":"json","per_page":2000},headers=UA,timeout=35)
    r.raise_for_status(); j=r.json()
    if not isinstance(j,list) or len(j)<2 or not j[1]: raise ValueError("World Bank returned no observations")
    rows=[]
    for x in j[1]:
        if x.get("value") is not None:
            rows.append((pd.Timestamp(int(x["date"]),12,31),float(x["value"])))
    d=pd.DataFrame(rows,columns=["date","value"]).sort_values("date")
    return d[d.date<=CUTOFF]
@st.cache_data(ttl=3600, show_spinner=False)
def fx_fred():
    r=requests.get("https://fred.stlouisfed.org/graph/fredgraph.csv",params={"id":"DEXINUS","cosd":"1993-01-01","coed":"2026-11-30"},headers=UA,timeout=40)
    r.raise_for_status()
    df=pd.read_csv(io.StringIO(r.text)); df.columns=["date","value"]
    df["date"]=pd.to_datetime(df.date,errors="coerce");df["value"]=pd.to_numeric(df.value,errors="coerce")
    return df.dropna().sort_values("date")
@st.cache_data(ttl=1800,show_spinner=False)
def nse_flows():
    sess=requests.Session()
    headers={"User-Agent":"Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120 Safari/537.36","Accept":"application/json, text/plain, */*","Referer":"https://www.nseindia.com/","Origin":"https://www.nseindia.com"}
    sess.get("https://www.nseindia.com",headers=headers,timeout=15)
    r=sess.get("https://www.nseindia.com/api/fiidiiTradeReact",headers=headers,timeout=20);r.raise_for_status()
    j=r.json()
    rows=j if isinstance(j,list) else next((v for v in j.values() if isinstance(v,list)),[])
    out=[]
    for x in rows:
        if not isinstance(x,dict):continue
        def pick(keys):
            for k in keys:
                if k in x and x[k] not in (None,"","-"):return x[k]
        dt=pick(["date","Date","tradeDate","tradedate"])
        f=pick(["fiiBuy","fii_buy","FII Buy","fii_buy_value","foreignBuy"])
        fs=pick(["fiiSell","fii_sell","FII Sell","fii_sell_value","foreignSell"])
        d=pick(["diiBuy","dii_buy","DII Buy","dii_buy_value"])
        ds=pick(["diiSell","dii_sell","DII Sell","dii_sell_value"])
        if dt and f is not None and fs is not None and d is not None and ds is not None:
            try:out.append({"date":pd.to_datetime(dt,dayfirst=True),"FPI net":float(f)-float(fs),"DII net":float(d)-float(ds)})
            except:pass
    df=pd.DataFrame(out)
    if df.empty:raise ValueError("Unexpected NSE response structure")
    return df.sort_values("date")

WB={
 "GDP growth":"NY.GDP.MKTP.KD.ZG",
 "Inflation (annual)":"FP.CPI.TOTL.ZG",
 "Foreign reserves (US$)":"FI.RES.TOTL.CD",
 "Current account (% GDP)":"BN.CAB.XOKA.GD.ZS",
 "Government debt (% GDP)":"GC.DOD.TOTL.GD.ZS",
 "Exports (% GDP)":"NE.EXP.GNFS.ZS",
 "Imports (% GDP)":"NE.IMP.GNFS.ZS",
 "Population growth":"SP.POP.GROW",
}
SEEDS={
 "CPI monthly":[("2026-01-31",2.75),("2026-03-31",3.40),("2026-06-30",4.38),("2026-07-31",4.45),("2026-08-31",4.80),("2026-09-30",5.54),("2026-10-31",6.09)],
 "Repo rate":[("2025-02-07",6.25),("2025-04-09",6.00),("2025-06-06",5.50),("2025-12-05",5.25),("2026-10-06",5.25),("2026-10-07",5.50)],
 "GDP quarterly":[("2025-09-30",8.1),("2026-06-30",7.8),("2026-09-30",7.9)],
 "IIP":[("2026-10-31",13.2)]
}
@st.cache_data(ttl=3600,show_spinner=False)
def get_wb_all():
    out={}
    for name,code in WB.items():
        try:out[name]=wb_series(code)
        except Exception as e:out[name]=pd.DataFrame(columns=["date","value"])
    return out
@st.cache_data(ttl=3600,show_spinner=False)
def get_fx():return fx_fred()
@st.cache_data(ttl=1800,show_spinner=False)
def get_flows():return nse_flows()
def seed_df(name):
    return pd.DataFrame(SEEDS[name],columns=["date","value"]).assign(date=lambda x:pd.to_datetime(x.date)).sort_values("date")
def chart_base(fig,title,height=350):
    fig.update_layout(title={"text":title,"font":{"family":"Manrope","size":16,"color":NAVY}},height=height,margin=dict(l=10,r=12,t=52,b=18),paper_bgcolor="rgba(0,0,0,0)",plot_bgcolor="rgba(0,0,0,0)",font={"family":"DM Sans","size":12,"color":"#44566A"},hovermode="x",legend={"orientation":"h","y":1.12})
    fig.update_xaxes(showgrid=False);fig.update_yaxes(gridcolor="rgba(120,140,160,.17)",zeroline=False)
    return fig
def line_chart(df,title,suffix="",color=BLUE,period=None):
    fig=go.Figure()
    if not df.empty:fig.add_trace(go.Scatter(x=df.date,y=df.value,mode="lines",line={"width":2.6,"color":color},hovertemplate="%{x|%Y}: %{y:,.2f}"+suffix+"<extra></extra>"))
    fig.update_yaxes(ticksuffix=suffix)
    if period:fig.update_xaxes(rangeselector={"buttons":[{"count":10,"label":"10Y","step":"year","stepmode":"backward"},{"count":20,"label":"20Y","step":"year","stepmode":"backward"},{"step":"all","label":"Max"}]})
    return chart_base(fig,title)
def val_fmt(v,name):
    if name=="Foreign reserves (US$)":return f"${v/1e9:,.1f}B"
    return f"{v:,.2f}%"
def refresh_all():
    wb_data=get_wb_all();fx=get_fx();return wb_data,fx

# Hero
st.markdown(f"""<div class="hero"><div class="eyebrow">Institutional country research · India</div><h1>India Macro Intelligence</h1><p>Monitor India's growth momentum, inflation, monetary policy, currency performance, external resilience and capital flows through long-history data and transparent sources.</p></div>""",unsafe_allow_html=True)
st.caption("Data cut-off: 30 November 2026 · Sources have different release lags; observation dates are shown individually.")
if st.button("↻ Refresh data",type="secondary"):
    get_wb_all.clear();get_fx.clear();get_flows.clear();st.rerun()
with st.spinner("Loading historical data..."):
    wbdata=get_wb_all()
    try:fx=get_fx();fx_error=None
    except Exception as e:fx=pd.DataFrame(columns=["date","value"]);fx_error=str(e)
# Dashboard data tiles, using cards in responsive 3-col rows to avoid clipping
recent_cpi=seed_df("CPI monthly");recent_repo=seed_df("Repo rate");recent_gdp=seed_df("GDP quarterly");recent_iip=seed_df("IIP")
cpi_last=recent_cpi.iloc[-1] if len(recent_cpi) else None
repo_last=recent_repo.iloc[-1] if len(recent_repo) else None
gdp_last=recent_gdp.iloc[-1] if len(recent_gdp) else None
iip_last=recent_iip.iloc[-1] if len(recent_iip) else None
fx_last=fx.iloc[-1] if len(fx) else None
wb_gdp=wbdata.get("GDP growth",pd.DataFrame())
annual_infl=wbdata.get("Inflation (annual)",pd.DataFrame())
reserves=wbdata.get("Foreign reserves (US$)",pd.DataFrame())
ca=wbdata.get("Current account (% GDP)",pd.DataFrame())
debt=wbdata.get("Government debt (% GDP)",pd.DataFrame())
def tile(col,label,value,sub):
    col.markdown(f'<div class="metricbox"><div class="metric-label">{label}</div><div class="metric-value">{value}</div><div class="metric-sub">{sub}</div></div>',unsafe_allow_html=True)
st.markdown('<div class="sectiontitle">Market and policy snapshot</div><div class="subtitle">A compact overview, with clear date labels and unclipped tiles.</div>',unsafe_allow_html=True)
cols=st.columns(3)
tile_values=[
 ("Inflation · CPI",f"{cpi_last.value:.2f}%" if cpi_last is not None else "Unavailable",f"Oct 2026 · seed data"),
 ("Policy repo",f"{repo_last.value:.2f}%" if repo_last is not None else "Unavailable",f"Logged policy observations"),
 ("GDP growth",f"{gdp_last.value:.1f}%" if gdp_last is not None else "Unavailable",f"Latest logged quarter · y/y"),
 ("Industrial production",f"{iip_last.value:.1f}%" if iip_last is not None else "Unavailable",f"Latest logged observation · y/y"),
 ("USD / INR",f"₹{fx_last.value:.2f}" if fx_last is not None else "Unavailable",f"Daily FRED · {fx_last.date:%d %b %Y}" if fx_last is not None else "Daily series"),
 ("FX reserve stock",f"${reserves.iloc[-1].value/1e9:,.1f}B" if len(reserves) else "Unavailable",f"World Bank annual · {int(reserves.iloc[-1].date.year)}" if len(reserves) else "Annual data"),
]
for i,(lab,v,s) in enumerate(tile_values):tile(cols[i%3],lab,v,s)
# Chart range controls
st.markdown('<div class="sectiontitle">Historical dashboard</div><div class="subtitle">Annual macro indicators use World Bank historical series; daily currency data use FRED. Select a range for the charts.</div>',unsafe_allow_html=True)
range_choice=st.segmented_control("Annual chart history",options=["10 years","20 years","30 years","Full history"],default="Full history")
yrs={"10 years":10,"20 years":20,"30 years":30,"Full history":1000}[range_choice]
def restrict(df):
    if df.empty:return df
    minyear=CUTOFF.year-yrs
    return df[df.date.dt.year>=minyear]
tabs=st.tabs(["Overview","Growth & activity","Prices & policy","External & currency","Capital flows","Sources & methodology"])
with tabs[0]:
    a,b=st.columns(2)
    d=restrict(wb_gdp)
    a.plotly_chart(line_chart(d,"GDP growth · annual World Bank","%",BLUE),use_container_width=True)
    d=restrict(annual_infl)
    b.plotly_chart(line_chart(d,"Inflation · annual World Bank","%",RED),use_container_width=True)
    a,b=st.columns(2)
    d=restrict(reserves).copy()
    if len(d):
        d["value"]=d.value/1e9
    a.plotly_chart(line_chart(d,"Foreign reserves · US$ bn","",GREEN),use_container_width=True)
    d=restrict(ca)
    b.plotly_chart(line_chart(d,"Current account · % GDP","%",AMBER),use_container_width=True)
with tabs[1]:
    st.markdown("### Long-run growth")
    a,b=st.columns(2)
    a.plotly_chart(line_chart(restrict(wb_gdp),"Real GDP growth · annual","%",BLUE),use_container_width=True)
    pop=restrict(wbdata.get("Population growth",pd.DataFrame()))
    b.plotly_chart(line_chart(pop,"Population growth · annual","%",GREEN),use_container_width=True)
    st.markdown("### Recent quarterly GDP and industrial production")
    a,b=st.columns(2)
    a.plotly_chart(line_chart(recent_gdp.rename(columns={"date":"date"}),"Logged quarterly GDP growth","%",BLUE),use_container_width=True)
    b.plotly_chart(line_chart(recent_iip,"Logged IIP growth","%",GREEN),use_container_width=True)
with tabs[2]:
    a,b=st.columns(2)
    a.plotly_chart(line_chart(recent_cpi,"Recent CPI inflation · logged monthly observations","%",RED),use_container_width=True)
    b.plotly_chart(line_chart(recent_repo,"RBI repo rate · logged policy observations","%",BLUE),use_container_width=True)
    a,b=st.columns(2)
    a.plotly_chart(line_chart(restrict(annual_infl),"Long historical inflation · World Bank","%",AMBER),use_container_width=True)
    if cpi_last is not None and repo_last is not None:
        st.info(f"Latest logged real policy rate (repo minus CPI): **{repo_last.value-cpi_last.value:+.2f} percentage points**. This is a simple contemporaneous proxy, not a forward-looking real rate.")
with tabs[3]:
    a,b=st.columns(2)
    if len(fx):
        fig=go.Figure(go.Scatter(x=fx.date,y=fx.value,mode="lines",line={"color":NAVY,"width":2.4},hovertemplate="%{x|%d %b %Y}: ₹%{y:.2f}<extra></extra>"))
        fig.update_xaxes(rangeselector={"buttons":[{"count":3,"label":"3M","step":"month","stepmode":"backward"},{"count":1,"label":"1Y","step":"year","stepmode":"backward"},{"count":5,"label":"5Y","step":"year","stepmode":"backward"},{"step":"all","label":"Max","stepmode":"backward"}]})
        fig.update_yaxes(tickprefix="₹")
        a.plotly_chart(chart_base(fig,"USD/INR · daily · higher = weaker rupee",360),use_container_width=True)
    else:a.warning("USD/INR series failed to load: "+str(fx_error))
    a.caption("FRED series DEXINUS · Federal Reserve H.10 daily reference rate.")
    rd=restrict(reserves).copy(); rd["value"]=rd.value/1e9 if not rd.empty else rd.value
    a.plotly_chart(line_chart(rd,"Foreign reserves · annual US$ bn","",GREEN),use_container_width=True)
    b.plotly_chart(line_chart(restrict(ca),"Current account balance · % GDP","%",AMBER),use_container_width=True)
    b.plotly_chart(line_chart(restrict(debt),"Government debt · % GDP","%",RED),use_container_width=True)
    ex=restrict(wbdata.get("Exports (% GDP)",pd.DataFrame()))
    im=restrict(wbdata.get("Imports (% GDP)",pd.DataFrame()))
    fig=go.Figure()
    if len(ex):fig.add_scatter(x=ex.date,y=ex.value,name="Exports",mode="lines",line={"width":2.5,"color":BLUE})
    if len(im):fig.add_scatter(x=im.date,y=im.value,name="Imports",mode="lines",line={"width":2.5,"color":AMBER})
    fig.update_yaxes(ticksuffix="% GDP")
    b.plotly_chart(chart_base(fig,"Trade · exports and imports (% GDP)",350),use_container_width=True)
with tabs[4]:
    st.markdown("### Foreign portfolio investor and domestic institutional flows")
    st.caption("NSE's endpoint is dynamic and can restrict automated requests. We show only actual records returned; no synthetic data.")
    try:
        flows=get_flows()
        flows=flows[flows.date<=CUTOFF]
        if not flows.empty:
            fig=go.Figure()
            for nm,clr in [("FPI net",BLUE),("DII net",GREEN)]:
                fig.add_trace(go.Scatter(x=flows.date,y=flows[nm],name=nm,mode="lines",line={"width":2},hovertemplate="%{x|%d %b %Y}: ₹%{y:,.0f} crore<extra></extra>"))
            fig.update_yaxes(title="₹ crore")
            st.plotly_chart(chart_base(fig,"Daily net cash-market flows",380),use_container_width=True)
            st.download_button("Download flows CSV",flows.to_csv(index=False).encode(),file_name="india_fpi_dii_flows.csv",mime="text/csv")
            st.caption(f"Latest observation: {flows.date.max():%d %b %Y} · data returned by NSE.")
        else:st.info("No flow records returned.")
    except Exception as e:
        st.warning("Automated NSE flow data could not be retrieved from this session.")
        st.markdown("[NSE FPI/DII data](https://www.nseindia.com/reports/fii-dii) · [NSDL FPI statistics](https://www.fpi.nsdl.co.in/web/Reports/Latest.aspx)")
        st.caption(f"Technical detail: {str(e)[:250]}")
    st.markdown("FPI/DII flows are shown as a separate, source-dependent module because coverage and access can vary. Check the official sources for the authoritative record.")
with tabs[5]:
    st.markdown("### Source register")
    sources=[
      ["USD/INR daily","FRED DEXINUS","https://fred.stlouisfed.org/series/DEXINUS","Daily; since 1993 (when available)","Live CSV"],
      ["GDP growth","World Bank WDI","https://data.worldbank.org/indicator/NY.GDP.MKTP.KD.ZG?locations=IN","Annual; long historical series","Live API"],
      ["Inflation","World Bank WDI","https://data.worldbank.org/indicator/FP.CPI.TOTL.ZG?locations=IN","Annual; long historical series","Live API"],
      ["Foreign reserves","World Bank WDI","https://data.worldbank.org/indicator/FI.RES.TOTL.CD?locations=IN","Annual; US dollars","Live API"],
      ["Current account","World Bank WDI","https://data.worldbank.org/indicator/BN.CAB.XOKA.GD.ZS?locations=IN","Annual; % GDP","Live API"],
      ["Government debt","World Bank WDI","https://data.worldbank.org/indicator/GC.DOD.TOTL.GD.ZS?locations=IN","Annual; availability varies","Live API"],
      ["Trade","World Bank WDI","https://data.worldbank.org/indicator/NE.EXP.GNFS.ZS?locations=IN","Annual; exports/imports % GDP","Live API"],
      ["Recent CPI","MoSPI","https://esankhyiki.mospi.gov.in/","Monthly release; limited logged history in this build","Logged observations"],
      ["Repo","RBI","https://www.rbi.org.in/","Policy-event observations logged in build","Logged observations"],
      ["FPI/DII","NSE / NSDL","https://www.nseindia.com/reports/fii-dii","Daily; retrieval may be restricted","Best-effort live"],
    ]
    st.dataframe(pd.DataFrame(sources,columns=["Series","Source","Link","Coverage / frequency","Data method"]),hide_index=True,use_container_width=True)
    st.markdown("### Annual series available")
    for name,df in wbdata.items():
        if not df.empty:st.caption(f"**{name}:** {int(df.date.min().year)}–{int(df.date.max().year)} · {len(df)} observations")
        else:st.caption(f"**{name}:** unavailable from World Bank endpoint in this refresh.")
    st.markdown("### Methodology and caveats")
    st.markdown("""
- **Cut-off:** observations later than 30 November 2026 are excluded. Release calendars and source lag mean a chart's latest data may be earlier.
- **Historical coverage:** annual indicators use World Bank API history; USD/INR uses the FRED H.10 series. These are not all daily or monthly datasets.
- **Recent CPI, repo, quarterly GDP and IIP:** logged observations included in this build, with limited recent coverage. These are not presented as full-history series.
- **FX:** USD/INR is INR per USD; rising values indicate rupee depreciation. FRED series DEXINUS.
- **Real policy rate:** repo minus the latest logged CPI, a simple approximation.
- **FPI/DII:** data are not fabricated; if the NSE endpoint is unavailable, official source links are provided.
- **Refresh:** click Refresh data to clear the one-hour data cache. Data source release dates are not the same as the dashboard refresh timestamp.
- **Interpretation:** educational macro-monitoring tool, not investment advice.
""")
    st.markdown("### Export historical datasets")
    for name,df in wbdata.items():
        if not df.empty:
            st.download_button(f"Download {name} CSV",df.to_csv(index=False).encode(),file_name=name.lower().replace(" ","_")+".csv",mime="text/csv",key="csv_"+name)
st.markdown("---")
st.caption("India Macro Intelligence · Historical and source-linked macro monitoring · data cutoff 30 November 2026")
