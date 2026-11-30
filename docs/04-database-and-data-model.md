# 04. Database and Data Model Documentation

## 1. Metadata Control Table (`dbo.ControlTable`)

Hosted in Azure SQL Database `northwind` (`northwindprodb.database.windows.net`).

| Column Name | Data Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `ControlID` | `INT` | `IDENTITY(1,1) PRIMARY KEY` | Surrogate primary key |
| `SourceTable` | `VARCHAR(100)` | `NOT NULL` | Source table name in Northwind SQL DB |
| `SinkTable` | `VARCHAR(100)` | `NOT NULL` | Target lowercase folder/file name in ADLS Gen2 Bronze |
| `LoadType` | `VARCHAR(50)` | `NOT NULL` (`'INC'` / `'FULL'`) | Determines ADF `IfCondition` branch |
| `WatermarkColumn` | `VARCHAR(100)` | `NULL` | Incremental tracking column (`OrderID` for `INC` tables) |
| `WatermarkValue` | `VARCHAR(100)` | `NULL` | Last successfully ingested high-watermark value (initialized to `'0'`) |
| `SourceQuery` | `NVARCHAR(MAX)` | `NULL` | SQL extraction query used by `FULL` load tables |
| `PipelineSchedule` | `VARCHAR(50)` | `NOT NULL` | Trigger schedule group (`'Daily'` or `'Weekly'`) |
| `IsActive` | `BIT` | `DEFAULT 1` | Soft toggle (`1` = active, `0` = excluded from ADF `Lookup1`) |
| `ModifiedDate` | `DATETIME` | `DEFAULT GETDATE()` | Audit timestamp updated on creation and watermark updates |

### Configured Table Matrix (13 Northwind Tables)

| ControlID | SourceTable | SinkTable | LoadType | WatermarkColumn | Initial Watermark | PipelineSchedule | IsActive |
| :---: | :--- | :--- | :---: | :--- | :---: | :---: | :---: |
| 1 | `Orders` | `orders` | `INC` | `OrderID` | `'0'` | `Daily` | `1` |
| 2 | `OrderDetails` | `orderdetails` | `INC` | `OrderID` | `'0'` | `Daily` | `1` |
| 3 | `Products` | `products` | `FULL` | `NULL` | `NULL` | `Weekly` | `1` |
| 4 | `Region` | `region` | `FULL` | `NULL` | `NULL` | `Weekly` | `1` |
| 5 | `Shippers` | `shippers` | `FULL` | `NULL` | `NULL` | `Weekly` | `1` |
| 6 | `Suppliers` | `suppliers` | `FULL` | `NULL` | `NULL` | `Weekly` | `1` |
| 7 | `Territories` | `territories` | `FULL` | `NULL` | `NULL` | `Weekly` | `1` |
| 8 | `Categories` | `categories` | `FULL` | `NULL` | `NULL` | `Weekly` | `1` |
| 9 | `CustomerCustomerDemo` | `customercustomerdemo` | `FULL` | `NULL` | `NULL` | `Weekly` | `0` *(Inactive)* |
| 10 | `CustomerDemographics` | `customerdemographics` | `FULL` | `NULL` | `NULL` | `Weekly` | `0` *(Inactive)* |
| 11 | `Customers` | `customers` | `FULL` | `NULL` | `NULL` | `Daily` | `1` |
| 12 | `Employees` | `employees` | `FULL` | `NULL` | `NULL` | `Weekly` | `1` |
| 13 | `EmployeeTerritories` | `employeeterritories` | `FULL` | `NULL` | `NULL` | `Weekly` | `1` |

---

## 2. Gold Layer Semantic Star Schema (`northwindwps.gold`)

```mermaid
erDiagram
    FACT_CUSTOMER_ORDERS {
        int OrderID PK
        string CustomerID
        int EmployeeID FK
        int ShipVia FK
        string CompanyName
        string ContactName
        string Country
        string Region
        timestamp OrderDate
        timestamp RequiredDate
        timestamp ShippedDate
        decimal Freight
        string ShipAddress
    }

    SHIPPERS {
        int ShipperID PK
        string CompanyName
        string Phone
    }

    EMPLOYEES {
        int EmployeeID PK
        string FirstName
        string LastName
        string Title
        string Country
    }

    FACT_CUSTOMER_ORDERS }o--|| SHIPPERS : "ShipVia -> ShipperID"
    FACT_CUSTOMER_ORDERS }o--|| EMPLOYEES : "EmployeeID -> EmployeeID"
```
