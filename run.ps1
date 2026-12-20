# Start Zevar Studio locally: API on http://127.0.0.1:8000 (and optionally Next.js UI on http://localhost:3000)
param(
    [int]$Port = 8000,
    [switch]$Reload,
    [switch]$WithWeb
)

Set-Location -Path $PSScriptRoot
if (-not (Test-Path ".env") -and (Test-Path ".env.example")) {
    Copy-Item ".env.example" ".env"
    Write-Host "Created .env from .env.example (local SQLite mode)."
}

if ($WithWeb) {
    Start-Process pwsh -ArgumentList "-NoExit", "-Command", "Set-Location '$PSScriptRoot'; npm --prefix apps/web run dev"
    Write-Host "Started Next.js UI on http://localhost:3000"
}

$args = @("-m", "uvicorn", "app.main:app", "--app-dir", "apps/api", "--host", "127.0.0.1", "--port", $Port)
if ($Reload) { $args += "--reload" }
python @args
