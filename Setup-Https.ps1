$ErrorActionPreference = 'Stop'

$mkcert = Get-Command mkcert -CommandType Application -ErrorAction SilentlyContinue
if (-not $mkcert) {
    throw 'mkcert was not found on PATH. Install it and open a new PowerShell window.'
}

$certificateDirectory = Join-Path $PSScriptRoot '.certs'
$certificate = Join-Path $certificateDirectory 'localhost.pem'
$privateKey = Join-Path $certificateDirectory 'localhost-key.pem'

Write-Host 'Installing the mkcert local CA in the Windows trust store.'
& $mkcert.Source -install
if ($LASTEXITCODE -ne 0) {
    throw "mkcert could not install the local CA (exit code $LASTEXITCODE)."
}

New-Item -ItemType Directory -Path $certificateDirectory -Force | Out-Null
& $mkcert.Source -cert-file $certificate -key-file $privateKey localhost
if ($LASTEXITCODE -ne 0) {
    throw "mkcert could not generate the localhost certificate (exit code $LASTEXITCODE)."
}

Write-Host 'From the repository root, start the HTTPS backend with:'
Write-Host '.\.venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8000 --ssl-certfile .certs/localhost.pem --ssl-keyfile .certs/localhost-key.pem'
Write-Host 'Health check: https://localhost:8000/api/health'
