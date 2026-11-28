"""
FindZora – Version 1: Basic Face Recognition
==============================================
Senior Developer: Antigravity AI Assistant
MCA Project – AI-Powered Event Photo Discovery

PURPOSE:
  Given one query photograph (a person's face) and a gallery folder
  containing event photographs, this script detects faces, generates
  ArcFace embeddings, compares them using cosine similarity, and
  displays the most likely matching photographs.

USAGE:
  python src/main.py --query dataset/query/query_person.jpg \
                     --gallery dataset/gallery \
                     --threshold 0.40

ALGORITHM OVERVIEW:
  Step 1 → Read query image
  Step 2 → Detect face using RetinaFace (via DeepFace)
  Step 3 → Generate ArcFace 512-D embedding for query face
  Step 4 → For each gallery photo, detect all faces
  Step 5 → Generate ArcFace embeddings for each gallery face
  Step 6 → Compute cosine similarity between query and each gallery face
  Step 7 → A gallery photo is a match if ANY face exceeds the threshold
  Step 8 → Rank matches by best similarity score
  Step 9 → Display results with scores, timing, and statistics
"""

import os
import sys
import time
import argparse
import logging
from pathlib import Path

import numpy as np
import cv2
from tqdm import tqdm

# ── Suppress verbose TF / DeepFace logs ──────────────────────────────────────
os.environ["TF_CPP_MIN_LOG_LEVEL"] = "3"
os.environ["TF_ENABLE_ONEDNN_OPTS"] = "0"
logging.getLogger("deepface").setLevel(logging.ERROR)

# ── Tell DeepFace to store model weights inside our project folder ────────────
# This avoids a Windows PermissionError when DeepFace tries to create
# C:\Users\<name>\.deepface\ in a restricted environment.
# We store models in <project_root>/models/.deepface/weights/ instead.
_PROJECT_ROOT = Path(__file__).parent.parent
_DEEPFACE_HOME = _PROJECT_ROOT / "models"
os.environ.setdefault("DEEPFACE_HOME", str(_DEEPFACE_HOME))

# DeepFace is imported after env vars so the log suppression takes effect
from deepface import DeepFace  # noqa: E402


# ─────────────────────────────────────────────────────────────────────────────
# CONFIGURATION DEFAULTS
# ─────────────────────────────────────────────────────────────────────────────

DETECTOR_BACKEND = "retinaface"   # Best accuracy; falls back to 'opencv' if slow
RECOGNITION_MODEL = "ArcFace"     # State-of-the-art face recognition model
EMBEDDING_DIM = 512               # ArcFace produces a 512-dimensional vector
SUPPORTED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}

BANNER = """
╔══════════════════════════════════════════════════════════════╗
║           F I N D Z O R A   –   F A C E   S E A R C H       ║
║      AI-Powered Event Photo Discovery  |  Version 1.0        ║
╚══════════════════════════════════════════════════════════════╝
"""


# ─────────────────────────────────────────────────────────────────────────────
# UTILITY FUNCTIONS
# ─────────────────────────────────────────────────────────────────────────────

def cosine_similarity(vec_a: np.ndarray, vec_b: np.ndarray) -> float:
    """
    Compute cosine similarity between two embedding vectors.

    Cosine similarity measures the angle between two vectors in
    high-dimensional space. It ranges from -1 to +1:
        1.0  → identical direction (same person)
        0.0  → orthogonal (unrelated)
       -1.0  → opposite direction (never happens with face embeddings)

    We use this instead of Euclidean distance because face embeddings
    from ArcFace are trained specifically for angular (cosine) comparison.

    Args:
        vec_a: First embedding (numpy 1-D array).
        vec_b: Second embedding (numpy 1-D array).

    Returns:
        Cosine similarity score as a float.
    """
    norm_a = np.linalg.norm(vec_a)
    norm_b = np.linalg.norm(vec_b)
    if norm_a == 0 or norm_b == 0:
        return 0.0
    return float(np.dot(vec_a, vec_b) / (norm_a * norm_b))


def is_image_file(path: Path) -> bool:
    """Return True if the file has a supported image extension."""
    return path.suffix.lower() in SUPPORTED_EXTENSIONS


