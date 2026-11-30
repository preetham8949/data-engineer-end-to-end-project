-- ============================================================================
-- Metadata Control Table DDL & Seed Data for Northwind Ingestion Pipeline
-- Target Database: northwind (Server: northwindprodb.database.windows.net)
-- ============================================================================

IF OBJECT_ID('dbo.ControlTable', 'U') IS NULL
BEGIN
    CREATE TABLE dbo.ControlTable
    (
        ControlID        INT IDENTITY(1,1) PRIMARY KEY,
        SourceTable      VARCHAR(100)  NOT NULL,
        SinkTable        VARCHAR(100)  NOT NULL,
        LoadType         VARCHAR(50)   NOT NULL CHECK (LoadType IN ('INC', 'FULL')),
        WatermarkColumn  VARCHAR(100)  NULL,
        WatermarkValue   VARCHAR(100)  NULL,
        SourceQuery      NVARCHAR(MAX) NULL,
        PipelineSchedule VARCHAR(50)   NOT NULL,
        IsActive         BIT           NOT NULL DEFAULT 1,
        ModifiedDate     DATETIME      NOT NULL DEFAULT GETDATE()
    );
END;
GO

INSERT INTO dbo.ControlTable
(
    SourceTable,
    SinkTable,
    LoadType,
    WatermarkColumn,
    WatermarkValue,
    SourceQuery,
    PipelineSchedule,
    IsActive
)
VALUES
    ('Orders',               'orders',               'INC',  'OrderID', '0',  NULL,                                   'Daily',  1),
    ('OrderDetails',         'orderdetails',         'INC',  'OrderID', '0',  NULL,                                   'Daily',  1),
    ('Products',             'products',             'FULL', NULL,      NULL, 'SELECT * FROM dbo.Products',           'Weekly', 1),
    ('Region',               'region',               'FULL', NULL,      NULL, 'SELECT * FROM dbo.Region',             'Weekly', 1),
    ('Shippers',             'shippers',             'FULL', NULL,      NULL, 'SELECT * FROM dbo.Shippers',           'Weekly', 1),
    ('Suppliers',            'suppliers',            'FULL', NULL,      NULL, 'SELECT * FROM dbo.Suppliers',          'Weekly', 1),
    ('Territories',          'territories',          'FULL', NULL,      NULL, 'SELECT * FROM dbo.Territories',        'Weekly', 1),
    ('Categories',           'categories',           'FULL', NULL,      NULL, 'SELECT * FROM dbo.Categories',         'Weekly', 1),
    ('CustomerCustomerDemo', 'customercustomerdemo', 'FULL', NULL,      NULL, 'SELECT * FROM dbo.CustomerCustomerDemo', 'Weekly', 0),
    ('CustomerDemographics', 'customerdemographics', 'FULL', NULL,      NULL, 'SELECT * FROM dbo.CustomerDemographics', 'Weekly', 0),
    ('Customers',            'customers',            'FULL', NULL,      NULL, 'SELECT * FROM dbo.Customers',          'Daily',  1),
    ('Employees',            'employees',            'FULL', NULL,      NULL, 'SELECT * FROM dbo.Employees',          'Weekly', 1),
    ('EmployeeTerritories',  'employeeterritories',  'FULL', NULL,      NULL, 'SELECT * FROM dbo.EmployeeTerritories',  'Weekly', 1);
GO
