// ContractBudget: the invoices each maintenance contract is EXPECTED to raise, built from the ERP.
//
// The ERP holds, for each contract: a start date, an end date and an invoicing cycle (monthly,
// quarterly, six-monthly, annual), plus one or more rate lines per piece of equipment covered.
// A rate line has a start date and an amount per invoice. When a price changes, a new line is added;
// the old one simply stops applying when the next one starts.
//
// Output: one row per contract per scheduled invoice date (ContractID, Date, Amount).
// The report compares this with invoices actually raised (ContractInvoices) to show annual value,
// lifetime value and what is still to be invoiced this year.
//
// Sources: Contracts (ContractNumber, StartDate, EndDate, InvCycle)
//          ContractRates (ContractID, EquipID, StartDate, Rate) - zero-value lines already removed

let
    // ===== 1. CONTRACTS AND THEIR INVOICING FREQUENCY =====
    ContractList = Table.Buffer(Table.SelectColumns(Contracts, {"ContractNumber", "StartDate", "EndDate", "InvCycle"})),

    #"Added Months Between Invoices" = Table.AddColumn(ContractList, "Months Between Invoices", each
        if [InvCycle] = "Monthly" then 1
        else if [InvCycle] = "Quarterly" then 3
        else if List.Contains({"Semi Annually", "Six Monthly", "Half Yearly"}, [InvCycle]) then 6
        else if List.Contains({"Annually", "Annual"}, [InvCycle]) then 12
        else null,
        type nullable number),

    #"Kept Contracts With Dates And A Cycle" = Table.SelectRows(#"Added Months Between Invoices", each
        [Months Between Invoices] <> null and [StartDate] <> null and [EndDate] <> null and [EndDate] >= [StartDate]),

    // ===== 2. ONE ROW PER SCHEDULED INVOICE DATE (start date, then every n months up to the end date) =====
    #"Added Invoice Dates" = Table.AddColumn(#"Kept Contracts With Dates And A Cycle", "Invoice Date", each
        let s = Date.From([StartDate]), e = Date.From([EndDate]), n = [Months Between Invoices]
        in List.Generate(() => 0, (i) => Date.AddMonths(s, i * n) <= e, (i) => i + 1, (i) => Date.AddMonths(s, i * n))),

    #"One Row Per Invoice Date" = Table.ExpandListColumn(#"Added Invoice Dates", "Invoice Date"),

    // ===== 3. WORK OUT WHEN EACH RATE LINE STOPS APPLYING =====
    // Within one contract and one piece of equipment, sort the lines by start date and pair each
    // line with the start of the next. A line applies until the day before the next one starts.
    Rates = Table.Buffer(Table.SelectColumns(ContractRates, {"ContractID", "EquipID", "StartDate", "Rate"})),

    #"Rates Per Equipment" = Table.Group(Rates, {"ContractID", "EquipID"}, {{"Rows", each
        let t = Table.Sort(_, {{"StartDate", Order.Ascending}})
        in Table.FromColumns(
            Table.ToColumns(t) & {List.Skip(t[StartDate], 1) & {null}},
            Table.ColumnNames(t) & {"Next Rate Starts"}),
        type table}}),

    #"Rates With Next Start" = Table.Combine(#"Rates Per Equipment"[Rows]),

    #"Added Counted Until" = Table.AddColumn(#"Rates With Next Start", "Counted Until", each
        if [Next Rate Starts] = null then null else Date.AddDays(Date.From([Next Rate Starts]), -1),
        type nullable date),

    #"Rates Per Contract" = Table.Buffer(Table.Group(Table.Buffer(#"Added Counted Until"), {"ContractID"},
        {{"Rates", each Table.Buffer(_), type table}})),

    // ===== 4. EXPECTED AMOUNT = SUM OF EVERY RATE LINE LIVE ON THAT INVOICE DATE =====
    #"Merged Rates" = Table.NestedJoin(#"One Row Per Invoice Date", {"ContractNumber"}, #"Rates Per Contract", {"ContractID"},
        "Contract Rates", JoinKind.LeftOuter),

    #"Added Expected Amount" = Table.AddColumn(#"Merged Rates", "Expected Amount", each
        let
            d = [Invoice Date],
            r = if Table.IsEmpty([Contract Rates]) then null else [Contract Rates]{0}[Rates],
            live = if r = null then {} else Table.SelectRows(r, (x) =>
                        Date.From(x[StartDate]) <= d and (x[Counted Until] = null or x[Counted Until] >= d))[Rate],
            total = List.Sum(List.Transform(live, Number.From))
        in
            if total = null then 0 else total,
        type number),

    // ===== 5. DROP DATES WITH NOTHING TO INVOICE AND TIDY UP =====
    #"Kept Dates With An Amount" = Table.SelectRows(#"Added Expected Amount", each [Expected Amount] > 0),

    Renamed = Table.RenameColumns(
        Table.SelectColumns(#"Kept Dates With An Amount", {"ContractNumber", "Invoice Date", "Expected Amount"}),
        {{"ContractNumber", "ContractID"}, {"Invoice Date", "Date"}, {"Expected Amount", "Amount"}}),
    Result = Table.TransformColumnTypes(Renamed, {{"ContractID", Int64.Type}, {"Date", type date}, {"Amount", Currency.Type}})
in
    Result
