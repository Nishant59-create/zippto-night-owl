"""Step 4: free night delivery vs control. Unit = assigned customer (everyone counts, even with 0 orders).
Output: report/experiment.md"""
import json
import duckdb
import numpy as np
from scipy import stats

con = duckdb.connect()
cost = json.load(open("data/cost_sheet.json"))
GM, PACK = cost["gross_margin_on_goods"], cost["packaging_cost_per_order"]
STORE = cost["night_store_cost_per_store_per_night_inr"]
con.sql(f"""CREATE TABLE o AS
SELECT c.*, {GM} * (gmv - discount) + delivery_fee - r.rider_cost_per_order - {PACK} AS contrib,
       date_diff('day', DATE '2026-09-28', created_ist::DATE) // 7 + 1 AS week
FROM 'data/clean_orders.parquet' c
JOIN read_csv('data/cost_rider_by_hour.csv') r ON r.hour = c.hour_ist
WHERE status = 'DELIVERED'""")
con.sql("CREATE VIEW a AS SELECT * FROM read_csv('data/experiment_assignment.csv')")

N, D, P = "since_launch AND is_night", "since_launch AND NOT is_night", "NOT since_launch"
weeks = ", ".join(f"count(*) FILTER (WHERE {N} AND week = {w}) AS w{w}" for w in range(1, 9))
u = con.sql(f"""
SELECT a.customer_id, a.experiment_group, cu.city, x.* EXCLUDE customer_id
FROM a LEFT JOIN read_csv('data/customers.csv') cu USING (customer_id) LEFT JOIN (
  SELECT customer_id,
    count(*) FILTER (WHERE {P}) AS pre_orders, coalesce(sum(gmv) FILTER (WHERE {P}), 0) AS pre_gmv,
    count(*) FILTER (WHERE {N}) AS night, coalesce(sum(gmv) FILTER (WHERE {N}), 0) AS night_gmv,
    coalesce(sum(contrib) FILTER (WHERE {N}), 0) AS night_contrib,
    count(*) FILTER (WHERE {D}) AS day, coalesce(sum(contrib) FILTER (WHERE {D}), 0) AS day_contrib, {weeks}
  FROM o GROUP BY 1) x USING (customer_id)""").df()
num = [c for c in u.columns if c not in ("customer_id", "experiment_group", "city")]
u[num] = u[num].fillna(0).astype(float)
u["converted"] = (u.night > 0).astype(float)
u["total_contrib"] = u.night_contrib + u.day_contrib
T, C = u[u.experiment_group == "free_delivery"], u[u.experiment_group == "control"]
lines = ["# Experiment: free night delivery vs control", ""]

def say(s=""):
    print(s); lines.append(s)
def table(head, rows):
    w = [max(len(str(r[i])) for r in [head] + rows) for i in range(len(head))]
    for r in [head] + rows:
        print("  ".join(str(v).rjust(w[i]) if i else str(v).ljust(w[i]) for i, v in enumerate(r)))
    lines.extend(["| " + " | ".join(map(str, r)) + " |" for r in [head, ["---"] * len(head)] + rows]); lines.append("")
def ptxt(p):
    return "<0.0001" if p < 0.0001 else f"{p:.4f}"
def mean_test(t, c):
    d = t.mean() - c.mean(); se = np.sqrt(t.var() / len(t) + c.var() / len(c))
    return d, d - 1.96 * se, d + 1.96 * se, 2 * stats.norm.sf(abs(d / se))
def ratio(x, y):
    """Per-order average with a customer-level standard error (delta method)."""
    r = x.sum() / y.sum(); return r, np.sqrt(((x - r * y) ** 2).sum()) / y.sum()
def lift(t, c):
    """% lift with a 95% interval (delta method on the log ratio)."""
    l = np.log(t.mean() / c.mean()); se = np.sqrt(t.var() / len(t) / t.mean()**2 + c.var() / len(c) / c.mean()**2)
    return l, se, 100 * (np.exp(l) - 1), 100 * (np.exp(l - 1.96 * se) - 1), 100 * (np.exp(l + 1.96 * se) - 1)

say("## E1. Was the split fair?")
srm = stats.chisquare([len(T), len(C)]).pvalue
city = stats.chi2_contingency(u.pivot_table(index="city", columns="experiment_group", values="night", aggfunc="count")).pvalue
rows = [["Group size", f"{len(T)}", f"{len(C)}", ptxt(srm)], ["City mix", "-", "-", ptxt(city)]]
for name, col in [("Orders per user before launch", "pre_orders"), ("GMV per user before launch", "pre_gmv")]:
    rows.append([name, f"{T[col].mean():.4f}", f"{C[col].mean():.4f}", ptxt(mean_test(T[col], C[col])[3])])
table(["Check", "Free delivery", "Control", "p-value"], rows)

say("## E2. Was free delivery actually applied? (delivered orders since launch)")
f = con.sql("""SELECT experiment_group, if(is_night, 'Night', 'Day') AS period, count(*) AS orders,
  round(avg(delivery_fee), 2) AS avg_fee, round(100.0 * avg((delivery_fee = 0)::INT), 2) AS zero_fee_pct,
  round(avg(discount), 2) AS avg_discount FROM o JOIN a USING (customer_id) WHERE since_launch GROUP BY 1, 2 ORDER BY 2 DESC, 1""").fetchall()
table(["Group", "Period", "Orders", "Avg fee", "Zero-fee %", "Avg discount"], [list(r) for r in f])

