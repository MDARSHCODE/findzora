"""
FindZora – Version 2 Smoke Test
=================================
Validates the indexing data structures, NumPy matrix vectorization,
and search math without requiring model inference.

Run:
    python tests/test_v2_smoke.py
"""

import sys
import json
import numpy as np
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

PASS = "  PASS ✓"
FAIL = "  FAIL ✗"
results = []


def check(desc: str, cond: bool):
    status = PASS if cond else FAIL
    print(f"{status}  {desc}")
    results.append(cond)


print("\n" + "═" * 58)
print("  FindZora v2 – Indexing & Search Smoke Tests")
print("═" * 58)

# ── Test 1: Vectorized Cosine Similarity Math ───────────────────────────────
matrix = np.array([
    [1.0, 0.0, 0.0],
    [0.0, 1.0, 0.0],
    [0.9, 0.1, 0.0],
], dtype=np.float32)

query = np.array([1.0, 0.0, 0.0], dtype=np.float32)

norms = np.linalg.norm(matrix, axis=1)
q_norm = np.linalg.norm(query)
scores = np.dot(matrix, query) / (norms * q_norm)

check("Vectorized cosine: exact match score == 1.0", abs(scores[0] - 1.0) < 1e-5)
check("Vectorized cosine: orthogonal score == 0.0", abs(scores[1]) < 1e-5)
check("Vectorized cosine: similar vector > 0.95", scores[2] > 0.95)

# ── Test 2: Index Files Verification ─────────────────────────────────────────
index_dir = Path(__file__).parent.parent / "index"
meta_path = index_dir / "metadata.json"
emb_path = index_dir / "embeddings.npy"

check("Index file exists: metadata.json", meta_path.exists())
check("Index file exists: embeddings.npy", emb_path.exists())

if meta_path.exists() and emb_path.exists():
    with open(meta_path, "r", encoding="utf-8") as f:
        meta = json.load(f)
    embs = np.load(str(emb_path))

    check("Metadata has total_faces key", "total_faces" in meta)
    check("Metadata face count matches embedding rows", len(meta["faces"]) == len(embs))
    check("Embedding dimension is 512", embs.shape[1] == 512)

    sample_face = meta["faces"][0]
    check("Face record has bounding_box (x, y, w, h)", all(k in sample_face["bounding_box"] for k in ["x", "y", "w", "h"]))
    check("Face record has landmarks (nose, eyes, mouth)", all(k in sample_face["landmarks"] for k in ["left_eye", "right_eye", "nose", "mouth_left", "mouth_right"]))

print("═" * 58)
passed = sum(results)
total = len(results)
print(f"  Results: {passed}/{total} tests passed")
if passed == total:
    print("  All v2 smoke tests PASSED.")
else:
    print("  Some tests FAILED.")
print("═" * 58 + "\n")

sys.exit(0 if passed == total else 1)
