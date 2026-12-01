import io
from datetime import datetime, timezone, timedelta, date
import requests
import pandas as pd, plotly.graph_objects as go, streamlit as st

st.set_page_config(page_title="India Macro Monitor", page_icon="🇮🇳", layout="wide")
INK, MUTE, BLUE, AMBER, RED, GREEN = "#12263a", "#6b7c8d", "#2f7fa3", "#d98f2b", "#c4473a", "#2e8b6a"
st.markdown(f"""<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&family=Manrope:wght@700;800&display=swap');
html,body,[class*="css"]{{font-family:Inter,sans-serif}}
.block-container{{max-width:1320px;padding-top:1rem}}
.hero{{background:linear-gradient(120deg,#0b1b2b,#16364a 62%,#1b4744);border-radius:20px;padding:30px 34px;margin-bottom:14px}}
.kick{{color:#9bb9c9;font-size:11px;letter-spacing:.16em;text-transform:uppercase;font-weight:600}}
.hero h1{{font-family:Manrope;color:#fff;font-size:32px;margin:6px 0 10px}}
.hero p{{color:#dbe6ee;font-size:16px;line-height:1.55;margin:0;max-width:980px}}
.fresh{{display:flex;gap:26px;flex-wrap:wrap;background:#f3f7fa;border:1px solid #dde6ed;border-radius:12px;padding:10px 16px;margin-bottom:12px;color:#33485b;font-size:13px}}
.card{{background:#fff;border:1px solid #dde6ed;border-radius:14px;padding:16px 18px;height:100%}}
.card h4{{font-family:Manrope;margin:0 0 6px;font-size:15px;color:{INK}}}
.card p{{margin:6px 0 0;font-size:13.5px;line-height:1.5;color:#33485b}}
.chip{{display:inline-block;font-size:11px;font-weight:600;padding:2px 9px;border-radius:99px;color:#fff;margin-left:6px;vertical-align:middle}}
[data-testid="stMetric"]{{background:#fff;border:1px solid #dde6ed;border-radius:12px;padding:12px 14px}}
[data-testid="stMetricValue"]{{font-family:Manrope;color:{INK}}}
.h{{font-family:Manrope;font-size:20px;color:{INK};margin:18px 0 2px}}
.meta{{color:{MUTE};font-size:12px;margin:-6px 0 12px;line-height:1.5}}
</style>""", unsafe_allow_html=True)

UA = {"User-Agent": "Mozilla/5.0 (IndiaMacroMonitor; academic project)"}

SEED_ROWS = [
    dict(series="cpi", date="2026-01-31", value=2.75, checked_on="2026-11-30", source_url="https://static.pib.gov.in/WriteReadData/specificdocs/documents/2026/feb/doc2026212787501.pdf"),
    dict(series="cpi", date="2026-03-31", value=3.40, checked_on="2026-11-30", source_url="https://static.pib.gov.in/WriteReadData/specificdocs/documents/2026/may/doc2026512869001.pdf"),
    dict(series="cpi", date="2026-06-30", value=4.38, checked_on="2026-11-30", source_url="https://static.pib.gov.in/WriteReadData/specificdocs/documents/2026/aug/doc2026812951801.pdf"),
    dict(series="cpi", date="2026-07-31", value=4.45, checked_on="2026-11-30", source_url="https://static.pib.gov.in/WriteReadData/specificdocs/documents/2026/aug/doc2026812951801.pdf"),
    dict(series="cpi", date="2026-08-31", value=4.80, checked_on="2026-11-30", source_url="https://www.rbi.org.in/scriptS/BS_ViewBulletin.aspx?Id=24511"),
    dict(series="cpi", date="2026-09-30", value=5.54, checked_on="2026-11-30", source_url="https://www.business-standard.com/s/2gAm9BS"),
    dict(series="cpi", date="2026-10-31", value=6.09, checked_on="2026-11-30", source_url="https://www.pib.gov.in/PressReleseDetailm.aspx?PRID=2335416"),
    dict(series="repo", date="2026-10-06", value=5.25, checked_on="2026-11-30", source_url="https://www.rbi.org.in/Scripts/BS_PressReleaseDisplay.aspx?prid=63742"),
    dict(series="repo", date="2026-10-07", value=5.50, checked_on="2026-11-30", source_url="https://www.rbi.org.in/Scripts/BS_PressReleaseDisplay.aspx?prid=63742"),
    dict(series="gdp", date="2025-09-30", value=8.1, checked_on="2026-11-30", source_url="https://www.etvbharat.com/en/business/indias-gdp-grows-7-dot-9-percent-in-september-quarter-govt-data-enn26113005016"),
    dict(series="gdp", date="2026-06-30", value=7.8, checked_on="2026-11-30", source_url="https://www.rbi.org.in/scriptS/BS_ViewBulletin.aspx?Id=24511"),
    dict(series="gdp", date="2026-09-30", value=7.9, checked_on="2026-11-30", source_url="https://www.etvbharat.com/en/business/indias-gdp-grows-7-dot-9-percent-in-september-quarter-govt-data-enn26113005016"),
    dict(series="iip", date="2026-10-31", value=13.2, checked_on="2026-11-30", source_url="https://www.indiatvnews.com/business/news/indias-gdp-grows-7-9-pc-in-july-september-quarter-of-fy27-government-data-2026-11-30-1060758"),
]

