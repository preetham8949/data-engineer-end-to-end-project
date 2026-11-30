# 09. Security and Governance Documentation

## 1. Secret Management & Zero-Hardcoded-Credentials Policy

- **Azure Key Vault (`ecomkeyvaultnorthwind`):** All database credentials (`sqldbpwd`) are stored centrally in Key Vault and retrieved at runtime by `datafactorynorthwind` via `AzureKeyVaultLS`. No passwords, connection strings, or SAS tokens exist in source control.
- **ADF Secure Logging:** `secureInput` and `secureOutput` should be enabled on credential-touching activities in production environments to prevent secret leakage into ADF run diagnostics.
- **Power BI PAT Governance:**
  - Power BI authenticates to `northwindwps` using a Databricks **Personal Access Token (PAT)**.
  - **Best Practices:** Enforce maximum PAT lifetime policies (e.g., 90 days) in Databricks Admin Settings, scope the token to a dedicated BI identity, and store the token only in Power BI Desktop's encrypted credential manager / Power BI Service dataset settings (never in Git).

---

## 2. Identity & Access Control (RBAC)

| Principal / Resource | Target Resource | Assigned Role / Access Pattern |
| :--- | :--- | :--- |
| `datafactorynorthwind` (Managed Identity) | `ecomkeyvaultnorthwind` | `Key Vault Secrets User` (read-only access to `sqldbpwd`) |
| `datafactorynorthwind` (Managed Identity) | `northwindstoragepro` | `Storage Blob Data Contributor` (write Bronze Parquet files) |
| `accessconnaa` (Access Connector) | `northwindstoragepro` | `Storage Blob Data Contributor` (read Bronze Parquet, manage storage access) |
| Databricks BI Identity / User | `northwindwps.gold.*` | `USE CATALOG`, `USE SCHEMA`, and `SELECT` on Gold tables only (least-privilege read access for Power BI) |

---

## 3. Repository Hygiene

1. **No account identifiers:** Subscription IDs, account email addresses, and session or diagnostic IDs are not included in documents, JSON files, or screenshots.
2. **No customer data files:** Raw `.bacpac` backups and `.pbix` binaries (which contain customer addresses and phone numbers) are excluded via `.gitignore`.
3. **Non-secret configuration only:** The repository contains only resource names and endpoints (`northwindprodb.database.windows.net`, `northwindstoragepro.dfs.core.windows.net`, `ecomkeyvaultnorthwind.vault.azure.net`).
