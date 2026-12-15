// MaintenanceSchedule: every planned-maintenance and service visit, past and future, for a
// month-by-month schedule grid (one row per contract, one column per month).
//
// Real visits come from the ERP job list. The ERP only holds jobs that have been raised, usually a
// few months ahead, so the grid would look empty further out. To fill it, each live contract's visits
// are PROJECTED forward to the contract end date at the interval they normally repeat at.
//
// Source: Jobs (ERP job list), Contracts (ContractNumber, Status, EndDate)

let
    PPMJobTypes = {"PPM Contract", "PPM Contract (Custom)", "PPM & Servicing", "PPM & Servicing (Custom)", "PPM Survey (Custom)"},
    ServiceJobTypes = {"Service (Custom)"},

    // ===== 1. KEEP PLANNED-MAINTENANCE AND SERVICE JOBS THAT ARE NOT CANCELLED =====
    #"Kept PPM And Service Jobs" = Table.SelectRows(Jobs, each
        List.Contains(PPMJobTypes & ServiceJobTypes, [JobType]) and [Status] <> "Cancelled" and [Due] <> null),
    #"Kept Schedule Columns" = Table.SelectColumns(#"Kept PPM And Service Jobs",
        {"JobID", "JobType", "Status", "Customer", "Site", "Area", "ContractID", "Due", "ToDo", "VisitDate", "LastVisitDate", "Completed"}),
    #"Renamed Columns" = Table.RenameColumns(#"Kept Schedule Columns", {
        {"JobType", "Job Type"}, {"Status", "Job Status"}, {"Area", "Region"}, {"ContractID", "Contract"}, {"Due", "Due Date"},
        {"ToDo", "Task"}, {"VisitDate", "Visit Booked"}, {"LastVisitDate", "Last Visit"}, {"Completed", "Completed Date"}}),

    // ===== 2. WHICH SCHEDULE, AND A SHORT TASK NAME THAT FITS IN A GRID CELL =====
    #"Added Schedule" = Table.AddColumn(#"Renamed Columns", "Schedule", each
        if List.Contains(ServiceJobTypes, [Job Type]) then "Service" else "PPM", type text),
    #"Added Short Task Name" = Table.AddColumn(#"Added Schedule", "Task Short", each
        let t = Text.Upper(if [Task] = null then "" else [Task]) in
        if [Schedule] = "Service" then
            (if Text.Contains(t, "MAJOR") then "Major" else if Text.Contains(t, "MINOR") then "Minor" else "Service")
        else if Text.Contains(Text.Upper([Job Type]), "SURVEY") then "Survey"
        else let q = List.First(List.Select({"Q1", "Q2", "Q3", "Q4"}, (x) => Text.Contains(t, x)), null)
             in if q = null then "PPM" else q & " PPM",
        type text),

    // ===== 3. DATES ONLY, SO THEY LINE UP WITH THE CALENDAR TABLE =====
    #"Set Date Types" = Table.TransformColumnTypes(#"Added Short Task Name",
        {{"Due Date", type date}, {"Visit Booked", type date}, {"Last Visit", type date}, {"Completed Date", type date}}),
    Real = Table.Buffer(#"Set Date Types"),

    // ===== 4. PROJECT FUTURE VISITS =====
    // For each contract and task, the step is the median gap between its due dates:
    // up to 100 days = quarterly, up to 200 = six-monthly, otherwise yearly.
    // Repeat from the latest real job, only for Active contracts, never past the contract end date,
    // never for surveys, and only from this month on.
    ThisMonth = Date.StartOfMonth(Date.From(DateTime.LocalNow())),
    LiveContracts = Table.Buffer(Table.TransformColumns(
        Table.SelectColumns(Table.SelectRows(Contracts, each [Status] = "Active" and [EndDate] <> null), {"ContractNumber", "EndDate"}),
        {{"ContractNumber", each Int64.From(_), Int64.Type}, {"EndDate", each Date.From(_), type date}})),

    #"Visits With Contract" = Table.SelectRows(Real, each [Contract] <> null and [Due Date] <> null and [Task Short] <> "Survey"),
    #"Grouped Visits" = Table.Group(#"Visits With Contract", {"Contract", "Task Short"}, {
        {"Last", each Table.Last(Table.Sort(_, {{"Due Date", Order.Ascending}})), type record},
        {"Dates", each List.Sort(List.Distinct(_[Due Date])), type list}}),
    #"Added Step" = Table.AddColumn(#"Grouped Visits", "Step Months", each
        let d = [Dates],
            gaps = List.Transform(List.Skip(List.Positions(d)), (i) => Duration.Days(d{i} - d{i - 1})),
            g = if List.IsEmpty(gaps) then null else List.Median(gaps)
        in if g = null or g > 200 then 12 else if g > 100 then 6 else 3,
        Int64.Type),
    #"Joined Contracts" = Table.ExpandTableColumn(
        Table.NestedJoin(#"Added Step", {"Contract"}, LiveContracts, {"ContractNumber"}, "K", JoinKind.Inner), "K", {"EndDate"}),
    #"Added Projected Rows" = Table.AddColumn(#"Joined Contracts", "P", each
        let last = [Last], step = [Step Months], endd = [EndDate], from = last[Due Date],
            dates = List.Generate(() => 1, (n) => Date.AddMonths(from, n * step) <= endd, (n) => n + 1, (n) => Date.AddMonths(from, n * step)),
            keep = List.Select(dates, (x) => x >= ThisMonth)
        in List.Transform(keep, (x) => last & [JobID = null, Job Status = "Projected", Due Date = x,
                                               Visit Booked = null, Last Visit = null, Completed Date = null])),
    #"Projected Visits" = Table.FromRecords(List.Combine(#"Added Projected Rows"[P]), Table.ColumnNames(Real), MissingField.UseNull),
    #"Typed Projected Visits" = Table.TransformColumnTypes(#"Projected Visits",
        List.Transform(Table.ColumnNames(Real), (c) => {c, Type.TableColumn(Value.Type(Real), c)})),

    Result = Table.Combine({Real, #"Typed Projected Visits"})
in
    Result
