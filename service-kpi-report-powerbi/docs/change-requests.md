# Change requests: what was asked, what I built

The report is live and used every week by the service manager. Requests came in by e-mail, usually
as a list. I delivered each batch as a new version, applied with a script (see [`tmdl/`](../tmdl/)),
and kept the previous version so we could always go back.

| Request (paraphrased) | What I built | Notes |
|---|---|---|
| "Order the works status: backlog, overdue, due, upcoming, no date" | `Works Status` worked out from the **due month**, with a hidden `Works Status Order` column set as its sort column | Maintenance is planned by month, so a job due on the 2nd isn't "overdue" on the 3rd |
| "Group the booked / not booked chart by work status" | `Works Booked` column as the legend, `Works Status` on the axis | [screenshot](../screenshots/works-status.png) |
| "Add an Estimator Hit Rate page" | Hit rate, order value and percentage earned measures, by estimator and by month | [DAX](../dax/estimator_hit_rate.dax), [screenshot](../screenshots/estimator-hit-rate.png) |
| "The percentage earned chart adds up to more than 100%" | Switched to a 100% stacked column of order value | See [lessons learned](lessons-learned.md#2-percentages-that-added-up-to-more-than-100) |
| "Add Awaiting Complete pages for remedials and contract works, and Completion Jobs" | Tables with `Time To Generate`, `Description`, `Last Update` and `Next Action` columns | [DAX](../dax/works_and_awaiting_complete.dax) |
| "Show the longest time without a visit, by customer" | **Max** of `Time To Generate` with customer on the rows; no new measure needed | I keep measures only where a visual uses them |
| "Add a Time To Generate column" | Days from the last visit to today, or to the completed date once completed | The manager's own definition, documented in the column's description |
| "Show annual value, lifetime value and what's still to invoice for each contract" | An invoice schedule built from the contract rate lines, compared with invoices raised | [M](../power-query/contract_invoice_schedule.pq), [DAX](../dax/contract_reporting.dax) |
| "Split contracts into 2 years or less and over 2 years" | `Contract Term` from the contract length in months | |
| "Track reports from review to customer" | Two SharePoint lists filled by a flow, loaded with a tolerant loader and related to jobs | [M](../power-query/sharepoint_list_loader.pq), [DAX](../dax/report_flow.dax) |
| "A schedule grid of every PPM and service visit" | Real jobs plus visits projected to the contract end date, coloured by status | [M](../power-query/maintenance_schedule_projection.pq), [DAX](../dax/maintenance_schedule.dax) |
| "Why does this contract show £8.7k when it should be about £1.3k?" | Traced it to the ERP's rate lines and wrote a check query that finds every contract like it | [Lessons learned #1](lessons-learned.md#1-a-contract-worth-6x-too-much), [query](../dax/queries/contract_value_check.dax) |
| "Remove the duplicate budget page" | Removed | |
| "Group the pages into folders" | Prototyped a navigation bar, then bookmarks, then section-prefixed page names. The manager preferred the earlier version without them | See [lessons learned](lessons-learned.md#5-there-are-no-page-folders) |
