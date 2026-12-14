"""
FindZora – File Transfer Protocol & Mobile LAN HTTPS Transfer (ftp_transfer.py)
=================================================================================
MCA Major Project – Evaluator & Architecture Module

PURPOSE:
  Handles ALL photograph transfer paths from mobile phones and DSLR/mirrorless
  cameras into the host laptop's `dataset/Primary_Dataset_Live/incoming/` queue:
    1. Auto-detects the laptop's active Wi-Fi LAN IPv4 address (`get_local_ip`).
    2. Provisions self-signed TLS/SSL certificates (`ensure_ssl_certificates`) so
       mobile browsers permit WebRTC `getUserMedia()` camera access and encrypted
       HTTPS photo uploads over local Wi-Fi.
    3. Saves mobile browser captures (`save_incoming_upload`) cleanly into
       `Primary_Dataset_Live/incoming/` with collision-safe filenames.
    4. Optionally runs a standard FTP server (`run_ftp_server` on port 2121) using
       `pyftpdlib` so Sony/Canon/Nikon Wi-Fi cameras or mobile FTP clients can
       push photos directly into `Primary_Dataset_Live/incoming/`.
"""

import socket
import argparse
from pathlib import Path
from datetime import datetime, timedelta, timezone

from backend.config import (
    PRIMARY_DATASET_DIR,
    LIVE_INCOMING_DIR,
    LIVE_INDEXED_DIR,
    QUERY_DIR,
    CERTS_DIR,
    init_all_directories,
    get_local_ip,
)


def ensure_ssl_certificates(cert_dir: Path = CERTS_DIR) -> tuple[Path, Path]:
    """
    Generate or load local self-signed TLS certificates (`cert.pem`, `key.pem`).
    Required so mobile Chrome/Safari allow `getUserMedia()` camera access over LAN.
    """
    cert_dir.mkdir(parents=True, exist_ok=True)
    cert_file = cert_dir / "cert.pem"
    key_file = cert_dir / "key.pem"

    if cert_file.exists() and key_file.exists():
        return cert_file, key_file

    print("[*] Generating local self-signed SSL certificate for mobile camera access...")
    from cryptography import x509
    from cryptography.x509.oid import NameOID
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import rsa

    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    subject = issuer = x509.Name([
        x509.NameAttribute(NameOID.COMMON_NAME, "FindZora Local HTTPS Server"),
        x509.NameAttribute(NameOID.ORGANIZATION_NAME, "FindZora"),
    ])

    now = datetime.now(timezone.utc)
    cert = (
        x509.CertificateBuilder()
        .subject_name(subject)
        .issuer_name(issuer)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now)
        .not_valid_after(now + timedelta(days=365))
        .sign(key, hashes.SHA256())
    )

    with open(key_file, "wb") as f:
        f.write(key.private_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PrivateFormat.TraditionalOpenSSL,
            encryption_algorithm=serialization.NoEncryption(),
        ))

    with open(cert_file, "wb") as f:
        f.write(cert.public_bytes(serialization.Encoding.PEM))

    return cert_file, key_file


def save_incoming_upload(filename: str, contents: bytes) -> str:
    """
    Persist an uploaded mobile/cameraman JPEG frame into `Primary_Dataset_Live/incoming/`
    with collision-safe sequential naming.
    """
    LIVE_INCOMING_DIR.mkdir(parents=True, exist_ok=True)
    raw_name = Path(filename).name
    dest = LIVE_INCOMING_DIR / raw_name

    counter = 1
    stem, suffix = dest.stem, dest.suffix
    while dest.exists():
        dest = LIVE_INCOMING_DIR / f"{stem}_{counter}{suffix}"
        counter += 1

    with open(dest, "wb") as f:
        f.write(contents)
    return dest.name


def run_ftp_server(
    host: str = "0.0.0.0",
    port: int = 2121,
    user: str = "cameraman",
    password: str = "findzora123",
):
    """
    Start a lightweight FTP ingestion server (port 2121) targeting
    `dataset/Primary_Dataset_Live/incoming/` for DSLR/mobile FTP auto-transfer.
    """
    from pyftpdlib.authorizers import DummyAuthorizer
    from pyftpdlib.handlers import FTPHandler
    from pyftpdlib.servers import FTPServer

    init_all_directories()
    incoming_folder = str(LIVE_INCOMING_DIR.resolve())

    authorizer = DummyAuthorizer()
    authorizer.add_user(user, password, incoming_folder, perm="elradfmwMT")

    handler = FTPHandler
    handler.authorizer = authorizer
    handler.banner = "FindZora Cameraman Live FTP Ingestion Service Ready."
    handler.passive_ports = range(60000, 60050)

    server = FTPServer((host, port), handler)
    server.max_cons = 32
    server.max_cons_per_ip = 8

    local_ip = get_local_ip()
    print(f"[+] FTP Transfer Server active on ftp://{local_ip}:{port} -> {incoming_folder}")
    server.serve_forever()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="FindZora Cameraman FTP Transfer Server")
    parser.add_argument("--host", type=str, default="0.0.0.0")
    parser.add_argument("--port", type=int, default=2121)
    parser.add_argument("--user", type=str, default="cameraman")
    parser.add_argument("--password", type=str, default="findzora123")
    args = parser.parse_args()
    run_ftp_server(host=args.host, port=args.port, user=args.user, password=args.password)
