"""
FindZora – Unified Vector Search & Face Indexing Core
=====================================================
Senior Developer: Antigravity AI Assistant
MCA Project – AI-Powered Event Photo Discovery

PURPOSE:
  Consolidated face recognition engine supporting:
    - RetinaFace face detection with landmark extraction
    - 512-D ArcFace Deep Feature Embeddings
    - FAISS IndexFlatIP (Cosine Similarity) for sub-millisecond search
    - Dual folder resolution: searches across both Primary_Dataset and Primary_Dataset_Live/indexed
"""

import os
import sys
import time
import json
import shutil
import logging
import threading
from pathlib import Path
from datetime import datetime

import numpy as np
import cv2
import faiss
from tqdm import tqdm

# Suppress TF logs
os.environ["TF_CPP_MIN_LOG_LEVEL"] = "3"
os.environ["TF_ENABLE_ONEDNN_OPTS"] = "0"
logging.getLogger("deepface").setLevel(logging.ERROR)

from backend.config import (
    PRIMARY_DATASET_DIR,
    LIVE_INCOMING_DIR,
    LIVE_INDEXED_DIR,
    INDEX_DIR,
    EMBEDDINGS_FILE,
    METADATA_FILE,
    FAISS_INDEX_FILE,
    RECOGNITION_MODEL,
    DETECTOR_BACKEND,
    EMBEDDING_DIM,
    SUPPORTED_EXTENSIONS,
)

from deepface import DeepFace  # noqa: E402


def l2_normalize(vectors: np.ndarray) -> np.ndarray:
    if len(vectors.shape) == 1:
        vectors = vectors.reshape(1, -1)
    norms = np.linalg.norm(vectors, axis=1, keepdims=True)
    norms[norms == 0] = 1e-10
    return vectors / norms


def _to_point(val, default=(0, 0)):
    if val is None:
        return list(default)
    if isinstance(val, (list, tuple)):
        return [int(v) for v in val]
    return list(default)


