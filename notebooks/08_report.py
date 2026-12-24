"""Step 8: build report/Zippto_Night_Owl_Report.pdf from the results of steps 2 to 6.
All figures are read from the result files, so the report always matches the queries."""
import io, re
from pathlib import Path
from xml.sax.saxutils import escape
import duckdb
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from reportlab.lib.colors import HexColor, white
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Image, PageBreak, Paragraph, Preformatted, SimpleDocTemplate, Spacer, Table, TableStyle, KeepTogether

NAVY, GOLD, PALE, INK = HexColor("#14305c"), HexColor("#b8892b"), HexColor("#f3f5f9"), HexColor("#222222")
fonts = Path(matplotlib.get_data_path()) / "fonts" / "ttf"
for n, f in [("V", "DejaVuSans"), ("VB", "DejaVuSans-Bold"), ("M", "DejaVuSansMono")]:
    pdfmetrics.registerFont(TTFont(n, str(fonts / f"{f}.ttf")))
pdfmetrics.registerFontFamily("V", normal="V", bold="VB", italic="V", boldItalic="VB")

# ---------- read results ----------
def tables(path):
    """{section title: [list of dict rows, ...]} from a markdown file."""
    out, sec, cur = {}, None, None
    for line in Path(path).read_text().splitlines():
        if line.startswith("## "): sec, cur = line[3:], None; out[sec] = []
        elif line.startswith("| ") or line.startswith("|---"):
            if set(line) <= set("|- "): continue
            cells = [c.strip() for c in line.strip("|").split("|")]
            if cur is None: cur = {"head": cells, "rows": []}; out[sec].append(cur)
            else: cur["rows"].append(dict(zip(cur["head"], cells)))
        elif not line.strip(): cur = None
    return out
def sec(t, start): return next(v for k, v in t.items() if k.startswith(start))
ans, exp, eco, bon = [tables(f"report/{n}.md") for n in ("answers", "experiment", "unit_economics", "bonus")]
A = {i: sec(ans, f"Q{i}.")[0]["rows"] for i in range(1, 13)}
num = lambda s: float(str(s).replace(",", "").replace("+", "").replace("%", ""))
def rs(v, d=2):
    v = float(v); return ("−" if v < 0 else "") + f"₹{abs(v):,.{d}f}"
def lakh(v):
    v = float(v); return ("−" if v < 0 else "") + f"₹{abs(v)/1e5:.2f} lakh"
E3 = {r["Metric"]: r for r in sec(exp, "E3")[0]["rows"]}
E4 = sec(exp, "E4")[0]["rows"]
exp_text, bon_text = Path("report/experiment.md").read_text(), Path("report/bonus.md").read_text()
def line(text, start): return next(l for l in text.splitlines() if l.startswith(start))
U5 = {(r["City"], r["Scenario"]): r for r in sec(eco, "U5")[0]["rows"]}
B1 = {r["City"]: r for r in sec(bon, "B1")[0]["rows"]}
CITY = ["Bengaluru", "Mumbai", "Gurugram", "Hyderabad"]
pay = {c: num(U5[c, "Everyone pays"]["Night result"]) for c in CITY + ["All"]}
vol = {c: num(U5[c, "Everyone pays"]["Per store-night"]) for c in CITY}
be = {c: num(U5[c, "Everyone pays"]["Break-even"]) for c in CITY}
night, day = A[6][0], A[6][1]
# Break-even orders per store-night if Zippto bears the full refund
be_ref = {}
for c in CITY:
    n = num(U5[c, "Everyone pays"]["Night orders"]); refund = (pay[c] - num(B1[c]["Zippto bears the full refund"])) / n
    be_ref[c] = int(2300 / (2300 / be[c] - refund)) + 1
