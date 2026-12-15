// ReportReviewEmails: one row per report e-mail logged to a SharePoint list by a Power Automate flow
// (the same loader, with a different ListTitle, builds ReportCustomerEmails).
//
// Written to survive the list being changed by someone else:
//  - columns are found by name whatever their spacing or capitals ("Date Sent", "DateSent", "Sent")
//  - person, lookup and multi-value columns are flattened to text
//  - a job number is pulled out of text like "Job 12345"
//  - if the list can't be reached at all, the table comes back EMPTY with the right columns,
//    so the rest of the report still refreshes instead of the whole refresh failing.

let
    SiteUrl = "https://contoso.sharepoint.com/sites/ServiceLists",   // placeholder
    ListTitle = "Report Sent for Review",

    Empty = #table(type table [JobID = nullable Int64.Type, #"Date Sent" = nullable datetime,
                               #"Sent To" = nullable text, #"Sent By" = nullable text, Subject = nullable text], {}),

    // "Date Sent" -> "datesent", so different spellings of a column name match
    Key = (n as text) as text => Text.Lower(Text.Remove(n, {" ", "_", "-"})),

    AsText = (v) as nullable text =>
        if v = null then null
        else if v is record then Text.From(Record.FieldOrDefault(v, "Title", Record.FieldOrDefault(v, "Email", null)))
        else if v is list then Text.Combine(List.Transform(v, each if _ is record then Text.From(Record.FieldOrDefault(_, "Title", "")) else Text.From(_)), "; ")
        else Text.From(v),

    AsJob = (v) as nullable number =>
        let t = AsText(v), d = if t = null then "" else Text.Select(t, {"0".."9"})
        in if d = "" then null else Number.FromText(d),

    AsDate = (v) as nullable datetime =>
        if v = null then null
        else if v is datetimezone then DateTimeZone.RemoveZone(DateTimeZone.ToLocal(v))
        else if v is datetime then v
        else if v is date then DateTime.From(v)
        else (try DateTimeZone.RemoveZone(DateTimeZone.ToLocal(DateTimeZone.From(v))) otherwise (try DateTime.From(v) otherwise null)),

    Load = () as table =>
        let
            Lists = SharePoint.Tables(SiteUrl, [Implementation = "2.0", ViewMode = "All"]),
            Found = Table.SelectRows(Lists, each Text.Lower(Text.Trim([Title])) = Text.Lower(ListTitle)),
            Items = Found{0}[Items],
            Names = Table.ColumnNames(Items),
            Col = (options as list) as nullable text => List.First(List.Select(Names, each List.Contains(options, Key(_))), null),
            JobCol = Col({"jobid", "jobnumber", "jobno"}),
            DateCol = Col({"datesent", "sentdate", "sentdatetime", "sent"}),
            ToCol = Col({"to", "sentto", "recipients"}),
            FromCol = Col({"from", "sentby", "sender"}),
            SubjectCol = Col({"subject"}),
            Rows = Table.FromRecords(
                Table.TransformRows(Items, (r) => [
                    JobID = if JobCol = null then null else AsJob(Record.Field(r, JobCol)),
                    #"Date Sent" = if DateCol = null then null else AsDate(Record.Field(r, DateCol)),
                    #"Sent To" = if ToCol = null then null else AsText(Record.Field(r, ToCol)),
                    #"Sent By" = if FromCol = null then null else AsText(Record.Field(r, FromCol)),
                    Subject = if SubjectCol = null then null else AsText(Record.Field(r, SubjectCol))
                ]),
                Value.Type(Empty)),
            Kept = Table.SelectRows(Rows, each [JobID] <> null)
        in
            Table.Buffer(Kept),

    Result = try Load() otherwise Empty
in
    Result
