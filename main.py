"""
FindZora – Core AI Algorithm & Application Entry Point (main.py)
=================================================================
MCA Major Project – Evaluator & Architecture Module

HOW THE 3 TOP-LEVEL MODULES WORK TOGETHER:
  1. `main.py` (THIS FILE – Core AI Engine & Server Orchestrator):
       - Runs RetinaFace face detection + 5-point landmark affine alignment.
       - Extracts 512-D ArcFace embeddings and applies L2 normalization.
       - Executes sub-millisecond FAISS `IndexFlatIP` cosine similarity search
         (default threshold = 0.45) with incremental live indexing.
       - Enforces the ArcFace Singularity / Occlusion Gate (`raw norm > 6.5` or
         `cosine > 0.70` to collapsed centroid -> returns strict `null`).
       - Launches the HTTPS FastAPI + Uvicorn server (and optional FTP server).
  2. `frontend.py`:
       - Serves the Attendee Discovery Portal (`/search`), Pro Cameraman Hub
         (`/cameraman`, PIN `6565`), OpenCV 24px quiet-zone QR (`/api/qr`),
         and the startup Tkinter QR popup window.
  3. `ftp_transfer.py`:
       - Handles mobile-to-PC photo ingestion over LAN HTTPS (`/api/upload`),
         optional DSLR FTP transfer (port `2121`), and self-signed TLS certs.

USAGE:
  python main.py --port 8000
  python main.py --port 8000 --sync-index
  python main.py --port 8000 --ftp
"""

import argparse
import threading

from backend.config import (
    PRIMARY_DATASET_DIR,
    LIVE_INDEXED_DIR,
    CERTS_DIR,
    init_all_directories,
    get_local_ip,
)
from backend.engine import FaceIndexEngine, l2_normalize
from frontend import launch_qr_popup
from ftp_transfer import ensure_ssl_certificates, run_ftp_server


def start_findzora():
    parser = argparse.ArgumentParser(description="FindZora Version 6.0 – Unified Launcher")
    parser.add_argument("--port", type=int, default=8000, help="HTTPS server port (default: 8000)")
    parser.add_argument("--host", type=str, default="0.0.0.0", help="Bind host (default: 0.0.0.0)")
    parser.add_argument("--sync-index", action="store_true", help="Sync all dataset photos into FAISS")
    parser.add_argument("--no-qr-popup", action="store_true", help="Disable startup Tkinter QR popup")
    parser.add_argument("--ftp", action="store_true", help="Also launch Cameraman FTP server on port 2121")
    args = parser.parse_args()

    init_all_directories()

    # Import FastAPI app & shared FaceIndexEngine instance
    import backend.api as api
    api.SERVER_PORT = args.port

    if args.sync_index:
        print("[*] Synchronizing face index across Primary_Dataset and Primary_Dataset_Live...")
        api.engine.sync_all_photos(force=False)

    # Flush any queued incoming cameraman snaps immediately on startup
    api.engine.process_incoming_photos()

    # Warm up RetinaFace + ArcFace in background RAM
    threading.Thread(target=api.engine.warmup, daemon=True).start()

    if args.ftp:
        threading.Thread(target=run_ftp_server, kwargs={"port": 2121}, daemon=True).start()

    local_ip = get_local_ip()
    search_url = f"https://{local_ip}:{args.port}/search"

    if not args.no_qr_popup:
        launch_qr_popup(search_url)

    print("\n" + "═" * 65)
    print("  F I N D Z O R A   –   V E R S I O N   6 . 0   ( M A I N )")
    print("  RetinaFace + ArcFace 512-D + FAISS IndexFlatIP + Occlusion Gate")
    print("═" * 65)
    print(f"  Primary Dataset Photos   : {len(list(PRIMARY_DATASET_DIR.glob('*.*')))}")
    print(f"  Live Captured Photos     : {len(list(LIVE_INDEXED_DIR.glob('*.*')))}")
    print(f"  Total Faces in Index     : {len(api.engine.embeddings)}")
    print("─" * 65)
    print(f"  CAMERAMAN HUB (PIN 6565) : https://{local_ip}:{args.port}/cameraman")
    print(f"  ATTENDEE DISCOVERY       : {search_url}")
    print(f"  ATTENDEE QR CODE IMAGE   : https://{local_ip}:{args.port}/api/qr")
    print(f"  MASTER DOCUMENTATION     : https://{local_ip}:{args.port}/docs")
    print("═" * 65 + "\n")

    cert_path, key_path = ensure_ssl_certificates(CERTS_DIR)
    import uvicorn
    uvicorn.run(
        api.app,
        host=args.host,
        port=args.port,
        ssl_certfile=str(cert_path),
        ssl_keyfile=str(key_path),
        log_level="info",
    )


if __name__ == "__main__":
    start_findzora()