actual = num(night["margin_per_order"]) * num(night["orders"])
diff = line(exp_text, "Difference, free")
diff_v, diff_lo, diff_hi = [num(x) for x in re.findall(r"-?[\d,]{4,}", diff)[:3]]
lift_v, lift_lo, lift_hi = [num(x) for x in re.findall(r"-?[\d.]+(?=%)", line(exp_text, "Night order lift").replace("95%", ""))[:3]]
w1, w8 = E4[0], E4[-1]
extra = num(sec(exp, "E5")[0]["rows"][0]["Night orders"]) - num(sec(exp, "E5")[0]["rows"][1]["Night orders"])

# The memo's wording depends on these facts. Stop if the data ever says otherwise.
for ok, why in [(num(night["margin_per_order"]) < 0, "nights lose money"), (diff_hi < 0, "free delivery loses money"),
                (pay["Bengaluru"] > 0, "Bengaluru is positive if everyone pays"), (pay["Gurugram"] < 0 and pay["Hyderabad"] < 0, "Gurugram and Hyderabad lose money"),
                (num(w8["95% interval"].split("% to ")[0]) < 0, "week 8 lift is not significant")]:
    if not ok: raise SystemExit(f"STOP: the memo says '{why}', but the results disagree. Rewrite the memo.")

# ---------- layout helpers ----------
S = lambda name, **k: ParagraphStyle(name, **{**dict(fontName="V", fontSize=9.2, leading=13, textColor=INK), **k})
body, small, cell = S("b", spaceAfter=5), S("s", fontSize=7.6, leading=10.5, textColor=HexColor("#555555"), spaceAfter=5), S("c", fontSize=7.8, leading=10)
head = S("h", fontName="VB", fontSize=7.8, leading=10, textColor=white)
h1 = S("h1", fontName="VB", fontSize=14, leading=18, textColor=NAVY, spaceAfter=5)
h2 = S("h2", fontName="VB", fontSize=10.2, leading=14, textColor=GOLD, spaceBefore=6, spaceAfter=3)
bul = S("bul", leftIndent=11, bulletIndent=1, spaceAfter=3)
W = A4[0] - 36 * mm
P = lambda t, s=body: Paragraph(t, s)
B = lambda t: Paragraph(t, bul, bulletText="•")
def T(hd, rows, widths=None):
    data = [[Paragraph(escape(str(x)), head) for x in hd]] + [[Paragraph(str(x), cell) for x in r] for r in rows]
    widths = [W * w / sum(widths) for w in widths] if widths else [W / len(hd)] * len(hd)
    t = Table(data, colWidths=widths, repeatRows=1)
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), NAVY), ("ROWBACKGROUNDS", (0, 1), (-1, -1), [white, PALE]), ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LINEBELOW", (0, 0), (-1, 0), 1.2, GOLD), ("LINEBELOW", (0, 1), (-1, -1), .3, HexColor("#d5dae4")), ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3)]))
    t.spaceAfter = 6; t.spaceBefore = 2
    return t
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 8, "axes.spines.top": False, "axes.spines.right": False, "axes.edgecolor": "#999", "axes.titlesize": 9.5, "axes.titleweight": "bold", "axes.titlelocation": "left"})
def fig(f, h):
    b = io.BytesIO(); f.savefig(b, format="png", dpi=200); plt.close(f); b.seek(0); return Image(b, width=W, height=h)

