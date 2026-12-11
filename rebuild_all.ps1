<#
.SYNOPSIS
    Auto build PyInstaller environment (remove old -> create Python 3.12 -> install dependencies -> package)
#>

# -------- User Configuration --------
$ENV_NAME   = "autotest"
$PRODUCT    = ".\framework2\products\cloud\vitalcare\mini program"
$DEST       = "dist\mini program"
$SPEC_FILE  = "cloud_test.spec"
# -------------------------------------

# Switch to script directory to avoid relative path errors
Push-Location $PSScriptRoot

# Convert PRODUCT to absolute path
$PRODUCT_ABS = Resolve-Path $PRODUCT -ErrorAction Stop
Write-Host "[INFO] Project directory: $PRODUCT_ABS" -ForegroundColor Cyan

# ---------- 1. Check if Conda is available ----------
if (-not (Get-Command conda -ErrorAction SilentlyContinue)) {
    Write-Error "ERROR: conda command not found. Please ensure Anaconda/Miniconda is installed and added to PATH."
    exit 1
}

conda deactivate
# ---------- 2. Remove existing environment with same name ----------
if (conda env list | Select-String -Pattern "^$ENV_NAME\s") {
    Write-Host "[WARN] Environment '$ENV_NAME' exists, removing..." -ForegroundColor Yellow
    conda env remove -n $ENV_NAME -y
    if ($LASTEXITCODE -ne 0) {
        Write-Error "ERROR: Failed to remove environment."
        exit 1
    }
}

# ---------- 3. Create new Python 3.12 environment ----------
Write-Host "[INFO] Creating new environment '$ENV_NAME' (Python 3.12) ..." -ForegroundColor Cyan
conda create -n $ENV_NAME python=3.12 -y
if ($LASTEXITCODE -ne 0) {
    Write-Error "ERROR: Failed to create environment."
    exit 1
}

conda activate $ENV_NAME

# ---------- 4. Install project dependencies ----------
$envFile = Join-Path $PRODUCT_ABS "environment.yaml"
$reqFile = Join-Path $PRODUCT_ABS "requirements.txt"

if (Test-Path $envFile) {
    Write-Host "[INFO] Found environment.yaml, installing with Conda..." -ForegroundColor Green
    conda env update -n $ENV_NAME -f $envFile
}
elseif (Test-Path $reqFile) {
    Write-Host "[INFO] Found requirements.txt, installing with pip..." -ForegroundColor Green
    pip install -r $reqFile
}
else {
    Write-Host "[WARN] No dependency file found, skipping installation." -ForegroundColor Yellow
}

# ---------- 5. Install PyInstaller ----------
Write-Host "[INFO] Installing PyInstaller ..." -ForegroundColor Cyan
conda install -n $ENV_NAME pyinstaller -y
if ($LASTEXITCODE -ne 0) {
    Write-Host "[WARN] Conda installation failed, trying pip..." -ForegroundColor Yellow
    conda run -n $ENV_NAME pip install pyinstaller
    if ($LASTEXITCODE -ne 0) {
        Write-Error "ERROR: Failed to install PyInstaller."
        exit 1
    }
}

# ---------- 6. Run PyInstaller packaging ----------
$specPath = Join-Path $PRODUCT_ABS $SPEC_FILE
if (-not (Test-Path $specPath)) {
    Write-Error "ERROR: .spec file not found: $specPath"
    exit 1
}

Write-Host "[INFO] Starting packaging, output directory: $DEST" -ForegroundColor Green
pyinstaller --distpath "$DEST" "$specPath"

if ($LASTEXITCODE -eq 0) {
    Write-Host "[SUCCESS] Packaging completed successfully! Output: $(Resolve-Path $DEST)" -ForegroundColor Green
}
else {
    Write-Error "ERROR: Packaging failed. Please check logs."
    exit 1
}

# Restore original working directory
Pop-Location