def usdinr_ecb():
    """ECB euro foreign exchange reference rates, quoted as INR per 1 USD, daily on working days."""
    out, start, today = [], date(2025, 1, 1), date.today()
    while start <= today:
        end = min(start + timedelta(days=80), today)
        r = requests.get(f"https://api.frankfurter.dev/v1/{start}..{end}", params={"base": "USD", "symbols": "INR"}, headers=UA, timeout=30)
        r.raise_for_status()
        out += [(d, float(v["INR"])) for d, v in r.json()["rates"].items()]
        start = end + timedelta(days=1)
    if not out: raise ValueError("no rates returned")
    return out

def _records(x):
    if isinstance(x, list) and x and isinstance(x[0], dict): return x
    if isinstance(x, dict):
        for v in x.values():
            r = _records(v)
            if r: return r
    return []

def mospi_cpi():
    """All-India combined CPI (base 2024) y/y inflation from api.mospi.gov.in. Schema unverified: on failure the error shows the field names."""
    last = None
    for path in ("/api/cpi/getCPIData", "/api/cpi/getCPIIndex"):
        r = requests.get("https://api.mospi.gov.in" + path, headers=UA, timeout=60, params={
            "base_year": "2024", "series": "Current", "year": "2025,2026", "state_code": "99", "limit": 1000, "Format": "JSON"})
        if r.status_code != 200: last = f"{path}: HTTP {r.status_code}"; continue
        recs = _records(r.json())
        if not recs: last = f"{path}: no records"; continue
        ik = next((k for k in recs[0] if "inflation" in k.lower()), None)
        yk = next((k for k in recs[0] if k.lower() == "year"), None)
        mk = next((k for k in recs[0] if "month" in k.lower() and "code" in k.lower()), None)
        if not (ik and yk and mk): raise ValueError(f"{path}: unexpected fields {list(recs[0])}")
        rows = {}
        for x in recs:
            txt = " ".join(str(v).lower() for k, v in x.items() if any(t in k.lower() for t in ("group", "item", "division", "sector")))
            if x.get(ik) in (None, "", "-") or ("general" not in txt and "all" not in txt and "combined" not in txt): continue
            d = (pd.Timestamp(int(x[yk]), int(x[mk]), 1) + pd.offsets.MonthEnd(0)).strftime("%Y-%m-%d")
            rows[d] = float(x[ik])
        if rows: return list(rows.items())
        last = f"{path}: no general-index rows in {list(recs[0])}"
    raise ValueError(last or "no endpoint worked")


def usdinr_fed():
    """Fallback: Federal Reserve H.10 noon buying rate via FRED's public CSV (no key needed)."""
    r = requests.get("https://fred.stlouisfed.org/graph/fredgraph.csv", params={"id": "DEXINUS", "cosd": "2025-01-01"}, headers=UA, timeout=30)
    r.raise_for_status()
    df = pd.read_csv(io.StringIO(r.text)); df.columns = ["date", "v"]
    df = df[pd.to_numeric(df.v, errors="coerce").notna()]
    if df.empty: raise ValueError("no rows")
    return [(str(a), float(b)) for a, b in zip(df.date, df.v)]