# ---------- story ----------
s = []
s += [P("CFO memo: Zippto Night Owl", h1),
  P(f"<b>Decision: end free night delivery now. Keep nights in Bengaluru for now, run a final 8-week trial in Mumbai, and stop nights in Gurugram and Hyderabad.</b> Every night order should pay the ₹25 fee."),
  P(f"Night delivery lost <b>{lakh(-actual)}</b> in its first 8 weeks, or {rs(-num(night['margin_per_order']))} per order. Day orders earned {rs(day['margin_per_order'])} each. The loss is not the same everywhere, and part of it comes from the free-delivery offer."),
  P("Three pieces of evidence", h2),
  P(f"<b>1. Free delivery costs more than it brings in.</b> In a fair random test it raised night orders by {lift_v:.2f}%, but giving it to everyone would have made the 8-week result {lakh(-diff_v)} worse than charging everyone (95% interval {lakh(-diff_hi)} to {lakh(-diff_lo)}). Each extra order cost about {rs(-diff_v/extra, 0)} in margin."),
  P(f"<b>2. The gain has faded.</b> The lift fell from {w1['Lift']} in week 1 to {abs(num(w8['Lift'])) if abs(num(w8['Lift'])) < .05 else num(w8['Lift']):.1f}% in week 8, when it could not be told apart from zero."),
  P("<b>3. Nights work only where stores are busy.</b> A night store costs ₹2,300 a night whether or not orders come. The table shows the 8-week result if every customer had paid the fee."),
  T(["City", "Orders per store-night", "Needed to break even", "8-week result", "95% interval", "Action"],
    [[c, f"{vol[c]:.1f}", f"{be[c]:.1f}", rs(pay[c], 0), U5[c, "Everyone pays"]["95% interval"].replace("-", "−"), a] for c, a in zip(CITY, ["Keep, then review", "8-week trial", "Stop", "Stop"])], [1.2, 1, 1, 1.1, 1.7, 1]),
  Spacer(1, 5),
  P(f"Stopping Gurugram and Hyderabad avoids a loss of about <b>{lakh(-(pay['Gurugram']+pay['Hyderabad']))}</b> every 8 weeks, if their night store cost can really be removed."),
  P("Risks", h2),
  B(f"<b>Refunds:</b> the results above leave refunds out, as the cost sheet does. If Zippto bears the full refund, Bengaluru's {rs(pay['Bengaluru'], 0)} becomes {rs(num(B1['Bengaluru']['Zippto bears the full refund']), 0)}. If it loses only its 22% margin, the figure is {rs(num(B1['Bengaluru']['Zippto loses only its 22% margin']), 0)}. Finance should confirm this first, because at full refund cost no city makes a profit at night." if num(max(B1.values(), key=lambda r: num(r["Zippto bears the full refund"]))["Zippto bears the full refund"]) < 0 else "Finance should confirm which applies."),
  B("<b>Lost day orders:</b> some night customers in the two closed cities may also order less in the day. The test compared delivery fees, not having nights against not having them, so it cannot measure this."),
  B("<b>Fee reaction:</b> customers used to free delivery may cut back when the fee returns."),
  P("Next review", h2),
  P(f"After 8 weeks, continue Mumbai only if it averages at least {int(be['Mumbai'])+1} fee-paying orders per store-night. If Zippto bears full refunds, the bar is higher: about {be_ref['Bengaluru']} orders in Bengaluru and {be_ref['Mumbai']} in Mumbai."), PageBreak()]

con = duckdb.connect(); con.sql("CREATE VIEW o AS SELECT * FROM read_csv('data/orders.csv', header=true, all_varchar=true)")
one = lambda q: con.execute(q).fetchall()[0][0]
raw = one("SELECT count(*) FROM o"); ded = one("SELECT count(*) FROM (SELECT DISTINCT order_id, status FROM o)")
cl = one("SELECT count(*) FROM 'data/clean_orders.parquet'"); dl = int(A[1][0]["delivered_orders"])
exact = raw - one("SELECT count(*) FROM (SELECT DISTINCT * FROM o)")
cityfix = one("SELECT count(*) FROM o WHERE city NOT IN ('Bengaluru','Mumbai','Gurugram','Hyderabad')")
flip = one(r"""SELECT count(*) FROM (SELECT strptime(created_at, '%Y-%m-%dT%H:%M:%SZ') AS t FROM o WHERE created_at LIKE '%Z')
  WHERE (hour(t) < 4) <> (hour(t + INTERVAL 330 MINUTE) < 4)""")
