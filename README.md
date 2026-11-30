# End-to-End Azure Data Engineering Project — Northwind E-Commerce Analytics

## Project Overview

This repository contains an end-to-end **Azure Data Engineering** solution built on a **Metadata-Driven Medallion Lakehouse** architecture in **Central India**. The solution ingests operational e-commerce data from **Azure SQL Database** using **Azure Data Factory (ADF)**, secures credentials via **Azure Key Vault**, lands raw files in **Azure Data Lake Storage Gen2 (Bronze)**, cleanses and deduplicates records into **Delta Lake** tables in **Azure Databricks (`northwindwps`) (Silver)**, models curated analytical tables **(Gold)**, and serves executive KPIs in **Power BI** connected via a **Personal Access Token (PAT)**.

---

## Architecture Diagram

```mermaid
flowchart TB
    subgraph RG["Azure Resource Group: ecomproject (Central India)"]
        subgraph SQL["Source & Control Layer"]
            SQLDB["Azure SQL Database: northwind<br/>(Server: northwindprodb)"]
            CTRL["dbo.ControlTable<br/>(LoadType, Watermark, Schedule, IsActive)"]
        end

        subgraph SEC["Security & Secret Management"]
            KV["Azure Key Vault: ecomkeyvaultnorthwind<br/>(Secret: sqldbpwd)"]
        end

        subgraph ING["Ingestion Layer: Azure Data Factory (datafactorynorthwind)"]
            TRG["Triggers: DailyDataPull / WeeklyDataPull"]
            PIPE["Pipeline: CopyDatafromSQLDB"]
        end

        subgraph LAKE["Storage & Lakehouse Layer"]
            ADLS["ADLS Gen2: northwindstoragepro<br/>(abfss://data@.../bronze)"]
            AC["Access Connector: accessconnaa"]
            DBX_S["Azure Databricks (northwindwps)<br/>Silver Layer: northwindwps.silver.* (Delta)"]
            DBX_G["Azure Databricks (northwindwps)<br/>Gold Layer: northwindwps.gold.* (Delta)"]
        end
    end

    subgraph BI["Analytics & Consumption Layer"]
        PBI["Power BI Report (Tab: E-COM)<br/>E-COMMERCE CUSTOMER INSIGHT DASHBOARD<br/>(Authenticated via Databricks PAT)"]
    end

    SQLDB --> PIPE
    CTRL -. "Metadata Lookup & Watermark Update" .-> PIPE
    KV -. "Key Vault Secret Reference" .-> PIPE
    TRG --> PIPE
    PIPE --> ADLS
    ADLS --> DBX_S
    AC -. "Managed Storage Access" .-> DBX_S
    DBX_S --> DBX_G
    DBX_G -->|"Databricks Connector + PAT"| PBI
```

---

## Azure Resource Inventory (`ecomproject`)

| Resource Name | Azure Service | Region | Role in Architecture |
| :--- | :--- | :--- | :--- |
| `northwindprodb` / `northwind` | Azure SQL Server / SQL Database | Central India | Operational Northwind OLTP database and metadata control store |
| `ecomkeyvaultnorthwind` | Azure Key Vault | Central India | Stores sensitive credentials (`sqldbpwd`) referenced by ADF |
| `datafactorynorthwind` | Azure Data Factory (V2) | Central India | Metadata-driven ingestion orchestration (Full & Incremental loads) |
| `northwindstoragepro` | Storage Account (ADLS Gen2) | Central India | Bronze layer object store (`data` container, Parquet files) |
| `accessconnaa` | Access Connector for Azure Databricks | Central India | Connects Azure Databricks to ADLS Gen2 storage |
| `dbnorthwinddev` | Azure Databricks Service (workspace) | Central India | PySpark & Delta Lake processing for Silver and Gold layers |
| `northwindwps` | Unity Catalog (in `dbnorthwinddev`) | Central India | Catalog holding the `silver` and `gold` Delta schemas |
| `E-COM` Report | Power BI | Power BI Service / Desktop | Interactive dashboard connected to Databricks Gold tables via PAT (DirectQuery) |

---

## Visual Walkthrough & Pipeline Execution Proof

All 15 implementation, pipeline run, data lake, Unity Catalog, and Power BI dashboard screenshots are included in `screenshots/`:

### 1. Azure Infrastructure & Source Metadata (`dbo.ControlTable`)
- **Azure Resource Group (`ecomproject`):** Houses all 7 cloud resources (`accessconnaa`, `datafactorynorthwind`, `dbnorthwinddev`, `ecomkeyvaultnorthwind`, `northwind`, `northwindprodb`, `northwindstoragepro`) in Central India.
  ![Azure Resource Group](screenshots/01_Azure_Resource_Group.png)
