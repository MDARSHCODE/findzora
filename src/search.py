"""
FindZora – Version 2: Fast Index Search Engine
=============================================
Senior Developer: Antigravity AI Assistant
MCA Project – AI-Powered Event Photo Discovery

PURPOSE:
  Loads the pre-computed face index (index/metadata.json and index/embeddings.npy).
  Processes ONLY the new query photograph, computes vectorized cosine similarity
  in milliseconds across all indexed faces, groups multi-person photos, and
  returns ranked results with exact bounding boxes and facial landmarks.

USAGE:
  python src/search.py --query dataset/query/image.png --index-dir index --threshold 0.40
"""

import os
import sys
import time
import json
import argparse
import logging
from pathlib import Path

import numpy as np

# ── Suppress verbose TF / DeepFace logs ──────────────────────────────────────
os.environ["TF_CPP_MIN_LOG_LEVEL"] = "3"
os.environ["TF_ENABLE_ONEDNN_OPTS"] = "0"
logging.getLogger("deepface").setLevel(logging.ERROR)

# Point DeepFace to project models folder
_PROJECT_ROOT = Path(__file__).parent.parent
_DEEPFACE_HOME = _PROJECT_ROOT / "models"
os.environ.setdefault("DEEPFACE_HOME", str(_DEEPFACE_HOME))

from deepface import DeepFace  # noqa: E402

RECOGNITION_MODEL = "ArcFace"
DETECTOR_BACKEND = "retinaface"
EMBEDDING_DIM = 512


def load_index(index_dir: str) -> tuple[dict, np.ndarray]:
    """
    Load structured metadata JSON and embeddings NumPy matrix.
    """
    idx_path = Path(index_dir)
    metadata_file = idx_path / "metadata.json"
    embeddings_file = idx_path / "embeddings.npy"

    if not metadata_file.exists():
        raise FileNotFoundError(
            f"Index metadata not found: {metadata_file}\n"
            f"Please run indexer first:\n"
            f"  python src/indexer.py --gallery dataset/gallery --output-dir {index_dir}"
        )
    if not embeddings_file.exists():
        raise FileNotFoundError(f"Embeddings matrix not found: {embeddings_file}")

    with open(metadata_file, "r", encoding="utf-8") as f:
        metadata = json.load(f)

    embeddings = np.load(str(embeddings_file))
    return metadata, embeddings


def extract_query_embedding(query_path: str) -> tuple[np.ndarray | None, dict | None]:
    """
    Detect the face in query image and return its 512-D embedding and facial area.
    """
    path = Path(query_path)
    if not path.exists():
        raise FileNotFoundError(f"Query image file not found: {query_path}")

    try:
        results = DeepFace.represent(
            img_path=str(path),
            model_name=RECOGNITION_MODEL,
            detector_backend=DETECTOR_BACKEND,
            enforce_detection=False,
            align=True,
        )
        if not results:
            return None, None
        face = results[0]
        emb = np.array(face["embedding"], dtype=np.float32)
        return emb, face.get("facial_area")
    except Exception as exc:
        print(f"  ✗ Error extracting query face: {exc}")
        return None, None


def search_index(
    query_embedding: np.ndarray,
    metadata: dict,
    embeddings_matrix: np.ndarray,
    threshold: float,
) -> list[dict]:
    """
    Vectorized cosine similarity comparison across all indexed faces.
    Groups multiple faces belonging to the same photograph so photos are
    never duplicated in results.
    """
    # 1. Compute cosine similarity for all indexed faces in 1 vector operation
    matrix_norms = np.linalg.norm(embeddings_matrix, axis=1)
    query_norm = np.linalg.norm(query_embedding)

    # Avoid zero division
    valid_mask = (matrix_norms > 0) & (query_norm > 0)
    scores = np.zeros(len(embeddings_matrix), dtype=np.float32)

    if query_norm > 0:
        dot_products = np.dot(embeddings_matrix, query_embedding)
        scores[valid_mask] = dot_products[valid_mask] / (matrix_norms[valid_mask] * query_norm)

    # 2. Match faces above threshold and group by photo
    matched_photos_map = {}
    faces_catalog = metadata.get("faces", [])

    for idx, score in enumerate(scores):
        if score >= threshold and idx < len(faces_catalog):
            face_meta = faces_catalog[idx]
            photo_name = face_meta["photo_name"]
            score_float = float(score)

            face_detail = {
                "face_index": face_meta["face_index"],
                "face_id_in_photo": face_meta["face_id_in_photo"],
                "similarity": score_float,
                "confidence": face_meta.get("confidence", 1.0),
                "bounding_box": face_meta.get("bounding_box", {}),
                "landmarks": face_meta.get("landmarks", {}),
            }

            if photo_name not in matched_photos_map:
                matched_photos_map[photo_name] = {
                    "photo_id": face_meta["photo_id"],
                    "photo_name": photo_name,
                    "photo_path": face_meta["photo_path"],
                    "best_score": score_float,
                    "matched_faces": [face_detail],
                }
            else:
                matched_photos_map[photo_name]["matched_faces"].append(face_detail)
                if score_float > matched_photos_map[photo_name]["best_score"]:
                    matched_photos_map[photo_name]["best_score"] = score_float

    # 3. Sort photos by highest face similarity score
    ranked_results = list(matched_photos_map.values())
    ranked_results.sort(key=lambda x: x["best_score"], reverse=True)
    return ranked_results


