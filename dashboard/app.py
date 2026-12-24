"""Zippto Night Owl dashboard. Run: streamlit run dashboard/app.py"""
import re
from pathlib import Path
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(page_title="Zippto Night Owl", page_icon="🌙", layout="wide")
NIGHT, DAY, FREE, CTRL = "#257de0", "#f47230", "#00b894", "#6a4ce2"
CITIES = ["Bengaluru", "Mumbai", "Gurugram", "Hyderabad"]
BANDS = ["00-04 Night", "04-08", "08-12", "12-16", "16-20", "20-24"]
GROUPS = {"free_delivery": "Free delivery", "control": "Control"}

@st.cache_data
def load():
    d = pd.read_parquet(Path(__file__).parent / "orders.parquet")
    d["band"] = np.array(BANDS)[d.hour // 4]
    d["group"] = d.grp.map(GROUPS)
    d["margin"] = d.before_store - d.store_share
    d["period"] = np.where(d.is_night, "Night", "Day")
    return d
df = load()

def summary(d, by):
    g = d.groupby(by, observed=True)
    t = g.agg(Orders=("gmv", "size"), GMV=("gmv", "sum"), AOV=("gmv", "mean"), Margin=("margin", "mean"),
              OnTime=("on_time", "mean"), Refund=("refund", "sum"))
    c = d.groupby((by if isinstance(by, list) else [by]) + ["customer"], observed=True).size()
    t["Repeat"] = 100 * (c >= 2).groupby(level=list(range(c.index.nlevels - 1))).mean()
    t["OnTime"] *= 100; t["Refund"] = 100 * t.Refund / t.GMV
    return t.reset_index()
COLS = {"GMV": st.column_config.NumberColumn("GMV (₹)", format="%,.0f"), "Orders": st.column_config.NumberColumn(format="%,d"),
        "AOV": st.column_config.NumberColumn("AOV (₹)", format="%.2f"), "Margin": st.column_config.NumberColumn("Margin / order (₹)", format="%.2f"),
        "OnTime": st.column_config.NumberColumn("On-time %", format="%.2f"), "Refund": st.column_config.NumberColumn("Refund %", format="%.2f"),
        "Repeat": st.column_config.NumberColumn("Repeat %", format="%.2f")}
def show(t):
    st.dataframe(t, hide_index=True, width="stretch", column_config=COLS)
def style(f, title, y, h=340):
    f.update_layout(title=dict(text=title, font_size=16), height=h, margin=dict(l=65, r=15, t=70, b=50), plot_bgcolor="white",
        paper_bgcolor="white", bargap=.45, legend=dict(orientation="h", y=1.12, x=0), hovermode="x unified", font=dict(color="#444"))
    f.update_yaxes(title=y, gridcolor="#ececec", zerolinecolor="#999"); f.update_xaxes(showgrid=False)
    return f
def draw(f, key):
    st.plotly_chart(f, width="stretch", key=key, theme=None)

st.title("🌙 Zippto Night Owl")
st.caption("Night = 00:00 to 04:00 IST. Cleaned, delivered orders only. Margin is after rider, packaging and night store cost, and before refunds.")
f1, f2, f3, f4 = st.columns([1.2, 1.2, 1.4, 1])
cities = f1.multiselect("City", CITIES, placeholder="All cities")
bands = f2.multiselect("Hour band (IST)", BANDS, placeholder="All hours")
weeks = f3.slider("Week (night delivery launched in week 9)", 1, 16, (9, 16))
grp = f4.selectbox("Experiment group", ["Both", "Free delivery", "Control"])
base = df[df.week.between(*weeks)]
if cities: base = base[base.city.isin(cities)]
if bands: base = base[base.band.isin(bands)]
d = base if grp == "Both" else base[base.group == grp]
if d.empty:
    st.warning("No orders match these filters. Night orders exist only from week 9."); st.stop()

k = st.columns(6)
rep = d.groupby("customer").size()
for c, (lab, val) in zip(k, [("Orders", f"{len(d):,}"), ("GMV", f"₹{d.gmv.sum()/1e7:.2f} cr"), ("AOV", f"₹{d.gmv.mean():,.2f}"),
    ("Margin per order", f"₹{d.margin.mean():,.2f}"), ("Repeat rate", f"{100*(rep >= 2).mean():.2f}%"), ("On-time", f"{100*d.on_time.mean():.2f}%")]):
    c.metric(lab, val)

t1, t2, t3, t4 = st.tabs(["Night vs day", "Experiment", "Drill-down", "Ask the data"])
with t1:
    show(summary(d, "period").rename(columns={"period": "Period"}))
    a, b = st.columns(2)
    h = d.groupby("hour").margin.mean()
    f = go.Figure()
    for n, col, ok in [("Night", NIGHT, h.index < 4), ("Day", DAY, h.index >= 4)]:
        f.add_bar(x=h.index[ok], y=h[ok].round(2), name=n, marker_color=col, marker_cornerradius=4, hovertemplate="₹%{y:.2f}")
    f.update_xaxes(title="Hour of day (IST)", dtick=2)
    with a: draw(style(f, "Margin per order by hour", "₹ per order"), "hour")
    w = d.groupby(["week", "period"]).size().unstack(fill_value=0)
    f = go.Figure()
    for n, col in [("Night", NIGHT), ("Day", DAY)]:
        if n in w: f.add_scatter(x=w.index, y=w[n], name=n, mode="lines+markers", line=dict(color=col, width=2), marker_size=8, hovertemplate="%{y:,}")
    f.update_xaxes(title="Week", dtick=1); f.update_yaxes(rangemode="tozero")
    with b: draw(style(f, "Orders per week", "Orders"), "week")
    c = d.groupby(["city", "period"]).margin.mean().unstack()
    c = c.reindex([x for x in CITIES if x in c.index])
    f = go.Figure()
    for n, col in [("Night", NIGHT), ("Day", DAY)]:
        if n in c: f.add_bar(x=c.index, y=c[n].round(2), name=n, marker_color=col, marker_cornerradius=4, text=[("-" if v < 0 else "") + f"₹{abs(v):.2f}" for v in c[n]], textposition="outside", hovertemplate="₹%{y:.2f}")
    draw(style(f, "Margin per order by city", "₹ per order", 380), "city")
with t2:
    st.markdown("**Free night delivery against control.** Uses the city and week filters. Night orders only; the hour and group filters don't apply here.")
    e = df[df.is_night & df.week.between(max(weeks[0], 9), max(weeks[1], 9))]
    if cities: e = e[e.city.isin(cities)]
    size = pd.read_csv(Path(__file__).parent / "groups.csv").set_index("experiment_group").customers
    g = e.groupby("grp").agg(orders=("gmv", "size"), buyers=("customer", "nunique"), aov=("gmv", "mean"), per=("before_store", "mean"), tot=("before_store", "sum")).reindex(list(GROUPS))
    n = size.reindex(list(GROUPS))
    st.dataframe(pd.DataFrame({"Assigned users": n.map("{:,}".format), "Night orders": g.orders.map("{:,}".format),
        "% who ordered at night": (100 * g.buyers / n).map("{:.2f}".format), "Night orders per assigned user": (g.orders / n).map("{:.4f}".format),
        "AOV (₹)": g.aov.map("{:.2f}".format), "Margin per order before store cost (₹)": g.per.map("{:.2f}".format),
        "Margin per assigned user before store cost (₹)": (g.tot / n).map("{:.2f}".format)}).T.rename(columns=GROUPS), width="stretch")
    if cities: st.caption("With a city filter, per-user figures still divide by all assigned users, so compare the two groups and not the levels.")
    r = e.groupby(["week", "grp"]).size().unstack(fill_value=0) / size
    x, y = st.columns(2)
    f = go.Figure()
    for q, col in [("free_delivery", FREE), ("control", CTRL)]:
        f.add_scatter(x=r.index, y=r[q].round(4), name=GROUPS[q], mode="lines+markers", line=dict(color=col, width=2), marker_size=8, hovertemplate="%{y:.4f}")
    f.update_xaxes(title="Week", dtick=1); f.update_yaxes(rangemode="tozero")
    with x: draw(style(f, "Night orders per assigned user", "Orders per user"), "exp1")
    l = 100 * (r.free_delivery / r.control - 1)
    f = go.Figure(go.Bar(x=l.index, y=l.round(1), marker_color=FREE, marker_cornerradius=4, text=[f"{v:+.1f}%" if abs(v) >= .05 else "0.0%" for v in l], textposition="outside", hovertemplate="%{y:+.1f}%"))
    f.update_xaxes(title="Week", dtick=1)
    with y: draw(style(f, "Order lift from free delivery", "% lift against control"), "exp2")
    st.caption("Intervals and significance tests are in report/experiment.md in the repo.")
with t3:
    lv = st.radio("Break down by", ["City", "Store", "Hour", "Week", "Experiment group"], horizontal=True)
    p = st.radio("Orders", ["Night", "Day", "All"], horizontal=True)
    z = d if p == "All" else d[d.period == p]
    st.caption("To drill down: choose a city in the filter at the top, then pick Store or Hour here.")
    if z.empty: st.info("No orders for this selection.")
    else:
        key = {"City": "city", "Store": ["city", "store_id"], "Hour": "hour", "Week": "week", "Experiment group": "group"}[lv]
        t = summary(z, key).rename(columns={"city": "City", "store_id": "Store", "hour": "Hour", "week": "Week", "group": "Group"})
        show(t); st.download_button("Download this table", t.to_csv(index=False), "zippto_table.csv", "text/csv")
with t4:
    st.markdown("Ask about **orders, GMV, AOV, margin, on-time, refunds or repeat rate**, by **city, store, hour, week or group**, for **night or day**.")
    st.caption("This matches keywords and calculates from the data. It is not an AI model, and it always shows how it read your question. Covers weeks 9-16; the filters above don't apply.")
    q = st.text_input("Your question", placeholder="Which city has the worst night margin?")
    if q:
        s = q.lower()
        mets = [("Margin", r"margin|profit|loss|lose|burn"), ("OnTime", r"on.?time|late|delay"), ("Repeat", r"repeat|loyal"), ("Refund", r"refund"),
                ("AOV", r"aov|average order|basket|order value"), ("GMV", r"gmv|sales|revenue"), ("Orders", r"order|demand|busy|how many")]
        met = next((m for m, rx in mets if re.search(rx, s)), None)
        dims = [("store_id", r"\bstores?\b"), ("hour", r"\bhours?\b"), ("week", r"\bweeks?\b"), ("group", r"group|free|control|experiment"), ("city", r"cit(y|ies)")]
        dim = next((m for m, rx in dims if re.search(rx, s)), "period")
        z = df[df.since_launch]; read = []
        hit = [c for c in CITIES if c.lower() in s]
        if hit: z = z[z.city.isin(hit)]; read.append(" and ".join(hit))
        nt, dy = bool(re.search(r"\bnights?\b", s)), bool(re.search(r"\bdays?\b|daytime", s))
        if nt != dy: z = z[z.is_night == nt]; read.append("night orders" if nt else "day orders")
        if not met: st.info("I couldn't tell which number you want. Try including a word such as margin, orders, AOV or refunds.")
        else:
            lab = {"store_id": "store", "group": "experiment group", "period": "night or day"}.get(dim, dim)
            st.markdown(f"Read as: **{met}** by **{lab}**" + (f" for **{', '.join(read)}**" if read else ""))
            show(summary(z, dim)[[dim, met] + ([] if met == "Orders" else ["Orders"])].sort_values(met if dim not in ("hour", "week") else dim))
