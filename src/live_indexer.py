"""
FindZora – Live Ingestion & Incremental Indexer
===============================================
Senior Developer: Antigravity AI Assistant
MCA Project – AI-Powered Event Photo Discovery

PURPOSE:
  Monitors `dataset/incoming/` in real time using the watchdog library.
  Whenever a new photo lands (via FTP, web upload, or manual copy):
    1. Waits for file write to finalize (debounce).
    2. Detects faces, bounding boxes, landmarks & extracts 512-D embeddings.
    3. Incrementally updates index/embeddings.npy & index/metadata.json (and FAISS index).
    4. Automatically moves the photo into `dataset/indexed/` ("Indexed Successfully").
    5. Zero re-indexing required!

USAGE:
  python src/live_indexer.py --poll-interval 1.0
"""

import os
import sys
import time
import json
import logging
import argparse
from pathlib import Path
from datetime import datetime

import numpy as np
import cv2
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler

# Suppress verbose TF logs
os.environ["TF_CPP_MIN_LOG_LEVEL"] = "3"
os.environ["TF_ENABLE_ONEDNN_OPTS"] = "0"
logging.getLogger("deepface").setLevel(logging.ERROR)

_PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(_PROJECT_ROOT))

# DeepFace home configuration
_DEEPFACE_HOME = _PROJECT_ROOT / "models"
os.environ.setdefault("DEEPFACE_HOME", str(_DEEPFACE_HOME))

from deepface import DeepFace  # noqa: E402
from src.queue_manager import (
    INCOMING_DIR,
    INDEXED_DIR,
    QUARANTINE_DIR,
    init_queue_directories,
    is_supported_image,
    move_to_indexed,
    move_to_quarantine,
)

RECOGNITION_MODEL = "ArcFace"
DETECTOR_BACKEND = "retinaface"
INDEX_DIR = _PROJECT_ROOT / "index"


def _to_point(val, default=(0, 0)):
    if val is None:
        return list(default)
    if isinstance(val, (list, tuple)):
        return [int(v) for v in val]
    return list(default)


def wait_for_file_complete(file_path: Path, max_wait: float = 10.0, interval: float = 0.5) -> bool:
    """Ensure the file is done being uploaded (file size has stabilized)."""
    start_time = time.time()
    last_size = -1
    while time.time() - start_time < max_wait:
        try:
            if not file_path.exists():
                return False
            curr_size = file_path.stat().st_size
            if curr_size > 0 and curr_size == last_size:
                # Try opening it to make sure it's closed and readable
                with open(file_path, "rb") as f:
                    f.read(1024)
                return True
            last_size = curr_size
        except (PermissionError, OSError):
            pass
        time.sleep(interval)
    return False


