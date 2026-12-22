$ErrorActionPreference = "Stop"

Set-Location $PSScriptRoot

function Invoke-Checked {
    param(
        [string]$Command,
        [string[]]$Arguments
    )

    & $Command @Arguments

    if ($LASTEXITCODE -ne 0) {
        throw "$Command failed with exit code $LASTEXITCODE."
    }
}

function Find-Python {
    foreach ($Command in @("python", "py")) {
        if (Get-Command $Command -ErrorAction SilentlyContinue) {
            try {
                & $Command --version 2>$null | Out-Null

                if ($LASTEXITCODE -eq 0) {
                    return $Command
                }
            }
            catch {
                continue
            }
        }
    }

    throw "No working Python installation found."
}

function Add-InstalledMkcertToPath {
    if (Get-Command mkcert -CommandType Application -ErrorAction SilentlyContinue) {
        return
    }

    foreach ($Scope in @('User', 'Machine')) {
        $SavedPath = [Environment]::GetEnvironmentVariable('Path', $Scope)
        foreach ($Entry in $SavedPath -split ';') {
            $Directory = [Environment]::ExpandEnvironmentVariables($Entry.Trim().Trim('"'))
            if ($Directory -and (Test-Path -LiteralPath (Join-Path $Directory 'mkcert.exe') -PathType Leaf)) {
                $env:Path += ";$Directory"
                Write-Host "Added installed mkcert to this PowerShell session's PATH."
                return
            }
        }
    }
}

Write-Host "=== Cereal API Setup ===" -ForegroundColor Cyan
Add-InstalledMkcertToPath

# Check prerequisites
Write-Host "`nChecking prerequisites..."

$PythonCommand = Find-Python

if (-not (Get-Command SqlLocalDB -ErrorAction SilentlyContinue)) {
    throw "SQL Server LocalDB is not installed or available in PATH."
}

$Driver = Get-OdbcDriver -Name "ODBC Driver 17 for SQL Server" `
    -Platform "64-bit" -ErrorAction SilentlyContinue

if (-not $Driver) {
    throw "ODBC Driver 17 for SQL Server is not installed."
}

if (-not (Get-Command sqlcmd -ErrorAction SilentlyContinue)) {
    throw "sqlcmd is not installed or available in PATH."
}

Invoke-Checked $PythonCommand @("--version")

Write-Host "Prerequisites OK." -ForegroundColor Green

# Create virtual environment
Write-Host "`nSetting up Python environment..."

if (-not (Test-Path ".venv\Scripts\python.exe")) {
    Invoke-Checked $PythonCommand @("-m", "venv", ".venv")
}

$Python = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"

# Install dependencies
Write-Host "`nInstalling dependencies..."

Invoke-Checked $Python @(
    "-m", "pip", "install",
    "--disable-pip-version-check",
    "-r", "requirements.txt"
)

Write-Host "Python environment ready." -ForegroundColor Green

# Initialise database
Write-Host "`nInitialising database..."

Invoke-Checked "SqlLocalDB" @("start", "MSSQLLocalDB")

Invoke-Checked "sqlcmd" @(
    "-S", "(localdb)\MSSQLLocalDB",
    "-E",
    "-C",
    "-b",
    "-i", "backend\Database\DatabaseSetup.sql"
)

Write-Host "Database ready." -ForegroundColor Green

# Import initial dataset
Write-Host "`nChecking cereal data..."

$CerealCount = & sqlcmd `
    -S "(localdb)\MSSQLLocalDB" `
    -E -C -b `
    -d "CerealAPI" `
    -h -1 -W `
    -Q "SET NOCOUNT ON; SELECT COUNT(*) FROM dbo.Cereals;"

if ($LASTEXITCODE -ne 0) {
    throw "Failed to check cereal data."
}

$CerealCount = [int]($CerealCount -join "").Trim()

if ($CerealCount -eq 0) {
    Write-Host "Importing initial cereal dataset..."

    Invoke-Checked $Python @(
        "-m", "backend.Parsers.cereal_parser", "cereal.csv"
    )

    Write-Host "Dataset imported." -ForegroundColor Green
}
else {
    Write-Host "Database already contains $CerealCount cereals. Skipping import."
}

# Import product images
Write-Host "`nImporting product images..."

Invoke-Checked $Python @(
    "-m", "backend.Scripts.import_images"
)

Write-Host "Product images imported." -ForegroundColor Green

# Run automated tests
Write-Host "`nRunning automated tests..."

Invoke-Checked $Python @("-m", "pytest", "-v")

Write-Host "`n=== Setup completed successfully ===" -ForegroundColor Green

Write-Host "`nFor first-time HTTPS setup, run .\Setup-Https.ps1."
Write-Host "To launch CerealAPI, run .\Start.ps1."
Write-Host "Swagger UI: https://localhost:8000/docs"