- **Source Database & `dbo.ControlTable`:** Shows all 13 Northwind tables and their metadata rules (`INC` on `OrderID` for `Orders` and `OrderDetails`, `FULL` for dimensions, `Daily`/`Weekly` schedules, and `IsActive` flags).
  ![SQL Source Database and ControlTable](screenshots/02_SQL_Source_Database.png)

### 2. Azure Data Factory (ADF) Orchestration & Pipeline Run Monitoring
- **Linked Services:** `AzureDataLakeStorage1`, `AzureKeyVaultLS`, and `AzureSqlDatabaseLS` configured with Key Vault secret referencing.
  ![ADF Linked Services](screenshots/03_ADF_Linked_Services.png)
- **Pipeline Orchestration (`CopyDatafromSQLDB`):** Parameterized by `Pipelineschedule`, starting with `Lookup1` and iterating via `ForEach1`.
  ![ADF Pipeline Lookup](screenshots/04_ADF_Pipeline_Lookup.png)
- **Dynamic Branching (`If Condition1`):** Evaluates `@equals(item().LoadType,'INC')` to route incremental vs. full-load tables.
  ![ADF Incremental vs Full Load Branching](screenshots/05_ADF_Pipeline_Inc_Full_Load.png)
- **Incremental & Full Load Activities:**
  - *True Branch (`INC`):* `GetMaxWaterMarkValue` -> `IncLoad` -> `Script1` (updates `WatermarkValue` in `dbo.ControlTable`).
    ![ADF Incremental Load Activities](screenshots/06_ADF_Incremental_Load.png)
  - *False Branch (`FULL`):* `Copy data1` executes `@item().SourceQuery` with `ReadUncommitted` isolation.
    ![ADF Full Load Activity](screenshots/07_ADF_Full_Load.png)
- **Live Run Progress & Succeeded Execution (`a4654891-36b4-40d6-b3b9-c0b25e09adb3`):**
  - *In-Progress Run:* `Lookup1` succeeded; `Copy data1` (`Customers`) running while `IncLoad` activities queue.
    ![ADF Pipeline Run Progress](screenshots/08_ADF_Pipeline_Run_Progress.png)
  - *Succeeded Pipeline Run:* All 12 child activity executions (`GetMaxWaterMarkValue`, `Copy data1`, `IncLoad`, `Script1`, `If Condition1`) completed with status **Succeeded** in under 50 seconds.
    ![ADF Pipeline Success Run](screenshots/09_ADF_Pipeline_Success_Run.png)
  - *Copy Activity Throughput Details (`64f02fad-eb7c-4506-b0f2-5c7db0ff0096`):* Observed **2,155 rows read / 2,155 rows written** (`73.27 KB` read -> `21.114 KB` Snappy Parquet written, `4 DIUs`, `19s` duration).
    ![ADF Copy Activity Metrics](screenshots/10_ADF_Pipeline_Success_Run_Count.png)

### 3. Medallion Lakehouse Layers (Bronze -> Silver -> Gold)
- **Bronze Layer (ADLS Gen2 `northwindstoragepro/data/bronze`):** Contains timestamped incremental folders (`orders/`, `orderdetails/`) and 9 full-snapshot `.parquet` files.
  ![Bronze Layer ADLS Gen2](screenshots/11_Bronze_Layer_ADLS_Gen2.png)
- **Silver Layer (`northwindwps.silver` in Unity Catalog):** All 11 active Northwind tables cleansed, null-filtered, deduplicated, and stored as managed Delta tables.
  ![Silver Layer Databricks Catalog](screenshots/12_Silver_Layer_Databricks_Catalog.png)
- **Gold Layer (`northwindwps.gold` in Unity Catalog):** Curated analytical star schema (`fact_customer_orders` with 831 rows, `employees`, and `shippers`).
  ![Gold Layer Databricks Catalog](screenshots/13_Gold_Layer_Databricks_Catalog.png)

### 4. Final Power BI Dashboard (`E-COM`)
- **All-Customers Executive View (`Full Name = All`):** Shows all **831** orders placed, carrier distribution (**United Package 39.23%**, **Federal Shipping 30.69%**, **Speedy Express 30.08%**), and employee order volume rankings.
  ![Final Power BI Dashboard All Customers](screenshots/14_Final_E_Com_Powerbi_Dashboard1.png)
- **Filtered Customer View (`Full Name = Ernst Handel`):** Demonstrates interactive cross-filtering across the KPI card, carrier share, employee breakdown, and order details (**31** orders placed).
  ![Final Power BI Dashboard Filtered](screenshots/15_Final_E_Com_Powerbi_Dashboard2.png)

---

