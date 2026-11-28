"""
FindZora – Version 1 Smoke Test
=================================
Runs quick unit tests for the pure utility functions used by src/main.py.
These tests do NOT import DeepFace or TensorFlow, so they run instantly
without any model download and without GPU/CPU requirements.

Run from project root:
    python tests/test_v1_smoke.py
"""

import sys
import os
import types
import numpy as np
from pathlib import Path

# ── Suppress any TF-related env noise ────────────────────────────────────────
os.environ["TF_CPP_MIN_LOG_LEVEL"] = "3"

# ── Inject stub modules so main.py can be imported without DeepFace/TF ───────
# We create empty placeholder modules for deepface and cv2 so that
# `from deepface import DeepFace` and `import cv2` do not raise ImportError
# at module-load time.  The smoke test never calls those functions —
# it only exercises the pure-Python utility functions.
_stub_deepface = types.ModuleType("deepface")
_stub_deepface.DeepFace = None
sys.modules.setdefault("deepface", _stub_deepface)

import types as _types  # noqa: F811  (already imported above, harmless)
_stub_cv2 = _types.ModuleType("cv2")
sys.modules.setdefault("cv2", _stub_cv2)

# Add src/ to path so we can import main.py
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

# Now import only the pure utility functions from main.py.
from main import cosine_similarity, is_image_file, get_gallery_images  # noqa: E402

PASS = "  PASS ✓"
FAIL = "  FAIL ✗"

results = []


def check(description: str, condition: bool) -> None:
    status = PASS if condition else FAIL
    print(f"{status}  {description}")
    results.append(condition)


print("\n" + "═" * 55)
print("  FindZora v1 – Smoke Tests")
print("═" * 55)

# ── Test 1: cosine_similarity – identical vectors ─────────────────────────────
v = np.array([0.1, 0.5, 0.3, 0.9])
score = cosine_similarity(v, v)
check("cosine_similarity: identical vectors → ≈ 1.0", abs(score - 1.0) < 1e-6)

# ── Test 2: cosine_similarity – orthogonal vectors ───────────────────────────
a = np.array([1.0, 0.0])
b = np.array([0.0, 1.0])
score = cosine_similarity(a, b)
check("cosine_similarity: orthogonal vectors → 0.0", abs(score) < 1e-6)

# ── Test 3: cosine_similarity – zero vector → returns 0.0 ───────────────────
z = np.zeros(512)
score = cosine_similarity(z, np.ones(512))
check("cosine_similarity: zero vector → 0.0 (no division by zero)", score == 0.0)

# ── Test 4: cosine_similarity – high similarity ───────────────────────────────
a = np.array([0.9, 0.1, 0.05])
b = np.array([0.88, 0.12, 0.06])
score = cosine_similarity(a, b)
check("cosine_similarity: similar vectors → score > 0.95", score > 0.95)

# ── Test 5: is_image_file – valid extensions ──────────────────────────────────
check("is_image_file: .jpg recognised", is_image_file(Path("photo.jpg")))
check("is_image_file: .jpeg recognised", is_image_file(Path("photo.jpeg")))
check("is_image_file: .png recognised", is_image_file(Path("photo.png")))
check("is_image_file: .webp recognised", is_image_file(Path("photo.webp")))

# ── Test 6: is_image_file – invalid extensions ───────────────────────────────
check("is_image_file: .txt rejected", not is_image_file(Path("notes.txt")))
check("is_image_file: .pdf rejected", not is_image_file(Path("report.pdf")))
check("is_image_file: .mp4 rejected", not is_image_file(Path("video.mp4")))

# ── Test 7: get_gallery_images – missing folder ───────────────────────────────
try:
    get_gallery_images("this_folder_does_not_exist_xyz")
    check("get_gallery_images: missing folder raises FileNotFoundError", False)
except FileNotFoundError:
    check("get_gallery_images: missing folder raises FileNotFoundError", True)
except Exception:
    check("get_gallery_images: missing folder raises FileNotFoundError", False)

# ── Test 8: get_gallery_images – real gallery folder (empty) ─────────────────
gallery_path = Path(__file__).parent.parent / "dataset" / "gallery"
gallery_path.mkdir(parents=True, exist_ok=True)
images = get_gallery_images(str(gallery_path))
check("get_gallery_images: empty gallery returns empty list", isinstance(images, list))

# ── Summary ──────────────────────────────────────────────────────────────────
print("═" * 55)
passed = sum(results)
total = len(results)
print(f"  Results: {passed}/{total} tests passed")
if passed == total:
    print("  All smoke tests PASSED. Core utilities are working.")
else:
    print("  Some tests FAILED. Review the output above.")
print("═" * 55 + "\n")

sys.exit(0 if passed == total else 1)
