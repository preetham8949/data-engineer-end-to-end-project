# 08. Monitoring and Troubleshooting Guide

## 1. Monitoring Checkpoints

| Layer | Monitoring Tool | Key Metrics & Health Checks |
| :--- | :--- | :--- |
| **ADF Ingestion** | ADF Monitor (`Pipeline runs` & `Trigger runs`) | Check `Lookup1` row count, `ForEach1` iteration success, `IncLoad` rows copied, and `Script1` watermark update status. |
| **SQL Control Table** | Azure SQL Query Editor (`dbo.ControlTable`) | Verify `WatermarkValue` advances after each `Daily` run (`Orders` and `OrderDetails`) and `ModifiedDate` reflects the latest run. |
| **ADLS Gen2 Bronze** | Azure Storage Explorer / Portal Metrics | Verify `<SinkTable>.parquet` timestamps for `FULL` tables and new UTC-timestamped files under `bronze/orders/` and `bronze/orderdetails/`. |
| **Databricks Silver/Gold** | Databricks Workflows & Spark UI | Monitor `SilverLayer` null/duplicate drop metrics, Delta `MERGE` row counts (`num_target_rows_inserted` / `updated`), and `GoldLayer` output row counts. |
| **Power BI** | Power BI Service dataset settings & report load | Confirm visuals load from Databricks and check the PAT expiration date before the token expires. |

---

## 2. Troubleshooting Runbook

| Symptom / Failure Mode | Likely Cause | Resolution |
| :--- | :--- | :--- |
| `IncLoad` fails with invalid column name or SQL syntax error | `WatermarkColumn` or `SourceTable` value in `dbo.ControlTable` does not match the source table | Correct the row in `dbo.ControlTable`; expressions use `@item().WatermarkColumn` and `dbo.@{item().SourceTable}`. |
| Same `OrderID` range is re-copied on every run | `Script1` did not run or `WatermarkValue` was not updated | Check `Script1` status in ADF Monitor and confirm `WatermarkValue` advances in `dbo.ControlTable`. |
| Lookup/Key Vault activity fails with access denied | ADF managed identity lacks access to `ecomkeyvaultnorthwind` | Assign `Key Vault Secrets User` to `datafactorynorthwind` on the vault. |
| Silver notebook fails with path not found | Bronze folder or `<table>.parquet` file does not exist yet | Run the ADF pipeline for the matching schedule (`Daily` / `Weekly`) and confirm files in `bronze/`. |
| Historical incremental orders missing in Silver | Incremental table written with overwrite instead of merge | Keep `orders` and `orderdetails` on Delta `MERGE INTO` upserts keyed on `OrderID` / `OrderID + ProductID`. |
| Power BI shows `401 Unauthorized` | Databricks Personal Access Token (PAT) expired or was revoked | Generate a new PAT in the Databricks workspace and update credentials in Power BI Service dataset settings. |

---

## 3. Run Benchmarks

| Execution Checkpoint | Observed Metric | Evidence Screenshot |
| :--- | :--- | :--- |
| **Pipeline Run (`CopyDatafromSQLDB`)** | Status: `Succeeded` (12/12 child activities completed in ~46s) | `screenshots/09_ADF_Pipeline_Success_Run.png` |
| **Incremental Copy (`IncLoad`)** | `2,155` rows read / `2,155` rows written (`73.27 KB` -> `21.114 KB` Snappy Parquet in `19s`, `4 DIUs`) | `screenshots/10_ADF_Pipeline_Success_Run_Count.png` |
| **Silver Layer (`northwindwps.silver`)** | All `11` active Northwind tables materialized as managed Delta tables | `screenshots/12_Silver_Layer_Databricks_Catalog.png` |
| **Gold Layer (`northwindwps.gold`)** | `fact_customer_orders` (`831` rows), `employees`, and `shippers` published | `screenshots/13_Gold_Layer_Databricks_Catalog.png` |
| **Power BI Dashboard (`E-COM`)** | `831` total orders (`31` filtered for *Ernst Handel*); `100%` carrier reconciliation | `screenshots/14_Final_E_Com_Powerbi_Dashboard1.png`, `15_Final_E_Com_Powerbi_Dashboard2.png` |
