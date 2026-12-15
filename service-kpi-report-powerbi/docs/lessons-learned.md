# Lessons learned

These are real problems from running this report for a demanding stakeholder: how each one showed up,
what caused it and what I changed. All the figures here come from the fictional sample data.

## 1. A contract worth 6x too much
**Symptom:** the manager flagged a contract showing £8,730 a year when it invoices about £1,280.
**Cause:** the report was right about the data, but the data was wrong. On that contract a piece of
equipment had been replaced. The new item had been given its rate, but the old item's rate line was
never set to zero, so both rates still counted.
**How I found it:** I listed every rate line on the contract with its start date. Two pieces of
equipment were both live, and the old line was 18 months older than the new one.
**Fix:** the rate was corrected in the ERP. The report shouldn't quietly patch over source data.
I also wrote a check ([`contract_value_check.dax`](../dax/queries/contract_value_check.dax)) that
compares each active contract's expected value for the next 12 months with what it invoiced over the
last 12, and lists any with a ratio above 1.5 or below 0.67. On the real data it found several more
contracts with the same pattern. [`scripts/invoice_schedule.py`](../scripts/invoice_schedule.py) runs
the same check on the sample data and fails if the planted case isn't caught.

## 2. Percentages that added up to more than 100%
**Symptom:** on the "percentage earned per month" chart, some months went past 100%.
**Cause:** the chart was adding up percentages. A percentage measure added across categories
(estimators, job types) isn't a percentage of anything.
**Fix:** show **order value** on a 100% stacked column. Power BI then works out each month's share
from the money itself, so every month adds up to exactly 100%.

## 3. Replacing a date column in a TMDL script
**Symptom:** a script that replaced two existing date columns failed with
*"Table 'LocalDateTable_…' with ShowAsVariationsOnly property set to '1' must be a target of a variation"*.
**Cause:** with auto date/time turned on, every date column has a hidden calendar table attached.
Replacing the column breaks the link to that hidden table.
**Fix:** create the new columns under **new names** (`Date Sent For Review`, not `Sent For Review`) and
point the visuals at them. Turning off auto date/time and using one shared calendar table would avoid
it entirely, and is next on the list.

## 4. One bad date made the file huge
**Symptom:** the .pbix grew far larger than its data justified.
**Cause:** a few ERP records had typo dates such as the year 9026. Auto date/time builds a hidden
calendar from the earliest to the latest date, so those few rows created calendars millions of rows long.
**Fix:** a small reusable function, [`clean_impossible_dates.pq`](../power-query/clean_impossible_dates.pq),
that blanks any date outside 2000–2100 in every date column of a query.

## 5. There are no page folders
**Request:** "group the pages in a folder."
**What I learned:** Power BI Desktop can't put pages into folders. I tried three ways to get close:
a navigation bar, bookmark-based menus, and page names prefixed by section. The manager found the
bookmarks hard to use and in the end preferred the earlier version with none of them.
**Lesson:** when a request uses a word the tool doesn't support, ask what problem it is meant to solve
before building anything. A 2-minute question would have saved two versions.

## 6. Apply model changes before opening the pages
**Symptom:** after a model change, some visuals showed a "Fix this" button. Clicking it removed the
missing fields from the visuals instead of fixing them.
**Fix:** apply the model script **first**, then open the pages, so the fields the visuals expect already
exist. Always keep the previous version, so a broken visual can be restored from it.

## 7. Lists that other people edit
The report-tracking lists in SharePoint belong to someone else, who can rename columns or move the
list. The loader ([`sharepoint_list_loader.pq`](../power-query/sharepoint_list_loader.pq)) finds columns
by a normalised name. If the list can't be reached at all, it returns an empty table, so one broken
list doesn't fail the refresh for the whole report.
