USE master;
GO

DECLARE @Reset BIT = 0; -- Set to 1 to reset the database, 0 to keep existing data

IF @Reset = 1 AND DB_ID(N'CerealAPI') IS NOT NULL
BEGIN
    ALTER DATABASE CerealAPI
        SET SINGLE_USER WITH ROLLBACK IMMEDIATE;

    DROP DATABASE CerealAPI;
END;

IF DB_ID(N'CerealAPI') IS NULL
BEGIN
    CREATE DATABASE CerealAPI;
END;
GO

USE CerealAPI;
GO

-- =============================================
-- Manufacturers
-- =============================================

IF OBJECT_ID(N'dbo.Manufacturers', N'U') IS NULL
BEGIN
    CREATE TABLE dbo.Manufacturers
    (
        ManufacturerID INT IDENTITY(1,1) PRIMARY KEY,
        Code CHAR(1) NOT NULL UNIQUE,
        Name NVARCHAR(100) NOT NULL UNIQUE
    );
END;
GO

-- =============================================
-- CerealTypes
-- =============================================

IF OBJECT_ID(N'dbo.CerealTypes', N'U') IS NULL
BEGIN
    CREATE TABLE dbo.CerealTypes
    (
        CerealTypeID INT IDENTITY(1,1) PRIMARY KEY,
        Code CHAR(1) NOT NULL UNIQUE,
        Name NVARCHAR(50) NOT NULL UNIQUE
    );
END;
GO

-- =============================================
-- Cereals
-- =============================================

IF OBJECT_ID(N'dbo.Cereals', N'U') IS NULL
BEGIN
    CREATE TABLE dbo.Cereals
    (
        CerealID INT IDENTITY(1,1) PRIMARY KEY,
        ManufacturerID INT NOT NULL,
        CerealTypeID INT NOT NULL,
        Name NVARCHAR(150) NOT NULL,
        Calories INT NOT NULL,
        Protein INT NOT NULL,
        Fat INT NOT NULL,
        Sodium INT NOT NULL,
        Fiber DECIMAL(6,2) NOT NULL,
        Carbohydrates DECIMAL(6,2) NULL,
        Sugars INT NULL,
        Potassium INT NULL,
        Vitamins INT NOT NULL,
        Shelf TINYINT NOT NULL,
        Weight DECIMAL(6,2) NOT NULL,
        Cups DECIMAL(6,2) NOT NULL,
        Rating DECIMAL(9,6) NOT NULL,
        ImageFilename NVARCHAR(255) NULL,

        CONSTRAINT FK_Cereals_Manufacturers
            FOREIGN KEY (ManufacturerID)
            REFERENCES dbo.Manufacturers(ManufacturerID),

        CONSTRAINT FK_Cereals_CerealTypes
            FOREIGN KEY (CerealTypeID)
            REFERENCES dbo.CerealTypes(CerealTypeID),

        CONSTRAINT CK_Cereals_NutritionalValues
            CHECK (
                Calories >= 0
                AND Protein >= 0
                AND Fat >= 0
                AND Sodium >= 0
                AND Fiber >= 0
                AND Carbohydrates >= 0
                AND Sugars >= 0
                AND Potassium >= 0
                AND Vitamins >= 0
            ),

        CONSTRAINT CK_Cereals_Shelf
            CHECK (Shelf BETWEEN 1 AND 3),

        CONSTRAINT CK_Cereals_ServingSize
            CHECK (Weight > 0 AND Cups > 0),

        CONSTRAINT CK_Cereals_Rating
            CHECK (Rating >= 0),

        CONSTRAINT UQ_Cereals_Manufacturer_Name
            UNIQUE (ManufacturerID, Name)
    );
END;
GO

IF COL_LENGTH(N'dbo.Cereals', N'ImageFilename') IS NULL
BEGIN
    ALTER TABLE dbo.Cereals
        ADD ImageFilename NVARCHAR(255) NULL;
END;
GO

-- =============================================
-- Users
-- =============================================

IF OBJECT_ID(N'dbo.Users', N'U') IS NULL
BEGIN
    CREATE TABLE dbo.Users
    (
        UserID INT IDENTITY(1,1) PRIMARY KEY,
        Username NVARCHAR(100) NOT NULL UNIQUE,
        PasswordHash NVARCHAR(255) NOT NULL
    );
END;
GO

-- =============================================
-- AuthSessions
-- =============================================

IF OBJECT_ID(N'dbo.AuthSessions', N'U') IS NULL
BEGIN
    CREATE TABLE dbo.AuthSessions
    (
        TokenDigest BINARY(32) PRIMARY KEY,
        UserID INT NOT NULL,
        ExpiresAt DATETIME2 NOT NULL,

        CONSTRAINT FK_AuthSessions_Users
            FOREIGN KEY (UserID) REFERENCES dbo.Users(UserID) ON DELETE CASCADE
    );

    CREATE INDEX IX_AuthSessions_ExpiresAt ON dbo.AuthSessions (ExpiresAt);
END;
GO

-- =============================================
-- Seed Manufacturers
-- =============================================

INSERT INTO dbo.Manufacturers (Code, Name)
SELECT Source.Code, Source.Name
FROM
(
    VALUES
        ('A', 'American Home Food Products'),
        ('G', 'General Mills'),
        ('K', 'Kelloggs'),
        ('N', 'Nabisco'),
        ('P', 'Post'),
        ('Q', 'Quaker Oats'),
        ('R', 'Ralston Purina')
) AS Source(Code, Name)
WHERE NOT EXISTS
(
    SELECT 1
    FROM dbo.Manufacturers AS M
    WHERE M.Code = Source.Code
);
GO

-- =============================================
-- Seed CerealTypes
-- =============================================

INSERT INTO dbo.CerealTypes (Code, Name)
SELECT Source.Code, Source.Name
FROM
(
    VALUES
        ('C', 'Cold'),
        ('H', 'Hot')
) AS Source(Code, Name)
WHERE NOT EXISTS
(
    SELECT 1
    FROM dbo.CerealTypes AS CT
    WHERE CT.Code = Source.Code
);
GO
