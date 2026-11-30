# Databricks notebook source
# MAGIC %md
# MAGIC # Silver Layer Ingestion, Data Quality & Delta Upserts
# MAGIC - Reads Bronze Snappy Parquet files from `northwindstoragepro`
# MAGIC - Applies primary/composite key null filtering and deduplication
# MAGIC - Upserts incremental tables (`orders`, `orderdetails`) via Delta `MERGE`
# MAGIC - Overwrites full-snapshot dimension/reference tables in `northwindwps.silver`

# COMMAND ----------

from delta.tables import DeltaTable
from pyspark.sql import functions as F

bronze_path = "abfss://data@northwindstoragepro.dfs.core.windows.net/bronze"
silver_schema = "northwindwps.silver"

spark.sql(f"CREATE SCHEMA IF NOT EXISTS {silver_schema}")

# COMMAND ----------

# Primary / composite key definitions per table
inc_table_keys = {
    "orders": ["OrderID"],
    "orderdetails": ["OrderID", "ProductID"],
}

full_table_keys = {
    "products": ["ProductID"],
    "region": ["RegionID"],
    "shippers": ["ShipperID"],
    "suppliers": ["SupplierID"],
    "customers": ["CustomerID"],
    "employees": ["EmployeeID"],
    "categories": ["CategoryID"],
    "territories": ["TerritoryID"],
    "employeeterritories": ["EmployeeID", "TerritoryID"],
}

# COMMAND ----------

# Process Incremental Tables with Data Quality + Delta MERGE
for table, keys in inc_table_keys.items():
    raw_df = spark.read.parquet(f"{bronze_path}/{table}")
    clean_df = raw_df.dropna(subset=keys).dropDuplicates(keys)

    target_table = f"{silver_schema}.{table}"
    if spark.catalog.tableExists(target_table):
        merge_cond = " AND ".join([f"target.{k} = source.{k}" for k in keys])
        delta_tbl = DeltaTable.forName(spark, target_table)
        (
            delta_tbl.alias("target")
            .merge(clean_df.alias("source"), merge_cond)
            .whenMatchedUpdateAll()
            .whenNotMatchedInsertAll()
            .execute()
        )
    else:
        (
            clean_df.write.format("delta")
            .mode("overwrite")
            .option("overwriteSchema", "true")
            .saveAsTable(target_table)
        )

    print(f"[SILVER INC] {target_table}: {spark.table(target_table).count()} total rows")

# COMMAND ----------

# Process Full-Snapshot Tables with Data Quality + Overwrite
for table, keys in full_table_keys.items():
    raw_df = spark.read.parquet(f"{bronze_path}/{table}.parquet")
    clean_df = raw_df.dropna(subset=keys).dropDuplicates(keys)

    target_table = f"{silver_schema}.{table}"
    (
        clean_df.write.format("delta")
        .mode("overwrite")
        .option("overwriteSchema", "true")
        .saveAsTable(target_table)
    )

    print(f"[SILVER FULL] {target_table}: {spark.table(target_table).count()} total rows")
