# Databricks notebook source
# MAGIC %md
# MAGIC # Gold Layer Curated Star Schema Modeling
# MAGIC - Builds `northwindwps.gold.fact_customer_orders` (preserving `CustomerID`)
# MAGIC - Publishes `northwindwps.gold.shippers` and `northwindwps.gold.employees`

# COMMAND ----------

silver_schema = "northwindwps.silver"
gold_schema = "northwindwps.gold"

spark.sql(f"CREATE SCHEMA IF NOT EXISTS {gold_schema}")

# COMMAND ----------

df_customers = spark.table(f"{silver_schema}.customers")
df_orders = spark.table(f"{silver_schema}.orders")

df_fact_customer_orders = (
    df_orders.alias("o")
    .join(df_customers.alias("c"), on="CustomerID", how="inner")
)

(
    df_fact_customer_orders.write.format("delta")
    .mode("overwrite")
    .option("overwriteSchema", "true")
    .saveAsTable(f"{gold_schema}.fact_customer_orders")
)

print(f"[GOLD] {gold_schema}.fact_customer_orders: {spark.table(f'{gold_schema}.fact_customer_orders').count()} rows")

# COMMAND ----------

df_shippers = spark.table(f"{silver_schema}.shippers")
(
    df_shippers.write.format("delta")
    .mode("overwrite")
    .option("overwriteSchema", "true")
    .saveAsTable(f"{gold_schema}.shippers")
)

df_employees = spark.table(f"{silver_schema}.employees")
(
    df_employees.write.format("delta")
    .mode("overwrite")
    .option("overwriteSchema", "true")
    .saveAsTable(f"{gold_schema}.employees")
)