class FaceIndexEngine:
    def __init__(self):
        self.embeddings = []
        self.metadata = {
            "version": "4.0",
            "updated_at": datetime.now().isoformat(),
            "model_name": RECOGNITION_MODEL,
            "detector_backend": DETECTOR_BACKEND,
            "embedding_dim": EMBEDDING_DIM,
            "total_photos": 0,
            "total_faces": 0,
            "faces": [],
        }
        self.faiss_index = None
        self._collapse_dir = None
        self._lock = threading.Lock()
        self.load_index()
        self._update_collapse_dir()

    def load_index(self):
        if METADATA_FILE.exists() and EMBEDDINGS_FILE.exists():
            try:
                with open(METADATA_FILE, "r", encoding="utf-8") as f:
                    self.metadata = json.load(f)
                arr = np.load(EMBEDDINGS_FILE).astype(np.float32)
                self.embeddings = list(arr)

                if FAISS_INDEX_FILE.exists():
                    self.faiss_index = faiss.read_index(str(FAISS_INDEX_FILE))
                elif len(self.embeddings) > 0:
                    self.rebuild_faiss()
            except Exception as e:
                print(f"[!] Warning reading index files: {e}")

    def save_index(self):
        INDEX_DIR.mkdir(parents=True, exist_ok=True)
        if len(self.embeddings) > 0:
            arr = np.array(self.embeddings, dtype=np.float32)
            np.save(EMBEDDINGS_FILE, arr)
            self.rebuild_faiss()

        self.metadata["total_faces"] = len(self.embeddings)
        self.metadata["updated_at"] = datetime.now().isoformat()
        with open(METADATA_FILE, "w", encoding="utf-8") as f:
            json.dump(self.metadata, f, indent=2)

    def _update_collapse_dir(self):
        """Compute the unit centroid of saturated/collapsed ArcFace vectors (raw norm > 7.5)."""
        if not self.embeddings:
            self._collapse_dir = None
            return
        arr = np.array(self.embeddings, dtype=np.float32)
        norms = np.linalg.norm(arr, axis=1)
        high = arr[norms > 7.5]
        if len(high) == 0:
            self._collapse_dir = None
            return
        norm_high = l2_normalize(high)
        self._collapse_dir = l2_normalize(norm_high.mean(axis=0))[0]

    def _is_collapsed_embedding(self, emb: np.ndarray) -> bool:
        """Detect occluded/corrupted ArcFace embeddings that collapse to a singular direction."""
        raw_norm = float(np.linalg.norm(emb))
        if raw_norm > 6.5:
            return True
        if self._collapse_dir is not None:
            unit = l2_normalize(emb)[0]
            if float(np.dot(unit, self._collapse_dir)) > 0.70:
                return True
        return False

    def rebuild_faiss(self):
        if len(self.embeddings) == 0:
            return
        arr = np.array(self.embeddings, dtype=np.float32)
        norm_arr = l2_normalize(arr)
        idx = faiss.IndexFlatIP(EMBEDDING_DIM)
        idx.add(norm_arr)
        self.faiss_index = idx
        faiss.write_index(idx, str(FAISS_INDEX_FILE))

    def extract_faces_from_image(self, img_path: Path):
        try:
            faces = DeepFace.represent(
                img_path=str(img_path),
                model_name=RECOGNITION_MODEL,
                detector_backend=DETECTOR_BACKEND,
                enforce_detection=True,
                align=True,
            )
            return [f for f in faces if float(f.get("face_confidence", 0.0)) >= 0.70]
        except Exception:
            return []

    def warmup(self):
        """Pre-load RetinaFace + ArcFace models into memory for instant snap & search."""
        try:
            dummy = np.zeros((160, 160, 3), dtype=np.uint8)
            DeepFace.represent(
                img_path=dummy,
                model_name=RECOGNITION_MODEL,
                detector_backend=DETECTOR_BACKEND,
                enforce_detection=False,
                align=False,
            )
            print("[✓] AI Models warmed up (RetinaFace + ArcFace ready in RAM)")
        except Exception as e:
            print(f"[!] Model warmup note: {e}")

    def locate_photo_file(self, photo_name: str) -> Path:
        """Find photograph in Primary_Dataset or Primary_Dataset_Live/indexed."""
        p1 = PRIMARY_DATASET_DIR / photo_name
        if p1.exists():
            return p1
        p2 = LIVE_INDEXED_DIR / photo_name
        if p2.exists():
            return p2
        return p1

    def sync_all_photos(self, force: bool = False):
        """Indexes all photos across both Primary_Dataset and Primary_Dataset_Live/indexed."""
        photos = []
        for d in [PRIMARY_DATASET_DIR, LIVE_INDEXED_DIR]:
            if d.exists():
                photos.extend([
                    p for p in d.iterdir()
                    if p.is_file() and p.suffix.lower() in SUPPORTED_EXTENSIONS
                ])

        existing_names = {f["photo_name"] for f in self.metadata.get("faces", [])}
        if force:
            self.embeddings = []
            self.metadata["faces"] = []
            existing_names = set()

        pending = [p for p in photos if p.name not in existing_names]
        print(f"\n[*] Total photos across datasets: {len(photos)}")
        print(f"[*] Already indexed: {len(photos) - len(pending)} | New to index: {len(pending)}")

        if not pending:
            print("[✓] All photographs are already up to date in the index!")
            if self.faiss_index is None and len(self.embeddings) > 0:
                self.rebuild_faiss()
            return

        for photo in tqdm(pending, desc="Indexing Photos"):
            self._append_photo_faces(photo)

        self.metadata["total_photos"] = len(photos)
        self.save_index()
        print(f"\n[✓] Indexing complete! Total cataloged faces: {len(self.embeddings)}")

    def _append_photo_faces(self, photo: Path) -> int:
        """Extract faces from a single photo and append embeddings + metadata."""
        faces = self.extract_faces_from_image(photo)
        added = 0
        for idx_in_photo, f in enumerate(faces):
            emb = np.array(f["embedding"], dtype=np.float32)
            self.embeddings.append(emb)

            area = f.get("facial_area", {})
            bbox = {
                "x": int(area.get("x", 0)),
                "y": int(area.get("y", 0)),
                "w": int(area.get("w", 0)),
                "h": int(area.get("h", 0)),
            }
            landmarks = {
                "left_eye": _to_point(area.get("left_eye")),
                "right_eye": _to_point(area.get("right_eye")),
                "nose": _to_point(area.get("nose")),
                "mouth_left": _to_point(area.get("mouth_left")),
                "mouth_right": _to_point(area.get("mouth_right")),
            }
            self.metadata["faces"].append({
                "face_index": len(self.embeddings) - 1,
                "photo_name": photo.name,
                "photo_path": str(photo.resolve()),
                "face_id_in_photo": idx_in_photo,
                "confidence": float(f.get("face_confidence", 1.0)),
                "bounding_box": bbox,
                "landmarks": landmarks,
            })
            added += 1
        return added

    def process_incoming_photos(self) -> int:
        """Move queued incoming live photos to indexed/ and incrementally update FAISS."""
        if not LIVE_INCOMING_DIR.exists():
            return 0

        LIVE_INDEXED_DIR.mkdir(parents=True, exist_ok=True)
        processed_count = 0
        new_embs = []
        with self._lock:
            incoming = sorted([
                p for p in LIVE_INCOMING_DIR.iterdir()
                if p.is_file() and p.suffix.lower() in SUPPORTED_EXTENSIONS
            ])
            if not incoming:
                return 0

            for src in incoming:
                dest = LIVE_INDEXED_DIR / src.name
                counter = 1
                while dest.exists():
                    dest = LIVE_INDEXED_DIR / f"{src.stem}_{counter}{src.suffix}"
                    counter += 1
                try:
                    shutil.move(str(src), str(dest))
                    before_len = len(self.embeddings)
                    self._append_photo_faces(dest)
                    if len(self.embeddings) > before_len:
                        new_embs.extend(self.embeddings[before_len:])
                    processed_count += 1
                except Exception as e:
                    print(f"[!] Failed indexing live snap {src.name}: {e}")

            if processed_count > 0:
                self.metadata["total_photos"] = int(self.metadata.get("total_photos", 0)) + processed_count
                if new_embs:
                    if self.faiss_index is None:
                        self.rebuild_faiss()
                    else:
                        norm_new = l2_normalize(np.array(new_embs, dtype=np.float32))
                        self.faiss_index.add(norm_new)
                        faiss.write_index(self.faiss_index, str(FAISS_INDEX_FILE))
                    np.save(EMBEDDINGS_FILE, np.array(self.embeddings, dtype=np.float32))
                self.metadata["total_faces"] = len(self.embeddings)
                self.metadata["updated_at"] = datetime.now().isoformat()
                with open(METADATA_FILE, "w", encoding="utf-8") as f:
                    json.dump(self.metadata, f)
                print(f"[✓] Live-indexed {processed_count} snap(s) | Total faces: {len(self.embeddings)}")
        return processed_count

    def search_person(self, query_img_path: Path, threshold: float = 0.45, top_k: int = 50):
        if not query_img_path.exists():
            raise FileNotFoundError(f"Query image missing: {query_img_path}")

        if self.faiss_index is None or len(self.embeddings) == 0:
            raise RuntimeError("Index is empty. Please run indexer first.")

        t0 = time.perf_counter()
        q_faces = self.extract_faces_from_image(query_img_path)
        if not q_faces:
            return {
                "query_image": str(query_img_path.name),
                "threshold": float(threshold),
                "total_faces_indexed": int(self.faiss_index.ntotal),
                "matches_count": 0,
                "query_extract_time_s": float(round(time.perf_counter() - t0, 3)),
                "faiss_search_time_ms": 0.0,
                "no_face": True,
                "message": "No recognizable face found in query photograph.",
                "results": [],
            }

        if len(q_faces) > 1:
            q_faces = sorted(q_faces, key=lambda x: x.get("face_confidence", 0), reverse=True)

        query_emb = np.array(q_faces[0]["embedding"], dtype=np.float32)
        if self._is_collapsed_embedding(query_emb):
            return {
                "query_image": str(query_img_path.name),
                "threshold": float(threshold),
                "total_faces_indexed": int(self.faiss_index.ntotal),
                "matches_count": 0,
                "query_extract_time_s": float(round(time.perf_counter() - t0, 3)),
                "faiss_search_time_ms": 0.0,
                "no_face": True,
                "message": "Face is occluded or unclear. Please remove any hand/obstruction and try again.",
                "results": [],
            }
        norm_query = l2_normalize(query_emb)
        query_time = time.perf_counter() - t0

        t_search = time.perf_counter()
        scores, indices = self.faiss_index.search(norm_query, min(top_k, self.faiss_index.ntotal))
        search_time_ms = (time.perf_counter() - t_search) * 1000

        photo_matches = {}
        faces_meta = self.metadata["faces"]

        for score, idx in zip(scores[0], indices[0]):
            if idx == -1 or score < threshold:
                continue
            face_info = faces_meta[idx]
            if float(face_info.get("confidence", 1.0)) < 0.70:
                continue
            if idx < len(self.embeddings) and self._is_collapsed_embedding(self.embeddings[idx]):
                continue
            p_name = face_info["photo_name"]

            # Locate actual file on disk; skip if file was deleted
            resolved_path = self.locate_photo_file(p_name)
            if not resolved_path.exists():
                continue

            if p_name not in photo_matches:
                photo_matches[p_name] = {
                    "photo_name": p_name,
                    "photo_path": str(resolved_path.resolve()),
                    "best_score": float(score),
                    "faces": [],
                }
            else:
                if score > photo_matches[p_name]["best_score"]:
                    photo_matches[p_name]["best_score"] = float(score)

            photo_matches[p_name]["faces"].append({
                "face_idx": int(idx),
                "score": float(score),
                "bbox": face_info.get("bounding_box", {}),
                "landmarks": face_info.get("landmarks", {}),
            })

        ranked = sorted(photo_matches.values(), key=lambda x: x["best_score"], reverse=True)
        return {
            "query_image": str(query_img_path.name),
            "threshold": float(threshold),
            "total_faces_indexed": int(self.faiss_index.ntotal),
            "matches_count": int(len(ranked)),
            "query_extract_time_s": float(round(query_time, 3)),
            "faiss_search_time_ms": float(round(search_time_ms, 2)),
            "results": ranked,
        }
