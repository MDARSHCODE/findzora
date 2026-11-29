"""
FindZora – Backend Configuration & Path Management
===================================================
Senior Developer: Antigravity AI Assistant
MCA Project – AI-Powered Event Photo Discovery
"""

from pathlib import Path
import os
import socket

# Base Directories
PROJECT_ROOT = Path(__file__).resolve().parent.parent
BACKEND_DIR = PROJECT_ROOT / "backend"
DATASET_DIR = PROJECT_ROOT / "dataset"
INDEX_DIR = PROJECT_ROOT / "index"
CERTS_DIR = PROJECT_ROOT / "certs"

# ── Clean Dataset Structure ──────────────────────────────────────────────────
# 1. Primary Dataset: Stored event & celebrity photographs
PRIMARY_DATASET_DIR = DATASET_DIR / "Primary_Dataset"

# 2. Live Dataset: Real-time cameraman captures
PRIMARY_DATASET_LIVE_DIR = DATASET_DIR / "Primary_Dataset_Live"
LIVE_INCOMING_DIR = PRIMARY_DATASET_LIVE_DIR / "incoming"
LIVE_INDEXED_DIR = PRIMARY_DATASET_LIVE_DIR / "indexed"

# 3. Query Dataset: Sample attendee selfies & judge demo queries
QUERY_DIR = DATASET_DIR / "query"

# Storage Files
EMBEDDINGS_FILE = INDEX_DIR / "embeddings.npy"
METADATA_FILE = INDEX_DIR / "metadata.json"
FAISS_INDEX_FILE = INDEX_DIR / "faiss.index"

# Models and Extensions
RECOGNITION_MODEL = "ArcFace"
DETECTOR_BACKEND = "retinaface"
EMBEDDING_DIM = 512
SUPPORTED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}

# Point DeepFace cache to project models folder
DEEPFACE_HOME = PROJECT_ROOT / "models"
os.environ.setdefault("DEEPFACE_HOME", str(DEEPFACE_HOME))


def init_all_directories():
    """Ensure all critical folders exist."""
    PRIMARY_DATASET_DIR.mkdir(parents=True, exist_ok=True)
    LIVE_INCOMING_DIR.mkdir(parents=True, exist_ok=True)
    LIVE_INDEXED_DIR.mkdir(parents=True, exist_ok=True)
    QUERY_DIR.mkdir(parents=True, exist_ok=True)
    INDEX_DIR.mkdir(parents=True, exist_ok=True)
    CERTS_DIR.mkdir(parents=True, exist_ok=True)


def get_local_ip() -> str:
    """Auto-detect laptop Wi-Fi IP address."""
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
    except Exception:
        ip = "127.0.0.1"
    finally:
        s.close()
    return ip
