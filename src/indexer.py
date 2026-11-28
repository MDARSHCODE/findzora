"""
FindZora – Version 2: Gallery Face Indexer
==========================================
Senior Developer: Antigravity AI Assistant
MCA Project – AI-Powered Event Photo Discovery

PURPOSE:
  Scans all photographs in an event gallery ONCE, detects all faces (single
  and multiple faces per photo), extracts their bounding boxes, facial
  landmarks (eyes, nose, mouth corners), generates 512-D ArcFace embeddings,
  and saves:
    1. index/embeddings.npy  -> (N, 512) NumPy matrix of face embeddings
    2. index/metadata.json    -> Structured JSON metadata for all detected faces

USAGE:
  python src/indexer.py --gallery dataset/gallery --output-dir index --event-id event_001
"""

import os
import sys
import time
import json
import argparse
import logging
from pathlib import Path
from datetime import datetime

import numpy as np
import cv2
from tqdm import tqdm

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
SUPPORTED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}


def _to_point(val, default=(0, 0)):
    """Safely convert a RetinaFace landmark value to [x, y] list.

    DeepFace may return None for a landmark when RetinaFace cannot locate it
    precisely (e.g. partially occluded faces, side-view poses).  Using .get()
    with a default of [0, 0] does NOT protect against this because the key
    IS present in the dict — its value is simply None.  This helper handles
    that case explicitly.
    """
    if val is None:
        return list(default)
    if isinstance(val, (list, tuple)):
        return [int(v) for v in val]
    return list(default)


def is_image_file(path: Path) -> bool:
    return path.suffix.lower() in SUPPORTED_EXTENSIONS


def get_gallery_images(gallery_dir: str) -> list[Path]:
    gallery_path = Path(gallery_dir)
    if not gallery_path.exists():
        raise FileNotFoundError(f"Gallery directory not found: {gallery_dir}")
    images = sorted([p for p in gallery_path.iterdir() if is_image_file(p)])
    return images


def extract_faces_with_landmarks(image_path: str) -> list[dict]:
    """
    Detect all faces in an image and extract:
      - 512-D ArcFace embedding
      - Bounding box (x, y, w, h)
      - Facial landmarks: left_eye, right_eye, nose, mouth_left, mouth_right
      - Detection confidence score
    """
    try:
        results = DeepFace.represent(
            img_path=image_path,
            model_name=RECOGNITION_MODEL,
            detector_backend=DETECTOR_BACKEND,
            enforce_detection=False,
            align=True,
        )
        return results if results else []
    except Exception as exc:
        tqdm.write(f"  ✗  Warning while processing {Path(image_path).name}: {exc}")
        return []


