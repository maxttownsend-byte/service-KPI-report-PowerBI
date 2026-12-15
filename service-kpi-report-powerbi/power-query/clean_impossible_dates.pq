// CleanDates: a reusable function that blanks out impossible dates in every date column of a table.
//
// Why: a handful of ERP records had typos like the year 9026. Power BI's auto date/time builds a
// hidden calendar for each date column that spans min to max date, so one bad value made calendars
// millions of rows long and bloated the file. Clearing dates outside 2000-2100 fixed the file size
// without touching the source system.
//
// Use:  Cleaned = CleanDates(#"Previous Step")

(t as table) as table =>
let
    DateColumns = Table.SelectRows(Table.Schema(t), each List.Contains({"date", "datetime", "datetimezone"}, [Kind]))[Name],
    Fix = (v) => if v = null then null else if Date.Year(v) < 2000 or Date.Year(v) > 2100 then null else v
in
    Table.TransformColumns(t, List.Transform(DateColumns, (c) => {c, Fix, Type.TableColumn(Value.Type(t), c)}))
