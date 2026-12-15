# Service KPI Report in Power BI

A live Power BI report for the service department of a UK engineering contractor. It covers maintenance
contracts, contract works, estimating, report turnaround and engineer bookings, and it reads straight from
the company's on-premises ERP (SQL Server).

I built and look after it for the service manager, who sends change requests by e-mail.
This repo has the logic behind it: the Power Query, the DAX, how changes were applied and what went wrong along the way.

![Estimator hit rate page (sample data)](screenshots/estimator-hit-rate.png)

> All names, sites, contract numbers and amounts in this repo are fictional. Company-specific details,
> server names and credentials have been removed. The `.pbix` itself is not included.

## Highlights

- **Contract value forecast from raw rate lines.** The ERP doesn't store "what this contract should invoice".
  I rebuild it in Power Query from each contract's invoicing cycle and its rate lines per piece of equipment.
  Price changes are handled, so the report can show annual value, lifetime value and what's still to
  invoice this year against invoices actually raised. ([M](power-query/contract_invoice_schedule.pq))
- **A data-quality check that found real errors.** A contract showing 6x its true value led to a check that
  compares expected with invoiced across every contract. It found several more with stale rate lines in the ERP.
  ([lessons learned](docs/lessons-learned.md#1-a-contract-worth-6x-too-much), [query](dax/queries/contract_value_check.dax))
- **Projected maintenance schedule.** The ERP only holds visits a few months ahead, so the schedule grid would
  look empty further out. Each contract's visits are projected to its end date at the interval they normally repeat at.
  ([M](power-query/maintenance_schedule_projection.pq))
- **Rules from the business, written into DAX.** These include the manager's own definition of "time to
  generate", month-based works status, and a `Next Action` column that turns free-text notes into
  who-does-what-next. ([DAX](dax/works_and_awaiting_complete.dax))
- **Changes delivered as scripts.** Each batch of requests went in as one TMDL script, so it could be
  reviewed, repeated and rolled back. ([tmdl/](tmdl/))

![Contract value: expected vs invoiced, with the data check (sample data)](screenshots/contract-value.png)

## Pages

| Section | Pages |
|---|---|
| Contracts | Overview, value this year, renewals and expiries, works status (booked / not booked), maintenance schedule grid |
| Estimator | Hit rate by estimator, order value, percentage earned per month, quotes waiting for an order |
| Awaiting complete | Remedials and contract works waiting to be completed, with time to generate, last update and next action |
| Completion jobs | Report flow, from sent for review to sent to the customer |
| Labour and purchasing | Future jobs booked per engineer, purchase orders and where the parts are |

## What's in this repo

| Folder | Contents |
|---|---|
| [`power-query/`](power-query/) | The contract invoice schedule, the projected maintenance schedule, a tolerant SharePoint list loader and a date-cleaning function |
| [`dax/`](dax/) | Measures and calculated columns by page, plus a data-quality query for DAX query view |
| [`tmdl/`](tmdl/) | An example change-request script and why changes were applied this way |
| [`docs/change-requests.md`](docs/change-requests.md) | Each request from the manager, what I built and where to find it |
| [`docs/lessons-learned.md`](docs/lessons-learned.md) | Real problems and how I fixed them |
| [`docs/data-model.md`](docs/data-model.md) | Tables, relationships and modelling conventions |
| [`sample-data/`](sample-data/) | Fictional contracts, rate lines, invoices and jobs |
| [`scripts/`](scripts/) | Python that generates the sample data, ports the invoice schedule logic to test it, and draws the screenshots |

To regenerate everything (`pip install matplotlib`):

```
python scripts/make_sample_data.py
python scripts/invoice_schedule.py      # runs the contract value check; fails if the planted error isn't caught
python scripts/make_screenshots.py
```

## Design decisions

- **Measures only where a visual uses them.** Cards and simple totals use implicit aggregations of well-named
  columns, which keeps the model easy to read for the next person.
- **Every field explains itself.** New columns and measures have descriptions, so hovering over one in Power BI
  shows how it's worked out.
- **Fix the source, don't patch the report.** When the numbers were wrong because the ERP was wrong, the fix went
  into the ERP. The report gained a check to catch it next time, not a workaround that hides it.
- **Refreshes shouldn't fail because of one source.** Sources owned by other people (SharePoint lists) come back
  as empty tables if they can't be reached, so the rest of the report still refreshes.

![Works status (sample data)](screenshots/works-status.png)

## What I'd do next

- Replace auto date/time with one shared calendar table (see [lesson 3](docs/lessons-learned.md#3-replacing-a-date-column-in-a-tmdl-script)).
- Have the ERP log the date a job changes status, so "time in each stage" can be measured rather than inferred.
- Schedule the data-quality check and e-mail the results, rather than running it by hand.

## Tools

Power BI (Power Query M, DAX, TMDL, DAX query view) · SQL Server · SharePoint Lists · Power Automate · Python (sample data and tests)
