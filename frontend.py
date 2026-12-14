"""
FindZora – Frontend Portals & QR Code UI Module (frontend.py)
=============================================================
MCA Major Project – Evaluator & Architecture Module

PURPOSE:
  Centralizes all user-facing web portals and QR code onboarding components:
    1. Attendee Discovery Portal (`/search` and `/home`):
       - 3-tab mobile-responsive React 18 SPA: Home, Saved (ZIP export), Settings.
       - Live selfie capture modal with 1.0x–3.5x zoom, double-tap camera flip,
         and multi-camera hardware fallback (`backend/static_search.html`).
    2. Pro Cameraman Hub (`/cameraman`):
       - 3-tab operational console: Capture (DSLR viewfinder), Dataset (PIN 6565),
         and QR Code flyer with PDF print (`backend/api_html.py`).
    3. Offline OpenCV QR Code Generator (`/api/qr` & Tkinter `launch_qr_popup`):
       - Encodes `https://<local-ip>:<port>/search` with a 24px pure-white
         quiet zone (`cv2.copyMakeBorder`) for reliable phone scanning.
    4. Master Interactive Documentation (`/docs` -> `backend/docs.html`).
"""

from pathlib import Path
from backend.config import QUERY_DIR, get_local_ip

PROJECT_ROOT = Path(__file__).resolve().parent


def generate_qr_image(url: str, scale: int = 6):
    """
    Generate a high-contrast QR PIL image with an ISO-compliant 24px white
    quiet zone using OpenCV `QRCodeEncoder` + `INTER_NEAREST` scaling.
    """
    import cv2
    from PIL import Image

    encoder = cv2.QRCodeEncoder.create()
    mat = encoder.encode(url)
    h, w = mat.shape
    arr = cv2.resize(mat, (w * scale, h * scale), interpolation=cv2.INTER_NEAREST)
    bordered = cv2.copyMakeBorder(arr, 24, 24, 24, 24, cv2.BORDER_CONSTANT, value=255)
    return Image.fromarray(bordered).convert("RGB")


def launch_qr_popup(search_url: str):
    """
    Spawn a non-blocking Tkinter GUI popup window displaying the live Attendee
    Discovery QR code so presenters/evaluators can scan immediately at boot.
    """
    def _popup():
        try:
            from PIL import ImageTk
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

            qr_img = generate_qr_image(search_url, scale=6)
            photo = ImageTk.PhotoImage(qr_img)

            tk.Label(
                root, text="FindZora Discovery QR",
                font=("Helvetica", 16, "bold"), fg="#a78bfa", bg="#0b0e1a"
            ).pack(pady=(20, 4))
            tk.Label(
                root, text="Scan with Phone to Find Event Photos",
                font=("Helvetica", 10), fg="#94a3b8", bg="#0b0e1a"
            ).pack(pady=(0, 14))

            frame = tk.Frame(root, bg="#ffffff", padx=12, pady=12)
            frame.pack()
            lbl_img = tk.Label(frame, image=photo, bg="#ffffff")
            lbl_img.image = photo
            lbl_img.pack()

            tk.Label(
                root, text=search_url, font=("Consolas", 10, "bold"),
                fg="#38bdf8", bg="#0b0e1a", wraplength=380
            ).pack(pady=(14, 6))

            def copy_to_clipboard():
                root.clipboard_clear()
                root.clipboard_append(search_url)
                btn_copy.config(text="✓ Copied to Clipboard!", bg="#10b981")

            btn_copy = tk.Button(
                root, text="📋 Copy URL", font=("Helvetica", 10, "bold"),
                bg="#7c3aed", fg="#ffffff", activebackground="#6d28d9",
                activeforeground="#ffffff", relief="flat", padx=16, pady=6,
                cursor="hand2", command=copy_to_clipboard,
            )
            btn_copy.pack(pady=8)

            tk.Label(
                root, text="Close this window anytime; server stays running.",
                font=("Helvetica", 8), fg="#64748b", bg="#0b0e1a"
            ).pack(side="bottom", pady=10)
            root.mainloop()
        except Exception:
            pass

    import threading
    threading.Thread(target=_popup, daemon=True).start()


def render_search_html(shutter_b64: str) -> str:
    """Load and return the Attendee Discovery Portal (`/search`) HTML."""
    search_html_file = PROJECT_ROOT / "backend" / "static_search.html"
    if search_html_file.exists():
        content = search_html_file.read_text(encoding="utf-8")
        return content.replace("/*__SHUTTER_B64__*/", f'"{shutter_b64}"')
    return "<h1>Attendee Search UI Missing</h1>"


def render_cameraman_html(shutter_b64: str, flip_b64: str, port: int = 8000) -> str:
    """Render the Pro Cameraman Hub (`/cameraman`) HTML with live LAN IP & port."""
    from backend.api_html import get_viewfinder_html
    return get_viewfinder_html(shutter_b64, flip_b64, local_ip=get_local_ip(), port=port)


def render_docs_html() -> str:
    """Load and return the Master Documentation page (`/docs`)."""
    docs_file = PROJECT_ROOT / "backend" / "docs.html"
    if docs_file.exists():
        return docs_file.read_text(encoding="utf-8")
    return "<h1>FindZora Documentation File Not Found</h1>"
