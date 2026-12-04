# Put the app on the internet for free, from this PC, using a Cloudflare quick tunnel (no account, no card).
#
#   .\scripts\go_public.ps1 -AdminEmail you@example.com
#
# What it does:
#   * uses a FRESH data folder (data-live), never the demo data, so no demo accounts or demo passwords are exposed
#   * ENV=prod  -> the free "dev top-up" is off, API docs are hidden
#   * SIGNUP_CREDITS=0 by default -> nobody gets free paid-for photos (change with -SignupCredits 1)
#   * starts the server on 127.0.0.1 and a tunnel that gives you a public https://<random>.trycloudflare.com address
#   * Ctrl+C stops both
#
# Without -Hostname the address changes every time you run it (quick tunnel, no account needed).
# With -Hostname app.yourdomain.com you get a FIXED address through a free Cloudflare named tunnel (needs your domain on
# Cloudflare and a one-time `cloudflared tunnel login`; see docs/DEPLOY-CLOUDFLARE.md).
# Either way the site is only up while this PC and this window are on.
param(
    [Parameter(Mandatory = $true)][string]$AdminEmail,
    [string]$UpiId = "",        # your UPI id (e.g. name@okhdfcbank): customers pay it, you add credits in Admin > Users
    [string]$Whatsapp = "",     # your WhatsApp number with country code (e.g. 919876543210): customers send the payment screenshot here
    [string]$Payee = "",        # name shown to the customer next to the UPI id
    [string]$Hostname = "",     # fixed address, e.g. app.yourdomain.com (named Cloudflare tunnel). Empty = random quick-tunnel address
    [string]$TunnelName = "zevar",
    [int]$Port = 8000,
    [int]$SignupCredits = 0,
    [switch]$NoTunnel   # start only the local server (used to test this script)
)

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root

$env:ENV = "prod"
$env:DATA_DIR = Join-Path $root "data-live"
Remove-Item Env:DB_PATH -ErrorAction SilentlyContinue   # the database goes inside DATA_DIR
$env:ADMIN_EMAILS = $AdminEmail
$env:SIGNUP_CREDITS = "$SignupCredits"
# The live site always uses the free cut-out renderer (never the fake "mock" one that .env may contain).
$env:PROVIDER = "cutout"
$env:PROVIDER_FALLBACK = ""
if ($UpiId) { $env:PAY_UPI_ID = $UpiId }
if ($Whatsapp) { $env:PAY_WHATSAPP = $Whatsapp }
if ($Payee) { $env:PAY_PAYEE = $Payee }
if (-not (Test-Path (Join-Path $root "models\isnet-general-use.onnx"))) {
    Write-Host "The matting model is missing. Run once:  python scripts/get_cutout_model.py" -ForegroundColor Yellow
    exit 1
}
if ($Hostname) { $env:PUBLIC_URL = "https://$Hostname" }   # used inside password-reset emails
if (-not $UpiId) { Write-Host "No -UpiId given: type it into Admin > Settings after you sign in, or customers cannot pay yet." -ForegroundColor Yellow }
New-Item -ItemType Directory -Force -Path $env:DATA_DIR | Out-Null

if (-not (Test-Path ".env") -and (Test-Path ".env.example")) { Copy-Item ".env.example" ".env" }

$logDir = Join-Path $env:DATA_DIR "logs"
New-Item -ItemType Directory -Force -Path $logDir | Out-Null
$apiLog = Join-Path $logDir "api.log"
$tunLog = Join-Path $logDir "tunnel.log"

$cf = (Get-Command cloudflared -ErrorAction SilentlyContinue).Source
if (-not $cf -and -not $NoTunnel) {
    Write-Host "cloudflared not found. Install it once with:  winget install Cloudflare.cloudflared" -ForegroundColor Yellow
    exit 1
}

