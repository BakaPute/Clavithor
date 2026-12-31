"""Échange direct entre deux Thor du même réseau : fichiers, texte et réglages, sans passer par un PC.

Celle qui reçoit montre un code à 6 chiffres et attend cinq minutes. L'autre la trouve toute seule, on y tape le code,
et ce qu'on envoie arrive dans le dossier d'échange. Rien n'est lu sur celle qui reçoit, rien ne s'y applique seul."""
from __future__ import annotations

import hashlib
import hmac
import http.client
import json
import os
import secrets
import socket
import ssl
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, quote, urlsplit

import kvm_files
import lan

PORT = 8444
OPEN_S = 5 * 60
MAX_FILE, MAX_TEXT = 4 << 30, 100_000
TRIES = 5
HELLO = b"omnithor?"


def proof(code: str, certificate_der: bytes, nonce: str) -> str:
    """Le code ne voyage jamais ; et il est lié au certificat vu, pour qu'on ne puisse pas s'intercaler."""
    return hmac.new(code.encode(), hashlib.sha256(certificate_der).digest() + nonce.encode(), "sha256").hexdigest()


class Receiver:
    def __init__(self, on_change=lambda: None, port: int = PORT, folder=kvm_files.download_dir, certificate=lan.certificate) -> None:
        self.on_change, self.port, self.folder, self.certificate = on_change, port, folder, certificate
        self.code, self.status, self.text = "", "", ""
        self.server: ThreadingHTTPServer | None = None
        self._until = 0.0
        self._lock = threading.Lock()

    @property
    def open(self) -> bool:
        return self.server is not None

    def start(self) -> None:
        if self.open:
            return
        cert, key = self.certificate()
        with open(cert, encoding="ascii") as f:
            self._der = ssl.PEM_cert_to_DER_cert(f.read())
        context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        context.load_cert_chain(cert, key)
        self.code, self.status, self.text = f"{secrets.randbelow(10 ** 6):06d}", "", ""
        self.failures, self.nonces, self.token = 0, {}, ""
        receiver = self

        class Handler(BaseHTTPRequestHandler):
            timeout = 30

            def setup(self) -> None:
                self.request.settimeout(self.timeout)
                self.request.do_handshake()
                super().setup()

            def log_message(self, *args) -> None:
                pass

            def do_POST(self) -> None:
                receiver._serve(self)

        class Server(ThreadingHTTPServer):
            daemon_threads, allow_reuse_address = True, True

            def handle_error(self, request, client_address) -> None:
                pass

        server = Server(("0.0.0.0", self.port), Handler)
        server.socket = context.wrap_socket(server.socket, server_side=True, do_handshake_on_connect=False)
        self.port = server.server_address[1]
        self.server, self._until = server, time.monotonic() + OPEN_S
        threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.3}, daemon=True).start()
        threading.Thread(target=self._watch, args=(server,), daemon=True).start()
        self.on_change()

    def _watch(self, server) -> None:
        """Répond aux Thor qui cherchent, et referme après cinq minutes."""
        def listen() -> socket.socket | None:
            finder = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            try:
                finder.bind(("0.0.0.0", self.port))
                finder.settimeout(1.0)
                return finder
            except OSError:  # la réception précédente finit de se refermer
                finder.close()
                return None

        finder = listen()
        while server is self.server and time.monotonic() < self._until:
            if not finder:
                time.sleep(0.5)
                finder = listen()
                continue
            try:
                asked, where = finder.recvfrom(64)
                if asked == HELLO and server is self.server and lan.local_client(where[0]):
                    finder.sendto(json.dumps({"omnithor": socket.gethostname()[:40], "port": self.port}).encode(), where)
            except (TimeoutError, socket.timeout):
                continue
            except OSError:
                break
        if finder:
            finder.close()
        if server is self.server:
            self.stop()

    def stop(self) -> None:
        server, self.server, self.code = self.server, None, ""
        if server:
            threading.Thread(target=lambda: (server.shutdown(), server.server_close()), daemon=True).start()
        self.on_change()

    def _serve(self, handler) -> None:
        def reply(status: int, **data) -> None:
            body = json.dumps(data).encode()
            handler.send_response(status)
            handler.send_header("Content-Length", str(len(body)))
            handler.send_header("Connection", "close")
            handler.end_headers()
            handler.wfile.write(body)

        if not lan.local_client(handler.client_address[0]) or not self.open:
            return reply(403, error="refusé")
        url, length = urlsplit(handler.path), int(handler.headers.get("Content-Length") or "-1")
        if url.path == "/nonce":
            nonce = secrets.token_hex(16)
            with self._lock:
                self.nonces = {k: v for k, v in list(self.nonces.items())[-20:]}
                self.nonces[nonce] = True
            return reply(200, nonce=nonce)
        if url.path == "/hello":
            if not 0 <= length <= 1000:
                return reply(400, error="refusé")
            data = json.loads(handler.rfile.read(length))
            with self._lock:
                fresh = self.nonces.pop(str(data.get("nonce")), False)
                good = fresh and hmac.compare_digest(proof(self.code, self._der, str(data.get("nonce"))), str(data.get("proof")))
                if good:
                    self.token = secrets.token_urlsafe(24)
                else:
                    self.failures += 1
                closing = self.failures >= TRIES
            if good:
                return reply(200, token=self.token)
            reply(403, error="Code incorrect")
            if closing:
                self.stop()
            return None
        if not self.token or not hmac.compare_digest(self.token, handler.headers.get("X-Token", "")):
            return reply(403, error="refusé")
        self._until = max(self._until, time.monotonic() + 60)
        if url.path == "/text" and 0 <= length <= MAX_TEXT * 4:
            self.text = handler.rfile.read(length).decode("utf-8", "replace")[:MAX_TEXT]
            self.status = "Texte reçu"
        elif url.path == "/file" and 0 <= length <= MAX_FILE:
            folder = self.folder()
            stat = os.statvfs(folder)
            if length > stat.f_bavail * stat.f_frsize - 500 * 1024 ** 2:
                reply(413, error="Pas assez de place sur l'autre Thor")
                return lan.drain(handler, length)

            def fill(f) -> None:
                left = length
                while left:
                    chunk = handler.rfile.read(min(left, 1 << 18))
                    if not chunk:
                        raise OSError("envoi interrompu")
                    f.write(chunk)
                    left -= len(chunk)
                    self._until = max(self._until, time.monotonic() + 60)
            name = kvm_files.safe_name(parse_qs(url.query).get("name", [""])[0])
            self.status = os.path.basename(kvm_files.arrive(folder, name, fill))
        else:
            return reply(404, error="refusé")
        reply(200, ok=True)
        self.on_change()


