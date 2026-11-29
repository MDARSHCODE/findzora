"""
FindZora – Open Source Face Recognition (Powered by ageitgey/face_recognition)
=============================================================================
Uses dlib's state-of-the-art 128-dimensional Deep Metric Learning model
(ResNet-34 based), achieving 99.38% accuracy on LFW benchmark.

PURPOSE:
  Scans all photographs in dataset/gallery, detects every face, extracts 128-D
  facial feature vectors, and saves them into a fast persistent pickle cache.

USAGE:
  python face_recognition_open_source_github/index_gallery.py --gallery dataset/gallery
"""

import os
import sys
import time
import pickle
import argparse
from pathlib import Path

import cv2
import numpy as np
from tqdm import tqdm

try:
    import face_recognition
except ImportError:
    print("\n[!] 'face_recognition' is not installed yet.")
    print("    Please run: pip install face-recognition (or pip install dlib-bin face-recognition)\n")
    sys.exit(1)

SUPPORTED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}


def get_image_files(folder: Path):
    return [
        p for p in folder.iterdir()
        if p.is_file() and p.suffix.lower() in SUPPORTED_EXTENSIONS
    ]


def main():
    parser = argparse.ArgumentParser(description="Index gallery using ageitgey/face_recognition")
    parser.add_argument("--gallery", type=str, default="dataset/gallery", help="Path to gallery folder")
    parser.add_argument("--output-dir", type=str, default="face_recognition_open_source_github/index_data", help="Output directory")
    parser.add_argument("--model", type=str, default="hog", choices=["hog", "cnn"], help="'hog' (fast, CPU) or 'cnn' (GPU/slower)")
    args = parser.parse_args()

    gallery_path = Path(args.gallery)
    if not gallery_path.exists():
        print(f"[!] Gallery folder not found: {gallery_path}")
        return

    out_dir = Path(args.output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    images = get_image_files(gallery_path)
    total_images = len(images)
    print("\n" + "=" * 65)
    print("  F I N D Z O R A   –   G A L L E R Y   I N D E X E R")
    print("  Powered by: ageitgey/face_recognition (dlib ResNet-34)")
    print("=" * 65)
    print(f"  Gallery folder   : {gallery_path.resolve()}")
    print(f"  Total photos     : {total_images}")
    print(f"  Detection model  : {args.model.upper()}")
    print("-" * 65)

    all_face_encodings = []
    all_face_metadata = []
    face_count = 0

    start_time = time.perf_counter()

    for idx, img_path in enumerate(tqdm(images, desc="Indexing Gallery")):
        try:
            # Load image using face_recognition (RGB format)
            img = face_recognition.load_image_file(str(img_path))

            # Detect face locations: (top, right, bottom, left)
            face_locations = face_recognition.face_locations(img, model=args.model)
            if not face_locations:
                continue

            # Compute 128-dimensional face encodings
            encodings = face_recognition.face_encodings(img, known_face_locations=face_locations)

            for face_idx, (loc, enc) in enumerate(zip(face_locations, encodings)):
                top, right, bottom, left = loc
                all_face_encodings.append(enc)
                all_face_metadata.append({
                    "face_id": face_count,
                    "photo_name": img_path.name,
                    "photo_path": str(img_path.resolve()),
                    "bbox": {
                        "top": int(top),
                        "right": int(right),
                        "bottom": int(bottom),
                        "left": int(left),
                        "width": int(right - left),
                        "height": int(bottom - top),
                    }
                })
                face_count += 1

        except Exception as e:
            # Skip corrupted images gracefully
            continue

    total_time = time.perf_counter() - start_time

    # Save to disk
    encodings_matrix = np.array(all_face_encodings, dtype=np.float64)
    data_bundle = {
        "encodings": encodings_matrix,
        "metadata": all_face_metadata,
        "total_images": total_images,
        "total_faces": face_count,
        "model": args.model,
    }

    cache_file = out_dir / "gallery_index.pkl"
    with open(cache_file, "wb") as f:
        pickle.dump(data_bundle, f)

    print("\n" + "=" * 65)
    print("  I N D E X I N G   C O M P L E T E   ✓")
    print(f"  Photographs scanned  : {total_images}")
    print(f"  Faces cataloged      : {face_count}")
    print(f"  Index saved to       : {cache_file}")
    print(f"  Total time           : {total_time:.2f} seconds")
    print("=" * 65 + "\n")


if __name__ == "__main__":
    main()
