"""
FindZora – Ingestion Queue Manager
==================================
Senior Developer: Antigravity AI Assistant
MCA Project – AI-Powered Event Photo Discovery

PURPOSE:
  Manages folder staging for Cameraman Live Ingestion:
    - dataset/incoming/   : Raw event photos waiting to be indexed ("Pending Index")
    - dataset/indexed/    : Verified photos whose faces are in the index ("Indexed Successfully")
    - dataset/quarantine/ : Non-image or corrupted files
"""

from pathlib import Path
import shutil

PROJECT_ROOT = Path(__file__).resolve().parent.parent
INCOMING_DIR = PROJECT_ROOT / "dataset" / "incoming"
INDEXED_DIR = PROJECT_ROOT / "dataset" / "indexed"
QUARANTINE_DIR = PROJECT_ROOT / "dataset" / "quarantine"
SUPPORTED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}


def init_queue_directories():
    """Ensure all staging folders exist."""
    INCOMING_DIR.mkdir(parents=True, exist_ok=True)
    INDEXED_DIR.mkdir(parents=True, exist_ok=True)
    QUARANTINE_DIR.mkdir(parents=True, exist_ok=True)
    return INCOMING_DIR, INDEXED_DIR, QUARANTINE_DIR


def is_supported_image(file_path: Path) -> bool:
    return file_path.suffix.lower() in SUPPORTED_EXTENSIONS


def move_to_indexed(file_path: Path) -> Path:
    """Safely move a photo from incoming to indexed directory."""
    INDEXED_DIR.mkdir(parents=True, exist_ok=True)
    dest = INDEXED_DIR / file_path.name
    # Handle name collision if file already exists
    if dest.exists():
        stem = file_path.stem
        suffix = file_path.suffix
        counter = 1
        while dest.exists():
            dest = INDEXED_DIR / f"{stem}_{counter}{suffix}"
            counter += 1
    shutil.move(str(file_path), str(dest))
    return dest


def move_to_quarantine(file_path: Path) -> Path:
    """Move corrupted or unsupported files out of the pipeline."""
    QUARANTINE_DIR.mkdir(parents=True, exist_ok=True)
    dest = QUARANTINE_DIR / file_path.name
    shutil.move(str(file_path), str(dest))
    return dest


if __name__ == "__main__":
    inc, idx, qua = init_queue_directories()
    print(f"Queue initialized:\n  Incoming  : {inc}\n  Indexed   : {idx}\n  Quarantine: {qua}")