$api = $null; $tun = $null
try {
    $api = Start-Process python -ArgumentList @("-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", "$Port") `
        -RedirectStandardOutput $apiLog -RedirectStandardError "$apiLog.err" -PassThru -WindowStyle Hidden
    $up = $false
    foreach ($i in 1..30) {
        Start-Sleep -Milliseconds 500
        try { if ((Invoke-WebRequest "http://127.0.0.1:$Port/api/health" -UseBasicParsing -TimeoutSec 2).StatusCode -eq 200) { $up = $true; break } } catch { }
    }
    if (-not $up) { throw "The server did not start. Look at $apiLog.err" }
    Write-Host "Server is running on http://127.0.0.1:$Port  (data folder: $($env:DATA_DIR))" -ForegroundColor Green

    if ($NoTunnel) { Write-Host "-NoTunnel: stopping after the check."; return }

    if ($Hostname) {
        # ---- fixed address: named Cloudflare tunnel ----
        $cred = Join-Path $env:USERPROFILE ".cloudflared\cert.pem"
        if (-not (Test-Path $cred)) {
            Write-Host "One-time step: run  cloudflared tunnel login  (a browser opens, pick the domain, approve), then run this script again." -ForegroundColor Yellow
            return
        }
        $found = (& $cf tunnel list --output json | ConvertFrom-Json) | Where-Object { $_.name -eq $TunnelName } | Select-Object -First 1
        if (-not $found) { & $cf tunnel create $TunnelName | Out-Null; $found = (& $cf tunnel list --output json | ConvertFrom-Json) | Where-Object { $_.name -eq $TunnelName } | Select-Object -First 1 }
        if (-not $found) { throw "Could not create the tunnel '$TunnelName'." }
        & $cf tunnel route dns --overwrite-dns $TunnelName $Hostname | Out-Null
        $cfg = Join-Path $env:DATA_DIR "tunnel.yml"
        @("tunnel: $($found.id)", "credentials-file: $(Join-Path $env:USERPROFILE ".cloudflared\$($found.id).json")",
          "ingress:", "  - hostname: $Hostname", "    service: http://127.0.0.1:$Port", "  - service: http_status:404") | Set-Content -Encoding ascii $cfg
        $tun = Start-Process $cf -ArgumentList @("tunnel", "--no-autoupdate", "--config", $cfg, "run", $TunnelName) `
            -RedirectStandardOutput $tunLog -RedirectStandardError "$tunLog.err" -PassThru -WindowStyle Hidden
        Start-Sleep -Seconds 6
        if ($tun.HasExited) { throw "The tunnel stopped. Look at $tunLog.err" }
        $url = "https://$Hostname"
    }
    else {
    $tun = Start-Process $cf -ArgumentList @("tunnel", "--no-autoupdate", "--url", "http://127.0.0.1:$Port") `
        -RedirectStandardOutput $tunLog -RedirectStandardError "$tunLog.err" -PassThru -WindowStyle Hidden
    $url = $null
    foreach ($i in 1..60) {
        Start-Sleep -Milliseconds 500
        foreach ($f in @("$tunLog.err", $tunLog)) {
            if (Test-Path $f) {
                $m = Select-String -Path $f -Pattern "https://[a-z0-9-]+\.trycloudflare\.com" -ErrorAction SilentlyContinue | Select-Object -First 1
                if ($m) { $url = $m.Matches[0].Value; break }
            }
        }
        if ($url) { break }
    }
    if (-not $url) { throw "No public address yet. Look at $tunLog.err" }
    }

    Write-Host ""
    Write-Host "  PUBLIC ADDRESS:  $url" -ForegroundColor Cyan
    Write-Host "  Admin sign-in:   create an account with $AdminEmail on that site, then open $url/admin.html"
    Write-Host "  Customers tap Buy credits -> pay your UPI id -> you press Approve in Admin > Orders."
    Write-Host ""
    Write-Host "Keep this window open. Press Ctrl+C to stop."
    while ($true) { Start-Sleep -Seconds 5; if ($api.HasExited) { throw "The server stopped. Look at $apiLog.err" } }
}
finally {
    foreach ($p in @($tun, $api)) { if ($p -and -not $p.HasExited) { Stop-Process -Id $p.Id -Force -ErrorAction SilentlyContinue } }
    Write-Host "Stopped."
}
