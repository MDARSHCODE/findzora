# FindZora – Installation Guide
## Step-by-Step Setup for Windows

---

## System Requirements

| Item | Minimum | Recommended |
|------|---------|-------------|
| Operating System | Windows 10 | Windows 11 |
| Python | 3.10 | 3.11 or 3.12 |
| RAM | 4 GB | 8 GB or more |
| Disk space | 2 GB | 4 GB (models + photos) |
| GPU | Not required | NVIDIA CUDA (optional, faster) |

> **Note:** Python 3.13 is supported. If you encounter any compatibility issues with TensorFlow, install Python 3.11 or 3.12 as well.

---

## Step 1: Verify Python

Open PowerShell or Command Prompt and type:

```powershell
python --version
```

Expected output:
```
Python 3.13.2
```

If Python is not installed, download it from https://www.python.org/downloads/

---

## Step 2: Navigate to the Project Folder

```powershell
cd d:\findzora
```

---

## Step 3: (Recommended) Create a Virtual Environment

A virtual environment keeps FindZora's packages separate from your other Python projects.

```powershell
python -m venv venv
```

Activate it:

```powershell
venv\Scripts\activate
```

Your prompt will change to show `(venv)` at the start.

> **Important:** Always activate the virtual environment before working on FindZora.

---

## Step 4: Install Dependencies

```powershell
pip install -r requirements.txt
```

This will install:
- `deepface` — face detection and recognition wrapper
- `tensorflow` — deep learning backend for ArcFace
- `numpy` — numerical computing
- `opencv-python` — image reading and processing
- `tqdm` — progress bar
- `matplotlib` — optional visualisation
- `scikit-learn` — similarity utilities
- `Pillow` — image format support

**Expected time:** 3–10 minutes depending on internet speed.

> **If TensorFlow is too slow or large:** Replace `tensorflow` in requirements.txt with `tensorflow-cpu` and re-run the install command.

---

## Step 5: First Run (Model Download)

On the **first run only**, DeepFace will automatically download the ArcFace model weights (~94 MB) from the internet into:

```
C:\Users\<your_username>\.deepface\weights\
```

This is a one-time download. Future runs will use the cached model.

To trigger the download and test the installation:

```powershell
python src/main.py --query dataset/query/query_person.jpg --gallery dataset/gallery
```

> Place a test photo in `dataset/query/` before running.

---

## Step 6: Run Smoke Tests (No Model Download Required)

Before adding photographs, verify that the utility functions work:

```powershell
python tests/test_v1_smoke.py
```

Expected output:
```
═══════════════════════════════════════════════════════
  FindZora v1 – Smoke Tests
═══════════════════════════════════════════════════════
  PASS ✓  cosine_similarity: identical vectors → ≈ 1.0
  PASS ✓  cosine_similarity: orthogonal vectors → 0.0
  PASS ✓  cosine_similarity: zero vector → 0.0
  PASS ✓  cosine_similarity: similar vectors → score > 0.95
  PASS ✓  is_image_file: .jpg recognised
  PASS ✓  is_image_file: .jpeg recognised
  PASS ✓  is_image_file: .png recognised
  PASS ✓  is_image_file: .webp recognised
  PASS ✓  is_image_file: .txt rejected
  PASS ✓  is_image_file: .pdf rejected
  PASS ✓  is_image_file: .mp4 rejected
  PASS ✓  get_gallery_images: missing folder raises FileNotFoundError
  PASS ✓  get_gallery_images: empty gallery returns empty list
═══════════════════════════════════════════════════════
  Results: 13/13 tests passed
  All smoke tests PASSED. Core utilities are working.
═══════════════════════════════════════════════════════
```

---

## Common Errors and Solutions

### Error: `tensorflow` installation fails

**Solution:** Try installing the CPU-only version:
```powershell
pip install tensorflow-cpu
```

### Error: `No module named 'cv2'`

**Solution:**
```powershell
pip install opencv-python
```

### Error: `Face could not be detected`

**Cause:** The image is blurry, too small, or the face is at an extreme angle.

**Solutions:**
- Use a clearer, well-lit, front-facing photograph.
- Try `--detector opencv` (less strict detector) for the query image.
- Reduce the threshold.

### Error: `ModuleNotFoundError: No module named 'deepface'`

**Cause:** Virtual environment may not be activated.

**Solution:**
```powershell
venv\Scripts\activate
pip install -r requirements.txt
```

### Error: `CUDA` or GPU-related warnings

These are non-fatal warnings from TensorFlow. The program will continue running on CPU. You can suppress them with:
```powershell
$env:TF_CPP_MIN_LOG_LEVEL = "3"
python src/main.py ...
```

---

## Usage Reference

```powershell
python src/main.py --help
```

```
usage: FindZora v1 [-h] --query QUERY --gallery GALLERY
                   [--threshold THRESHOLD]
                   [--detector {retinaface,opencv,mtcnn,ssd,dlib,mediapipe}]

Arguments:
  --query       Path to the query photograph (required)
  --gallery     Path to the gallery folder (required)
  --threshold   Similarity threshold, 0.0–1.0 (default: 0.40)
  --detector    Face detector backend (default: retinaface)
```

---

## Git Workflow

```powershell
# Check current branch
git branch

# See changes made
git status

# View project history
git log --oneline
```

---

*Installation Guide for FindZora v1 — MCA Project*