s += [P("1. Data quality", h1), T(["Issue", "Raw rows affected", "Fix"], [
   ["Duplicate rows", f"{raw-ded:,}", f"Kept one row per order ID and status. Only {exact:,} were exact copies; the rest differed in city spelling, or had the same moment saved in both UTC and IST."],
   ["UTC and IST mixed", f"{int(A[11][0]['utc_rows']):,}", f"Times ending in Z (all from legacy_pos) moved forward 5 h 30 min. This changed the day or night label of {flip:,} rows."],
   ["City spellings", f"{cityfix:,}", "Mapped to 4 city names. Every row then matched its store's city."],
   ["Test orders", format(one("SELECT count(*) FROM o WHERE lower(is_test) = 'true'"), ","), "Removed (is_test is true; IDs start with T)."],
   ["Refunds as negative rows", format(one("SELECT count(*) FROM o WHERE status = 'REFUNDED'"), ","), "Kept separate and linked to the original order by removing -R from the ID."]], [1.2, .9, 3.4]),
  Spacer(1, 6), T(["Stage", "Rows left", "Removed"], [["Raw", f"{raw:,}", ""], ["After duplicates", f"{ded:,}", f"{raw-ded:,}"], ["After test orders", f"{cl:,}", f"{ded-cl:,}"], ["Delivered orders only", f"{dl:,}", f"{cl-dl:,} cancelled and refund rows"]], [1.5, 1, 2]),
  P("<b>Choice made:</b> a refund counts under the time its original order was placed. Blank delivery times belong only to cancelled and refund rows, so they needed no fix."), Spacer(1, 6)]

two = lambda q, k, f=lambda x: x: "Night " + f(A[q][0][k]) + "; day " + f(A[q][1][k])
pct = lambda x: f"{num(x):.2f}%"
ex = {r["experiment_group"]: r for r in A[12]}
s += [P("2. The 12 business questions", h1), T(["Q", "Question", "Answer"], [
  ["1", "Delivered orders after cleaning", f"<b>{dl:,}</b>"],
  ["2", "Net GMV by city since launch, ranked", "<br/>".join(f"{r['city_rank']}. {r['city']} {rs(num(r['net_gmv']))}" for r in A[2])],
  ["3", "Night share of orders since launch", f"<b>{pct(A[3][0]['night_share_pct'])}</b>"], ["4", "Average order value (GMV)", two(4, "aov", rs)], ["5", "On-time %", two(5, "on_time_pct", pct)],
  ["6", "Contribution margin per order", two(6, "margin_per_order", rs)], ["7", "City with the most negative night margin", f"<b>{A[7][0]['city']}</b>, {rs(A[7][0]['margin_per_order'])}"],
  ["8", "Night repeat rate", f"<b>{pct(A[8][0]['repeat_rate_pct'])}</b>"], ["9", "Refund rate (% of GMV)", two(9, "refund_rate_pct", pct)], ["10", "Duplicate order rows removed", f"<b>{int(A[10][0]['duplicate_rows']):,}</b>"],
  ["11", "Raw rows stamped in UTC", f"<b>{int(A[11][0]['utc_rows']):,}</b>"],
  ["12", "Night orders per assigned user", f"Free delivery {num(ex['free_delivery']['per_user']):.4f}; control {num(ex['control']['per_user']):.4f}; lift <b>{pct(ex['free_delivery']['lift_vs_control_pct'])}</b>"]], [.3, 2.2, 3]),
  P("The query for each answer is in the appendix and in sql/12_questions.sql.", small), PageBreak()]

U1 = sec(eco, "U1"); parts = [("margin_on_goods", "22% margin on goods"), ("discount", "Discounts"), ("delivery_fee", "Delivery fee"), ("rider", "Rider"), ("packaging", "Packaging"), ("store", "Night store cost"), ("final_margin", "<b>Margin per order</b>")]
s += [P("3. Unit economics", h1), P("Net revenue is 22% of (GMV − discount) plus the delivery fee. The ₹2,300 night store cost is spread over that store-night's orders."),
  T(["₹ per order", "Night", "Day"], [[l] + [rs(num(r[k]) + 0.0) for r in U1[0]["rows"]] for k, l in parts], [2, 1, 1]), Spacer(1, 6)]
