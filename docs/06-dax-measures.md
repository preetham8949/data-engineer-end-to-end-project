# 06. DAX Measures & KPI Documentation

## 1. Core KPIs & Measures

| Measure / Visual Metric | Observed Output | DAX Definition | Business Definition |
| :--- | :---: | :--- | :--- |
| **OrderID Placed** | `831` | `OrderID Placed = DISTINCTCOUNT(fact_customer_orders[OrderID])` | Total unique e-commerce orders placed across active filters |
| **Orders by Shipper Share (%)** | `39.23%` / `30.69%` / `30.08%` | `Order Share % = DIVIDE([OrderID Placed], CALCULATE([OrderID Placed], ALL(shippers[CompanyName])), 0)` | Percentage share of total orders handled by each shipping carrier |
| **Employee Full Name** *(Calculated Column)* | `Margaret`, `Janet`, etc. | `Full Name = employees[FirstName] & " " & employees[LastName]` | Display name used in slicers and employee performance visuals |
| **Shipped Orders** *(Extension, not in current report)* | — | `Shipped Orders = CALCULATE([OrderID Placed], NOT(ISBLANK(fact_customer_orders[ShippedDate])))` | Count of orders that have a confirmed `ShippedDate` |
| **Pending Shipment Orders** *(Extension, not in current report)* | — | `Pending Orders = CALCULATE([OrderID Placed], ISBLANK(fact_customer_orders[ShippedDate]))` | Orders placed without a `ShippedDate` yet |
| **Average Shipping Lead Time (Days)** *(Extension, not in current report)* | — | `Avg Shipping Days = AVERAGEX(FILTER(fact_customer_orders, NOT(ISBLANK(fact_customer_orders[ShippedDate]))), DATEDIFF(fact_customer_orders[OrderDate], fact_customer_orders[ShippedDate], DAY))` | Average turnaround days between `OrderDate` and `ShippedDate` |
