# 05. Power BI Report & PAT Connectivity Documentation

## 1. Report Overview

- **Report Title:** `E-COMMERCE CUSTOMER INSIGHT DASHBOARD`
- **Report Tab:** `E-COM`
- **Data Source:** Azure Databricks (`northwindwps`, schema `gold`)
- **Connectivity Mode:** DirectQuery
- **Authentication Method:** **Personal Access Token (PAT)** generated in Azure Databricks (`User Settings -> Developer -> Access Tokens`) and entered in Power BI Desktop / Power BI Service data source credentials.

---

## 2. Power BI Connectivity Architecture (Databricks + PAT)

1. Power BI uses the native **Azure Databricks** connector pointing to the Databricks Server Hostname and HTTP Path (`northwindwps` in Central India).
2. Authentication is configured via **Personal Access Token (PAT)**, allowing Power BI to query `northwindwps.gold.fact_customer_orders`, `northwindwps.gold.shippers`, and `northwindwps.gold.employees`.
3. After publishing to Power BI Service, the PAT is stored encrypted inside the dataset's **Data source credentials** settings.

---

## 3. Report Visuals & Layout (`E-COM` Page)

| Visual Element | Visual Type | Fields / Metrics Displayed | Observed Values / Insights |
| :--- | :--- | :--- | :--- |
| **Customer Filter** | Dropdown Slicer | `Full Name` (defaults to `All`) | Filters KPIs, charts, and order table by full name |
| **Total Orders KPI** | Card Visual | `OrderID Placed` (Distinct Count of `OrderID`) | **`831`** total orders placed |
| **Orders by Company** | Donut Chart | Legend: `CompanyName` (from `shippers`)<br/>Values: Order Count & % Share | - **United Package:** `326` (`39.23%`)<br/>- **Federal Shipping:** `255` (`30.69%`)<br/>- **Speedy Express:** `250` (`30.08%`) |
| **Orders Processed by Employee** | Clustered Column Chart | Axis: `Employee Name`<br/>Values: `OrderID Count` | Ranked descending: Margaret (`156`), Janet (`127`), Nancy (`124`), Laura (`104`), Andrew (`96`), Robert (`72`), Michael (`67`), Anne (`43`), Steven (`42`) |
| **Order & Shipment Details** | Table Visual | `Employee Name`, `Order ID`, `Company Name`, `Region`, `Shipping Company Name`, `OrderDate`, `Country`, `Phone`, `ShipAddress`, `ShippedDate` | Granular row-level audit table sorted by `Phone` / customer records |

---

## 4. Semantic Model Relationships

- `fact_customer_orders[ShipVia]` (`Many`) -> `shippers[ShipperID]` (`One`, single-direction filter)
- `fact_customer_orders[EmployeeID]` (`Many`) -> `employees[EmployeeID]` (`One`, single-direction filter)
