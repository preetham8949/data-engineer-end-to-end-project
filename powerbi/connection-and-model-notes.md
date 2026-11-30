# Power BI Connection & Semantic Model Notes

## Databricks Connection via Personal Access Token (PAT)

1. **Connector:** Azure Databricks (workspace `dbnorthwinddev`, catalog `northwindwps`, Central India)
2. **Authentication:** Personal Access Token (PAT)
3. **Connectivity Mode:** DirectQuery
4. **Tables Connected:**
   - `northwindwps.gold.fact_customer_orders`
   - `northwindwps.gold.shippers`
   - `northwindwps.gold.employees`
5. **Relationships:**
   - `fact_customer_orders[ShipVia]` -> `shippers[ShipperID]` (Many-to-One)
   - `fact_customer_orders[EmployeeID]` -> `employees[EmployeeID]` (Many-to-One)
6. **Security Reminder:** Never commit `.pbix` files containing cached PAT tokens or raw customer PII to public repositories.
