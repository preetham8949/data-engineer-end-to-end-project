# 01. Project Architecture Documentation

## 1. Architectural Pattern: Metadata-Driven Medallion Lakehouse

This platform implements a modern **Medallion Lakehouse** architecture on Microsoft Azure (`ecomproject` resource group, **Central India** region), decoupled into four logical tiers:

1. **Source & Metadata Control Tier (`Azure SQL Database`):** Hosts the operational Northwind database (`northwind` on `northwindprodb`) alongside `dbo.ControlTable`, which acts as the single source of truth for ingestion rules (`LoadType`, `WatermarkColumn`, `WatermarkValue`, `SourceQuery`, `PipelineSchedule`, and `IsActive`).
2. **Orchestration & Ingestion Tier (`Azure Data Factory V2`):** A single parameterized pipeline (`CopyDatafromSQLDB`) in `datafactorynorthwind` dynamically reads active metadata rows for a given schedule (`Daily` or `Weekly`), branches between Full and Incremental extraction, and writes Snappy-compressed Parquet files to ADLS Gen2.
3. **Storage & Lakehouse Compute Tier (`ADLS Gen2` + `Azure Databricks`):**
   - **Bronze (`northwindstoragepro`):** Raw immutable Parquet files under `abfss://data@northwindstoragepro.dfs.core.windows.net/bronze/`.
   - **Silver (`northwindwps.silver`):** Standardized Delta Lake tables with null-key filtering, deduplication, and incremental `MERGE INTO` upserts.
   - **Gold (`northwindwps.gold`):** Curated star-schema Delta tables (`fact_customer_orders`, `shippers`, `employees`) optimized for BI queries.
4. **Consumption Tier (`Power BI`):** Connects directly to the Databricks Gold tables in `northwindwps` using a **Personal Access Token (PAT)** to power the **E-Commerce Customer Insight Dashboard (`E-COM`)**.

---

## 2. End-to-End Data Flow Diagram

```mermaid
sequenceDiagram
    autonumber
    participant TRG as ADF Trigger<br/>(DailyDataPull / WeeklyDataPull)
    participant ADF as ADF Pipeline<br/>(CopyDatafromSQLDB)
    participant KV as Azure Key Vault<br/>(ecomkeyvaultnorthwind)
    participant SQL as Azure SQL DB<br/>(northwindprodb/northwind)
    participant ADLS as ADLS Gen2 Bronze<br/>(northwindstoragepro)
    participant DBX as Azure Databricks<br/>(northwindwps)
    participant PBI as Power BI<br/>(E-COM Dashboard)

    TRG->>ADF: Trigger run with Pipelineschedule ("Daily" / "Weekly")
    ADF->>KV: Fetch secret "sqldbpwd" via AzureKeyVaultLS
    KV-->>ADF: Return database credential securely
    ADF->>SQL: Lookup active rows in dbo.ControlTable
    SQL-->>ADF: Return table metadata list
    loop ForEach Active Table
        alt LoadType == "INC"
            ADF->>SQL: Query MAX(WatermarkColumn) from SourceTable
            SQL-->>ADF: Return maxval
            ADF->>SQL: Extract rows WHERE WatermarkColumn > WatermarkValue
            SQL-->>ADF: Stream incremental delta rows
            ADF->>ADLS: Write timestamped Snappy Parquet to bronze/SinkTable/
            ADF->>SQL: UPDATE dbo.ControlTable SET WatermarkValue = maxval
        else LoadType == "FULL"
            ADF->>SQL: Execute SourceQuery (SELECT * FROM SourceTable)
            SQL-->>ADF: Stream full snapshot
            ADF->>ADLS: Overwrite Snappy Parquet at bronze/SinkTable.parquet
        end
    end
    DBX->>ADLS: Read Bronze Parquet via Access Connector (accessconnaa)
    DBX->>DBX: SilverLayer.py: Filter null keys, deduplicate, write/merge Delta
    DBX->>DBX: GoldLayer.py: Join customers & orders, publish Gold Delta tables
    PBI->>DBX: Authenticate via PAT & query northwindwps.gold.*
```

---

## 3. Architectural Decisions & Rationale

| Design Choice | Selected Implementation | Architectural Rationale |
| :--- | :--- | :--- |
| **Metadata-Driven Ingestion** | Single pipeline (`CopyDatafromSQLDB`) + `dbo.ControlTable` | Eliminates creating 13 separate copy pipelines; onboarding a new table requires only an `INSERT` into `dbo.ControlTable`. |
| **Hybrid Load Strategy** | `INC` (watermark on `OrderID`) for transactional tables; `FULL` for reference dimensions | Minimizes SQL DB I/O and network transfer on growing order tables while keeping small dimension tables (`Customers`, `Products`, `Shippers`, `Employees`) simple and consistent. |
| **Snappy Parquet in Bronze** | `ParquetDS` & `ParquetFullDS` with `snappy` compression | Preserves source data types, reduces ADLS Gen2 storage footprint, and provides fast columnar reads for Spark. |
| **Delta Lake in Silver & Gold** | 3-level catalog namespace (`northwindwps.silver.*`, `northwindwps.gold.*`) | Provides ACID transactions, schema enforcement, time travel, and efficient `MERGE` upserts. |
| **Centralized Secret & BI Auth** | Azure Key Vault (`ecomkeyvaultnorthwind`) + Databricks PAT | Keeps passwords out of ADF JSON definitions and isolates BI authentication to revocable Databricks tokens. |
