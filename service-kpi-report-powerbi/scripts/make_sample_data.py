"""Generate the fictional sample data in sample-data/.

Everything here is made up: customers, sites, people, contract numbers and amounts.
One contract (C-118) is deliberately given a stale rate line, an old piece of equipment whose
rate was never zeroed, to reproduce the data problem described in docs/lessons-learned.md.
"""
import csv, random, datetime as dt
from pathlib import Path

random.seed(7)
ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "sample-data"
OUT.mkdir(exist_ok=True)
TODAY = dt.date(2026, 12, 15)            # fixed so the sample output is reproducible

def add_months(d, n):
    y, m = divmod(d.month - 1 + n, 12)
    return dt.date(d.year + y, m + 1, min(d.day, 28))

def write(name, rows):
    with open(OUT / name, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader(); w.writerows(rows)

# ---- contracts --------------------------------------------------------------
SITES = [("Northfield Hospital", "Northfield Health Trust"), ("Riverside Clinic", "Riverside Care Ltd"),
         ("Harbour Medical Centre", "Harbour Health"), ("Elmwood Research Labs", "Elmwood University"),
         ("Kingsmead Hospital", "Kingsmead Health Trust"), ("Ashby Day Surgery", "Ashby Surgical Ltd"),
         ("Westgate Laboratories", "Westgate Pharma"), ("Moorland Community Hospital", "Moorland Health"),
         ("Fairview Dental Hospital", "Fairview Dental"), ("Oakley Science Park", "Oakley Estates"),
         ("St Brennan's Hospital", "St Brennan's Trust"), ("Lakeside Clinic", "Lakeside Care Ltd"),
         ("Brookfield Hospice", "Brookfield Hospice"), ("Granton Veterinary Centre", "Granton Vets")]
CYCLES = ["Quarterly", "Quarterly", "Annually", "Monthly", "Six Monthly"]
contracts, rates = [], []
for i, (site, cust) in enumerate(SITES):
    num = 101 + i * 3 if i != 5 else 118
    start = dt.date(random.choice([2023, 2024, 2025]), random.choice([1, 4, 7, 10]), 1)
    years = random.choice([1, 2, 3, 5])
    end = add_months(start, years * 12) - dt.timedelta(1)
    status = "Active" if end >= TODAY else "Completed"
    cycle = CYCLES[i % len(CYCLES)]
    contracts.append(dict(ContractNumber=num, Customer=cust, Site=site, Status=status,
                          StartDate=start, EndDate=end,
                          RenewalDate=add_months(end, -3) if years > 1 else end, InvCycle=cycle))
    per_invoice = {"Monthly": 1, "Quarterly": 3, "Six Monthly": 6, "Annually": 12}[cycle]
    for e in range(random.choice([1, 2, 3])):
        equip = 5000 + i * 10 + e
        annual = random.choice([1200, 2400, 3600, 4800, 6500, 9000])
        rate = round(annual * per_invoice / 12, 2)
        rates.append(dict(ContractID=num, EquipID=equip, StartDate=start, Rate=rate))
        if random.random() < 0.35:                                   # a price rise part-way through
            rates.append(dict(ContractID=num, EquipID=equip, StartDate=add_months(start, 12), Rate=round(rate * 1.04, 2)))

# C-118: equipment replaced in 2025; the new item got a rate, the old one was never zeroed.
c118 = next(c for c in contracts if c["ContractNumber"] == 118)
c118.update(StartDate=dt.date(2024, 1, 1), EndDate=dt.date(2028, 12, 31), RenewalDate=dt.date(2028, 9, 30),
            Status="Active", InvCycle="Annually")
rates = [r for r in rates if r["ContractID"] != 118]
rates += [dict(ContractID=118, EquipID=5901, StartDate=dt.date(2024, 1, 1), Rate=7450.00),   # old item: stale
          dict(ContractID=118, EquipID=5902, StartDate=dt.date(2025, 7, 1), Rate=1280.00)]   # replacement
STALE = {(118, 5901)}

# ---- invoices actually raised (what the rates SHOULD have produced) -----------
def schedule(c):
    n = {"Monthly": 1, "Quarterly": 3, "Six Monthly": 6, "Annually": 12}[c["InvCycle"]]
    d, i = c["StartDate"], 0
    while add_months(c["StartDate"], i * n) <= c["EndDate"]:
        yield add_months(c["StartDate"], i * n); i += 1

invoices, inv_no = [], 70001
for c in contracts:
    for d in schedule(c):
        if d > TODAY: break
        live = {}
        for r in rates:
            if r["ContractID"] == c["ContractNumber"] and r["StartDate"] <= d and (r["ContractID"], r["EquipID"]) not in STALE:
                live[r["EquipID"]] = r["Rate"]                      # latest line per equipment wins
        if c["ContractNumber"] == 118 and d >= dt.date(2025, 7, 1):
            live = {5902: 1280.00}
        elif c["ContractNumber"] == 118:
            live = {5901: 7450.00}
        amt = sum(live.values())
        if amt:
            invoices.append(dict(InvoiceNo=inv_no, ContractID=c["ContractNumber"],
                                 TaxPoint=d + dt.timedelta(random.randint(0, 20)), Invoiced=round(amt, 2)))
            inv_no += 1

# ---- jobs: quotes/orders for the hit-rate page, and contract works for Works Status ----
ESTIMATORS = ["A. Patel", "J. Okafor", "R. Byrne", "S. Novak"]
WIN = {"A. Patel": 0.55, "J. Okafor": 0.42, "R. Byrne": 0.63, "S. Novak": 0.35}
jobs, job_id = [], 40001
for _ in range(260):
    est = random.choice(ESTIMATORS)
    logged = TODAY - dt.timedelta(random.randint(5, 360))
    quoted = logged + dt.timedelta(random.randint(1, 14))
    won = random.random() < WIN[est] and quoted < TODAY - dt.timedelta(7)
    jobs.append(dict(JobID=job_id, JobGroup="Quotation", Estimator=est, Customer=random.choice(SITES)[1],
                     LoggedDate=logged, QuoteDate=quoted if quoted <= TODAY else "",
                     OrderNo=f"PO{random.randint(10000, 99999)}" if won else "",
                     ValueQuoted=random.choice([450, 900, 1500, 2800, 4200, 7500, 12000, 18500]),
                     Due="", VisitDate="", LastVisitDate="", Completed=""))
    job_id += 1
for _ in range(140):
    c = random.choice([c for c in contracts if c["Status"] == "Active"])
    due = add_months(TODAY.replace(day=1), random.randint(-5, 3)) + dt.timedelta(random.randint(0, 25))
    booked = random.random() < (0.35 if due < TODAY.replace(day=1) else 0.6)
    visit = due + dt.timedelta(random.randint(-10, 40)) if booked else ""
    jobs.append(dict(JobID=job_id, JobGroup="Contract Works", Estimator="", Customer=c["Customer"],
                     LoggedDate=add_months(due, -2), QuoteDate="", OrderNo="", ValueQuoted="",
                     Due=due if random.random() > 0.05 else "", VisitDate=visit,
                     LastVisitDate=due - dt.timedelta(random.randint(20, 120)) if random.random() < 0.8 else "",
                     Completed=""))
    job_id += 1

write("contracts.csv", contracts)
write("contract_rates.csv", rates)
write("contract_invoices.csv", invoices)
write("jobs.csv", jobs)
print(f"{len(contracts)} contracts, {len(rates)} rate lines, {len(invoices)} invoices, {len(jobs)} jobs")
