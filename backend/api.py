"""
FindZora – Unified Event Photo Discovery API & Cameraman Viewfinder
===================================================================
Senior Developer: Antigravity AI Assistant
MCA Project – AI-Powered Event Photo Discovery

ROUTES:
  - GET  /cameraman        -> Pro DSLR Hardware Viewfinder Portal (Mobile Camera)
  - POST /api/upload       -> Ingest live camera snap into dataset/Primary_Dataset_Live/incoming/
  - GET  /search           -> Interactive Photo Search UI (Query by selfie or demo figures)
  - POST /api/search       -> Run sub-millisecond FAISS search against indexed faces
  - GET  /api/stats        -> Live metrics (total photos, indexed faces, queue size)
  - GET  /photos/{filename}-> Serve high-res event photographs from either dataset folder
"""

import sys
import shutil
import argparse
from pathlib import Path
from typing import List, Optional

import uvicorn
from fastapi import FastAPI, UploadFile, File, Form, Query, HTTPException, BackgroundTasks
from fastapi.responses import HTMLResponse, RedirectResponse, JSONResponse, FileResponse, Response
from fastapi.middleware.cors import CORSMiddleware

_PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(_PROJECT_ROOT))

from backend.config import (
    PRIMARY_DATASET_DIR,
    LIVE_INCOMING_DIR,
    LIVE_INDEXED_DIR,
    QUERY_DIR,
    CERTS_DIR,
    init_all_directories,
    get_local_ip,
)
from backend.engine import FaceIndexEngine