def usdinr():
    try: return usdinr_ecb()
    except Exception: return usdinr_fed()

META = {
 "cpi": dict(name="CPI inflation", group="Prices and policy", freq="monthly", dp=2, prefix="", suffix="%", mode="live", fn=mospi_cpi,
    unit="% change y/y, All-India combined, base 2024=100", source="MoSPI (NSO) CPI press release / eSankhyiki API", url="https://esankhyiki.mospi.gov.in/",
    note="New series from Jan 2026 (base 2024); not chained to the 2012-base series. Latest print is provisional. Gaps fill when the API pull succeeds."),
 "repo": dict(name="RBI policy repo rate", group="Prices and policy", freq="event-driven", dp=2, prefix="", suffix="%", mode="manual",
    unit="% per annum", source="RBI Monetary Policy Statement", url="https://www.rbi.org.in/Scripts/BS_PressReleaseDisplay.aspx?prid=63742",
    note="Changes only at MPC meetings. Updated by hand after each decision; earlier meetings can be added to SEED_ROWS in app.py."),
 "gdp": dict(name="Real GDP growth", group="Activity", freq="quarterly", dp=1, prefix="", suffix="%", mode="manual",
    unit="% change y/y, constant prices (FY = April to March)", source="MoSPI (NSO) quarterly GDP estimates", url="https://www.mospi.gov.in/",
    note="Released about 60 days after quarter end. Updated by hand after each release."),
 "iip": dict(name="Industrial production (IIP)", group="Activity", freq="monthly", dp=1, prefix="", suffix="%", mode="manual",
    unit="% change y/y, General index", source="MoSPI (NSO) IIP release", url="https://www.mospi.gov.in/",
    note="Updated by hand after each release."),
 "usdinr": dict(name="USD/INR", group="Currency", freq="daily", dp=2, prefix="₹", suffix="", mode="live", fn=usdinr,
    unit="INR per 1 USD (direct quote; higher = weaker rupee)", source="ECB euro foreign exchange reference rates via Frankfurter", url="https://api.frankfurter.dev/",
    note="ECB reference rate set around 14:15 CET on working days; not the RBI/FBIL reference rate. Spot-check against FBIL."),
}


@st.cache_data(ttl=3600, show_spinner="Pulling the latest data...")
def load():
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
    res, ok, live = {}, 0, 0
    for k, m in META.items():
        obs = {r["date"]: float(r["value"]) for r in SEED_ROWS if r["series"] == k}
        checked = max([r["checked_on"] for r in SEED_ROWS if r["series"] == k], default=None)
        status, err, last = "manual", "", checked
        if m["mode"] == "live":
            live += 1
            try: obs.update(dict(m["fn"]())); status, last = "ok", now; ok += 1
            except Exception as e: status, err, last = "stale", f"{type(e).__name__}: {e}"[:200], checked
        o = sorted(obs.items())
        res[k] = {**{x: v for x, v in m.items() if x != "fn"}, "obs": o, "status": status, "error": err, "last_success_utc": last, "latest_obs": o[-1][0] if o else None}
    return {"refreshed_utc": now if ok else None, "live_ok": ok, "live_total": live, "series": res}

def show(fig):
    try: st.plotly_chart(fig, width="stretch")
    except TypeError: st.plotly_chart(fig, use_container_width=True)
def tbl(df, **kw):
    try: st.dataframe(df, width="stretch", **kw)
    except TypeError: st.dataframe(df, use_container_width=True, **kw)

D = load(); S = D["series"]

def frame(k):
    d = pd.DataFrame(S[k]["obs"], columns=["date", "value"]); d["date"] = pd.to_datetime(d["date"]); return d
def last(k):
    d = frame(k); return d.iloc[-1] if len(d) else None
def quarter(ts):
    q = {3: "Q4", 6: "Q1", 9: "Q2", 12: "Q3"}[ts.month]; fy = ts.year if ts.month == 3 else ts.year + 1
    return f"{q} FY{str(fy)[2:]}"
def when(k, ts):
    f = S[k]["freq"]
    return quarter(ts) if f == "quarterly" else (f"{ts:%b %Y}" if f == "monthly" else f"{ts:%d %b %Y}")