def display_results(
    query_path: str,
    metadata: dict,
    results: list[dict],
    threshold: float,
    query_time: float,
    match_time: float,
    show_details: bool = False,
):
    print("\n" + "═" * 65)
    print("  F I N D Z O R A   –   I N D E X   S E A R C H   R E S U L T S")
    print("  Version 2: Sub-Second Vectorized Search")
    print("═" * 65)
    print(f"  Query image          : {Path(query_path).name}")
    print(f"  Event ID             : {metadata.get('event_id', 'unknown')}")
    print(f"  Model                : {metadata.get('model_name', RECOGNITION_MODEL)}")
    print(f"  Similarity threshold : {threshold:.2f}")
    print("─" * 65)
    print(f"  Total photos in index: {metadata.get('total_photos', 0)}")
    print(f"  Total faces in index : {metadata.get('total_faces', 0)}")
    print(f"  Matching photos found: {len(results)}")
    print(f"  Query embedding time : {query_time:.3f} seconds")
    print(f"  Index search time    : {match_time * 1000:.2f} milliseconds  (⚡ instantaneous)")
    print("─" * 65)

    if not results:
        print(f"\n  No matching photographs found with similarity >= {threshold:.2f}.")
        print("  Try a lower threshold or verify the query photograph.")
    else:
        print("\n  Matching Photographs (ranked by similarity):\n")
        for rank, match in enumerate(results, start=1):
            score = match["best_score"]
            bar_len = int(score * 20)
            score_bar = "█" * bar_len
            face_count = len(match["matched_faces"])
            face_plural = "face" if face_count == 1 else "faces"

            print(
                f"  {rank:>2}. {match['photo_name']:<30} "
                f"Score: {score:.4f}  |{score_bar:<20}|  ({face_count} {face_plural} matched)"
            )

            if show_details:
                for face in match["matched_faces"]:
                    bb = face.get("bounding_box", {})
                    lm = face.get("landmarks", {})
                    print(
                        f"      └─ Face #{face['face_id_in_photo']}: "
                        f"bbox=[x={bb.get('x')}, y={bb.get('y')}, w={bb.get('w')}, h={bb.get('h')}], "
                        f"nose={lm.get('nose')}"
                    )

        print("\n  ─── Score Interpretation ──────────────────────────────")
        print("  >= 0.65 : Strong confident match (same person)")
        print("  0.40–0.60: Moderate similarity (inspect visually)")
        print("  < 0.40  : Low similarity / likely different person")

    print("═" * 65 + "\n")


def main():
    parser = argparse.ArgumentParser(
        description="FindZora v2 Search: Instant face search against pre-computed index."
    )
    parser.add_argument("--query", required=True, help="Path to attendee query photograph.")
    parser.add_argument("--index-dir", default="index", help="Directory containing metadata.json & embeddings.npy")
    parser.add_argument("--threshold", type=float, default=0.40, help="Cosine similarity threshold (default: 0.40)")
    parser.add_argument("--show-details", action="store_true", help="Print bounding box and landmark points.")
    args = parser.parse_args()

    # 1. Load index
    try:
        metadata, embeddings_matrix = load_index(args.index_dir)
    except FileNotFoundError as exc:
        print(f"\n  ERROR: {exc}")
        sys.exit(1)

    # 2. Extract query embedding
    q_start = time.perf_counter()
    query_emb, facial_area = extract_query_embedding(args.query)
    q_elapsed = time.perf_counter() - q_start

    if query_emb is None:
        print(f"\n  ERROR: Could not detect any face in query image: {args.query}")
        print("  Please provide a clearer, well-lit photo.")
        sys.exit(1)

    # 3. Vectorized search against index
    s_start = time.perf_counter()
    results = search_index(
        query_embedding=query_emb,
        metadata=metadata,
        embeddings_matrix=embeddings_matrix,
        threshold=args.threshold,
    )
    s_elapsed = time.perf_counter() - s_start

    # 4. Display results
    display_results(
        query_path=args.query,
        metadata=metadata,
        results=results,
        threshold=args.threshold,
        query_time=q_elapsed,
        match_time=s_elapsed,
        show_details=args.show_details,
    )


if __name__ == "__main__":
    main()
