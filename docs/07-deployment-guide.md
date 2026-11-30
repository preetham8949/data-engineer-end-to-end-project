# 07. Deployment Guide

## 1. Prerequisites

- Active Azure environment with permissions (`Contributor` + `User Access Administrator`) to create resources in **Central India**.
- Azure Resource Group `ecomproject` created in `centralindia`.
- Power BI Desktop and a Power BI workspace for publishing.

---

## 2. Step-by-Step Implementation

### Step 1: Provision Core Azure Infrastructure (`ecomproject`)
1. **Azure Storage Account (`northwindstoragepro`):**
   - Enable **Hierarchical Namespace (ADLS Gen2)** during creation.
   - Create container `data` and directory `bronze`.
2. **Azure Key Vault (`ecomkeyvaultnorthwind`):**
   - Create Key Vault using **Azure RBAC** permission model.
   - Add secret `sqldbpwd` containing the SQL login password for `dbadmin`.
3. **Azure SQL Server & Database (`northwindprodb` / `northwind`):**
   - Deploy Azure SQL Database `northwind` and load the Northwind schema.
   - Allow Azure services and resources to access the server.
   - Execute `sql/control/ControlTable.sql` to create and populate `dbo.ControlTable`.

### Step 2: Configure Azure Data Factory (`datafactorynorthwind`)
1. Grant `datafactorynorthwind` Managed Identity:
   - **`Key Vault Secrets User`** role on `ecomkeyvaultnorthwind`.
   - **`Storage Blob Data Contributor`** role on `northwindstoragepro`.
2. Deploy the JSON definitions in `adf/`:
   - Linked Services: `AzureKeyVaultLS.json`, `AzureSqlDatabaseLS.json`, `AzureDataLakeStorage1.json`.
   - Datasets: `AzureSqlTableDS.json`, `ParquetDS.json`, `ParquetFullDS.json`.
   - Pipeline: `CopyDatafromSQLDB.json`.
   - Triggers: `DailyDataPull.json` and `WeeklyDataPull.json`.
3. Test connections on each linked service, **Publish All**, and start the triggers (`runtimeState: "Started"`).

### Step 3: Configure Azure Databricks (`northwindwps` & `accessconnaa`)
1. Ensure Access Connector `accessconnaa` has **`Storage Blob Data Contributor`** on `northwindstoragepro`.
2. Configure catalog `northwindwps` and schemas `silver` and `gold`.
3. Upload `databricks/silver/SilverLayer.py` and `databricks/gold/GoldLayer.py` and schedule them sequentially (`SilverLayer` -> `GoldLayer`) after ADF ingestion completes.

### Step 4: Connect Power BI via Personal Access Token (PAT)
1. In the Azure Databricks workspace (`dbnorthwinddev`), generate a **Personal Access Token (PAT)** under **Settings -> Developer -> Access tokens** (set an expiration window, e.g., 90 days) and copy it securely.
2. Open Power BI Desktop -> **Get Data -> Azure Databricks**.
3. Enter the Databricks Server Hostname and HTTP Path, select **Personal Access Token**, and paste the PAT.
4. Connect to `northwindwps.gold.fact_customer_orders`, `northwindwps.gold.shippers`, and `northwindwps.gold.employees` using **DirectQuery**, set the relationships (`ShipVia` and `EmployeeID`), publish to Power BI Service, and set the data source credentials using the PAT.
