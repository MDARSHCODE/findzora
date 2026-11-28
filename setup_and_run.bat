@echo off
REM ================================================================
REM  FindZora – One-Click Setup and Run Script
REM  Run this from the project root: d:\findzora
REM  Just double-click this file OR run it in Command Prompt
REM ================================================================

echo.
echo ================================================================
echo   F I N D Z O R A  –  Setup and Run  (Version 1)
echo ================================================================
echo.

REM ── Step 1: Check Python ─────────────────────────────────────────
echo [1/6] Checking Python installation...
python --version
if %errorlevel% neq 0 (
    echo ERROR: Python not found. Please install Python 3.10+ from https://python.org
    pause
    exit /b 1
)
echo.

REM ── Step 2: Install all dependencies ─────────────────────────────
echo [2/6] Installing Python dependencies...
echo       (This may take 5-15 minutes on first run - TensorFlow is large)
echo.
python -m pip install --upgrade pip
python -m pip install numpy opencv-python tqdm scikit-learn Pillow matplotlib deepface tensorflow
if %errorlevel% neq 0 (
    echo.
    echo TensorFlow install failed. Trying CPU-only version...
    python -m pip install numpy opencv-python tqdm scikit-learn Pillow matplotlib deepface tensorflow-cpu
    if %errorlevel% neq 0 (
        echo ERROR: Dependency installation failed. Check your internet connection.
        pause
        exit /b 1
    )
)
echo.
echo [2/6] Dependencies installed successfully.
echo.

REM ── Step 3: Run smoke tests ───────────────────────────────────────
echo [3/6] Running smoke tests (no model download needed)...
python tests\test_v1_smoke.py
if %errorlevel% neq 0 (
    echo ERROR: Smoke tests failed. Something is wrong with the code.
    pause
    exit /b 1
)
echo.

REM ── Step 4: Check dataset folders ────────────────────────────────
echo [4/6] Checking dataset folders...

if not exist "dataset\gallery" (
    mkdir dataset\gallery
    echo   Created: dataset\gallery\
)
if not exist "dataset\query" (
    mkdir dataset\query
    echo   Created: dataset\query\
)

REM Count images in gallery
set gallery_count=0
for %%f in (dataset\gallery\*.jpg dataset\gallery\*.jpeg dataset\gallery\*.png dataset\gallery\*.webp dataset\gallery\*.bmp) do (
    set /a gallery_count+=1
)

REM Count images in query
set query_count=0
for %%f in (dataset\query\*.jpg dataset\query\*.jpeg dataset\query\*.png dataset\query\*.webp) do (
    set /a query_count+=1
)

echo.
echo   Gallery folder: dataset\gallery\
echo   Query folder  : dataset\query\
echo.

if %gallery_count%==0 (
    echo ================================================================
    echo   ACTION REQUIRED:
    echo   Your gallery folder is EMPTY.
    echo.
    echo   Please copy 10-30 event photos into:
    echo     d:\findzora\dataset\gallery\
    echo.
    echo   And copy 1 query photo into:
    echo     d:\findzora\dataset\query\
    echo.
    echo   Then run this script again.
    echo ================================================================
    pause
    exit /b 0
)

if %query_count%==0 (
    echo ================================================================
    echo   ACTION REQUIRED:
    echo   Your query folder is EMPTY.
    echo.
    echo   Please copy 1 photo of the person to search into:
    echo     d:\findzora\dataset\query\
    echo.
    echo   Then run this script again.
    echo ================================================================
    pause
    exit /b 0
)

echo   Gallery images found: (see folder)
echo   Query image found   : (see folder)
echo.

REM ── Step 5: Find the query image name ────────────────────────────
echo [5/6] Finding query image...
set query_file=
for %%f in (dataset\query\*.jpg dataset\query\*.jpeg dataset\query\*.png dataset\query\*.webp) do (
    if "!query_file!"=="" set query_file=%%f
)

REM Fallback for systems where delayed expansion is off
for %%f in (dataset\query\*.jpg) do set query_file=%%f
for %%f in (dataset\query\*.jpeg) do set query_file=%%f
for %%f in (dataset\query\*.png) do set query_file=%%f
for %%f in (dataset\query\*.webp) do set query_file=%%f

echo   Using query image: %query_file%
echo.

REM ── Step 6: Run FindZora face search ─────────────────────────────
echo [6/6] Running FindZora face search...
echo       (First run downloads ArcFace model ~94MB - please wait)
echo.
python src\main.py --query "%query_file%" --gallery dataset\gallery --threshold 0.40

echo.
echo ================================================================
echo   Search complete! See results above.
echo.
echo   To search again with a different threshold:
echo     python src\main.py --query dataset\query\your_photo.jpg --gallery dataset\gallery --threshold 0.35
echo.
echo   Threshold guide:
echo     0.30 = Loose  (more results)
echo     0.40 = Balanced (default)
echo     0.55 = Strict (fewer false positives)
echo ================================================================
echo.
pause
