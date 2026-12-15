# Applying changes as a TMDL script

Each batch of change requests went into the model as one script, not as clicks.
You run it in Power BI Desktop under **View → TMDL view → Apply**.

Why do it this way:

- **Reviewable.** The whole change can be read before it runs, and kept afterwards as a record of what changed.
- **Repeatable.** If the manager wants the changes on another copy of the report, the same script applies them there too.
- **Atomic.** It either all applies or none of it does, so a half-finished edit can't break a report people are using.

[`change_request_example.tmdl`](change_request_example.tmdl) is cut down from a real batch. It does three things:

- adds a table loaded from a SharePoint list;
- adds calculated columns to an existing table with `ref table`;
- adds the relationship between them.

`createOrReplace` creates any object that doesn't exist yet and replaces any that does. The `///` lines become the
descriptions people see when they hover over a field in the Data pane.
