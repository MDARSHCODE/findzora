"""
FindZora – Search Person (Powered by ageitgey/face_recognition)
==============================================================
Uses Euclidean face distance metric:
  - Distance <= 0.60: Default threshold for standard face recognition
  - Distance <= 0.50: Strict threshold (low false positives)
  - Distance <= 0.65: Relaxed threshold (great for sunglasses, side angles, lighting changes)

USAGE:
  python face_recognition_open_source_github/search_person.py --query dataset/query/target_srk_query.jpg --tolerance 0.60
"""

import sys
import time
import pickle
import argparse
from pathlib import Path

import numpy as np

try:
    import face_recognition
except ImportError:
    print("\n[!] 'face_recognition' is not installed yet.")
    print("    Please run: pip install face-recognition (or pip install dlib-bin face-recognition)\n")
    sys.exit(1)


def main():
    parser = argparse.ArgumentParser(description="Search person using ageitgey/face_recognition")
    parser.add_argument("--query", type=str, required=True, help="Path to query image")
    parser.add_argument("--index", type=str, default="face_recognition_open_source_github/index_data/gallery_index.pkl", help="Path to gallery index pickle file")
    parser.add_argument("--tolerance", type=float, default=0.60, help="Distance threshold (default: 0.60. Lower is stricter, higher is more relaxed)")
    parser.add_argument("--show-details", action="store_true", help="Show face bounding box details")
    args = parser.parse_args()

    q_path = Path(args.query)
    if not q_path.exists():
        print(f"[!] Query image not found: {q_path}")
        return

    idx_file = Path(args.index)
    if not idx_file.exists():
        print(f"[!] Index file not found at: {idx_file}")
        print("    Please run index_gallery.py first.")
        return

    # Load gallery index
    with open(idx_file, "rb") as f:
        data = pickle.load(f)

    gallery_encodings = data["encodings"]
    gallery_metadata = data["metadata"]
    total_faces = len(gallery_encodings)

    print("\n" + "=" * 65)
    print("  F I N D Z O R A   –   S E A R C H   E N G I N E")
    print("  Powered by: ageitgey/face_recognition (dlib ResNet-34)")
    print("=" * 65)
    print(f"  Query image      : {q_path.name}")
    print(f"  Indexed faces    : {total_faces}")
    print(f"  Tolerance        : {args.tolerance:.2f} (distance <= {args.tolerance:.2f} matches)")
    print("-" * 65)

    # Load query image and extract encoding
    t_start_query = time.perf_counter()
    query_img = face_recognition.load_image_file(str(q_path))
    query_locations = face_recognition.face_locations(query_img)

    if not query_locations:
        print("[!] No face found in query photo! Try another photo.")
        return

    # If query photo has sunglasses or multiple faces, compute encodings for all and pick the first
    query_encodings = face_recognition.face_encodings(query_img, known_face_locations=query_locations)
    query_enc = query_encodings[0]
    query_time = time.perf_counter() - t_start_query

    # Compute Euclidean distances to all indexed gallery faces
    t_start_search = time.perf_counter()
    distances = face_recognition.face_distance(gallery_encodings, query_enc)
    search_time_ms = (time.perf_counter() - t_start_search) * 1000

    # Group matches by photograph
    photo_matches = {}
    for idx, dist in enumerate(distances):
        if dist <= args.tolerance:
            meta = gallery_metadata[idx]
            p_name = meta["photo_name"]
            similarity_pct = max(0.0, (1.0 - (dist / args.tolerance))) * 100.0

            if p_name not in photo_matches:
                photo_matches[p_name] = {
                    "photo_name": p_name,
                    "photo_path": meta["photo_path"],
                    "best_distance": float(dist),
                    "best_similarity": similarity_pct,
                    "matched_faces": [],
                }
            else:
                if dist < photo_matches[p_name]["best_distance"]:
                    photo_matches[p_name]["best_distance"] = float(dist)
                    photo_matches[p_name]["best_similarity"] = similarity_pct

            photo_matches[p_name]["matched_faces"].append({
                "face_id": meta["face_id"],
                "distance": float(dist),
                "bbox": meta["bbox"],
            })

    # Sort photos by best distance ascending (lower distance = better match)
    ranked_photos = sorted(photo_matches.values(), key=lambda x: x["best_distance"])

    print(f"  Matching photos found : {len(ranked_photos)}")
    print(f"  Query extraction time : {query_time:.3f} s")
    print(f"  Search comparison time: {search_time_ms:.2f} ms")
    print("-" * 65)

    if ranked_photos:
        print("\n  Matching Photographs (Ranked by Confidence):\n")
        for rank, match in enumerate(ranked_photos, start=1):
            dist = match["best_distance"]
            sim = match["best_similarity"]
            bar_len = int((1.0 - (dist / args.tolerance)) * 20)
            bar = "█" * max(0, bar_len) + " " * max(0, 20 - bar_len)

            print(f"  {rank:2d}. {match['photo_name']:<32} Dist: {dist:.4f}  |{bar}|  ({sim:.1f}% confidence)")

            if args.show_details:
                for f in match["matched_faces"]:
                    b = f["bbox"]
                    print(f"      └─ Face #{f['face_id']}: box=[top={b['top']}, right={b['right']}, bottom={b['bottom']}, left={b['left']}], dist={f['distance']:.4f}")
                print()
    else:
        print(f"\n  [!] No photos matched below distance threshold {args.tolerance:.2f}.")
        print("      Try relaxing the tolerance with: --tolerance 0.65")

    print("=" * 65 + "\n")


if __name__ == "__main__":
    main()
