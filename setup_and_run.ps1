# ================================================================
#  FindZora – One-Click Setup and Run Script (PowerShell)
#  Usage: Right-click → Run with PowerShell
#     OR: Open PowerShell in d:\findzora and run:
#         .\setup_and_run.ps1
# ================================================================

$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

Write-Host ""
Write-Host "================================================================" -ForegroundColor Cyan
Write-Host "  F I N D Z O R A  -  Setup and Run  (Version 1)" -ForegroundColor Cyan
Write-Host "================================================================" -ForegroundColor Cyan
Write-Host ""

# ── Step 1: Check Python ──────────────────────────────────────────
Write-Host "[1/6] Checking Python..." -ForegroundColor Yellow
try {
    $pyver = python --version 2>&1
    Write-Host "      Found: $pyver" -ForegroundColor Green
} catch {
    Write-Host "ERROR: Python not found. Install from https://python.org" -ForegroundColor Red
    Read-Host "Press Enter to exit"
    exit 1
}
Write-Host ""

# ── Step 2: Install dependencies ─────────────────────────────────
Write-Host "[2/6] Installing Python dependencies..." -ForegroundColor Yellow
Write-Host "      (First time: ~5-15 minutes. TensorFlow is large ~1GB)" -ForegroundColor Gray
Write-Host ""

python -m pip install --upgrade pip --quiet

# Install non-TF packages first (fast)
Write-Host "      Installing core packages (OpenCV, NumPy, tqdm, etc.)..." -ForegroundColor Gray
python -m pip install numpy opencv-python tqdm scikit-learn Pillow matplotlib --quiet
Write-Host "      Core packages installed." -ForegroundColor Green

# Install DeepFace
Write-Host "      Installing DeepFace..." -ForegroundColor Gray
python -m pip install deepface --quiet
Write-Host "      DeepFace installed." -ForegroundColor Green

# Install TensorFlow (try GPU first, fall back to CPU)
Write-Host "      Installing TensorFlow (this takes the longest)..." -ForegroundColor Gray
try {
    python -m pip install tensorflow --quiet
    Write-Host "      TensorFlow installed." -ForegroundColor Green
} catch {
    Write-Host "      Falling back to tensorflow-cpu..." -ForegroundColor Yellow
    python -m pip install tensorflow-cpu --quiet
    Write-Host "      tensorflow-cpu installed." -ForegroundColor Green
}

Write-Host ""
Write-Host "[2/6] All dependencies installed successfully." -ForegroundColor Green
Write-Host ""

# ── Step 3: Run smoke tests ───────────────────────────────────────
Write-Host "[3/6] Running smoke tests..." -ForegroundColor Yellow
python tests\test_v1_smoke.py
if ($LASTEXITCODE -ne 0) {
    Write-Host "ERROR: Smoke tests failed." -ForegroundColor Red
    Read-Host "Press Enter to exit"
    exit 1
}
Write-Host "      Smoke tests PASSED." -ForegroundColor Green
Write-Host ""

# ── Step 4: Check dataset folders ────────────────────────────────
Write-Host "[4/6] Checking dataset folders..." -ForegroundColor Yellow

New-Item -ItemType Directory -Force -Path "dataset\gallery" | Out-Null
New-Item -ItemType Directory -Force -Path "dataset\query"   | Out-Null

$galleryImages = Get-ChildItem "dataset\gallery" -Include "*.jpg","*.jpeg","*.png","*.webp","*.bmp" -ErrorAction SilentlyContinue
$queryImages   = Get-ChildItem "dataset\query"   -Include "*.jpg","*.jpeg","*.png","*.webp"          -ErrorAction SilentlyContinue

Write-Host ""
Write-Host "      Gallery: dataset\gallery\  ($($galleryImages.Count) images found)" -ForegroundColor White
Write-Host "      Query  : dataset\query\    ($($queryImages.Count) images found)" -ForegroundColor White
Write-Host ""

if ($galleryImages.Count -eq 0) {
    Write-Host "================================================================" -ForegroundColor Red
    Write-Host "  ACTION REQUIRED: Gallery folder is EMPTY!" -ForegroundColor Red
    Write-Host ""
    Write-Host "  Copy 10-30 event photos into:" -ForegroundColor Yellow
    Write-Host "    $PSScriptRoot\dataset\gallery\" -ForegroundColor White
    Write-Host ""
    Write-Host "  Copy 1 query photo (person to find) into:" -ForegroundColor Yellow
    Write-Host "    $PSScriptRoot\dataset\query\" -ForegroundColor White
    Write-Host ""
    Write-Host "  Then run this script again." -ForegroundColor Yellow
    Write-Host "================================================================" -ForegroundColor Red
    # Open the folder for convenience
    Start-Process explorer.exe "dataset\gallery"
    Read-Host "Press Enter to exit"
    exit 0
}

if ($queryImages.Count -eq 0) {
    Write-Host "================================================================" -ForegroundColor Red
    Write-Host "  ACTION REQUIRED: Query folder is EMPTY!" -ForegroundColor Red
    Write-Host ""
    Write-Host "  Copy 1 photo of the person you want to find into:" -ForegroundColor Yellow
    Write-Host "    $PSScriptRoot\dataset\query\" -ForegroundColor White
    Write-Host ""
    Write-Host "  Then run this script again." -ForegroundColor Yellow
    Write-Host "================================================================" -ForegroundColor Red
    Start-Process explorer.exe "dataset\query"
    Read-Host "Press Enter to exit"
    exit 0
}

Write-Host "[4/6] Dataset folders are ready." -ForegroundColor Green
Write-Host ""

# ── Step 5: Identify query image ──────────────────────────────────
Write-Host "[5/6] Selecting query image..." -ForegroundColor Yellow
$queryFile = $queryImages[0].FullName
Write-Host "      Using: $($queryImages[0].Name)" -ForegroundColor White
if ($queryImages.Count -gt 1) {
    Write-Host "      (Multiple query images found; using the first one)" -ForegroundColor Gray
    Write-Host "      To use a different one, run manually:" -ForegroundColor Gray
    Write-Host "      python src\main.py --query dataset\query\YOUR_PHOTO.jpg --gallery dataset\gallery" -ForegroundColor Gray
}
Write-Host ""

# ── Step 6: Run FindZora ──────────────────────────────────────────
Write-Host "[6/6] Running FindZora face search..." -ForegroundColor Yellow
Write-Host "      NOTE: First run downloads ArcFace model (~94 MB). Please wait." -ForegroundColor Gray
Write-Host ""

python src\main.py --query $queryFile --gallery dataset\gallery --threshold 0.40

Write-Host ""
Write-Host "================================================================" -ForegroundColor Cyan
Write-Host "  Search complete! Results shown above." -ForegroundColor Cyan
Write-Host ""
Write-Host "  To run again with different settings:" -ForegroundColor White
Write-Host ""
Write-Host "  python src\main.py \" -ForegroundColor Gray
Write-Host "      --query dataset\query\your_photo.jpg \" -ForegroundColor Gray
Write-Host "      --gallery dataset\gallery \" -ForegroundColor Gray
Write-Host "      --threshold 0.40" -ForegroundColor Gray
Write-Host ""
Write-Host "  Threshold guide:" -ForegroundColor White
Write-Host "    0.30 = Loose  (more results, more false positives)" -ForegroundColor Gray
Write-Host "    0.40 = Balanced (recommended default)" -ForegroundColor Green
Write-Host "    0.55 = Strict (fewer results, fewer false positives)" -ForegroundColor Gray
Write-Host "================================================================" -ForegroundColor Cyan
Write-Host ""

Read-Host "Press Enter to close"