f, ax = plt.subplots(1, 2, figsize=(7.1, 2.5), constrained_layout=True)
rows = U1[1]["rows"]; v = [num(r["final_margin"]) for r in rows]
ax[0].bar([r["hour_band"].replace(" Night", "\nNight") for r in rows], v, color=["#257de0"] + ["#f47230"] * 5, width=.6); ax[0].axhline(0, color="#777", lw=.8); ax[0].set_title("Margin per order by hour band (₹)")
for i, x in enumerate(v): ax[0].text(i, x + (2 if x > 0 else -2), f"{x:.0f}", ha="center", va="bottom" if x > 0 else "top")
ax[0].set_ylim(min(v) - 18, max(v) + 14); ax[0].tick_params(labelsize=7)
ax[1].bar(CITY, [vol[c] for c in CITY], color="#257de0", width=.55, label="Orders if everyone pays")
for i, c in enumerate(CITY):
    ax[1].plot([i - .38, i + .38], [be[c]] * 2, color="#b8892b", lw=2.4, label="Break-even" if i == 0 else None); ax[1].text(i, 1.2, f"{vol[c]:.1f}", ha="center", color="white", fontweight="bold")
ax[1].set_title("Orders per store-night against break-even"); ax[1].set_ylim(0, max(max(vol.values()), max(be.values())) * 1.35); ax[1].legend(frameon=False, fontsize=7, loc="upper right", ncol=2)
s += [fig(f, W * 2.5 / 7.1)]
U2 = sec(eco, "U2")[0]
s += [P("Margin per order by city and hour band (₹)", h2), T(["Hour band"] + CITY, [[r["hour_band"]] + [rs(num(r[c])) for c in CITY] for r in U2["rows"]]),
  P(f"<b>Conclusion:</b> night orders are not margin-positive. Each earns {rs(num(night['net_revenue'])-num(night['rider'])-num(night['packaging']))} before store cost, but the store cost is {rs(night['store_cost'])} per order."), PageBreak()]

E1 = sec(exp, "E1")[0]
s += [P("4. Experiment: free night delivery", h1), P("Every assigned customer is counted, including those who never ordered. Intervals are 95%."),
  P("Was the split fair?", h2), T(E1["head"], [list(r.values()) for r in E1["rows"]], [2, 1, 1, 1]),
  P("No sign of a problem: groups were similar in size, city mix and past orders. Free delivery was applied to all of the free group's night orders and none of the control group's." if min(num(r["p-value"]) for r in E1["rows"]) > .05 and [num(r["Zero-fee %"]) for r in sec(exp, "E2")[0]["rows"] if r["Period"] == "Night"] == [0, 100] else "<b>Check the split and the offer before trusting this result.</b>"),
  P("Effect since launch", h2), T(["Metric", "Free", "Control", "Difference", "95% interval", "p-value"], [[k] + [escape(x) for x in list(r.values())[1:]] for k, r in E3.items()], [2.6, .8, .8, .9, 1.5, .8]),
  P("*Compares only people who ordered, so it is less reliable than the per-assigned-user rows.", small)]
f, ax = plt.subplots(figsize=(7.1, 2.1), constrained_layout=True)
l = [num(r["Lift"]) for r in E4]; ci = [[num(x) for x in r["95% interval"].split(" to ")] for r in E4]
ax.errorbar(range(1, 9), l, yerr=[[a - b[0] for a, b in zip(l, ci)], [b[1] - a for a, b in zip(l, ci)]], fmt="o-", color="#257de0", lw=1.8, ms=5, elinewidth=1.2, capsize=3)
ax.axhline(0, color="#777", lw=.8); ax.set_title("Lift in night orders by week since launch (%, with 95% intervals)"); ax.set_xticks(range(1, 9)); ax.set_xlabel("Week since launch"); ax.set_xlim(.6, 8.6)
for i, a in enumerate(l): ax.annotate(f"{a:+.0f}%".replace("-0%", "0%").replace("+0%", "0%"), (i + 1, a), xytext=(7, 4), textcoords="offset points", fontsize=7.5)
s += [fig(f, W * 2.1 / 7.1), P(escape(line(exp_text, "Weeks 1-4")) + ". " + escape(line(exp_text, "Change in lift")) + ". The effect fades, which fits a novelty effect."),
  P("Could this result be wrong?", h2),
  B("<b>Time:</b> eight weeks may not show the settled effect, and the 8-week average overstates what free delivery does now."),
  B("<b>Scope:</b> the test compares fees. It cannot show how many night orders would otherwise have come in the day."),
  B("<b>Many comparisons:</b> several metrics were tested, so results with p-values near 0.05 need care. The main findings are far below that."),
  B("<b>City results:</b> the groups are smaller there, and the files don't say whether customers were randomised within each city."), PageBreak()]

