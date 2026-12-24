"""Step 6: refund sensitivity, day orders of night users, and a 4-week night forecast.
Output: report/bonus.md"""
import json
import duckdb
import numpy as np
import pandas as pd

con = duckdb.connect()
cost = json.load(open("data/cost_sheet.json"))
GM, PACK, STORE = cost["gross_margin_on_goods"], cost["packaging_cost_per_order"], cost["night_store_cost_per_store_per_night_inr"]
con.sql("CREATE VIEW a AS SELECT * FROM read_csv('data/experiment_assignment.csv')")
con.sql(f"""CREATE TABLE d AS
SELECT c.*, a.experiment_group, {GM} * (c.gmv - c.discount) + c.delivery_fee - r.rider_cost_per_order - {PACK} AS before_store,
  coalesce(f.refund, 0) AS refund
FROM 'data/clean_orders.parquet' c JOIN read_csv('data/cost_rider_by_hour.csv') r ON r.hour = c.hour_ist
LEFT JOIN a USING (customer_id)
LEFT JOIN (SELECT replace(order_id, '-R', '') AS order_id, -gmv AS refund FROM 'data/clean_orders.parquet'
           WHERE status = 'REFUNDED') f USING (order_id)
WHERE c.status = 'DELIVERED'""")
nights = con.execute("SELECT max(date_diff('day', DATE '2026-09-28', created_ist::DATE)) + 1 FROM d").fetchall()[0][0]
lines = ["# Extra checks and bonus analysis", ""]

def say(s=""):
    print(s); lines.append(s)
def table(df):
    print(df.to_string(index=False)); print()
    lines.extend(["| " + " | ".join(map(str, r)) + " |" for r in
                  [list(df.columns), ["---"] * len(df.columns)] + df.values.tolist()]); lines.append("")

say("## B1. Night result if everyone pays the fee, with refunds counted")
total, ctrl = con.execute("SELECT count(*), count(*) FILTER (WHERE experiment_group = 'control') FROM a").fetchall()[0]
rows = []
for c in ["Bengaluru", "Mumbai", "Gurugram", "Hyderabad"]:
    m, r = con.execute(f"""SELECT sum(before_store), sum(refund) FROM d
        WHERE since_launch AND is_night AND experiment_group = 'control' AND city = '{c}'""").fetchall()[0]
    ns = con.execute(f"SELECT count(*) FROM read_csv('data/stores.csv') WHERE night_enabled AND city = '{c}'").fetchall()[0][0]
    m, r, fixed = m * total / ctrl, r * total / ctrl, ns * nights * STORE
    rows.append([c, f"{m-fixed:,.0f}", f"{m-GM*r-fixed:,.0f}", f"{m-r-fixed:,.0f}"])
table(pd.DataFrame(rows, columns=["City", "Refunds ignored", "Zippto loses only its 22% margin", "Zippto bears the full refund"]))

say("## B2. Do night users order more during the day too?")
u = con.sql("""SELECT a.customer_id,
  count(*) FILTER (WHERE d.since_launch AND d.is_night) > 0 AS night_user,
  count(*) FILTER (WHERE NOT d.since_launch) AS before, count(*) FILTER (WHERE d.since_launch AND NOT d.is_night) AS after
  FROM a LEFT JOIN d USING (customer_id) GROUP BY 1""").df()
u["change"] = u.after - u.before
N, O = u[u.night_user], u[~u.night_user]
table(pd.DataFrame([[n, f"{len(g):,}", f"{g.before.mean():.3f}", f"{g.after.mean():.3f}", f"{g.change.mean():+.3f}"]
    for n, g in [("Night users", N), ("Everyone else", O)]],
    columns=["Customers", "Count", "Day orders per user, 8 weeks before", "Day orders per user, 8 weeks after", "Change"]))
dd = N.change.mean() - O.change.mean(); se = np.sqrt(N.change.var() / len(N) + O.change.var() / len(O))
lo, hi = dd - 1.96 * se, dd + 1.96 * se
word = "grew more than" if lo > 0 else "grew less than" if hi < 0 else "changed about the same as"
say(f"Day orders of night users {word} everyone else's: difference {dd:+.3f} orders per user (95% interval {lo:+.3f} to {hi:+.3f}).")
say("This is a comparison, not proof: people chose to become night users.")
say()

say("## B3. Night demand forecast, next 4 weeks")
y = con.sql("SELECT created_ist::DATE AS day, count(*) AS n FROM d WHERE is_night AND since_launch GROUP BY 1").df()
y["day"] = pd.to_datetime(y.day)
y = y.set_index("day").n.reindex(pd.date_range("2026-09-28", periods=nights), fill_value=0).astype(float)
def weekday_avg(tr, days):
    t = tr.iloc[-28:]; return t.groupby(t.index.dayofweek).mean().reindex(days.dayofweek).to_numpy()
def trend(tr, days):
    X = lambda ix: np.column_stack([(ix - y.index[0]).days / 7] + [(ix.dayofweek == k).astype(float) for k in range(7)])
    b = np.linalg.lstsq(X(tr.index), np.log(np.maximum(tr.to_numpy(), 1)), rcond=None)[0]; return np.exp(X(days) @ b)
models, err = {"Weekday average of last 4 weeks": weekday_avg, "Trend + weekday": trend}, {}
train, test = y.iloc[:-14], y.iloc[-14:]
for k, f in models.items():
    err[k] = 100 * np.mean(np.abs(f(train, test.index) - test) / test)
best = min(err, key=err.get)
say("Back-test on the last 2 weeks (average daily error): " + "; ".join(f"{k} {v:.1f}%" for k, v in err.items()))
say(f"Model used: {best}")
days = pd.date_range(y.index[-1] + pd.Timedelta(days=1), periods=28)
fc = models[best](y, days)
fit = weekday_avg(y, y.index) if best.startswith("Weekday") else trend(y, y.index)
resid = (y.to_numpy() - fit)[-28:]
# weekly interval: day-to-day noise plus uncertainty in the overall level
wk_sd = np.sqrt(7 * resid.var(ddof=7) + (7 * resid.std(ddof=7) / np.sqrt(28)) ** 2)
c8, t8 = con.execute(f"""SELECT count(*) FILTER (WHERE experiment_group = 'control') * {total} / {ctrl}, count(*) FROM d
  WHERE is_night AND created_ist >= TIMESTAMP '2026-10-26'""").fetchall()[0]
rows = []
for w in range(4):
    v = fc[7*w:7*w+7].sum()
    rows.append([f"{days[7*w]:%d %b} to {days[7*w+6]:%d %b}", f"{v:,.0f}", f"{v-1.96*wk_sd:,.0f} to {v+1.96*wk_sd:,.0f}", f"{v*c8/t8:,.0f}"])
rows.append(["4 weeks", f"{fc.sum():,.0f}", "", f"{fc.sum()*c8/t8:,.0f}"])
table(pd.DataFrame(rows, columns=["Week", "Night orders, offer as now", "95% interval", "If everyone pays the fee"]))
say("The fee column uses the control group's ordering rate in weeks 5-8. The interval assumes no holiday effect or new promotion.")
open("report/bonus.md", "w").write("\n".join(lines))
print("Saved report/bonus.md")