def get_gallery_images(gallery_dir: str) -> list[Path]:
    """
    Collect all supported image paths from the gallery folder.

    Args:
        gallery_dir: Path string to the gallery directory.

    Returns:
        Sorted list of Path objects for valid image files.
    """
    gallery_path = Path(gallery_dir)
    if not gallery_path.exists():
        raise FileNotFoundError(f"Gallery folder not found: {gallery_dir}")
    if not gallery_path.is_dir():
        raise NotADirectoryError(f"Not a directory: {gallery_dir}")

    images = sorted([p for p in gallery_path.iterdir() if is_image_file(p)])
    return images


# ─────────────────────────────────────────────────────────────────────────────
# FACE EMBEDDING EXTRACTION
# ─────────────────────────────────────────────────────────────────────────────

def extract_embedding(image_path: str, enforce_detection: bool = True) -> list[np.ndarray]:
    """
    Detect all faces in an image and return their ArcFace embeddings.

    HOW IT WORKS:
      1. DeepFace.represent() feeds the image through RetinaFace detector.
      2. RetinaFace locates every face bounding box in the image.
      3. Each detected face region is cropped and aligned (eyes, nose, mouth
         landmarks are used to rotate/scale to a standard 112×112 patch).
      4. The aligned patch is passed through the ArcFace neural network.
      5. ArcFace outputs a 512-dimensional embedding vector.

    WHY ARCFACE:
      ArcFace (Additive Angular Margin Loss) is a margin-based face recognition
      model trained on millions of faces. It achieves state-of-the-art accuracy
      on LFW, IJB-C benchmarks.  It is easy to install via DeepFace and does
      NOT require dlib or cmake.

    Args:
        image_path: Absolute or relative path to the image file.
        enforce_detection: If True, raises an error when no face is found.
                           If False, returns an empty list silently.

    Returns:
        List of numpy arrays, one 512-D embedding per detected face.
        Empty list if no faces are found (when enforce_detection=False).
    """
    try:
        result = DeepFace.represent(
            img_path=image_path,
            model_name=RECOGNITION_MODEL,
            detector_backend=DETECTOR_BACKEND,
            enforce_detection=enforce_detection,
            align=True,                   # Align face using 5 landmarks
        )
        # result is a list of dicts; each dict has key "embedding"
        embeddings = [np.array(face["embedding"]) for face in result]
        return embeddings

    except ValueError as exc:
        # DeepFace raises ValueError when no face is detected
        if "Face could not be detected" in str(exc) or enforce_detection is False:
            return []
        raise


# ─────────────────────────────────────────────────────────────────────────────
# QUERY PROCESSING
# ─────────────────────────────────────────────────────────────────────────────

def load_query_embedding(query_path: str) -> tuple[np.ndarray | None, bool]:
    """
    Load and extract the face embedding from the query image.

    Args:
        query_path: Path to the query photograph.

    Returns:
        Tuple of (embedding_or_None, face_detected_bool).
    """
    path = Path(query_path)
    if not path.exists():
        raise FileNotFoundError(f"Query image not found: {query_path}")
    if not is_image_file(path):
        raise ValueError(f"Unsupported file type: {path.suffix}")

    print(f"\n  Analysing query image: {path.name}")
    embeddings = extract_embedding(str(path), enforce_detection=False)

    if not embeddings:
        print("  ⚠  WARNING: No face detected in the query image.")
        print("     → Please use a clear, front-facing photograph.")
        return None, False

    if len(embeddings) > 1:
        print(f"  ⚠  Multiple faces detected in query image. Using the first face only.")

    print(f"  ✓  Query face detected and embedding extracted (dim={EMBEDDING_DIM}).")
    return embeddings[0], True


# ─────────────────────────────────────────────────────────────────────────────
# GALLERY PROCESSING AND MATCHING
# ─────────────────────────────────────────────────────────────────────────────

