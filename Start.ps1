$ErrorActionPreference = 'Stop'

$python = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
$backendAddress = '127.0.0.1'
$backendPort = 8000
$apiUrl = "https://localhost:$backendPort/api"
$healthUrl = "$apiUrl/health"
$certificate = '.certs/localhost.pem'
$privateKey = '.certs/localhost-key.pem'

$healthProbe = @'
from contextlib import closing
import sys

from frontend.Services.api_client import ApiClient

with closing(ApiClient(sys.argv[1])) as api:
    response = api.client.get('/health', timeout=1.0)
    response.raise_for_status()
    sys.exit(response.json().get('message') != 'Welcome to the Cereal API!')
'@

function Test-CerealApiHealth {
    try {
        & $python -c $healthProbe $apiUrl 2>$null
        return $LASTEXITCODE -eq 0
    }
    catch {
        return $false
    }
}

if (-not (Test-Path -LiteralPath $python -PathType Leaf)) {
    throw 'The project virtual environment is missing. Run Setup.ps1 first.'
}

function Wait-CerealApiBackend {
    param([System.Diagnostics.Process]$Process)

    $startupTimer = [System.Diagnostics.Stopwatch]::StartNew()
    while ($true) {
        if ($Process.HasExited) {
            throw "The backend exited during startup. Check the installed dependencies and whether port $backendPort is already in use."
        }

        if (Test-CerealApiHealth) {
            return
        }

        if ($startupTimer.Elapsed.TotalSeconds -ge 15) {
            throw "The backend did not become ready at $healthUrl within 15 seconds."
        }

        Start-Sleep -Milliseconds 200
    }
}

$backendProcess = $null
Push-Location -LiteralPath $PSScriptRoot
try {
    if (Test-CerealApiHealth) {
        Write-Host "CerealAPI is already running at $apiUrl."
    }
    else {
        if (-not (Test-Path -LiteralPath $certificate -PathType Leaf) -or
            -not (Test-Path -LiteralPath $privateKey -PathType Leaf)) {
            throw 'The local HTTPS certificate or key is missing. Run Setup-Https.ps1 first.'
        }

        $backendProcess = Start-Process -FilePath $python -ArgumentList @(
            '-m', 'uvicorn', 'backend.main:app',
            '--host', $backendAddress, '--port', $backendPort,
            '--ssl-certfile', $certificate, '--ssl-keyfile', $privateKey
        ) -WorkingDirectory $PSScriptRoot -WindowStyle Hidden -PassThru

        Wait-CerealApiBackend -Process $backendProcess
        Write-Host "CerealAPI backend is ready at $healthUrl."
    }

    & $python -m frontend.main
    if ($LASTEXITCODE -ne 0) {
        throw "The CerealAPI desktop app exited with code $LASTEXITCODE."
    }
}
finally {
    Pop-Location
    if ($null -ne $backendProcess) {
        try {
            if (-not $backendProcess.HasExited) {
                # The Windows virtual environment launcher can spawn Python as a child.
                & taskkill.exe /PID $backendProcess.Id /T /F | Out-Null
            }
        }
        finally {
            $backendProcess.Dispose()
        }
    }
}