def build_index(
    gallery_dir: str,
    output_dir: str,
    event_id: str = "event_001",
    force_rebuild: bool = False,
) -> tuple[int, int, float]:
    """
    Scans gallery photos and writes index/embeddings.npy + index/metadata.json.
    """
    out_path = Path(output_dir)
    out_path.mkdir(parents=True, exist_ok=True)

    metadata_file = out_path / "metadata.json"
    embeddings_file = out_path / "embeddings.npy"

    if metadata_file.exists() and embeddings_file.exists() and not force_rebuild:
        print(f"\n  [INFO] Index already exists at: {out_path}")
        print("  Use --force-rebuild to regenerate the index from scratch.")
        with open(metadata_file, "r", encoding="utf-8") as f:
            meta = json.load(f)
        return meta.get("total_photos", 0), meta.get("total_faces", 0), 0.0

    gallery_images = get_gallery_images(gallery_dir)
    if not gallery_images:
        raise ValueError(f"No valid image files found in: {gallery_dir}")

    print("\n" + "═" * 62)
    print("  F I N D Z O R A   –   G A L L E R Y   I N D E X E R")
    print("  Version 2: Persistent Face & Landmark Indexing")
    print("═" * 62)
    print(f"  Event ID         : {event_id}")
    print(f"  Gallery folder   : {gallery_dir}")
    print(f"  Total photos     : {len(gallery_images)}")
    print(f"  Recognition model: {RECOGNITION_MODEL}")
    print(f"  Face detector    : {DETECTOR_BACKEND}")
    print(f"  Output directory : {out_path.resolve()}")
    print("─" * 62)
    print("  Extracting facial embeddings, landmarks, and bounding boxes...\n")

    start_time = time.perf_counter()

    all_embeddings = []
    faces_metadata = []
    photos_without_faces = []

    face_counter = 0

    for photo_idx, img_path in enumerate(tqdm(gallery_images, desc="  Indexing", unit="photo")):
        faces = extract_faces_with_landmarks(str(img_path))

        if not faces:
            photos_without_faces.append(img_path.name)
            continue

        for face_idx, face in enumerate(faces):
            embedding = np.array(face["embedding"], dtype=np.float32)
            all_embeddings.append(embedding)

            # Extract facial area & landmarks
            area = face.get("facial_area", {})
            bbox = {
                "x": int(area.get("x", 0)),
                "y": int(area.get("y", 0)),
                "w": int(area.get("w", 0)),
                "h": int(area.get("h", 0)),
            }

            landmarks = {
                "left_eye":   _to_point(area.get("left_eye")),
                "right_eye":  _to_point(area.get("right_eye")),
                "nose":       _to_point(area.get("nose")),
                "mouth_left": _to_point(area.get("mouth_left")),
                "mouth_right":_to_point(area.get("mouth_right")),
            }

            confidence = float(face.get("face_confidence", 1.0))

            faces_metadata.append(
                {
                    "face_index": face_counter,
                    "event_id": event_id,
                    "photo_id": f"photo_{photo_idx + 1:04d}",
                    "photo_name": img_path.name,
                    "photo_path": str(img_path.resolve()),
                    "face_id_in_photo": face_idx,
                    "confidence": round(confidence, 4),
                    "bounding_box": bbox,
                    "landmarks": landmarks,
                }
            )
            face_counter += 1

    elapsed = time.perf_counter() - start_time

    # Save embeddings as NumPy binary array
    embeddings_matrix = np.array(all_embeddings, dtype=np.float32)
    np.save(str(embeddings_file), embeddings_matrix)

    # Save structured metadata as JSON
    index_manifest = {
        "event_id": event_id,
        "created_at": datetime.now().isoformat(),
        "model_name": RECOGNITION_MODEL,
        "detector_backend": DETECTOR_BACKEND,
        "embedding_dim": EMBEDDING_DIM,
        "total_photos": len(gallery_images),
        "total_faces": len(faces_metadata),
        "photos_with_faces": len(gallery_images) - len(photos_without_faces),
        "photos_without_faces": photos_without_faces,
        "embeddings_file": embeddings_file.name,
        "faces": faces_metadata,
    }

    with open(metadata_file, "w", encoding="utf-8") as f:
        json.dump(index_manifest, f, indent=2)

    print("\n" + "═" * 62)
    print("  I N D E X I N G   C O M P L E T E   ✓")
    print("═" * 62)
    print(f"  Photographs indexed : {len(gallery_images)}")
    print(f"  Total faces cataloged: {len(faces_metadata)}")
    print(f"  Embeddings matrix   : {embeddings_matrix.shape} -> {embeddings_file.name}")
    print(f"  Metadata catalog    : {metadata_file.name} ({len(faces_metadata)} face records)")
    print(f"  Indexing time       : {elapsed:.2f} seconds")
    print("═" * 62 + "\n")

    return len(gallery_images), len(faces_metadata), elapsed


def main():
    parser = argparse.ArgumentParser(
        description="FindZora v2 Indexer: Build persistent face and landmark index."
    )
    parser.add_argument("--gallery", default="dataset/gallery", help="Path to event photos folder.")
    parser.add_argument("--output-dir", default="index", help="Output directory for index files.")
    parser.add_argument("--event-id", default="event_001", help="Identifier for this event.")
    parser.add_argument("--force-rebuild", action="store_true", help="Force rebuild even if index exists.")
    args = parser.parse_args()

    build_index(
        gallery_dir=args.gallery,
        output_dir=args.output_dir,
        event_id=args.event_id,
        force_rebuild=args.force_rebuild,
    )


if __name__ == "__main__":
    main()
