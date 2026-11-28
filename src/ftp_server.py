"""
FindZora – Cameraman FTP Ingestion Server
=========================================
Senior Developer: Antigravity AI Assistant
MCA Project – AI-Powered Event Photo Discovery

PURPOSE:
  Runs a lightweight, high-concurrency FTP server on the laptop.
  Allows DSLR/Mirrorless cameras (Sony, Canon, Nikon with Wi-Fi FTP) or mobile apps
  to auto-upload event photographs directly into `dataset/incoming/` the moment
  the photographer clicks the shutter.

DEFAULT CONFIGURATION:
  - Host     : 0.0.0.0 (Binds to all local network adapters / Wi-Fi)
  - Port     : 2121 (Standard non-root port for easy Windows operation)
  - User     : cameraman
  - Password : findzora123
  - Home Dir : dataset/incoming/

USAGE:
  python src/ftp_server.py --port 2121 --user cameraman --password findzora123
"""

import sys
import socket
import argparse
from pathlib import Path

from pyftpdlib.authorizers import DummyAuthorizer
from pyftpdlib.handlers import FTPHandler
from pyftpdlib.servers import FTPServer

_PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(_PROJECT_ROOT))

from src.queue_manager import init_queue_directories, INCOMING_DIR


def get_local_ip() -> str:
    """Detect the laptop's primary Wi-Fi / LAN IP address."""
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        # Does not actually connect; used to route out to determine local IP
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
    except Exception:
        ip = "127.0.0.1"
    finally:
        s.close()
    return ip


def run_ftp_server(host: str = "0.0.0.0", port: int = 2121, user: str = "cameraman", password: str = "findzora123"):
    init_queue_directories()
    incoming_folder = str(INCOMING_DIR.resolve())

    authorizer = DummyAuthorizer()
    # 'elradfmwMT': Full write, read, create, append permissions
    authorizer.add_user(user, password, incoming_folder, perm="elradfmwMT")
    # Optional anonymous read-only access (disabled by default for security)
    # authorizer.add_anonymous(incoming_folder)

    handler = FTPHandler
    handler.authorizer = authorizer
    handler.banner = "FindZora Cameraman Live Ingestion Service v3.0 Ready."
    # Passive ports range for firewall friendliness
    handler.passive_ports = range(60000, 60050)

    server = FTPServer((host, port), handler)
    server.max_cons = 32
    server.max_cons_per_ip = 8

    local_ip = get_local_ip()

    print("\n" + "═" * 65)
    print("  F I N D Z O R A   –   C A M E R A M A N   F T P   S E R V E R")
    print("  Version 3: Real-Time Event Photo Ingestion")
    print("═" * 65)
    print(f"  Target Storage Folder : {incoming_folder}")
    print(f"  Local Machine IP      : {local_ip}")
    print(f"  Listening Port        : {port}")
    print(f"  FTP Username          : {user}")
    print(f"  FTP Password          : {password}")
    print("─" * 65)
    print(f"  CAMERA SETUP INSTRUCTIONS:")
    print(f"    1. Connect camera & this laptop to the same Wi-Fi network.")
    print(f"    2. On Camera Menu -> Network -> FTP Transfer Settings:")
    print(f"         Host IP  : {local_ip}")
    print(f"         Port     : {port}")
    print(f"         Username : {user}")
    print(f"         Password : {password}")
    print(f"    3. Turn ON 'FTP Auto Transfer' on the camera.")
    print("─" * 65)
    print("  [✓] Waiting for incoming event photographs... (Press Ctrl+C to stop)\n")

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n[*] Shutting down Cameraman FTP server gracefully.")


def main():
    parser = argparse.ArgumentParser(description="FindZora Cameraman Live FTP Server")
    parser.add_argument("--host", type=str, default="0.0.0.0", help="Host binding (default: 0.0.0.0)")
    parser.add_argument("--port", type=int, default=2121, help="FTP Port (default: 2121)")
    parser.add_argument("--user", type=str, default="cameraman", help="FTP Username")
    parser.add_argument("--password", type=str, default="findzora123", help="FTP Password")
    args = parser.parse_args()

    run_ftp_server(host=args.host, port=args.port, user=args.user, password=args.password)


if __name__ == "__main__":
    main()