def process_gallery(
    gallery_images: list[Path],
    query_embedding: np.ndarray,
    threshold: float,
) -> tuple[list[dict], int, list[str]]:
    """
    Process every gallery image, extract face embeddings, and compare
    each face against the query embedding using cosine similarity.

    MATCHING LOGIC:
      - For each gallery photo, extract embeddings of ALL detected faces.
      - Compute cosine similarity between the query embedding and each face.
      - If the highest similarity in that photo exceeds the threshold,
        the photo is considered a match.
      - Return the photo once, ranked by its best similarity score.

    Args:
        gallery_images: List of Path objects for gallery images.
        query_embedding: The 512-D ArcFace embedding of the query face.
        threshold: Minimum cosine similarity to count as a match (0.0–1.0).

    Returns:
        matches      – List of dicts, each with keys:
                         photo_name, photo_path, best_score, face_count
        total_faces  – Total number of faces detected across all gallery photos
        failed_images – List of filenames that could not be processed
    """
    matches: list[dict] = []
    total_faces: int = 0
    failed_images: list[str] = []

    print(f"\n  Scanning gallery: {len(gallery_images)} photographs …\n")

    for img_path in tqdm(gallery_images, desc="  Processing", unit="photo"):
        try:
            # Try to read the image first to catch corrupt files early
            img = cv2.imread(str(img_path))
            if img is None:
                failed_images.append(img_path.name)
                continue

            embeddings = extract_embedding(str(img_path), enforce_detection=False)

            if not embeddings:
                # No face in this photo; skip but don't count as failed
                total_faces += 0
                continue

            total_faces += len(embeddings)

            # Compare query against every face in this photo
            similarities = [
                cosine_similarity(query_embedding, emb) for emb in embeddings
            ]
            best_score = max(similarities)

            if best_score >= threshold:
                matches.append(
                    {
                        "photo_name": img_path.name,
                        "photo_path": str(img_path),
                        "best_score": best_score,
                        "face_count": len(embeddings),
                    }
                )

        except Exception as exc:  # noqa: BLE001
            failed_images.append(img_path.name)
            tqdm.write(f"  ✗  Failed to process {img_path.name}: {exc}")

    # Sort matches best-score-first
    matches.sort(key=lambda x: x["best_score"], reverse=True)
    return matches, total_faces, failed_images


# ─────────────────────────────────────────────────────────────────────────────
# RESULT DISPLAY
# ─────────────────────────────────────────────────────────────────────────────

def display_results(
    query_path: str,
    gallery_images: list[Path],
    matches: list[dict],
    total_faces: int,
    failed_images: list[str],
    threshold: float,
    elapsed_seconds: float,
    query_face_detected: bool,
) -> None:
    """
    Print a formatted summary of the search results to the terminal.

    Score interpretation guide shown to the user:
      • Cosine similarity is NOT a probability.
      • Scores above the threshold indicate the model believes the faces
        are from the same person; they should be treated as suggestions,
        not guaranteed identities.
    """
    photos_processed = len(gallery_images)
    photos_with_no_face = photos_processed - len(failed_images) - sum(
        1 for _ in gallery_images
        if any(m["photo_name"] == _.name for m in matches)
        or _.name in failed_images
    )

    print("\n")
    print("═" * 62)
    print("  F I N D Z O R A   –   S E A R C H   R E S U L T S")
    print("═" * 62)
    print(f"  Query image          : {Path(query_path).name}")
    print(f"  Query face detected  : {'YES ✓' if query_face_detected else 'NO ✗'}")
    print(f"  Recognition model    : {RECOGNITION_MODEL}  (512-D embeddings)")
    print(f"  Detection backend    : {DETECTOR_BACKEND}")
    print(f"  Similarity threshold : {threshold:.2f}")
    print("─" * 62)
    print(f"  Gallery photos processed : {photos_processed}")
    print(f"  Total faces detected     : {total_faces}")
    print(f"  Images failed / skipped  : {len(failed_images)}")
    print(f"  Matching photos found    : {len(matches)}")
    print(f"  Processing time          : {elapsed_seconds:.2f} seconds")
    print("─" * 62)

    if not query_face_detected:
        print("\n  ✗ Cannot search: query face was not detected.")
        print("    Please provide a clear, well-lit, front-facing photograph.")
        print("═" * 62)
        return

    if not matches:
        print("\n  No matching photographs found above the threshold.")
        print(f"  Try lowering the threshold below {threshold:.2f} if you believe")
        print("  the person is in the gallery but was missed.")
    else:
        print("\n  Matching Photographs (ranked by similarity):\n")
        for rank, match in enumerate(matches, start=1):
            score_bar = "█" * int(match["best_score"] * 20)
            print(
                f"  {rank:>2}. {match['photo_name']:<30} "
                f"Score: {match['best_score']:.4f}  |{score_bar:<20}|"
            )
        print()
        print("  ─── Score Interpretation ───────────────────────────────")
        print("  Scores above your threshold indicate a likely face match.")
        print("  These are model similarity scores, NOT identity proofs.")
        print("  Higher score = more confident match.")
        print("  Recommended thresholds:")
        print("    0.30 → Loose  (more results, more false positives)")
        print("    0.40 → Balanced  (default, good starting point)")
        print("    0.55 → Strict  (fewer results, fewer false positives)")

    if failed_images:
        print("\n  ─── Failed / Skipped Images ─────────────────────────────")
        for name in failed_images:
            print(f"    ✗  {name}")

    print("═" * 62)
    print()