def discover(seconds: float = 2.5, port: int = PORT, where=("255.255.255.255",)) -> list[dict]:
    """Les Thor qui attendent sur ce réseau : [{"name", "address", "port"}]."""
    found, mine = {}, lan.lan_address()
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        s.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        s.settimeout(0.3)
        end, again = time.monotonic() + seconds, 0.0
        while time.monotonic() < end:
            if time.monotonic() >= again:
                again = time.monotonic() + 0.8
                for address in where:
                    try:
                        s.sendto(HELLO, (address, port))
                    except OSError:
                        pass
            try:
                data, sender = s.recvfrom(512)
                said = json.loads(data)
                if sender[0] != mine and lan.local_client(sender[0]):
                    found[sender[0]] = {"name": str(said["omnithor"])[:40], "address": sender[0], "port": int(said["port"])}
            except (OSError, ValueError, KeyError, TypeError):
                continue
    return list(found.values())


class Sender:
    def __init__(self, address: str, port: int = PORT) -> None:
        self.address, self.port, self.token, self._der = address, port, "", b""

    def _connect(self) -> http.client.HTTPSConnection:
        context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
        context.check_hostname, context.verify_mode = False, ssl.CERT_NONE  # vérifié par « proof », et le même ensuite
        link = http.client.HTTPSConnection(self.address, self.port, timeout=30, context=context)
        link.connect()
        der = link.sock.getpeercert(True)
        if self._der and der != self._der:
            raise OSError("ce n'est plus la même Thor")
        self._der = der
        return link

    def _post(self, path: str, body, length: int, headers=()) -> dict:
        link = self._connect()
        try:
            try:
                link.request("POST", path, body=body, headers={"Content-Length": str(length), "X-Token": self.token, **dict(headers)})
            except (BrokenPipeError, ConnectionResetError, ssl.SSLError):
                pass  # refusé avant la fin de l'envoi : la réponse dit pourquoi
            answer = link.getresponse()
            data = json.loads(answer.read(5000) or b"{}")
            if answer.status != 200:
                raise OSError(data.get("error") or "refusé")
            return data
        finally:
            link.close()

    def login(self, code: str) -> None:
        nonce = self._post("/nonce", b"", 0)["nonce"]
        body = json.dumps({"nonce": nonce, "proof": proof(code, self._der, nonce)}).encode()
        self.token = self._post("/hello", body, len(body))["token"]

    def text(self, text: str) -> None:
        body = text[:MAX_TEXT].encode()
        self._post("/text", body, len(body))

    def file(self, path: str, progress=lambda part: None) -> None:
        size, sent = os.path.getsize(path), 0
        with open(path, "rb") as f:
            def chunks():
                nonlocal sent
                while chunk := f.read(1 << 18):
                    sent += len(chunk)
                    progress(sent / max(1, size))
                    yield chunk
            self._post("/file?name=" + quote(os.path.basename(path)), chunks(), size)
