"""
FindZora – Live Ingestion & Incremental Indexer (Version 4.0)
=============================================================
Senior Developer: Antigravity AI Assistant
MCA Project – AI-Powered Event Photo Discovery

PURPOSE:
  Monitors `dataset/Primary_Dataset_Live/incoming/` in real time.
  When a photo lands (from the cameraman viewfinder or upload):
    1. Extracts faces and embeddings using RetinaFace + ArcFace.
    2. Incrementally appends to the unified FAISS index & metadata.json.
    3. Moves the photo into `dataset/Primary_Dataset_Live/indexed/`.
    4. Makes the photo immediately discoverable in `/search` in < 5 milliseconds!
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

# Suppress TF logs
os.environ["TF_CPP_MIN_LOG_LEVEL"] = "3"
os.environ["TF_ENABLE_ONEDNN_OPTS"] = "0"
logging.getLogger("deepface").setLevel(logging.ERROR)

_PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(_PROJECT_ROOT))

from backend.config import (
    LIVE_INCOMING_DIR,
    LIVE_INDEXED_DIR,
    SUPPORTED_EXTENSIONS,
    init_all_directories,
)
from backend.engine import FaceIndexEngine, _to_point


def is_supported_image(file_path: Path) -> bool:
    return file_path.suffix.lower() in SUPPORTED_EXTENSIONS


def wait_for_file_complete(file_path: Path, max_wait: float = 10.0, interval: float = 0.5) -> bool:
    start_time = time.time()
    last_size = -1
    while time.time() - start_time < max_wait:
        try:
            if not file_path.exists():
                return False
            curr_size = file_path.stat().st_size
            if curr_size > 0 and curr_size == last_size:
                with open(file_path, "rb") as f:
                    f.read(1024)
                return True
            last_size = curr_size
        except (PermissionError, OSError):
            pass
        time.sleep(interval)
    return False


def move_to_live_indexed(file_path: Path) -> Path:
    LIVE_INDEXED_DIR.mkdir(parents=True, exist_ok=True)
    dest = LIVE_INDEXED_DIR / file_path.name
    counter = 1
    stem = file_path.stem
    suffix = file_path.suffix
    while dest.exists():
        dest = LIVE_INDEXED_DIR / f"{stem}_{counter}{suffix}"
        counter += 1
    import shutil
    shutil.move(str(file_path), str(dest))
    return dest


class LivePhotoHandler(FileSystemEventHandler):
    def __init__(self, engine: FaceIndexEngine):
        self.engine = engine

    def on_created(self, event):
        if event.is_directory:
            return
        file_path = Path(event.src_path)
        if not is_supported_image(file_path):
            return

        if wait_for_file_complete(file_path):
            self.process_photo(file_path)

    def process_photo(self, photo_path: Path):
        print(f"\n[⚡ LIVE INGESTION] Processing: {photo_path.name}")
        t0 = time.perf_counter()

        # Extract faces
        face_objs = self.engine.extract_faces_from_image(photo_path)
        faces_found = len(face_objs) if face_objs else 0

        # Move to indexed storage
        final_dest = move_to_live_indexed(photo_path)

        if face_objs:
            for idx_in_photo, face in enumerate(face_objs):
                emb = np.array(face["embedding"], dtype=np.float32)
                self.engine.embeddings.append(emb)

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

                self.engine.metadata["faces"].append({
                    "face_index": len(self.engine.embeddings) - 1,
                    "photo_name": final_dest.name,
                    "photo_path": str(final_dest.resolve()),
                    "face_id_in_photo": idx_in_photo,
                    "confidence": float(face.get("face_confidence", 1.0)),
                    "bounding_box": bbox,
                    "landmarks": landmarks,
                })

            self.engine.save_index()

        elapsed = time.perf_counter() - t0
        print(f"  [✓] Indexed {faces_found} face(s) in {elapsed:.2f}s")
        print(f"  [✓] Stored: {final_dest.name}")
        print(f"  [✓] Total Database Faces: {len(self.engine.embeddings)}")


def run_watcher(poll_interval: float = 1.0):
    init_all_directories()
    engine = FaceIndexEngine()

    # Process backlog
    backlog = [p for p in LIVE_INCOMING_DIR.iterdir() if p.is_file() and is_supported_image(p)]
    handler = LivePhotoHandler(engine)
    if backlog:
        print(f"[*] Processing {len(backlog)} backlog files in incoming...")
        for p in backlog:
            handler.process_photo(p)

    observer = Observer()
    observer.schedule(handler, str(LIVE_INCOMING_DIR.resolve()), recursive=False)
    observer.start()

    print("\n" + "═" * 65)
    print("  F I N D Z O R A   –   L I V E   A U T O - I N D E X E R")
    print("  Version 4.0: Dual-Dataset Ingestion Daemon")
    print("═" * 65)
    print(f"  Incoming Queue Folder : {LIVE_INCOMING_DIR.resolve()}")
    print(f"  Live Indexed Folder   : {LIVE_INDEXED_DIR.resolve()}")
    print(f"  Total Faces in Index  : {len(engine.embeddings)}")
    print("─" * 65)
    print("  [*] Watching for incoming event photos... (Ctrl+C to stop)\n")

    try:
        while True:
            time.sleep(poll_interval)
    except KeyboardInterrupt:
        observer.stop()
    observer.join()


if __name__ == "__main__":
    run_watcher()
