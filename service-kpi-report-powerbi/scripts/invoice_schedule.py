"""A Python port of power-query/contract_invoice_schedule.pq, used to test the logic on the sample
data and to run the same check as dax/queries/contract_value_check.dax.

    python scripts/invoice_schedule.py

Rules (same as the M query):
  * one scheduled invoice at the contract start date, then every 1/3/6/12 months up to the end date
  * a rate line applies from its start date until the day before the next line for the SAME equipment
  * the expected amount on a date is the sum of every rate line live on that date
"""
import csv, datetime as dt
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TODAY = dt.date(2026, 12, 15)
STEP = {"Monthly": 1, "Quarterly": 3, "Semi Annually": 6, "Six Monthly": 6, "Half Yearly": 6, "Annually": 12, "Annual": 12}

def d(s): return dt.date.fromisoformat(s) if s else None

def add_months(x, n):
    y, m = divmod(x.month - 1 + n, 12)
    return dt.date(x.year + y, m + 1, min(x.day, 28))

def load(name): return list(csv.DictReader(open(ROOT / "sample-data" / name)))

def rate_windows(rates):
    """(contract) -> list of (start, counted_until or None, rate)"""
    by_equip = defaultdict(list)
    for r in rates:
        by_equip[(int(r["ContractID"]), r["EquipID"])].append((d(r["StartDate"]), float(r["Rate"])))
    out = defaultdict(list)
    for (contract, _), lines in by_equip.items():
        lines.sort()
        for i, (start, rate) in enumerate(lines):
            until = lines[i + 1][0] - dt.timedelta(1) if i + 1 < len(lines) else None
            out[contract].append((start, until, rate))
    return out

def invoice_schedule(contracts, rates):
    windows = rate_windows(rates)
    rows = []
    for c in contracts:
        n, s, e = STEP.get(c["InvCycle"]), d(c["StartDate"]), d(c["EndDate"])
        if not (n and s and e and e >= s): continue
        i = 0
        while (inv := add_months(s, i * n)) <= e:
            amount = sum(rate for start, until, rate in windows[int(c["ContractNumber"])]
                         if start <= inv and (until is None or until >= inv))
            if amount > 0: rows.append((int(c["ContractNumber"]), inv, round(amount, 2)))
            i += 1
    return rows

def value_check(contracts, schedule, invoices):
    """Active contracts whose next-12-months expected value is >1.5x or <0.67x the last 12 months invoiced."""
    ahead = add_months(TODAY, 12); back = add_months(TODAY, -12)
    exp, inv = defaultdict(float), defaultdict(float)
    for c, day, amt in schedule:
        if TODAY <= day < ahead: exp[c] += amt
    for r in invoices:
        if back <= d(r["TaxPoint"]) < TODAY: inv[int(r["ContractID"])] += float(r["Invoiced"])
    flagged = []
    for c in contracts:
        k = int(c["ContractNumber"])
        if c["Status"] == "Active" and inv[k] > 0:
            ratio = exp[k] / inv[k]
            if ratio > 1.5 or ratio < 0.67: flagged.append((k, c["Site"], exp[k], inv[k], round(ratio, 2)))
    return sorted(flagged, key=lambda x: -x[4])

if __name__ == "__main__":
    contracts, rates, invoices = load("contracts.csv"), load("contract_rates.csv"), load("contract_invoices.csv")
    sched = invoice_schedule(contracts, rates)
    print(f"{len(sched)} scheduled invoices across {len({s[0] for s in sched})} contracts")
    flagged = value_check(contracts, sched, invoices)
    print("\nContracts to check (expected vs invoiced):")
    for k, site, e, i, r in flagged:
        print(f"  {k:>4}  {site:<28} expected £{e:>10,.2f}  invoiced £{i:>10,.2f}  ratio {r}")
    # the planted stale rate line must be caught
    assert any(k == 118 for k, *_ in flagged), "stale rate on contract 118 was not flagged"
    print("\nOK: the stale rate line on contract 118 is flagged.")