say("## E3. Effect since launch")
rows = []
def add(name, t, c, d, lo, hi, p, dp):
    rows.append([name, f"{t:.{dp}f}", f"{c:.{dp}f}", f"{d:+.{dp}f}", f"{lo:+.{dp}f} to {hi:+.{dp}f}", ptxt(p)])
def add_mean(name, col, dp, k=1):
    add(name, k * T[col].mean(), k * C[col].mean(), *[k * v for v in mean_test(T[col], C[col])[:3]], mean_test(T[col], C[col])[3], dp)
def add_ratio(name, x, y, dp):
    (rt, st), (rc, sc) = ratio(T[x], T[y]), ratio(C[x], C[y]); d, se = rt - rc, np.hypot(st, sc)
    add(name, rt, rc, d, d - 1.96 * se, d + 1.96 * se, 2 * stats.norm.sf(abs(d / se)), dp)
add_mean("Conversion: % with a night order", "converted", 2, 100)
add_mean("Night orders per assigned user", "night", 4)
add_ratio("Night orders per night customer*", "night", "converted", 4)
add_ratio("Night AOV, Rs*", "night_gmv", "night", 2)
add_ratio("Night margin per order before store cost, Rs*", "night_contrib", "night", 2)
add_mean("Night margin per assigned user before store cost, Rs", "night_contrib", 2)
add_mean("Day orders per assigned user", "day", 4)
add_mean("Day + night margin per assigned user before store cost, Rs", "total_contrib", 2)
table(["Metric", "Free delivery", "Control", "Difference", "95% interval", "p-value"], rows)
say("*Compares only people who ordered, so it is less reliable than the per-assigned-user rows.")
_, _, L, lo, hi = lift(T.night, C.night)
say(f"Night order lift: {L:.2f}% (95% interval {lo:.2f}% to {hi:.2f}%)")
rng = np.random.default_rng(42); tn, cn = T.night.to_numpy(), C.night.to_numpy()
b = [100 * (rng.choice(tn, len(tn)).mean() / rng.choice(cn, len(cn)).mean() - 1) for _ in range(2000)]
say(f"Same interval by bootstrap (2,000 resamples): {np.percentile(b, 2.5):.2f}% to {np.percentile(b, 97.5):.2f}%")
say()

say("## E4. Does the effect fade? (novelty check)")
rows = []
for w in range(1, 9):
    _, _, l, lo, hi = lift(T[f"w{w}"], C[f"w{w}"])
    rows.append([f"Week {w}", f"{T[f'w{w}'].mean():.4f}", f"{C[f'w{w}'].mean():.4f}", f"{l:+.1f}%", f"{lo:+.1f}% to {hi:+.1f}%"])
table(["Week", "Free delivery", "Control", "Lift", "95% interval"], rows)
early, late = [f"w{w}" for w in (1, 2, 3, 4)], [f"w{w}" for w in (5, 6, 7, 8)]
Le, Ll = lift(T[early].sum(axis=1), C[early].sum(axis=1)), lift(T[late].sum(axis=1), C[late].sum(axis=1))
say(f"Weeks 1-4 lift: {Le[2]:.2f}% ({Le[3]:.2f}% to {Le[4]:.2f}%); weeks 5-8 lift: {Ll[2]:.2f}% ({Ll[3]:.2f}% to {Ll[4]:.2f}%)")
te, tl, ce, cl = [g[k].sum(axis=1).to_numpy() for g in (T, C) for k in (early, late)]
bs = []
for _ in range(2000):
    i, j = rng.integers(0, len(te), len(te)), rng.integers(0, len(ce), len(ce))
    bs.append(100 * (tl[i].mean() / cl[j].mean() - te[i].mean() / ce[j].mean()))
say(f"Change in lift, late minus early: {Ll[2]-Le[2]:+.2f} points (95% interval {np.percentile(bs, 2.5):+.2f} to {np.percentile(bs, 97.5):+.2f})")
say()

say("## E5. Money: 8-week night result if ALL assigned users were in one group")
con.sql("CREATE VIEW s AS SELECT * FROM read_csv('data/stores.csv')")
stores, nights = con.execute("SELECT (SELECT count(*) FROM s WHERE night_enabled), (SELECT max(date_diff('day', DATE '2026-09-28', created_ist::DATE)) + 1 FROM o)").fetchall()[0]
fixed = stores * nights * STORE; n = len(u)
rows = [[nm, f"{g.night.mean()*n:,.0f}", f"{g.night_contrib.mean()*n:,.0f}", f"{fixed:,.0f}", f"{g.night_contrib.mean()*n-fixed:,.0f}"]
        for nm, g in [("Everyone gets free delivery", T), ("Nobody gets free delivery", C)]]
table(["Scenario", "Night orders", "Margin before store cost, Rs", "Store cost, Rs", "Night result, Rs"], rows)
d, lo, hi, p = mean_test(T.night_contrib, C.night_contrib)
say(f"Difference, free delivery minus none: Rs {d*n:,.0f} (95% interval {lo*n:,.0f} to {hi*n:,.0f})")
say()

say("## E6. Effect by city (small groups, so read with care)")
rows = []
for c in sorted(u.city.dropna().unique()):
    t, k = T[T.city == c], C[C.city == c]
    l = lift(t.night, k.night); m = mean_test(t.night_contrib, k.night_contrib)
    rows.append([c, f"{l[2]:+.1f}%", f"{l[3]:+.1f}% to {l[4]:+.1f}%", f"{m[0]:+.2f}", f"{m[1]:+.2f} to {m[2]:+.2f}"])
table(["City", "Order lift", "95% interval", "Night margin per user, Rs", "95% interval"], rows)
open("report/experiment.md", "w").write("\n".join(lines))
print("Saved report/experiment.md")