# ─────────────────────────────────────────────────────────────────────────────
# ARGUMENT PARSER
# ─────────────────────────────────────────────────────────────────────────────

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="FindZora v1",
        description=(
            "FindZora: AI-Powered Event Photo Discovery.\n"
            "Compare a query face against a folder of event photographs."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Example:\n"
            "  python src/main.py "
            "--query dataset/query/query_person.jpg "
            "--gallery dataset/gallery "
            "--threshold 0.40\n\n"
            "Thresholds:\n"
            "  0.30 → Loose search  (more matches)\n"
            "  0.40 → Balanced      (recommended default)\n"
            "  0.55 → Strict search (fewer false positives)\n"
        ),
    )
    parser.add_argument(
        "--query",
        required=True,
        help="Path to the query photograph (the person you are searching for).",
    )
    parser.add_argument(
        "--gallery",
        required=True,
        help="Path to the folder containing event photographs.",
    )
    parser.add_argument(
        "--threshold",
        type=float,
        default=0.40,
        help=(
            "Cosine similarity threshold (0.0 – 1.0). "
            "Photographs with a similarity above this value are returned as matches. "
            "Default: 0.40"
        ),
    )
    parser.add_argument(
        "--detector",
        default=DETECTOR_BACKEND,
        choices=["retinaface", "opencv", "mtcnn", "ssd", "dlib", "mediapipe"],
        help=(
            "Face detection backend. "
            "'retinaface' is the most accurate. "
            "'opencv' is fastest but less accurate. "
            "Default: retinaface"
        ),
    )
    return parser


# ─────────────────────────────────────────────────────────────────────────────
# MAIN ENTRY POINT
# ─────────────────────────────────────────────────────────────────────────────

def main() -> None:
    print(BANNER)

    parser = build_parser()
    args = parser.parse_args()

    # Allow the user to override the detector from the CLI
    global DETECTOR_BACKEND
    DETECTOR_BACKEND = args.detector

    threshold = args.threshold
    if not (0.0 <= threshold <= 1.0):
        print("  ERROR: Threshold must be between 0.0 and 1.0.")
        sys.exit(1)

    print(f"  Query   : {args.query}")
    print(f"  Gallery : {args.gallery}")
    print(f"  Threshold (cosine similarity): {threshold}")
    print(f"  Detector: {DETECTOR_BACKEND}  |  Model: {RECOGNITION_MODEL}")

    # ── STEP 1–3: Extract query embedding ────────────────────────────────────
    start_time = time.perf_counter()
    try:
        query_embedding, query_face_detected = load_query_embedding(args.query)
    except (FileNotFoundError, ValueError) as exc:
        print(f"\n  ERROR: {exc}")
        sys.exit(1)

    if not query_face_detected:
        display_results(
            args.query, [], [], 0, [], threshold,
            time.perf_counter() - start_time, False,
        )
        sys.exit(0)

    # ── STEP 4–8: Process gallery and match ──────────────────────────────────
    try:
        gallery_images = get_gallery_images(args.gallery)
    except (FileNotFoundError, NotADirectoryError) as exc:
        print(f"\n  ERROR: {exc}")
        sys.exit(1)

    if not gallery_images:
        print(f"\n  ERROR: No supported image files found in: {args.gallery}")
        print(f"  Supported types: {', '.join(sorted(SUPPORTED_EXTENSIONS))}")
        sys.exit(1)

    matches, total_faces, failed_images = process_gallery(
        gallery_images, query_embedding, threshold
    )
    elapsed = time.perf_counter() - start_time

    # ── STEP 9: Display results ───────────────────────────────────────────────
    display_results(
        args.query,
        gallery_images,
        matches,
        total_faces,
        failed_images,
        threshold,
        elapsed,
        query_face_detected,
    )


if __name__ == "__main__":
    main()
