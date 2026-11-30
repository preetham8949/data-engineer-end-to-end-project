# 02. Azure Data Factory Technical Documentation

## 1. Factory Configuration Overview

- **Factory Name:** `datafactorynorthwind`
- **Resource Group:** `ecomproject`
- **Region:** `centralindia`
- **Core Pipeline:** `CopyDatafromSQLDB`

---

## 2. Linked Services

| Linked Service | Connector Type | Endpoint / Target | Authentication Mechanism |
| :--- | :--- | :--- | :--- |
| `AzureKeyVaultLS` | `AzureKeyVault` | `https://ecomkeyvaultnorthwind.vault.azure.net/` | ADF System-Assigned Managed Identity |
| `AzureSqlDatabaseLS` | `AzureSqlDatabase` | Server: `northwindprodb.database.windows.net`<br/>Database: `northwind` | SQL Authentication (`dbadmin`) with password retrieved dynamically from `AzureKeyVaultLS` secret `sqldbpwd` (`encrypt: mandatory`) |
| `AzureDataLakeStorage1` | `AzureBlobFS` | `https://northwindstoragepro.dfs.core.windows.net` | Managed Identity / Storage Account RBAC (`Storage Blob Data Contributor`) |

---

## 3. Datasets

| Dataset Name | Type | Linked Service | Parameters | Dynamic Path & File Expression | Compression |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `AzureSqlTableDS` | `AzureSqlTable` | `AzureSqlDatabaseLS` | None | Query-driven (`sqlReaderQuery` supplied by pipeline activities) | N/A |
| `ParquetDS` | `Parquet` | `AzureDataLakeStorage1` | `FileName` (`string`) | Container: `data`<br/>Folder: `@concat('bronze/', dataset().FileName)`<br/>File: `@concat(utcNow(), '.parquet')` | `snappy` |
| `ParquetFullDS` | `Parquet` | `AzureDataLakeStorage1` | `FileName` (`string`) | Container: `data`<br/>Folder: `bronze`<br/>File: `@concat(dataset().FileName, '.parquet')` | `snappy` |

---

## 4. Pipeline Specification: `CopyDatafromSQLDB`

### Pipeline Parameters
- `Pipelineschedule` (`String`): Filters active metadata rows (`"Daily"` or `"Weekly"`).

### Activity Execution Flow

1. **`Lookup1` (`Lookup` Activity)**
   - **Purpose:** Fetches all active table configurations matching the trigger schedule.
   - **Query:**
     ```sql
     SELECT * FROM dbo.ControlTable
     WHERE IsActive = 1
       AND PipelineSchedule = '@{pipeline().parameters.Pipelineschedule}'
     ```
   - **Settings:** `firstRowOnly: false`, `isolationLevel: ReadCommitted`, `queryTimeout: 00:10:00`.

2. **`ForEach1` (`ForEach` Activity)**
   - **Purpose:** Iterates over `@activity('Lookup1').output.value`.
   - **Concurrency:** Default (parallel) execution; each table writes to an isolated sink path and updates only its own `ControlTable` row. Set `isSequential: true` when debugging or throttling a small SQL tier.

3. **`If Condition1` (`IfCondition` Activity)**
   - **Expression:** `@equals(item().LoadType, 'INC')`
   - **True Branch (Incremental Load):**
     1. **`GetMaxWaterMarkValue` (`Lookup`):** Executes `SELECT COALESCE(MAX(@{item().WatermarkColumn}), 0) AS maxval FROM dbo.@{item().SourceTable}` to capture the upper bound of the current batch.
     2. **`IncLoad` (`Copy`):** Extracts incremental rows (`SELECT * FROM dbo.@{item().SourceTable} WHERE @{item().WatermarkColumn} > @{item().WatermarkValue} AND @{item().WatermarkColumn} <= @{activity('GetMaxWaterMarkValue').output.value[0].maxval}`) and sinks to `ParquetDS` (`FileName = @item().SinkTable`).
     3. **`Script1` (`Script`):** Updates `dbo.ControlTable` using parameterized SQL (`UPDATE dbo.ControlTable SET WatermarkValue = @watermarkValue, ModifiedDate = GETDATE() WHERE SourceTable = @tableName`) only after `IncLoad` succeeds.
   - **False Branch (Full Load):**
     1. **`Copy data1` (`Copy`):** Executes `@item().SourceQuery` with `ReadUncommitted` isolation and writes a full Snappy Parquet file via `ParquetFullDS` (`FileName = @item().SinkTable`).

---

## 5. Triggers

| Trigger Name | Type | Target Pipeline | Parameter Passed | Recurrence & Time Zone |
| :--- | :--- | :--- | :--- | :--- |
| `DailyDataPull` | `ScheduleTrigger` | `CopyDatafromSQLDB` | `Pipelineschedule = "Daily"` | Every 1 Day at `00:00` (`India Standard Time`) |
| `WeeklyDataPull` | `ScheduleTrigger` | `CopyDatafromSQLDB` | `Pipelineschedule = "Weekly"` | Every 1 Week (`India Standard Time`) (Sunday, `01:00`; see `adf/trigger/WeeklyDataPull.json`) |
