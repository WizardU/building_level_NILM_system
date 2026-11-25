# Portable environment setup for the NILM package.
# Usage examples:
#   powershell -ExecutionPolicy Bypass -File setup\portable_setup.ps1 -Check
#   powershell -ExecutionPolicy Bypass -File setup\portable_setup.ps1 -Backend
#   powershell -ExecutionPolicy Bypass -File setup\portable_setup.ps1 -ML -TorchCpu
#   powershell -ExecutionPolicy Bypass -File setup\portable_setup.ps1 -Web
#   powershell -ExecutionPolicy Bypass -File setup\portable_setup.ps1 -Mobile
#   powershell -ExecutionPolicy Bypass -File setup\portable_setup.ps1 -Backend -ML -Web -Mobile
param(
    [switch]$Backend,
    [switch]$ML,
    [switch]$Web,
    [switch]$Mobile,
    [switch]$TorchCpu,
    [switch]$Check
)

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root

function Write-Step([string]$Message) {
    Write-Host "`n==> $Message" -ForegroundColor Cyan
}

function Test-PythonVersion([string]$Cmd, [string[]]$ArgList) {
    $old = $ErrorActionPreference
    $ErrorActionPreference = "SilentlyContinue"
    try {
        $out = & $Cmd @($ArgList + @("-c", "import sys; print(sys.version_info[0]*100+sys.version_info[1])")) 2>$null
        if ($LASTEXITCODE -eq 0 -and $out) {
            $num = 0
            $text = ([string]($out | Select-Object -Last 1)).Trim()
            if ([int]::TryParse($text, [ref]$num) -and $num -ge 310) { return $num }
        }
    } catch {
        # probe failed: try the next launcher
    } finally {
        $ErrorActionPreference = $old
    }
    return 0
}

function Resolve-Python {
    if (Get-Command python -ErrorAction SilentlyContinue) {
        if ((Test-PythonVersion "python" @()) -ge 310) {
            return @{ Cmd = "python"; Args = @() }
        }
    }
    if (Get-Command py -ErrorAction SilentlyContinue) {
        foreach ($ver in @("-3.12", "-3")) {
            if ((Test-PythonVersion "py" @($ver)) -ge 310) {
                return @{ Cmd = "py"; Args = @($ver) }
            }
        }
    }
    throw "Python 3.10+ not found. Install Python 3.12 and add it to PATH (or install the 'py' launcher)."
}

function New-Venv([string]$RelativeDir) {
    $venv = Join-Path $Root $RelativeDir
    $pythonExe = Join-Path $venv "Scripts\python.exe"
    if (Test-Path $pythonExe) {
        Write-Host "reuse $RelativeDir\.venv"
        return $pythonExe
    }
    $py = Resolve-Python
    Write-Host "creating $RelativeDir\.venv"
    & $py.Cmd @($py.Args + @("-m", "venv", $venv))
    if ($LASTEXITCODE -ne 0) { throw "venv creation failed for $RelativeDir" }
    return $pythonExe
}

function Node-Version {
    if (-not (Get-Command node -ErrorAction SilentlyContinue)) { throw "Node.js not found. Install Node 22.12+ (mobile) or 18+ (web)." }
    $raw = (& node --version).Trim()
    $ver = $raw.TrimStart("v")
    return [version]$ver
}

function Install-Backend {
    Write-Step "Backend: virtualenv + pip requirements"
    $python = New-Venv "NILM\backend"
    & $python -m pip install --upgrade pip
    & $python -m pip install -r (Join-Path $Root "NILM\backend\requirements.txt")
    if ($LASTEXITCODE -ne 0) { throw "backend pip install failed" }
    Write-Host "backend ready: NILM\backend\.venv" -ForegroundColor Green
}

function Install-ML {
    Write-Step "ML: virtualenv + torch + requirements"
    $python = New-Venv "NILM\ml"
    & $python -m pip install --upgrade pip
    if ($TorchCpu) {
        Write-Host "installing CPU-only torch"
        & $python -m pip install torch --index-url https://download.pytorch.org/whl/cpu
        if ($LASTEXITCODE -ne 0) { throw "CPU torch install failed" }
    } else {
        Write-Host "installing torch from default index (for CUDA, install torch manually first)"
    }
    & $python -m pip install -r (Join-Path $Root "NILM\ml\requirements.txt")
    if ($LASTEXITCODE -ne 0) { throw "ML pip install failed" }
    Write-Host "ML ready: NILM\ml\.venv" -ForegroundColor Green
}

function Install-Web {
    Write-Step "Web: npm dependencies"
    $ver = Node-Version
    if ($ver -lt [version]"16.0") { throw "Web needs Node >= 16 (found $ver)" }
    Push-Location (Join-Path $Root "NILM\web")
    try {
        if (Test-Path "package-lock.json") { npm ci } else { npm install }
        if ($LASTEXITCODE -ne 0) { throw "npm install failed for web" }
    } finally { Pop-Location }
    Write-Host "web ready: NILM\web\node_modules" -ForegroundColor Green
}

function Install-Mobile {
    Write-Step "Mobile H5: npm dependencies"
    $ver = Node-Version
    if ($ver -lt [version]"22.12") { throw "uni-app needs Node >= 22.12 (found $ver)" }
    Push-Location (Join-Path $Root "NILM\mobile")
    try {
        if (Test-Path "package-lock.json") { npm ci } else { npm install }
        if ($LASTEXITCODE -ne 0) { throw "npm install failed for mobile" }
    } finally { Pop-Location }
    Write-Host "mobile ready: NILM\mobile\node_modules" -ForegroundColor Green
}

function Run-Check {
    Write-Step "Package self check"
    $py = Resolve-Python
    & $py.Cmd @($py.Args + @((Join-Path $Root "setup\portable_check.py")))
    if ($LASTEXITCODE -ne 0) { throw "portable_check failed" }
}

if (-not ($Backend -or $ML -or $Web -or $Mobile -or $Check)) {
    Write-Host "NILM portable setup" -ForegroundColor Cyan
    Write-Host "  -Check    verify package contents (recommended first)"
    Write-Host "  -Backend  create NILM\backend\.venv and install requirements"
    Write-Host "  -ML       create NILM\ml\.venv and install requirements (-TorchCpu for CPU-only torch)"
    Write-Host "  -Web      npm install/ci for NILM\web"
    Write-Host "  -Mobile   npm install/ci for NILM\mobile (Node >= 22.12)"
    Write-Host "`nExample: powershell -ExecutionPolicy Bypass -File setup\portable_setup.ps1 -Check -Backend"
    Run-Check
    exit 0
}

if ($Check) { Run-Check }
if ($Backend) { Install-Backend }
if ($ML) { Install-ML }
if ($Web) { Install-Web }
if ($Mobile) { Install-Mobile }

Write-Host "`nDone." -ForegroundColor Green
Write-Host "Next steps:"
Write-Host "  cd NILM\backend; .\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000"
Write-Host "  cd NILM; .\backend\.venv\Scripts\python.exe scripts\smoke_api.py"
Write-Host "  cd NILM\web; npm run dev -- --host 127.0.0.1 --port 3000"
Write-Host "  cd NILM\mobile; npm run dev:h5"
