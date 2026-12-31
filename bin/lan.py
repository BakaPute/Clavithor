"""Ce que partagent le contrôle à distance et l'échange entre deux Thor : l'adresse, le certificat, le réseau local seulement."""
from __future__ import annotations

import ipaddress
import os
import re
import socket
import subprocess
import time

STATE_DIR = os.path.expanduser("~/.config/omnithor/kvm")


def lan_address() -> str:
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        try:
            s.connect(("10.255.255.255", 1))  # aucun paquet envoyé : choisit seulement l'interface
            return s.getsockname()[0]
        except OSError:
            return "127.0.0.1"


def local_client(address: str) -> bool:
    ip = ipaddress.ip_address(address.split("%")[0])
    ip = getattr(ip, "ipv4_mapped", None) or ip
    return ip.is_private or ip.is_loopback or ip.is_link_local


def host_allowed(host: str) -> bool:
    """Refuse les noms de domaine : un site piégé ne peut pas viser la console par « DNS rebinding »."""
    name = re.sub(r":\d+$", "", host or "").strip("[]")
    if name in ("localhost",) or name.endswith(".local"):
        return True
    try:
        ipaddress.ip_address(name)
        return True
    except ValueError:
        return False


def certificate() -> tuple[str, str]:
    cert, key = os.path.join(STATE_DIR, "cert.pem"), os.path.join(STATE_DIR, "key.pem")
    if not (os.path.exists(cert) and os.path.exists(key)):
        os.makedirs(STATE_DIR, mode=0o700, exist_ok=True)
        old = os.umask(0o077)
        try:
            subprocess.run(["openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-days", "3650", "-subj",
                            "/CN=OmniThor", "-keyout", key, "-out", cert], check=True, capture_output=True, timeout=60)
        finally:
            os.umask(old)
    return cert, key


def drain(handler, length: int, seconds: float = 2.0) -> None:
    """Après un refus : lire encore un peu ce qui arrive, sinon la connexion est coupée avant que la raison soit lue."""
    end = time.monotonic() + seconds
    try:
        handler.wfile.flush()
        while length > 0 and time.monotonic() < end:
            chunk = handler.rfile.read(min(length, 1 << 18))
            if not chunk:
                break
            length -= len(chunk)
    except OSError:
        pass