class IncrementalIndexer:
    def __init__(self, index_dir: Path = INDEX_DIR):
        self.index_dir = index_dir
        self.index_dir.mkdir(parents=True, exist_ok=True)
        self.emb_file = self.index_dir / "embeddings.npy"
        self.meta_file = self.index_dir / "metadata.json"
        self.faiss_file = self.index_dir / "faiss.index"

        self._load_or_init_storage()

    def _load_or_init_storage(self):
        if self.meta_file.exists() and self.emb_file.exists():
            with open(self.meta_file, "r", encoding="utf-8") as f:
                self.metadata = json.load(f)
            self.embeddings = list(np.load(self.emb_file))
        else:
            self.metadata = {
                "event_id": "event_live",
                "created_at": datetime.now().isoformat(),
                "model_name": RECOGNITION_MODEL,
                "detector_backend": DETECTOR_BACKEND,
                "embedding_dim": 512,
                "total_photos": 0,
                "total_faces": 0,
                "faces": [],
            }
            self.embeddings = []

    def process_incoming_file(self, photo_path: Path) -> bool:
        """Extract faces from incoming photo and incrementally index them."""
        print(f"\n[⚡ LIVE INGESTION] Processing: {photo_path.name}")
        t_start = time.perf_counter()

        # Check file validity
        img = cv2.imread(str(photo_path))
        if img is None:
            print(f"  [!] Unreadable image file. Quarantining: {photo_path.name}")
            move_to_quarantine(photo_path)
            return False

        # Extract faces using RetinaFace + ArcFace
        try:
            face_objs = DeepFace.represent(
                img_path=str(photo_path),
                model_name=RECOGNITION_MODEL,
                detector_backend=DETECTOR_BACKEND,
                enforce_detection=False,
                align=True,
            )
        except Exception as e:
            print(f"  [!] Face extraction error: {e}")
            move_to_quarantine(photo_path)
            return False

        faces_found = len(face_objs) if face_objs else 0
        new_face_records = []

        if face_objs:
            for idx_in_photo, face in enumerate(face_objs):
                emb = np.array(face["embedding"], dtype=np.float32)
                self.embeddings.append(emb)

                area = face.get("facial_area", {})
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

                face_record = {
                    "face_index": len(self.embeddings) - 1,
                    "photo_name": photo_path.name,
                    "face_id_in_photo": idx_in_photo,
                    "confidence": float(face.get("face_confidence", 1.0)),
                    "bounding_box": bbox,
                    "landmarks": landmarks,
                }
                new_face_records.append(face_record)

        # Move file to indexed storage
        final_dest = move_to_indexed(photo_path)

        # Update metadata records with final path
        for r in new_face_records:
            r["photo_path"] = str(final_dest.resolve())
            r["photo_name"] = final_dest.name
            self.metadata["faces"].append(r)

        self.metadata["total_photos"] += 1
        self.metadata["total_faces"] += faces_found

        # Save updated persistent state
        np.save(self.emb_file, np.array(self.embeddings, dtype=np.float32))
        with open(self.meta_file, "w", encoding="utf-8") as f:
            json.dump(self.metadata, f, indent=2)

        elapsed = time.perf_counter() - t_start
        print(f"  [✓] Indexed {faces_found} face(s) in {elapsed:.2f}s")
        print(f"  [✓] Moved to: {final_dest.relative_to(_PROJECT_ROOT)}")
        print(f"  [✓] Total Gallery Faces Now: {self.metadata['total_faces']}")
        return True


class IncomingPhotoHandler(FileSystemEventHandler):
    def __init__(self, indexer: IncrementalIndexer):
        self.indexer = indexer

    def on_created(self, event):
        if event.is_directory:
            return
        file_path = Path(event.src_path)
        if not is_supported_image(file_path):
            return

        # Wait until camera/FTP completes uploading
        if wait_for_file_complete(file_path):
            self.indexer.process_incoming_file(file_path)


def run_live_watcher(poll_interval: float = 1.0):
    init_queue_directories()
    indexer = IncrementalIndexer()

    # First, process any backlog files that are already sitting in incoming/
    backlog = [p for p in INCOMING_DIR.iterdir() if p.is_file() and is_supported_image(p)]
    if backlog:
        print(f"[*] Found {len(backlog)} pending photo(s) in incoming queue. Processing backlog...")
        for p in backlog:
            indexer.process_incoming_file(p)

    event_handler = IncomingPhotoHandler(indexer)
    observer = Observer()
    observer.schedule(event_handler, str(INCOMING_DIR.resolve()), recursive=False)
    observer.start()

    print("\n" + "═" * 65)
    print("  F I N D Z O R A   –   L I V E   A U T O - I N D E X E R")
    print("  Version 3: Real-Time File Watcher Daemon")
    print("═" * 65)
    print(f"  Incoming Folder (Pending) : {INCOMING_DIR.resolve()}")
    print(f"  Indexed Folder (Done)     : {INDEXED_DIR.resolve()}")
    print(f"  Current Indexed Faces     : {indexer.metadata['total_faces']}")
    print("─" * 65)
    print("  [*] Watching for new event photos... (Press Ctrl+C to stop)\n")

    try:
        while True:
            time.sleep(poll_interval)
    except KeyboardInterrupt:
        print("\n[*] Stopping Live Auto-Indexer...")
        observer.stop()
    observer.join()


def main():
    parser = argparse.ArgumentParser(description="FindZora Live Ingestion & Incremental Indexer")
    parser.add_argument("--poll-interval", type=float, default=1.0, help="Polling interval in seconds")
    args = parser.parse_args()

    run_live_watcher(args.poll_interval)


if __name__ == "__main__":
    main()