def fmt(v, k): m = S[k]; return f"{m['prefix']}{v:,.{m['dp']}f}{m['suffix']}"
def chip(t, c): return f'<span class="chip" style="background:{c}">{t}</span>'
def base(fig, h=330, title=""):
    fig.update_layout(height=h, margin=dict(l=8, r=8, t=44, b=8), title=dict(text=title, font=dict(size=15, family="Manrope", color=INK)),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", font=dict(family="Inter", size=12), showlegend=False, hovermode="x")
    fig.update_xaxes(showgrid=False); fig.update_yaxes(gridcolor="rgba(120,140,160,.18)", zeroline=False); return fig
def meta(k):
    m, l = S[k], last(k)
    tag = {"ok": "Live", "manual": "Logged from official release", "stale": "Live pull unavailable, showing logged official releases"}[m["status"]]
    st.markdown(f'<div class="meta"><b>{tag}</b> · {m["unit"]} · {m["freq"].capitalize()} · Latest: {when(k, l.date) if l is not None else "n/a"} · '
                f'<a href="{m["url"]}">{m["source"]}</a><br>{m["note"]}{" · Error: " + m["error"] if m["status"] == "stale" and m["error"] else ""}</div>', unsafe_allow_html=True)

cpi, repo, gdp, iip, fx = (last(k) for k in ("cpi", "repo", "gdp", "iip", "usdinr"))
real = repo.value - cpi.value if (repo is not None and cpi is not None) else None

# ---------- Hero and headline ----------
if cpi is not None and repo is not None and gdp is not None:
    infl = "above the RBI's 6% tolerance ceiling" if cpi.value > 6 else ("inside the RBI's 2-6% band" if cpi.value >= 2 else "below the RBI's 2-6% band")
    head = (f"India is growing fast ({gdp.value:.1f}% in {quarter(gdp.date)}) but inflation is {cpi.value:.2f}%, {infl}. "
            f"With the repo rate at {repo.value:.2f}%, the real policy rate is {real:+.2f} points.")
else: head = "Growth, inflation, policy and the rupee in one view."
st.markdown(f'<div class="hero"><div class="kick">Country monitor · India · as of {pd.Timestamp.now():%d %B %Y}</div><h1>India Macro Monitor</h1><p>{head}</p></div>', unsafe_allow_html=True)
st.markdown(f'<div class="fresh"><span>Last successful live refresh (UTC): <b>{D.get("refreshed_utc") or "never"}</b></span>'
            f'<span>Live series healthy: <b>{D.get("live_ok", 0)}/{D.get("live_total", 0)}</b></span>'
            f'<span>Refresh time is when the pipeline last ran. Each chart shows its own latest observation date.</span></div>', unsafe_allow_html=True)

if st.button("↻ Refresh data now"): load.clear(); st.rerun()
# ---------- The read ----------
c1, c2, c3 = st.columns(3)
if cpi is not None:
    col, tag = (RED, "Above ceiling") if cpi.value > 6 else ((AMBER, "Above target") if cpi.value > 4 else (GREEN, "At or below target"))
    c1.markdown(f'<div class="card"><h4>Inflation {chip(tag, col)}</h4><p>CPI is {cpi.value:.2f}% in {when("cpi", cpi.date)}. The RBI targets 4% with a 2-6% tolerance band. '
                f'Food and fuel are driving it, and the RBI has said rate cuts are off the table.</p></div>', unsafe_allow_html=True)
if repo is not None and real is not None:
    col, tag = (RED, "Negative real rate") if real < 0 else (GREEN, "Positive real rate")
    c2.markdown(f'<div class="card"><h4>Policy {chip(tag, col)}</h4><p>Repo rate {repo.value:.2f}% minus CPI {cpi.value:.2f}% gives a real rate of {real:+.2f} points. '
                f'A negative real rate means policy is still loose against inflation. The next MPC meeting is 2 to 4 December 2026.</p></div>', unsafe_allow_html=True)
iip_txt = f", and industrial output rose {iip.value:.1f}% in {when('iip', iip.date)}" if iip is not None else ""
if gdp is not None:
    c3.markdown(f'<div class="card"><h4>Growth {chip("Strong", GREEN) if gdp.value >= 7 else chip("Moderate", AMBER)}</h4><p>GDP grew {gdp.value:.1f}% y/y in {quarter(gdp.date)}'
                f'{iip_txt}. '
                f'The RBI projects about 7.1% for FY27, so growth is running ahead of its forecast.</p></div>', unsafe_allow_html=True)

# ---------- KPI tiles ----------
st.markdown("")
tiles = st.columns(6)
def tile(col, k, label=None, delta=None):
    l = last(k)
    if l is None: col.metric(label or S[k]["name"], "No data"); return
    col.metric(label or S[k]["name"], fmt(l.value, k), delta=delta); col.caption(f"{when(k, l.date)} · {S[k]['freq']}")
d = frame("cpi"); tile(tiles[0], "cpi", delta=f"{cpi.value - d.iloc[-2].value:+.2f} pp vs prior month" if len(d) > 1 else None)
tile(tiles[1], "repo", delta=f"{repo.value - frame('repo').iloc[-2].value:+.2f} pp at last decision" if len(frame("repo")) > 1 else None)
if real is not None: tiles[2].metric("Real policy rate", f"{real:+.2f} pp"); tiles[2].caption("Repo minus latest CPI · derived")
tile(tiles[3], "gdp"); tile(tiles[4], "iip")
f = frame("usdinr"); ch = None
if len(f) > 21: ch = f"{(f.iloc[-1].value / f.iloc[-22].value - 1) * 100:+.1f}% vs ~1 month ago"
tile(tiles[5], "usdinr", delta=ch)

tab1, tab2, tab3, tab4 = st.tabs(["Charts", "What to watch and do", "Sources and verification", "Methodology"])

with tab1:
    a, b = st.columns(2)
    with a:
        d = frame("cpi"); fig = go.Figure()
        fig.add_hrect(y0=2, y1=6, fillcolor=BLUE, opacity=.08, line_width=0)
        fig.add_hline(y=4, line_dash="dot", line_color=MUTE, annotation_text="RBI target 4%", annotation_position="bottom right")
        fig.add_scatter(x=d.date, y=d.value, mode="lines+markers", line=dict(color=RED, width=3), marker=dict(size=7), hovertemplate="%{x|%b %Y}: %{y:.2f}%<extra></extra>")
        fig.update_xaxes(tickformat="%b %Y"); fig.update_yaxes(ticksuffix="%")
        show(base(fig, title="CPI inflation vs the RBI band (shaded 2-6%)")); meta("cpi")
    with b:
        d = frame("repo"); fig = go.Figure()
        fig.add_scatter(x=list(d.date) + [pd.Timestamp.now().normalize()], y=list(d.value) + [d.value.iloc[-1]], mode="lines+markers", line=dict(color=BLUE, width=3, shape="hv"), marker=dict(size=7),
                        hovertemplate="%{x|%d %b %Y}: %{y:.2f}%<extra></extra>")
        fig.update_xaxes(tickformat="%d %b %Y"); fig.update_yaxes(ticksuffix="%", range=[min(d.value) - .5, max(d.value) + .5])
        show(base(fig, title="RBI repo rate (step line)")); meta("repo")
    a, b = st.columns(2)
    with a:
        d = frame("gdp"); lab = [quarter(x) for x in d.date]
        fig = go.Figure(go.Bar(x=lab, y=d.value, marker_color=BLUE, text=[f"{v:.1f}%" for v in d.value], textposition="outside", hovertemplate="%{x}: %{y:.1f}%<extra></extra>"))
        fig.update_yaxes(ticksuffix="%", range=[0, max(d.value) * 1.25])
        show(base(fig, title="Real GDP growth, y/y")); meta("gdp")
    with b:
        d = frame("iip"); lab = [f"{x:%b %Y}" for x in d.date]
        fig = go.Figure(go.Bar(x=lab, y=d.value, marker_color=GREEN, text=[f"{v:.1f}%" for v in d.value], textposition="outside"))
        fig.update_yaxes(ticksuffix="%", range=[0, max(d.value) * 1.25])
        show(base(fig, title="Industrial production (IIP), y/y")); meta("iip")
    f = frame("usdinr")
    if len(f):
        fig = go.Figure(go.Scatter(x=f.date, y=f.value, mode="lines", line=dict(color=INK, width=2.2), hovertemplate="%{x|%d %b %Y}: ₹%{y:.2f}<extra></extra>"))
        fig.update_xaxes(tickformat="%b %Y", rangeselector=dict(buttons=[dict(count=3, label="3M", step="month", stepmode="backward"), dict(count=1, label="1Y", step="year", stepmode="backward"), dict(step="all", label="Max")]))
        fig.update_yaxes(tickprefix="₹")
        show(base(fig, 340, "USD/INR: rupees per US dollar (up = weaker rupee)"))
    else: st.warning("USD/INR live pull failed (ECB and Fed fallback). Click Refresh data now or check network access.")
    meta("usdinr")

with tab2:
    st.markdown('<div class="h">Dates that move these numbers</div>', unsafe_allow_html=True)
    tbl(pd.DataFrame([
        {"Date": "2 to 4 Dec 2026", "Event": "RBI Monetary Policy Committee meeting", "Why it matters": "Another hike, or a pause, sets loan and deposit rates and the rupee's direction"},
        {"Date": "14 Dec 2026", "Event": "November CPI (MoSPI)", "Why it matters": "Shows whether inflation keeps rising after 6.09% in October"},
        {"Date": "7 Jan 2027", "Event": "First advance GDP estimate for FY27", "Why it matters": "Official full-year growth call"}]), hide_index=True)
    a, b = st.columns(2)
    a.markdown('<div class="card"><h4>If you are studying this</h4><p><b>1.</b> Compare CPI to the shaded 2-6% band: it is the RBI\'s mandate.<br>'
               '<b>2.</b> Read the real policy rate: with inflation above the repo rate, policy is accommodative on paper.<br>'
               '<b>3.</b> Note the series break: CPI moved to a 2024 base in January 2026, so earlier years are not directly comparable.<br>'
               '<b>4.</b> Open Sources and verification to see every number traced to an official release.</p></div>', unsafe_allow_html=True)
    b.markdown('<div class="card"><h4>If you invest or borrow in India</h4><p><b>Loans:</b> a repo hike raises floating-rate loan EMIs.<br>'
               '<b>Deposits and bonds:</b> new fixed deposits tend to pay more after hikes; existing bond prices tend to fall.<br>'
               '<b>Rupee:</b> a weaker rupee raises the cost of imports and foreign education, and cuts returns for foreign investors.<br>'
               '<b>Next step:</b> check the 2 to 4 December decision before changing any rate-sensitive position.<br>'
               '<span style="color:#6b7c8d">Educational context only. Not investment advice.</span></p></div>', unsafe_allow_html=True)

with tab3:
    sd = pd.DataFrame(SEED_ROWS)
    st.markdown('<div class="h">Every manually logged figure, with its source</div>', unsafe_allow_html=True)
    tbl(sd, hide_index=True, column_config={"source_url": st.column_config.LinkColumn("source")})
    st.markdown('<div class="h">Data health</div>', unsafe_allow_html=True)
    tbl(pd.DataFrame([{"Series": m["name"], "Mode": m["mode"], "Frequency": m["freq"], "Latest observation": when(k, last(k).date) if last(k) is not None else "n/a",
        "Last live pull or check (UTC)": m["last_success_utc"] or "never", "Status": m["status"]} for k, m in S.items()]), hide_index=True)
    st.caption("Spot-check one USD/INR day against the ECB reference-rate page and note it in your submission.")

with tab4:
    st.markdown("""**Transformations.** Real policy rate = repo rate minus latest CPI y/y (percentage points). Quarter labels follow the Indian fiscal year (April to March), so Jul-Sep 2026 is Q2 FY27.
**Exchange rate.** Rupees per one US dollar (direct quote). A higher number means a weaker rupee. ECB reference rates are not the RBI/FBIL rate.
**Refresh.** A scheduled GitHub Action pulls live series on weekdays. Live series re-pull at most once an hour when the page is opened. Release-driven series (repo, GDP, IIP) are logged from official releases in SEED_ROWS at the top of app.py. A failed live pull never updates its timestamp.
**Limits.** CPI is on a new 2024 base from January 2026, so only about ten months of y/y history exist. Latest CPI and IIP are provisional and get revised.""")
st.caption("Informational only; not investment advice.")
