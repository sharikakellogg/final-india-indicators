import streamlit as st, pandas as pd, requests, plotly.graph_objects as go
from datetime import datetime
st.set_page_config(page_title="India Macro | Investor Brief",page_icon="🇮🇳",layout="wide")
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600&family=Playfair+Display:wght@600&display=swap');
.block-container{max-width:1320px;padding-top:1.1rem} html,body,[class*="css"]{font-family:'DM Sans',sans-serif}
.hero{background:linear-gradient(120deg,#10263b,#19465a 65%,#286258);padding:28px 30px;border-radius:18px;color:#fff;margin-bottom:16px}
.hero h1{font-family:'Playfair Display',serif;color:white;font-size:34px;margin:5px 0}.hero p{color:#dce8ee}.eyebrow{letter-spacing:.18em;font-size:11px;color:#b5d0dc}
div[data-testid="stMetric"]{border:1px solid #e1e9ef;border-radius:14px;padding:12px;background:#f8fbfd}
.section{font-size:22px;font-weight:600;color:#18384e;margin:22px 0 5px}.muted{color:#738392;font-size:12px}
.analysis{background:#f4f7f9;border-left:4px solid #2c7880;padding:13px 16px;border-radius:8px;margin-bottom:10px}
</style>""",unsafe_allow_html=True)
st.markdown('<div class="hero"><div class="eyebrow">MACRO MONITOR · INDIA</div><h1>India Macro Intelligence</h1><p>Six indicators for assessing growth, price stability, currency risk and external and fiscal resilience — framed for international investors.</p></div>',unsafe_allow_html=True)
st.caption("Data policy: use the highest-frequency reliable series available; show release dates and avoid filling gaps with fabricated values. Some official indicators are naturally quarterly or annual.")
cutoff=pd.Timestamp.today().normalize()
@st.cache_data(ttl=3600)
def wb(indicator):
 url=f"https://api.worldbank.org/v2/country/IND/indicator/{indicator}?format=json&per_page=1000"
 r=requests.get(url,timeout=20);r.raise_for_status();j=r.json()
 if len(j)<2 or not j[1]: return pd.DataFrame(columns=['date','value'])
 d=pd.DataFrame([{'date':pd.Timestamp(int(x['date']),1,1),'value':float(x['value'])} for x in j[1] if x.get('value') is not None])
 return d.sort_values('date')
@st.cache_data(ttl=3600)
def fred(series,start='1990-01-01'):
 url='https://fred.stlouisfed.org/graph/fredgraph.csv'
 r=requests.get(url,params={'id':series,'cosd':start},timeout=25);r.raise_for_status()
 d=pd.read_csv(pd.io.common.StringIO(r.text));d.columns=['date','value'];d.date=pd.to_datetime(d.date,errors='coerce');d.value=pd.to_numeric(d.value,errors='coerce');return d.dropna().sort_values('date')
def get(series,func,*args):
 try:
  result=func(*args)
  if result is None:
   return pd.DataFrame(), None
  return result, None
 except Exception as e:
  return pd.DataFrame(),str(e)
# Frequencies: GDP quarterly; CPI monthly; USD/INR daily; reserves monthly if RBI feed available (annual WB fallback); CAD quarterly (annual WDI fallback); debt annual.
datasets={};errors={}
datasets['GDP growth']=get('gdp',wb,'NY.GDP.MKTP.KD.ZG')[0]
# CPI: CPI inflation annual World Bank fallback. Monthly OECD feed may not consistently resolve, thus fallback is clearly identified.
cpi,e=get('cpi',fred,'INDCPIALLMINMEI','1990-01-01')
if e or cpi.empty:
 datasets['Inflation']=get('inflation',wb,'FP.CPI.TOTL.ZG')[0]; datasets['Inflation frequency']='Annual fallback';errors['Inflation']=e
else: datasets['Inflation']=cpi;datasets['Inflation frequency']='Monthly series'
datasets['USD/INR']=get('fx',fred,'DEXINUS','1993-01-01')[0]
res,e=get('reserves',fred,'TRESEINM194N','1990-01-01')
if e or res.empty:res=get('reserves fallback',wb,'FI.RES.TOTL.CD')[0];datasets['FX reserves frequency']='Annual fallback';errors['FX reserves']=e
else:datasets['FX reserves frequency']='Feed frequency'
datasets['FX reserves']=res
cad,e=get('cad',fred,'INDCABGDP','1990-01-01')
if e or cad.empty:cad=get('cad fallback',wb,'BN.CAB.XOKA.GD.ZS')[0];datasets['Current account frequency']='Annual fallback';errors['Current account']=e
else:datasets['Current account frequency']='Quarterly feed'
datasets['Current account']=cad
datasets['Government debt']=get('debt',wb,'GC.DOD.TOTL.GD.ZS')[0]
freq={'GDP growth':'Annual (World Bank indicator)','Inflation':datasets.get('Inflation frequency','Annual'),'USD/INR':'Daily','FX reserves':datasets.get('FX reserves frequency','Annual'),'Current account':datasets.get('Current account frequency','Annual'),'Government debt':'Annual'}
def latest(df):
 if df is None or df.empty:return None,None
 row=df.iloc[-1];return row.value,row.date
def fmt(name,v):
 if v is None:return 'Unavailable'
 if name=='USD/INR':return f"₹{v:,.2f}"
 if name=='FX reserves':return f"${v/1e9:,.1f}B" if abs(v)>1e6 else f"{v:,.1f}"
 if name in ('GDP growth','Inflation','Current account','Government debt'):return f"{v:.1f}%"
 return f"{v:,.2f}"
def interpret(name,v,dt):
 if v is None:return "The data feed did not return a usable observation. No value is imputed."
 if name=='GDP growth':
  return ("Growth is strong; this supports earnings and domestic-demand narratives, but investors should test whether growth is broad-based and translate into earnings." if v>=6.5 else "Growth is below a high-growth benchmark; assess cyclical support, policy response and earnings sensitivity.")
 if name=='Inflation':
  return ("Inflation appears contained; this can support real consumption and monetary-policy flexibility, subject to food, fuel and core-price momentum." if v<4.5 else "Inflation is elevated relative to a 4% target-centred framework; monitor persistence, real rates and the policy trade-off.")
 if name=='USD/INR':
  return "A rising USD/INR means rupee depreciation. For foreign investors, currency returns can offset local equity or bond gains; assess hedging costs and trend, not a single print."
 if name=='FX reserves':
  return "Reserves are a buffer against external shocks and disorderly currency moves. The absolute level is less informative than adequacy, import cover, intervention and reserve changes."
 if name=='Current account':
  return ("A surplus/near-balanced position reduces external financing dependence." if v>=0 else "A deficit is not automatically problematic; its size, financing composition, services/remittance offsets and oil sensitivity matter.")
 if name=='Government debt':
  return "Debt sustainability depends on the debt trajectory, growth-versus-interest dynamics, revenue mobilisation and fiscal credibility; annual series are structural context rather than a trading signal."
 return "Monitor trend and context."
insight_extra={
'GDP growth':"Investor lens: sustained real activity supports revenue growth, but the dashboard does not infer equity-market upside directly. Watch private consumption, investment, exports and sector dispersion.",
'Inflation':"Investor lens: stable inflation can support predictable rates and purchasing power. A renewed food or energy shock could complicate rate expectations and margins.",
'USD/INR':"Investor lens: local asset performance and USD returns diverge when the rupee moves. Currency weakness may reflect global dollar strength, oil, capital flows or domestic fundamentals; interpret alongside reserves.",
'FX reserves':"Investor lens: reserve adequacy is a confidence and shock-absorption measure. Avoid treating reserve accumulation alone as a bullish signal if it reflects borrowed or volatile flows.",
'Current account':"Investor lens: external balance is shaped by energy imports, services exports and remittances. Financing quality and volatility of flows matter as much as the headline ratio.",
'Government debt':"Investor lens: fiscal consolidation and public investment trade-offs influence sovereign risk, rates and the private-sector crowding-in/out debate. Definitions can vary across datasets."
}
labels={'GDP growth':'Real GDP growth','Inflation':'Consumer price inflation','USD/INR':'Rupees per US dollar','FX reserves':'Foreign exchange reserves','Current account':'Current account balance','Government debt':'Government debt'}
# Chart range selector, no draggable range slider
years=st.selectbox('Historical window', ['10 years','20 years','30 years','Full history'],index=1)
yr={'10 years':10,'20 years':20,'30 years':30,'Full history':200}[years]
cards=['GDP growth','Inflation','USD/INR','FX reserves','Current account','Government debt']
for start in range(0,6,3):
 cols=st.columns(3)
 for i,name in enumerate(cards[start:start+3]):
  df=datasets.get(name,pd.DataFrame());v,dt=latest(df)
  with cols[i]:
   st.metric(labels[name],fmt(name,v),None)
   st.caption(f"Observation: {dt.strftime('%b %Y') if dt is not None else '—'} · Frequency: {freq[name]}")
st.markdown('<div class="section">Indicator readout</div>',unsafe_allow_html=True)
for name in cards:
 df=datasets.get(name,pd.DataFrame())
 if df.empty:
  st.warning(f"{labels[name]}: no usable observation currently available.")
  continue
 v,dt=latest(df)
 st.markdown(f"### {labels[name]}")
 st.markdown(f'<div class="analysis"><b>Read-through:</b> {interpret(name,v,dt)}<br><br><b>Investor rationale:</b> {insight_extra[name]}</div>',unsafe_allow_html=True)
 st.caption(f"Latest reported observation: {dt.strftime('%b %Y')} · {freq[name]}")
 try:
  filtered=df[df.date>=cutoff-pd.DateOffset(years=yr)]
  fig=go.Figure();fig.add_trace(go.Scatter(x=filtered.date,y=filtered.value,mode='lines',line={'width':2.5},fill='tozeroy',fillcolor='rgba(40,120,128,0.10)'))
  fig.update_layout(height=260,margin=dict(l=8,r=8,t=8,b=8),xaxis=dict(showgrid=False),yaxis=dict(gridcolor='rgba(100,120,140,.15)'),showlegend=False,plot_bgcolor='white',paper_bgcolor='white')
  st.plotly_chart(fig,use_container_width=True,config={'displayModeBar':False})
 except Exception as ex:st.caption("Chart unavailable for this series.")
 st.download_button(f"Download {labels[name]} data",df.to_csv(index=False),file_name=name.lower().replace('/','-').replace(' ','_')+'.csv',mime='text/csv',key='dl_'+name)
st.markdown('<div class="section">How to read this dashboard</div>',unsafe_allow_html=True)
st.markdown("""- **Growth:** structural and cyclical momentum, not a direct valuation signal.
- **Inflation:** purchasing power, policy flexibility and cost pressures.
- **Currency:** USD return translation and external confidence.
- **Reserves:** shock absorption and liquidity buffer.
- **Current account:** external financing needs and resilience.
- **Debt:** fiscal room, policy credibility and long-term interest-rate pressure.""")
st.caption("Sources: World Bank World Development Indicators and FRED feeds. RBI/official releases should be used to verify publication dates, definitions and latest releases. Frequencies are shown transparently; fallback data may be lower frequency. Refresh interval: 1 hour.")
with st.expander("Data limitations and methodology"):
 st.write("This dashboard is a macro monitoring aid, not investment advice. Source series may be delayed, revised, unavailable or differently defined. If a preferred high-frequency feed is unavailable, the app falls back to annual World Bank data where configured and labels the frequency. Analysis is rules-based editorial interpretation, not a forecast. Always cross-check RBI and Ministry of Statistics releases before investment decisions.")
 if errors:
  st.write("Feed notes:",errors)
if st.button("Refresh data now"):st.cache_data.clear();st.rerun()