app = FastAPI(
    title="FindZora API",
    description="Real-Time Event Photo Discovery & Biometric Ingestion System",
    version="4.0",
    docs_url="/api-testing",  # Moves Swagger interactive API to /api-testing
    redoc_url=None,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize Storage & Engine
init_all_directories()
engine = FaceIndexEngine()
SERVER_PORT = 8000

# Read audio files for DSLR Viewfinder
_SHUTTER_AUDIO_FILE = _PROJECT_ROOT / "src" / "shutter_b64.txt"
_FLIP_AUDIO_FILE = _PROJECT_ROOT / "src" / "flip_b64.txt"
SHUTTER_AUDIO_B64 = _SHUTTER_AUDIO_FILE.read_text().strip() if _SHUTTER_AUDIO_FILE.exists() else ""
FLIP_AUDIO_B64 = _FLIP_AUDIO_FILE.read_text().strip() if _FLIP_AUDIO_FILE.exists() else ""


@app.get("/favicon.ico", include_in_schema=False)
def favicon():
    logo_file = _PROJECT_ROOT / "backend" / "logo.png"
    if logo_file.exists():
        return FileResponse(str(logo_file), media_type="image/png")
    svg = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="#a78bfa" stroke-width="2"><path d="M23 19a2 2 0 0 1-2 2H3a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h4l2-3h6l2 3h4a2 2 0 0 1 2 2z"/><circle cx="12" cy="13" r="4"/></svg>'
    return Response(content=svg, media_type="image/svg+xml")


@app.get("/logo.png", include_in_schema=False)
def get_logo():
    logo_file = _PROJECT_ROOT / "backend" / "logo.png"
    if logo_file.exists():
        return FileResponse(str(logo_file), media_type="image/png")
    raise HTTPException(status_code=404, detail="Logo not found")


@app.get("/hero-bg.jpg", include_in_schema=False)
@app.get("/dashboard_bg.jpg", include_in_schema=False)
def get_hero_bg():
    bg_file = _PROJECT_ROOT / "backend" / "hero-bg.jpg"
    if bg_file.exists():
        return FileResponse(str(bg_file), media_type="image/jpeg")
    raise HTTPException(status_code=404, detail="Hero background not found")


def generate_qr_image(url: str, scale: int = 6):
    """Generate a high-contrast QR PIL image with a crisp white quiet zone."""
    import cv2
    from PIL import Image
    encoder = cv2.QRCodeEncoder.create()
    mat = encoder.encode(url)
    h, w = mat.shape
    arr = cv2.resize(mat, (w * scale, h * scale), interpolation=cv2.INTER_NEAREST)
    bordered = cv2.copyMakeBorder(arr, 24, 24, 24, 24, cv2.BORDER_CONSTANT, value=255)
    return Image.fromarray(bordered).convert("RGB")


@app.get("/api/qr", include_in_schema=False)
def get_qr_png(data: Optional[str] = None):
    """Generates an instant high-resolution QR code PNG for the Attendee Search portal."""
    import io
    target_url = data or f"https://{get_local_ip()}:{SERVER_PORT}/search"
    img = generate_qr_image(target_url, scale=6)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    buf.seek(0)
    return Response(content=buf.getvalue(), media_type="image/png")


# ── 1. Serve Photographs Across Both Datasets ────────────────────────────────
@app.get("/photos/{filename}")
def get_photo(filename: str):
    # Check Primary_Dataset first
    target = PRIMARY_DATASET_DIR / filename
    if not target.exists():
        target = _PROJECT_ROOT / "dataset" / "primary_dataset_1" / filename
    if not target.exists():
        target = _PROJECT_ROOT / "dataset" / "primary_dataset_2" / filename
    if not target.exists():
        # Check Live Indexed next
        target = LIVE_INDEXED_DIR / filename
    if not target.exists():
        # Check Query directory
        target = QUERY_DIR / filename
    if not target.exists():
        # Check showcase directory
        target = _PROJECT_ROOT / "backend" / "showcase" / filename
    if not target.exists():
        raise HTTPException(status_code=404, detail="Photo not found")
    return FileResponse(str(target))

@app.get("/showcase/{filename}", include_in_schema=False)
def get_showcase_image(filename: str):
    target = _PROJECT_ROOT / "backend" / "showcase" / filename
    if target.exists():
        return FileResponse(str(target))
    raise HTTPException(status_code=404, detail="Showcase image not found")


# ── 2. Live System Stats & Queries ──────────────────────────────────────────
@app.get("/api/stats")
def get_system_stats():
    primary_count = len(list(PRIMARY_DATASET_DIR.glob("*.*")))
    live_count = len(list(LIVE_INDEXED_DIR.glob("*.*")))
    incoming_count = len(list(LIVE_INCOMING_DIR.glob("*.*")))
    query_count = len(list(QUERY_DIR.glob("*.*")))

    return {
        "status": "online",
        "version": "6.0-final",
        "primary_dataset_photos": primary_count,
        "live_indexed_photos": live_count,
        "total_event_photos": primary_count + live_count,
        "total_faces_cataloged": len(engine.embeddings),
        "incoming_queue_size": incoming_count,
        "queries_available": query_count,
        "model": "RetinaFace + ArcFace 512-D (FAISS IndexFlatIP)",
    }


@app.get("/api/queries")
def get_query_list():
    queries = [
        p.name for p in QUERY_DIR.glob("*.*")
        if p.is_file() and not p.name.startswith(".")
    ]
    return {"queries": sorted(queries)}


@app.get("/api/gallery")
def get_gallery_photos(limit: int = 100, offset: int = 0, include_live: bool = False):
    """
    Returns public verified event photos. Live captured attendee photos
    are strictly excluded by default to protect user biometric privacy.
    """
    photos = []
    datasets = [(PRIMARY_DATASET_DIR, "primary")]
    if include_live:
        datasets.append((LIVE_INDEXED_DIR, "live"))

    for d, source in datasets:
        if d.exists():
            for p in d.iterdir():
                if p.is_file() and p.suffix.lower() in {".jpg", ".jpeg", ".png", ".webp"}:
                    photos.append({
                        "name": p.name,
                        "source": source,
                        "size_kb": round(p.stat().st_size / 1024, 1),
                    })
    photos.reverse()
    return {
        "total": len(photos),
        "photos": photos[offset:offset+limit]
    }


@app.get("/background-wallpaper.jpg", include_in_schema=False)
def get_background_wallpaper():
    bg_file = _PROJECT_ROOT / "backend" / "mockup_reference.jpg"
    if bg_file.exists():
        return FileResponse(str(bg_file), media_type="image/jpeg")
    raise HTTPException(status_code=404, detail="Wallpaper not found")



# ── Protected Database API (PIN: 6565) ─────────────────────────────────────
@app.get("/api/database")
def get_database_structure(pin: str = Query(...), folder: str = Query("all")):
    """
    Protected endpoint to inspect dataset folders (Primary_Dataset, primary_dataset_1,
    primary_dataset_2, Primary_Dataset_Live, query). Requires security PIN 6565.
    """
    if str(pin).strip() != "6565":
        raise HTTPException(status_code=403, detail="Invalid Security PIN. Access Denied.")

    folder_str = folder.default if hasattr(folder, "default") else str(folder)
    folders = {
        "primary_dataset": _PROJECT_ROOT / "dataset" / "Primary_Dataset",
        "primary_dataset_1": _PROJECT_ROOT / "dataset" / "primary_dataset_1",
        "primary_dataset_2": _PROJECT_ROOT / "dataset" / "primary_dataset_2",
        "primary_dataset_live": _PROJECT_ROOT / "dataset" / "Primary_Dataset_Live" / "indexed",
        "query": _PROJECT_ROOT / "dataset" / "query",
    }

    result = {}
    for key, fpath in folders.items():
        if folder_str != "all" and key != folder_str:
            continue
        items = []
        if fpath.exists():
            for p in sorted(fpath.iterdir()):
                if p.is_file() and not p.name.startswith("."):
                    items.append({
                        "name": p.name,
                        "size_kb": round(p.stat().st_size / 1024, 1),
                        "folder": key,
                    })
        result[key] = {
            "folder_name": key,
            "total_files": len(items),
            "files": items[:150]
        }

    return {"status": "authenticated", "datasets": result}

# ── 3. Cameraman Upload Ingestion ───────────────────────────────────────────
@app.post("/api/upload")
async def upload_photos(background_tasks: BackgroundTasks, files: List[UploadFile] = File(...)):
    LIVE_INCOMING_DIR.mkdir(parents=True, exist_ok=True)
    uploaded_names = []

    for file in files:
        if not file.filename:
            continue
        raw_name = Path(file.filename).name
        dest = LIVE_INCOMING_DIR / raw_name

        counter = 1
        stem = dest.stem
        suffix = dest.suffix
        while dest.exists():
            dest = LIVE_INCOMING_DIR / f"{stem}_{counter}{suffix}"
            counter += 1

        contents = await file.read()
        with open(dest, "wb") as f:
            f.write(contents)

        uploaded_names.append(dest.name)

    if uploaded_names:
        background_tasks.add_task(engine.process_incoming_photos)

    return JSONResponse(content={"status": "success", "uploaded": uploaded_names})


# ── 4. Biometric Search API ─────────────────────────────────────────────────
@app.post("/api/search")
async def search_faces(
    file: Optional[UploadFile] = File(None),
    query_filename: Optional[str] = Form(None),
    threshold: Optional[float] = Form(0.45),
    top_k: Optional[int] = Form(50),
):
    # Safely cast form inputs
    try:
        thresh_val = float(threshold) if threshold is not None else 0.45
    except (ValueError, TypeError):
        thresh_val = 0.40

    try:
        top_k_val = int(top_k) if top_k is not None else 50
    except (ValueError, TypeError):
        top_k_val = 50

    if file and file.filename:
        temp_query = QUERY_DIR / f"temp_{Path(file.filename).name}"
        with open(temp_query, "wb") as f:
            f.write(await file.read())
        target_path = temp_query
    elif query_filename:
        target_path = QUERY_DIR / query_filename
        if not target_path.exists():
            raise HTTPException(status_code=404, detail=f"Query '{query_filename}' not found in dataset/query/")
    else:
        raise HTTPException(status_code=400, detail="Provide an image file or query_filename")

    try:
        # Flush any just-snapped cameraman photos in incoming/ before searching
        engine.process_incoming_photos()
        results = engine.search_person(target_path, threshold=thresh_val, top_k=top_k_val)
        return JSONResponse(content=results)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        if file and file.filename and target_path.exists():
            try:
                target_path.unlink()
            except Exception:
                pass


# ── 5. Cameraman DSLR Viewfinder UI ─────────────────────────────────────────
@app.get("/")
@app.get("/home")
def root():
    return RedirectResponse(url="/search")


@app.get("/cameraman", response_class=HTMLResponse)
def get_cameraman_portal():
    from backend.api_html import get_viewfinder_html
    local_ip = get_local_ip()
    return get_viewfinder_html(SHUTTER_AUDIO_B64, FLIP_AUDIO_B64, local_ip=local_ip, port=SERVER_PORT)


# ── 6. Interactive Attendee Discovery Portal (React + Axios) ────────────────
@app.get("/search", response_class=HTMLResponse)
def get_search_portal():
    search_html_file = _PROJECT_ROOT / "backend" / "static_search.html"
    if search_html_file.exists():
        content = search_html_file.read_text(encoding="utf-8")
        return content.replace("/*__SHUTTER_B64__*/", f'"{SHUTTER_AUDIO_B64}"')
    queries = [p.name for p in QUERY_DIR.glob("*.*") if p.is_file() and not p.name.startswith(".")]
    from backend.api_html import get_search_html
    return get_search_html(queries)


# ── 7. Master Project Documentation (Viva / MCA Project Defense) ─────────────
@app.get("/docs", response_class=HTMLResponse)
def get_master_documentation():
    docs_file = _PROJECT_ROOT / "backend" / "docs.html"
    if docs_file.exists():
        return docs_file.read_text(encoding="utf-8")
    return HTMLResponse("<h1>FindZora Documentation File Not Found</h1>", status_code=404)


def launch_qr_popup(search_url: str):
    """
    Spawns an instant Tkinter popup window displaying the live Attendee Search QR code
    so the presenter or cameraman can immediately present it to attendees.
    Runs asynchronously in a background thread without blocking Uvicorn startup.
    """
    def _popup():
        try:
            import cv2
            from PIL import Image, ImageTk
            import tkinter as tk

            root = tk.Tk()
            root.title("FindZora – Attendee Discovery QR")
            root.geometry("420x540")
            root.configure(bg="#0b0e1a")
            root.resizable(False, False)

            try:
                root.attributes("-topmost", True)
            except Exception:
                pass

            # Generate QR Image with crisp white quiet zone
            qr_img = generate_qr_image(search_url, scale=6)
            photo = ImageTk.PhotoImage(qr_img)

            # Title
            lbl_title = tk.Label(root, text="FindZora Discovery QR", font=("Helvetica", 16, "bold"), fg="#a78bfa", bg="#0b0e1a")
            lbl_title.pack(pady=(20, 4))

            lbl_sub = tk.Label(root, text="Scan with Phone to Find Event Photos", font=("Helvetica", 10), fg="#94a3b8", bg="#0b0e1a")
            lbl_sub.pack(pady=(0, 14))

            # White Frame for QR Code
            frame = tk.Frame(root, bg="#ffffff", padx=12, pady=12)
            frame.pack()
            lbl_img = tk.Label(frame, image=photo, bg="#ffffff")
            lbl_img.image = photo
            lbl_img.pack()

            # URL Label
            lbl_url = tk.Label(root, text=search_url, font=("Consolas", 10, "bold"), fg="#38bdf8", bg="#0b0e1a", wraplength=380)
            lbl_url.pack(pady=(14, 6))

            def copy_to_clipboard():
                root.clipboard_clear()
                root.clipboard_append(search_url)
                btn_copy.config(text="✓ Copied to Clipboard!", bg="#10b981")

            btn_copy = tk.Button(
                root,
                text="📋 Copy URL",
                font=("Helvetica", 10, "bold"),
                bg="#7c3aed",
                fg="#ffffff",
                activebackground="#6d28d9",
                activeforeground="#ffffff",
                padx=20,
                pady=6,
                relief="flat",
                cursor="hand2",
                command=copy_to_clipboard
            )
            btn_copy.pack(pady=8)

            root.mainloop()
        except Exception as e:
            pass

    import threading
    t = threading.Thread(target=_popup, daemon=True)
    t.start()


def main():
    parser = argparse.ArgumentParser(description="FindZora Version 6.0 Backend Server")
    parser.add_argument("--port", type=int, default=8000, help="Port (default: 8000)")
    parser.add_argument("--host", type=str, default="0.0.0.0", help="Host (default: 0.0.0.0)")
    parser.add_argument("--sync-index", action="store_true", help="Index all photos from Primary_Dataset and Live")
    parser.add_argument("--no-qr-popup", action="store_true", help="Disable GUI QR popup")
    args = parser.parse_args()

    global SERVER_PORT
    SERVER_PORT = args.port

    init_all_directories()

    if args.sync_index:
        print("[*] Synchronizing face index across Primary_Dataset and Primary_Dataset_Live...")
        engine.sync_all_photos(force=False)

    # Always process any queued snaps in Primary_Dataset_Live/incoming on startup
    engine.process_incoming_photos()

    # Pre-warm RetinaFace + ArcFace in background for instant first snap/search
    import threading
    threading.Thread(target=engine.warmup, daemon=True).start()

    local_ip = get_local_ip()
    search_url = f"https://{local_ip}:{args.port}/search"

    if not args.no_qr_popup:
        launch_qr_popup(search_url)

    print("\n" + "═" * 65)
    print("  F I N D Z O R A   –   V E R S I O N   6 . 0   B A C K E N D")
    print("  Unified Dual-Dataset & Cameraman Hardware Ingestion")
    print("═" * 65)
    print(f"  Primary Dataset Photos   : {len(list(PRIMARY_DATASET_DIR.glob('*.*')))}")
    print(f"  Live Captured Photos     : {len(list(LIVE_INDEXED_DIR.glob('*.*')))}")
    print(f"  Total Faces in Index     : {len(engine.embeddings)}")
    print("─" * 65)
    print(f"  VIEWFINDER (Cameraman)   : https://{local_ip}:{args.port}/cameraman")
    print(f"  ATTENDEE DISCOVERY       : {search_url}")
    print(f"  ATTENDEE QR CODE IMAGE   : https://{local_ip}:{args.port}/api/qr")
    print(f"  MASTER DOCUMENTATION     : https://{local_ip}:{args.port}/docs")
    print(f"  SWAGGER API TESTING      : https://{local_ip}:{args.port}/api-testing")
    print("─" * 65)
    print(f"  [+] Instant QR Code GUI Popup Window Activated (Tkinter)")
    print("═" * 65 + "\n")

    from src.cameraman_web import ensure_ssl_certificates
    cert_path, key_path = ensure_ssl_certificates(CERTS_DIR)

    uvicorn.run(
        app,
        host=args.host,
        port=args.port,
        ssl_certfile=str(cert_path),
        ssl_keyfile=str(key_path),
        log_level="info",
    )


if __name__ == "__main__":
    main()
