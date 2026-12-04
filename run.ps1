# Start the website + API on http://127.0.0.1:8000
param([int]$Port = 8000, [switch]$Reload)

Set-Location -Path $PSScriptRoot
if (-not (Test-Path ".env") -and (Test-Path ".env.example")) {
    Copy-Item ".env.example" ".env"
    Write-Host "Created .env from .env.example (demo mode: no API keys needed)."
}
$args = @("-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", $Port)
if ($Reload) { $args += "--reload" }
python @args