## Design Highlights

1. **Metadata-driven ingestion:** One parameterized ADF pipeline (`CopyDatafromSQLDB`) drives all 13 source tables from `dbo.ControlTable`; onboarding a new table is a single `INSERT`.
2. **Bounded incremental extraction:** Watermark loads read `WatermarkColumn > WatermarkValue AND <= MAX(WatermarkColumn)`, and the watermark is updated only after the copy succeeds, so a failed run can be safely re-run.
3. **Idempotent Silver layer:** Incremental tables (`orders`, `orderdetails`) are upserted with Delta `MERGE INTO` on primary/composite keys; full-snapshot tables are overwritten after null-key filtering and deduplication.
4. **Gold model for BI:** `fact_customer_orders` keeps `CustomerID` and joins customers to orders; `shippers` and `employees` are published as dimensions for Power BI.
5. **Credential handling:** The SQL password lives in Azure Key Vault (`sqldbpwd`) and is referenced by ADF; Power BI authenticates to Databricks with a revocable Personal Access Token. No secrets are stored in this repository.

---

## Repository Structure

```text
azure-northwind-lakehouse-portfolio/
├── README.md                                  # Executive overview, architecture diagram, visual walkthrough
├── .gitignore                                 # Excludes secrets, .env files, local caches, raw binaries
├── screenshots/                               # 15 end-to-end execution, catalog & dashboard screenshots
│   ├── 01_Azure_Resource_Group.png
│   ├── 02_SQL_Source_Database.png
│   ├── 03_ADF_Linked_Services.png
│   ├── 04_ADF_Pipeline_Lookup.png
│   ├── 05_ADF_Pipeline_Inc_Full_Load.png
│   ├── 06_ADF_Incremental_Load.png
│   ├── 07_ADF_Full_Load.png
│   ├── 08_ADF_Pipeline_Run_Progress.png
│   ├── 09_ADF_Pipeline_Success_Run.png
│   ├── 10_ADF_Pipeline_Success_Run_Count.png
│   ├── 11_Bronze_Layer_ADLS_Gen2.png
│   ├── 12_Silver_Layer_Databricks_Catalog.png
│   ├── 13_Gold_Layer_Databricks_Catalog.png
│   ├── 14_Final_E_Com_Powerbi_Dashboard1.png
│   └── 15_Final_E_Com_Powerbi_Dashboard2.png
├── docs/
│   ├── 01-project-architecture.md             # End-to-end architecture, Medallion design, data flow diagrams
│   ├── 02-adf-technical-documentation.md      # ADF pipeline, activities, datasets, linked services, triggers
│   ├── 03-data-transformations.md             # Bronze -> Silver -> Gold logic, deduplication, Delta MERGE
│   ├── 04-database-and-data-model.md          # ControlTable DDL, Northwind source schema, Gold star schema
│   ├── 05-power-bi-report.md                  # Dashboard visuals, slicers, Databricks PAT connectivity
│   ├── 06-dax-measures.md                     # KPI definitions and DAX measures
│   ├── 07-deployment-guide.md                 # Step-by-step Azure, ADF, Databricks, and Power BI setup
│   ├── 08-monitoring-and-troubleshooting.md   # Pipeline monitoring, benchmarks, failure runbook
│   └── 09-security-and-governance.md          # Key Vault, PAT rotation, RBAC, repository hygiene
├── sql/
│   └── control/
│       └── ControlTable.sql                   # dbo.ControlTable DDL & seed script
├── adf/
│   ├── pipeline/
│   │   └── CopyDatafromSQLDB.json             # Metadata-driven ingestion pipeline
│   ├── dataset/
│   │   ├── AzureSqlTableDS.json               # Azure SQL source dataset
│   │   ├── ParquetDS.json                     # Incremental partitioned Parquet sink dataset
│   │   └── ParquetFullDS.json                 # Full-load Parquet sink dataset
│   ├── linkedService/
│   │   ├── AzureSqlDatabaseLS.json            # SQL linked service backed by Azure Key Vault
│   │   ├── AzureDataLakeStorage1.json         # ADLS Gen2 linked service
│   │   └── AzureKeyVaultLS.json               # Azure Key Vault linked service
│   └── trigger/
│       ├── DailyDataPull.json                 # Daily schedule trigger (IST)
│       └── WeeklyDataPull.json                # Weekly schedule trigger (IST)
├── databricks/
│   ├── silver/
│   │   └── SilverLayer.py                     # PySpark Silver ingestion, data quality, and Delta MERGE
│   └── gold/
│       └── GoldLayer.py                       # PySpark Gold modeling
└── powerbi/
    └── connection-and-model-notes.md          # Power BI PAT connection setup & semantic model notes