B2, B3 = sec(bon, "B2")[0], sec(bon, "B3")[0]
s += [P("5. Bonus analysis", h1), P("Do night users order more during the day too?", h2), T(B2["head"], [list(r.values()) for r in B2["rows"]], [1.2, .8, 1.5, 1.5, .8]),
  P(escape(line(bon_text, "Day orders of night users")) + " " + escape(line(bon_text, "This is a comparison"))),
  P(f"In the experiment, free night delivery changed day orders by {E3['Day orders per assigned user']['Difference']} per user (95% interval {E3['Day orders per assigned user']['95% interval']})."),
  P("Night demand forecast, next 4 weeks", h2), T(B3["head"], [list(r.values()) for r in B3["rows"]], [1.5, 1.2, 1.4, 1.2]),
  P(escape(line(bon_text, "Back-test")) + ". " + escape(line(bon_text, "The fee column"))), P("The dashboard also has an Ask the data tab, which answers typed questions by matching keywords. It is not an AI model.")]
s += [P("6. AI judgment", h1)] + [P(re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", escape(p.strip()))) for p in Path("report/ai_note.md").read_text().split("\n\n") if p.strip() and not p.startswith("#")]
url = Path("report/dashboard_url.txt"); link = url.read_text().strip() if url.exists() else ""
s += [P("Links", h2), P("Code: https://github.com/Nishant59-create/zippto-night-owl" + (f"<br/>Dashboard: {escape(link)}" if link else ""))]
s += [PageBreak(), P("Appendix: queries for the 12 answers", h1), P("The views used below (raw, clean, delivered, refunds, margin) are defined in notebooks/03_answers.py.", small)]
import textwrap
for q, title, sql in re.findall(r"-- (Q\d+): (.*?)\n(.*?;)", Path("sql/12_questions.sql").read_text(), flags=re.S):
    code = "\n".join("\n".join(textwrap.wrap(x, 104, subsequent_indent="      ", drop_whitespace=False, replace_whitespace=False)) if len(x) > 104 else x for x in sql.splitlines())
    s += [KeepTogether([P(f"{q}. {escape(title)}", h2), Preformatted(code, S("code", fontName="M", fontSize=6.6, leading=8.6, backColor=PALE, borderPadding=4, spaceAfter=6))])]

def page(c, d):
    c.saveState(); c.setFillColor(NAVY); c.rect(0, A4[1] - 11 * mm, A4[0], 11 * mm, stroke=0, fill=1); c.setFillColor(GOLD); c.rect(0, A4[1] - 12 * mm, A4[0], 1 * mm, stroke=0, fill=1)
    c.setFont("VB", 8.5); c.setFillColor(white); c.drawString(18 * mm, A4[1] - 7.2 * mm, "Zippto Night Owl"); c.setFont("V", 7.5); c.drawRightString(A4[0] - 18 * mm, A4[1] - 7.2 * mm, "India AI Open, Data Analyst (Gen AI)")
    c.setFillColor(HexColor("#666666")); c.drawRightString(A4[0] - 18 * mm, 8 * mm, f"Page {d.page}"); c.restoreState()
SimpleDocTemplate("report/Zippto_Night_Owl_Report.pdf", pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm, topMargin=18 * mm, bottomMargin=14 * mm,
    title="Zippto Night Owl: report and CFO memo", author="Nishant59-create").build(s, onFirstPage=page, onLaterPages=page)
print("Saved report/Zippto_Night_Owl_Report.pdf")
