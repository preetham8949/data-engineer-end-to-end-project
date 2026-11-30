# 03. Data Transformation Documentation (Bronze → Silver → Gold)

## 1. Medallion Layer Summary

| Layer | Storage / Catalog | Format | Retention & Write Pattern | Primary Responsibility |
| :--- | :--- | :--- | :--- | :--- |
| **Bronze** | `abfss://data@northwindstoragepro.dfs.core.windows.net/bronze` | Snappy Parquet | Append timestamped files (`INC`) / Overwrite snapshot (`FULL`) | Raw source fidelity landing zone |
| **Silver** | `northwindwps.silver.*` | Delta Lake | `MERGE INTO` upsert (`INC` tables) / `overwrite` (`FULL` tables) | Schema alignment, null-key rejection, primary/composite key deduplication |
| **Gold** | `northwindwps.gold.*` | Delta Lake | `overwrite` with `overwriteSchema = true` | Dimensional modeling (`fact_*` and dimension tables) for Power BI |

---

## 2. Silver Layer Logic (`databricks/silver/SilverLayer.py`)

### Ingestion Groups
- **Incremental Tables (`inc_table_keys`):** `orders`, `orderdetails` — read from folder path `abfss://data@northwindstoragepro.dfs.core.windows.net/bronze/<table>/` (containing one or more timestamped Parquet batches).
- **Full-Refresh Tables (`full_table_keys`):** `products`, `region`, `shippers`, `suppliers`, `customers`, `employees`, `categories`, `territories`, `employeeterritories` — read from `abfss://data@northwindstoragepro.dfs.core.windows.net/bronze/<table>.parquet`.

### Data Quality & Cleansing Rules
Every table passes through standardized PySpark quality gates before committing to `northwindwps.silver`:

1. **Primary & Composite Key Null Filtering (`dropna`):**
   - Single-key tables (`orders`, `products`, `region`, `shippers`, `suppliers`, `customers`, `employees`, `categories`, `territories`): rows with `NULL` in `<Entity>ID` are dropped.
   - Composite-key tables:
     - `orderdetails`: drops rows where `OrderID` or `ProductID` is `NULL`.
     - `employeeterritories`: drops rows where `EmployeeID` or `TerritoryID` is `NULL`.
2. **Duplicate Detection & Deduplication (`dropDuplicates`):**
   - Deduplicates on exact primary or composite business keys so downstream joins never fan out.
3. **Delta Lake Persistence:**
   - **Incremental Tables:** Executed via Delta `MERGE INTO` (`DeltaTable.forName(...).merge(...)`) keyed on `OrderID` (for `orders`) and `OrderID + ProductID` (for `orderdetails`).
   - **Full Tables:** Written via `.write.format("delta").mode("overwrite").option("overwriteSchema", "true")`.

---

## 3. Gold Layer Logic (`databricks/gold/GoldLayer.py`)

### Curated Tables Produced

1. **`northwindwps.gold.fact_customer_orders`**
   - **Source:** `northwindwps.silver.customers` (`INNER JOIN` on `CustomerID`) with `northwindwps.silver.orders`.
   - **Grain:** One row per placed order (`OrderID`).

2. **`northwindwps.gold.shippers`**
   - **Source:** `northwindwps.silver.shippers`
   - **Grain:** One row per shipping carrier (`ShipperID`: United Package, Federal Shipping, Speedy Express).

3. **`northwindwps.gold.employees`**
   - **Source:** `northwindwps.silver.employees`
   - **Grain:** One row per employee (`EmployeeID`).
