"""Draw the screenshots in screenshots/ from the fictional sample data (pip install matplotlib).
They mirror pages of the real report; the numbers are all made up."""
import csv, datetime as dt
from collections import defaultdict, Counter
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from invoice_schedule import load, invoice_schedule, value_check, TODAY, add_months

ROOT = Path(__file__).resolve().parent.parent
SHOTS = ROOT / "screenshots"; SHOTS.mkdir(exist_ok=True)
plt.rcParams.update({"font.family": "DejaVu Sans", "axes.spines.top": False, "axes.spines.right": False,
                     "axes.titleweight": "bold", "axes.titlesize": 12})
NAVY, BLUE, LIGHT, GREY, RED, AMBER, GREEN = "#1F4E78", "#2E75B6", "#BDD7EE", "#BFBFBF", "#E06666", "#FFD966", "#70AD47"
d = lambda s: dt.date.fromisoformat(s) if s else None
jobs = load("jobs.csv")

def banner(fig, text):
    fig.patches.append(matplotlib.patches.Rectangle((0, 0.93), 1, 0.07, transform=fig.transFigure, color=NAVY, zorder=-1))
    fig.text(0.015, 0.965, text, color="white", fontsize=14, weight="bold", va="center")

# ---- 1. Estimator hit rate ---------------------------------------------------
quotes = [j for j in jobs if j["JobGroup"] == "Quotation" and (j["QuoteDate"] or j["OrderNo"])]
fig, (a, b) = plt.subplots(1, 2, figsize=(13, 5.2), dpi=110, gridspec_kw={"width_ratios": [1, 1.6]})
banner(fig, "Estimator · Hit Rate (sample data)")
est = sorted({j["Estimator"] for j in quotes})
rate = [sum(1 for j in quotes if j["Estimator"] == e and j["OrderNo"]) / sum(1 for j in quotes if j["Estimator"] == e) for e in est]
bars = a.bar(est, rate, color=BLUE)
for r, bar in zip(rate, bars):
    a.text(bar.get_x() + bar.get_width() / 2, r + 0.015, f"{r:.0%}", ha="center", fontsize=10)
a.set_ylim(0, 1); a.yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0))
a.set_title("Hit rate by estimator (orders ÷ enquiries quoted)", loc="left")

months = [add_months(TODAY.replace(day=1), -i) for i in range(11, -1, -1)]
won, lost = [], []
for m in months:
    inm = [j for j in quotes if d(j["LoggedDate"]).replace(day=1) == m]
    w = sum(float(j["ValueQuoted"]) for j in inm if j["OrderNo"]); t = sum(float(j["ValueQuoted"]) for j in inm)
    won.append(w / t if t else 0); lost.append(1 - w / t if t else 0)
lab = [m.strftime("%b %y") for m in months]
b.bar(lab, won, color=GREEN, label="Order value won")
b.bar(lab, lost, bottom=won, color=GREY, label="Quoted, not won")
for i, w in enumerate(won):
    b.text(i, w / 2, f"{w:.0%}", ha="center", va="center", fontsize=8, color="white", weight="bold")
b.yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0)); b.set_ylim(0, 1)
b.set_title("Percentage earned per month (each month adds up to 100%)", loc="left")
b.legend(loc="upper center", bbox_to_anchor=(0.5, -0.1), ncol=2, frameon=False); b.tick_params(axis="x", labelsize=8)
fig.tight_layout(rect=(0, 0, 1, 0.92)); fig.savefig(SHOTS / "estimator-hit-rate.png"); plt.close(fig)

# ---- 2. Contract value: expected vs invoiced, plus the data check ------------
contracts, rates, invoices = load("contracts.csv"), load("contract_rates.csv"), load("contract_invoices.csv")
sched = invoice_schedule(contracts, rates)
year = TODAY.year
exp_m, inv_m = defaultdict(float), defaultdict(float)
for c, day, amt in sched:
    if day.year == year: exp_m[day.month] += amt
for r in invoices:
    t = d(r["TaxPoint"])
    if t.year == year: inv_m[t.month] += float(r["Invoiced"])
fig, (a, b) = plt.subplots(1, 2, figsize=(13, 5.2), dpi=110, gridspec_kw={"width_ratios": [1.5, 1]})
banner(fig, "Contracts · Value This Year (sample data)")
x = range(1, 13); w = 0.38
a.bar([i - w / 2 for i in x], [exp_m[i] for i in x], w, color=LIGHT, label="Expected (from contract rates)")
a.bar([i + w / 2 for i in x], [inv_m[i] for i in x], w, color=NAVY, label="Invoiced")
a.set_xticks(list(x), [dt.date(year, i, 1).strftime("%b") for i in x])
a.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"£{v/1000:.0f}k"))
a.set_title(f"{year}: expected vs invoiced by month (the January gap is contract 118)", loc="left"); a.legend(frameon=False)
b.axis("off"); b.set_title("Data check: expected far from invoiced", loc="left")
rows = [[str(k), s, f"£{e:,.0f}", f"£{i:,.0f}", f"{r}×"] for k, s, e, i, r in value_check(contracts, sched, invoices)]
tbl = b.table(cellText=rows or [["–", "none", "", "", ""]], colLabels=["Contract", "Site", "Next 12m", "Last 12m", "Ratio"],
              loc="upper center", colWidths=[0.14, 0.38, 0.17, 0.17, 0.12])
tbl.auto_set_font_size(False); tbl.set_fontsize(9); tbl.scale(1, 1.6)
for (r_, c_), cell in tbl.get_celld().items():
    if r_ == 0: cell.set_facecolor(NAVY); cell.get_text().set_color("white"); cell.get_text().set_weight("bold")
    elif c_ == 4: cell.set_facecolor("#F8D7D7")
b.text(0.0, 0.74, "Cause: old equipment replaced, but its rate line\nwas never zeroed, so both rates count.",
       fontsize=9, style="italic", transform=b.transAxes)
fig.tight_layout(rect=(0, 0, 1, 0.92)); fig.savefig(SHOTS / "contract-value.png"); plt.close(fig)

# ---- 3. Contract works: booked / not booked by works status ------------------
ORDER = ["Backlog", "Overdue", "Due", "Upcoming", "No due date"]
def status(due):
    if not due: return "No due date"
    md = (due.year - TODAY.year) * 12 + due.month - TODAY.month
    return "Backlog" if md <= -2 else "Overdue" if md == -1 else "Due" if md == 0 else "Upcoming"
works = [j for j in jobs if j["JobGroup"] == "Contract Works"]
booked = Counter(status(d(j["Due"])) for j in works if j["VisitDate"])
notb = Counter(status(d(j["Due"])) for j in works if not j["VisitDate"])
fig, a = plt.subplots(figsize=(9, 4.6), dpi=110)
banner(fig, "Contracts · Works Status (sample data)")
a.barh(ORDER[::-1], [booked[s] for s in ORDER[::-1]], color=GREEN, label="Booked")
a.barh(ORDER[::-1], [notb[s] for s in ORDER[::-1]], left=[booked[s] for s in ORDER[::-1]], color=RED, label="Not booked")
for i, s in enumerate(ORDER[::-1]):
    a.text(booked[s] + notb[s] + 0.5, i, str(booked[s] + notb[s]), va="center", fontsize=9)
a.set_title("Open contract jobs by due month, booked vs not booked", loc="left"); a.legend(frameon=False, loc="lower right")
fig.tight_layout(rect=(0, 0, 1, 0.9)); fig.savefig(SHOTS / "works-status.png"); plt.close(fig)
print("screenshots written to", SHOTS)
