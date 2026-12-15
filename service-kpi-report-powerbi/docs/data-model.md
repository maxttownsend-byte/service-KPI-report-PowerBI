# Data model

A star-like model around the ERP's job list. Table names have been made generic. In the real model,
most tables are SQL Server views or tables in the company's on-premises ERP, loaded through Power Query.

```mermaid
erDiagram
    Contracts ||--o{ ContractBudget : "expected invoices (built in M)"
    Contracts ||--o{ ContractInvoices : "invoices raised"
    Contracts ||--o{ ContractRates : "rate lines per equipment"
    Contracts ||--o{ Jobs : "contract jobs"
    Jobs ||--o{ ReportReviewEmails : "sent for review"
    Jobs ||--o{ ReportCustomerEmails : "sent to customer"
    Jobs ||--o| JobNotes : "latest note"
    Jobs }o--|| Engineers : "engineer"
    Engineers ||--o{ EngineerActivity : "timesheet activity"
    Contracts ||--o{ MaintenanceSchedule : "real + projected visits"
    Calendar ||--o{ MaintenanceSchedule : "month columns"

    Contracts {
        int ContractNumber PK
        string Customer
        string Site
        string Status
        date StartDate
        date EndDate
        date RenewalDate
        string InvCycle
    }
    ContractRates {
        int ContractID FK
        int EquipID
        date StartDate
        decimal Rate
    }
    ContractBudget {
        int ContractID FK
        date Date
        decimal Amount
    }
    ContractInvoices {
        int ContractID FK
        date TaxPoint
        decimal Invoiced
    }
    Jobs {
        int JobID PK
        string JobType
        string Status
        string Authority
        date Due
        date VisitDate
        date LastVisitDate
        date Completed
        date QuoteDate
        string OrderNo
        decimal ValueQuoted
    }
```

| Table | Source | Notes |
|---|---|---|
| `Jobs` | ERP job list view | Calculated columns for works status, awaiting complete, report flow and hit rate |
| `Contracts` | ERP contract view | Expiry and renewal bands, contract term |
| `ContractRates` | ERP rate table | Zero-value lines removed at load |
| `ContractBudget` | **Built in Power Query** from `Contracts` + `ContractRates` | [contract_invoice_schedule.pq](../power-query/contract_invoice_schedule.pq) |
| `ContractInvoices` | ERP invoice table | Compared with `ContractBudget` |
| `MaintenanceSchedule` | **Built in Power Query** from `Jobs` + `Contracts` | [maintenance_schedule_projection.pq](../power-query/maintenance_schedule_projection.pq) |
| `ReportReviewEmails`, `ReportCustomerEmails` | SharePoint lists filled by Power Automate | [sharepoint_list_loader.pq](../power-query/sharepoint_list_loader.pq) |
| `JobNotes` | ERP job table, first line of notes only | Kept small: one short text column |

## Conventions

- **Measures only where a visual needs them.** Cards and simple totals use implicit aggregations
  (Sum, Max, Average) of well-named columns, so the model doesn't fill up with one-off measures.
- **Every new column and measure has a description** (the `///` lines in TMDL). It shows when you
  hover over the field, so the manager can see exactly how a number is defined.
- **Display folders by page** (Contract Works, Awaiting Complete, Report Flow, Contract Reporting),
  so related fields sit together.
- **"This year" labels instead of hard-coded years**, so slicers roll over on their own in January.
