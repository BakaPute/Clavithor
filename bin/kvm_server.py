#!/usr/bin/env python3
"""IPKVM : page web HTTPS protégée par un code, réservée au réseau local.

Lancé par le clavier de l'écran du bas. Écrit une ligne JSON d'état sur sa sortie à chaque changement et
s'arrête quand son entrée se ferme (donc dès que le clavier s'arrête).
"""
from __future__ import annotations

import hmac
import json
import os
import re
import resource
import secrets
import signal
import ssl
import sys
import tempfile
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, quote, urlsplit

import boost
import capture_stall
import finger
import kvm_control
import kvm_files
import kvm_gamescope
import kvm_input
import kvm_media
import i18n
import i18n_web
import keyboard_layout
import game_info
import lan
import saves
from lan import certificate, host_allowed, lan_address, local_client
from kvm_page import PAGE

PORT = int(os.environ.get("OMNITHOR_KVM_PORT", "8443"))
IDLE_OFF_S = 5 * 60           # personne de connecté : le serveur s'éteint
SESSION_IDLE_S = 60 * 60
SILENT_OFF_S = 90             # page disparue sans prévenir : la capture s'arrête
MAX_UPLOAD = 4 * 1024 ** 3
MAX_JSON = 200_000
SPEED_S = 3.0                 # durée du test de débit
STUCK_S = 10.0                # une opération vidéo qui ne finit pas : ce programme se relance tout seul
RESTART = 75                  # le code de sortie que kvm_control comprend comme « relance-moi »


class Auth:
    """Un code à 6 chiffres. 5 erreurs bloquent une minute ; 20 erreurs arrêtent le serveur."""

    def __init__(self) -> None:
        self.code = f"{secrets.randbelow(10 ** 6):06d}"
        self.tokens: dict[str, float] = {}
        self.failures, self.locked_until = 0, 0.0
        self.lock = threading.Lock()

    def restore(self, path: str) -> None:
        """Même code et même session après un changement de mode."""
        try:
            with open(path, encoding="utf-8") as f:
                saved = json.load(f)
            if re.fullmatch(r"\d{6}", saved["code"]):
                self.code, self.failures = saved["code"], int(saved["failures"])
                self.tokens = {t: time.monotonic() for t in saved["tokens"]}
        except (OSError, ValueError, KeyError, TypeError):
            pass

    def save(self, path: str) -> None:
        if not os.path.exists(path):  # désactivé entre-temps : ne pas recréer
            return
        with self.lock:
            data = {"code": self.code, "failures": self.failures, "tokens": list(self.tokens)}
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f)

    def login(self, code: str, now: float) -> tuple[str | None, str]:
        with self.lock:
            if now < self.locked_until:
                return None, f"Trop d'essais : attends {int(self.locked_until - now) + 1} s"
            if not hmac.compare_digest(code.encode(), self.code.encode()):
                self.failures += 1
                if self.failures % 5 == 0:
                    self.locked_until = now + 60
                return None, "Code incorrect"
            token = secrets.token_urlsafe(32)
            self.tokens = {token: now}  # une seule session à la fois
            return token, ""

    def check(self, token: str, now: float) -> bool:
        with self.lock:
            seen = self.tokens.get(token)
            if seen is None or now - seen > SESSION_IDLE_S:
                return False
            self.tokens[token] = now
            return True

    @property
    def burned(self) -> bool:
        return self.failures >= 20


class Taken(Exception):
    """Une autre page est déjà connectée : celle-ci ne doit pas lui reprendre la main sans qu'on le demande."""


VIEWS = ("top", "bottom", "both")


class State:
    def __init__(self) -> None:
        self.auth = Auth()
        self.url = f"https://{lan_address()}:{PORT}"
        self.session: kvm_media.Session | None = None
        self.portal = kvm_media.Portal() if kvm_input.desktop_mode() else None
        self.input = None
        self.cursor = None
        self.codec = "vp8"
        self.error = ""
        self.last_active = time.monotonic()
        self.lock = threading.Lock()
        self.heard = time.monotonic()  # dernier signe de la page
        self.quit = threading.Event()
        self.asked_to_quit = False
        self.page = ""  # la page connectée : une seule à la fois
        self.busy_since: float | None = None
        self._cursor_lock, self._waker = threading.Lock(), None
        self._shown, self._told_still = 0, False
        self._last_line = ""

    def emit(self) -> None:
        address = lan_address()  # le Wi-Fi a pu arriver ou changer depuis le démarrage
        if address != "127.0.0.1":
            self.url = f"https://{address}:{PORT}"
        line = json.dumps({"url": self.url, "code": self.auth.code, "error": self.error,
                           "connected": bool(self.session and self.session.connected)})
        if line != self._last_line:
            self._last_line = line
            print(line, flush=True)

    def input_ready(self):
        if self.input is None:
            geometry = self.portal.top_geometry if self.portal else None
            self.input = kvm_input.Input(geometry=geometry)
        return self.input

    def cursor_hidden(self) -> bool | None:
        with self._cursor_lock:  # deux sessions peuvent se croiser un instant
            if self.cursor is None:
                self.cursor = kvm_gamescope.CursorWatch()
            return self.cursor.hidden()

    def wake(self, name: str) -> None:
        """L'écran est immobile et gamescope n'a donc rien à envoyer : lui faire redessiner la même image."""
        if name == "bottom" and not self.portal:
            return kvm_input.redraw_bottom()
        if self.input:
            self.input.nudge()
        if not self.portal:
            with self._cursor_lock:
                self._waker = self._waker or kvm_gamescope.Waker()
                self._waker.poke()

    def show(self, session, view: str, game: dict | None, fast: bool) -> None:
        """Change d'écran ou de mode, sans couper. Le dernier choix l'emporte."""
        self._shown += 1
        turn = self._shown
        if self.portal:
            game = None
        if game:
            game = kvm_media.fit_game(game, session.codec)
        if turn != self._shown or session.closed:
            return
        session.show(view if view in VIEWS else "both", game, fast)
        boost.tell(bool(game))
        session.tell({"t": "shown", "view": session.view, "game": session.game})

    def open_session(self, codec: str, view: str = "both", game: dict | None = None,
                     fast: bool = True, page: str = "", asked: bool = True) -> tuple[str, list]:
        with self.lock:
            if self.portal:
                self.portal.start()  # la console peut demander l'accord : ce n'est pas un blocage
            self.busy_since = time.monotonic()
            try:
                return self._open(codec, view if view in VIEWS else "both", game, fast, page, asked)
            finally:
                self.busy_since = None

    def _open(self, codec: str, view: str, game: dict | None, fast: bool, page: str, asked: bool) -> tuple[str, list]:
        if self.session and self.session.connected and page != self.page:
            if not asked:
                raise Taken("OmniThor est ouvert dans une autre fenêtre")
            self.session.tell({"t": "taken"})  # l'autre page s'arrête, au lieu de se reconnecter à son tour
            time.sleep(0.1)
        self.page = page
        if self.session and not self.session.close(wait=True):
            self.restart("la capture précédente ne s'arrête pas")
        inp = self.input_ready()
        if self.portal:
            game = None  # le mode jeu lit directement gamescope, absent du bureau
        locate = lambda: kvm_media.sources(self.portal)  # noqa: E731
        found = locate()
        if game:
            game = kvm_media.fit_game(game, codec)
        self.heard = time.monotonic()
        if not self.portal and not inp.warp:
            try:
                inp.warp = kvm_gamescope.Warp()
                try:
                    inp.finger = inp.finger or finger.Finger()
                    inp.finger_wanted = kvm_gamescope.SurfaceSize().steam_focused
                except OSError:
                    pass  # sans lui, la souris reste une souris
            except (OSError, RuntimeError, AttributeError) as err:
                print(json.dumps({"progress": f"Pointeur direct indisponible : {err}"}), file=sys.stderr, flush=True)

        def message(text: str) -> None:
            try:
                if len(text) < 2000:
                    asked = json.loads(text)
                    if asked.get("t") == "show":  # vérifier un réglage de l'encodeur peut prendre du temps
                        threading.Thread(target=self.show, daemon=True, args=(
                            session, str(asked.get("view")), kvm_media.clean_game(asked.get("game")),
                            asked.get("fast") is not False)).start()
                    else:
                        inp.handle(asked)
            except (ValueError, KeyError, TypeError, OSError):
                pass

        session = self.session = kvm_media.Session(
            found, codec, message, inp.leave, view, game, None if self.portal else self.cursor_hidden, fast,
            self.wake, None if self.portal else locate)
        boost.tell(bool(game))
        try:
            return session.offer(), session.tracks
        except Exception:
            self.session.close(wait=True)
            if self.portal:
                self.portal.session = None  # le partage a pu être arrêté côté KDE : redemander
            raise

    def restart(self, reason: str) -> None:
        """Repartir de zéro : le code et la connexion de la page sont gardés, elle se reconnecte toute seule."""
        print(json.dumps({"progress": "Redémarrage du contrôle à distance…", "reason": reason}), flush=True)
        session, ended = self.session, []
        if session:  # partir pendant qu'on filme peut faire planter gamescope, et le jeu avec
            ending = threading.Thread(target=lambda: ended.append(session.close(wait=True)), daemon=True)
            ending.start()
            ending.join(kvm_media.CLOSE_S + 0.5)
            if ended != [True]:  # la capture tourne encore, ou close() lui-même est bloqué
                capture_stall.hold()
        os._exit(RESTART)

    def watch_video(self) -> None:
        """Chaque seconde : une vidéo bloquée ne doit jamais demander de redémarrer la console."""
        now, session = time.monotonic(), self.session
        if self.busy_since and now - self.busy_since > 2 * STUCK_S:
            self.restart("connexion bloquée")
        if session and session.stuck_for > STUCK_S:
            self.restart("capture bloquée")
        problem = session.problem() if session and not session.closed else ""
        still = bool(session and session.connected and session.still)
        if still and not self._told_still:
            session.tell({"t": "still"})
        self._told_still = still
        if not problem:
            return
        if os.environ.get("OMNITHOR_KVM_RESTARTS", "0") == "0":
            self.restart(problem)
        if self.error != problem:  # déjà relancé une fois : le dire, la souris et le clavier marchent encore
            self.error = problem
            session.tell({"t": "trouble", "text": problem})


class Handler(BaseHTTPRequestHandler):
    server_version = "OmniThor"
    sys_version = ""
    protocol_version = "HTTP/1.1"
    timeout = 30
    state: State

    def setup(self) -> None:
        self.request.settimeout(self.timeout)
        self.request.do_handshake()  # dans le fil du client : un client lent ne bloque pas les autres
        super().setup()

    def log_message(self, *args) -> None:
        pass

    def reply(self, status: int, body=b"", kind="application/json", headers=()) -> None:
        if isinstance(body, (dict, list)):
            body = json.dumps(body).encode()
        self.send_response(status)
        for name, value in (("Content-Type", kind), ("Content-Length", str(len(body))), ("Cache-Control", "no-store"),
                            ("X-Content-Type-Options", "nosniff"), ("X-Frame-Options", "DENY"),
                            ("Referrer-Policy", "no-referrer"), *headers):
            self.send_header(name, value)
        if status >= 400:
            self.close_connection = True  # un corps non lu ne doit pas devenir la requête suivante
        self.end_headers()
        self.wfile.write(body)

    def allowed(self) -> bool:
        if local_client(self.client_address[0]) and host_allowed(self.headers.get("Host", "")):
            return True
        self.reply(403, {"error": "Accès réservé au réseau local"})
        return False

    def signed_in(self) -> bool:
        cookie = re.search(r"(?:^|;\s*)kvm=([\w-]+)", self.headers.get("Cookie", ""))
        if cookie and self.state.auth.check(cookie[1], time.monotonic()):
            self.state.last_active = self.state.heard = time.monotonic()
            return True
        self.reply(401, {"error": "Code demandé"})
        return False

    def body(self) -> dict:
        length = int(self.headers.get("Content-Length", "0"))
        if not 0 <= length <= MAX_JSON:
            raise ValueError("requête trop grande")
        data = json.loads(self.rfile.read(length) or b"{}")
        if not isinstance(data, dict):
            raise ValueError("objet JSON attendu")
        return data

    def do_GET(self) -> None:
        if not self.allowed():
            return
        url = urlsplit(self.path)
        if url.path == "/":
            self.reply(200, i18n_web.translate(PAGE, page_language()).encode(), "text/html; charset=utf-8", [(
                "Content-Security-Policy",
                "default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; connect-src 'self'; "
                "media-src 'self' blob:; frame-ancestors 'none'")])
        elif not self.signed_in():
            return
        elif url.path == "/api/files":
            try:
                self.reply(200, kvm_files.listing(parse_qs(url.query).get("dir", [""])[0]))
            except PermissionError:
                self.reply(403, {"error": "Dossier protégé"})
            except OSError:
                self.reply(404, {"error": "Dossier introuvable"})
        elif url.path == "/api/saves":
            self.reply(200, saves.overview(os.path.expanduser("~"), game_info.running_appid()))
        elif url.path == "/save":
            query = parse_qs(url.query)
            appid, home = query.get("appid", [""])[0], os.path.expanduser("~")
            path = saves.path_of(appid, query.get("id", [""])[0], home)
            name = kvm_files.safe_name(game_info.game_name(appid, home)) if path else ""
            self.send_open(path, f"{name} {os.path.basename(path)}" if path else "")
        elif url.path == "/file":
            self.send_path(parse_qs(url.query).get("path", [""])[0])
        elif url.path == "/api/stats":
            session, inp = self.state.session, self.state.input
            self.reply(200, {"rates": session.rates() if session else {}, "sound": session.sound.describe() if session else {},
                             "delay": session.delay_ms() if session else None, "live": bool(session and not session.closed),
                             "pointer": inp.warp.describe() if inp and hasattr(inp.warp, "describe") else ""})
        elif url.path == "/api/speed":
            self.send_speed()
        elif url.path == "/api/clipboard":
            text = kvm_input.paste_from_thor()
            self.reply(200, {"text": text or "", "ok": text is not None})
        else:
            self.reply(404, {"error": "introuvable"})

    def send_speed(self) -> None:
        """Test de débit : des octets sans intérêt pendant quelques secondes, le navigateur mesure."""
        self.close_connection = True
        self.send_response(200)
        self.send_header("Content-Type", "application/octet-stream")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Connection", "close")
        self.end_headers()
        chunk, end = os.urandom(1 << 18), time.monotonic() + SPEED_S
        try:
            while time.monotonic() < end:
                self.wfile.write(chunk)
        except OSError:
            pass  # page fermée pendant le test

    def send_path(self, asked: str) -> None:
        path = kvm_files.allowed(asked)
        if path and os.path.isdir(path):
            return self.send_folder(path)
        self.send_open(path, os.path.basename(path or ""))

    def send_open(self, path: str | None, name: str) -> None:
        try:
            f = open(path, "rb") if path and os.path.isfile(path) else None
        except OSError:
            f = None
        if not f:
            return self.reply(404, {"error": "introuvable"})
        with f:
            left = os.fstat(f.fileno()).st_size
            self.download_headers(name, left)
            while left and (chunk := f.read(min(left, 1 << 16))):  # un fichier qui grandit ne dépasse pas la taille annoncée
                self.wfile.write(chunk)
                left -= len(chunk)
                self.state.last_active = time.monotonic()
            if left:
                self.close_connection = True

    def send_folder(self, path: str) -> None:
        self.close_connection = True  # taille inconnue d'avance : la fin de la connexion marque la fin du fichier
        self.download_headers(os.path.basename(path) + ".zip", None)
        handler = self

        class Out:
            def write(self, data) -> int:
                handler.wfile.write(data)
                handler.state.last_active = time.monotonic()
                return len(data)

            def flush(self) -> None:
                pass
        try:
            kvm_files.write_zip(path, Out())
        except OSError:
            pass  # téléchargement annulé

    def download_headers(self, name: str, size: int | None) -> None:
        self.send_response(200)
        self.send_header("Content-Type", "application/octet-stream")
        self.send_header("Content-Disposition", "attachment; filename*=UTF-8''" + quote(name))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Cache-Control", "no-store")
        self.send_header(*(("Connection", "close") if size is None else ("Content-Length", str(size))))
        self.end_headers()

    def do_POST(self) -> None:
        if not self.allowed():
            return
        if self.headers.get("X-KVM") != "1":  # un autre site ne peut pas ajouter cet en-tête
            return self.reply(403, {"error": "refusé"})
        url = urlsplit(self.path)
        try:
            if url.path == "/api/login":
                token, error = self.state.auth.login(str(self.body().get("code", "")), time.monotonic())
                self.state.auth.save(kvm_control.FLAG)
                if not token:
                    return self.reply(403, {"error": error})
                return self.reply(200, {"ok": True}, headers=[(
                    "Set-Cookie", f"kvm={token}; Path=/; Secure; HttpOnly; SameSite=Strict")])
            if not self.signed_in():
                return
            if url.path == "/api/upload":
                query = parse_qs(url.query)
                return self.upload(query.get("name", ["fichier"])[0], query.get("dir", [""])[0])
            if url.path == "/api/save-upload":
                return self.save_upload(parse_qs(url.query).get("appid", [""])[0])
            data = self.body()
            if url.path == "/api/saves":
                return self.saves(data)
            if url.path == "/api/offer":
                codec = "h264" if data.get("codec") == "h264" and self.state.codec == "h264" else "vp8"
                try:
                    sdp, tracks = self.state.open_session(
                        codec, str(data.get("view", "both")), kvm_media.clean_game(data.get("game")),
                        data.get("fast") is not False, str(data.get("page", ""))[:40], data.get("auto") is not True)
                except Taken as err:
                    return self.reply(409, {"error": str(err)})
                self.state.error = ""
                self.reply(200, {"sdp": sdp, "tracks": tracks, "desktop": kvm_input.desktop_mode(),
                                 "direct": bool(self.state.portal or self.state.input.warp), "finger": bool(getattr(self.state.input, "finger", None)),
                                 "best": self.state.codec, "game": self.state.session.game})
            elif url.path == "/api/bye":  # page fermée
                if self.state.session and data.get("page", self.state.page) == self.state.page:
                    self.state.session.close()
                self.reply(200, {"ok": True})
            elif url.path == "/api/quit":
                self.reply(200, {"ok": True})
                self.state.asked_to_quit = True
                self.state.quit.set()
            elif url.path == "/api/answer" and self.state.session:
                self.state.session.answer(str(data.get("sdp", "")))
                self.reply(200, {"ok": True})
            elif url.path == "/api/text":
                text = str(data.get("text", ""))[:100_000]
                if data.get("type"):
                    missed = self.state.input_ready().type_text(text)
                    self.reply(200, {"ok": True, "missed": missed})
                else:
                    self.reply(200, {"ok": kvm_input.copy_to_thor(text)})
            else:
                self.reply(404, {"error": "introuvable"})
        except Exception as err:  # la page doit recevoir la cause
            error = str(err)[:200]
            if url.path != "/api/login":  # n'importe qui peut l'appeler : rien à montrer sur la console
                self.state.error = error
            try:
                self.reply(500, {"error": error})
            except OSError:
                pass

    def saves(self, data: dict) -> None:
        home, appid, ident = os.path.expanduser("~"), str(data.get("appid", "")), str(data.get("id", ""))
        try:
            if data.get("do") == "make":
                saves.make(appid, home)
            elif data.get("do") == "restore":
                saves.restore(appid, ident, home, game_info.running_appid())
            elif data.get("do") == "delete":
                saves.delete(appid, ident, home)
            else:
                return self.reply(400, {"error": "introuvable"})
        except saves.SavesError as err:
            return self.reply(409, {"error": str(err)})
        self.reply(200, saves.overview(home, game_info.running_appid()))

    def refuse(self, status: int, error: str, length: int) -> None:
        """Refuse un envoi, en laissant au navigateur le temps de lire pourquoi."""
        self.reply(status, {"error": error})
        lan.drain(self, length)

    def save_upload(self, appid: str) -> None:
        length, home = int(self.headers.get("Content-Length", "-1")), os.path.expanduser("~")
        if not appid.isdigit() or not 0 < length <= saves.MAX_TOTAL:
            return self.refuse(413, "Ce zip n'est pas une copie de sauvegardes", length)
        folder = os.path.join(home, ".local/share")
        stat = os.statvfs(folder)
        if length > stat.f_bavail * stat.f_frsize - 500 * 1024 ** 2:
            return self.refuse(413, "pas assez de place sur la Thor", length)
        fd, path = tempfile.mkstemp(prefix=".omnithor-", suffix=".zip", dir=folder)
        try:
            with os.fdopen(fd, "wb") as f:
                self.receive(f, length)
            saves.adopt(appid, path, home)
        except saves.SavesError as err:
            return self.reply(409, {"error": str(err)})
        finally:
            if os.path.exists(path):
                os.remove(path)
        self.reply(200, saves.overview(home, game_info.running_appid()))

    def receive(self, f, left: int) -> None:
        while left:
            chunk = self.rfile.read(min(left, 1 << 16))
            if not chunk:
                raise OSError("envoi interrompu")
            f.write(chunk)
            left -= len(chunk)
            self.state.last_active = time.monotonic()

    def upload(self, name: str, asked: str = "") -> None:
        length = int(self.headers.get("Content-Length", "-1"))
        if not 0 <= length <= MAX_UPLOAD:
            return self.refuse(413, "fichier trop grand (4 Go au plus)", length)
        folder = kvm_files.download_dir()  # recréé s'il a été supprimé
        if asked and asked != folder:
            folder = kvm_files.allowed(asked)
            if not folder or not os.path.isdir(folder):
                return self.refuse(404, "Dossier introuvable", length)
            if not os.access(folder, os.W_OK | os.X_OK):
                return self.refuse(403, "Dossier protégé", length)
        stat = os.statvfs(folder)
        if length > stat.f_bavail * stat.f_frsize - 500 * 1024 ** 2:
            return self.refuse(413, "pas assez de place sur la Thor", length)
        path = kvm_files.arrive(folder, kvm_files.safe_name(name), lambda f: self.receive(f, length))
        self.reply(200, {"ok": True, "name": os.path.basename(path)})


class Server(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self, address, context) -> None:
        self.context = context
        super().__init__(address, Handler)

    def get_request(self):
        sock, address = self.socket.accept()
        sock.settimeout(30)
        return self.context.wrap_socket(sock, server_side=True, do_handshake_on_connect=False), address

    def handle_error(self, request, client_address) -> None:
        pass  # poignées de main refusées (certificat pas encore accepté) et connexions coupées


def page_language() -> str:
    """La langue choisie sur la console (ou celle du système)."""
    chosen = i18n.preferences(os.path.join(os.path.dirname(lan.STATE_DIR), "ui.json")).get("lang")
    return i18n.choose(chosen, i18n.system_language())


def more_files() -> None:
    """La limite habituelle (1024) est vite atteinte par une connexion vidéo et ses mémoires partagées."""
    soft, hard = resource.getrlimit(resource.RLIMIT_NOFILE)
    wanted = 65536 if hard == resource.RLIM_INFINITY else min(65536, hard)
    if soft != resource.RLIM_INFINITY and soft < wanted:
        resource.setrlimit(resource.RLIMIT_NOFILE, (wanted, hard))


def leave(state) -> bool:
    """Relâche tout, puis attend que la capture soit arrêtée. Faux si elle ne s'arrête pas."""
    kvm_files.abandon()
    if state.input:
        state.input.leave()
    ended = state.session.close(wait=True) if state.session else True
    if state.input:
        state.input.dev.close()
    time.sleep(0.3)
    return ended


def main() -> None:
    more_files()
    keyboard_layout.current = keyboard_layout.system_layout()  # pour taper le texte envoyé par le navigateur
    try:
        tell = lambda m: print(json.dumps({"progress": m}), flush=True)  # noqa: E731
        kvm_media.ensure_pipewiresrc(tell)
        kvm_media.ensure_webrtc(tell)
        state = State()
        state.auth.restore(kvm_control.FLAG)
        state.codec = "h264" if kvm_media.hardware_h264_works() else "vp8"
        context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        context.load_cert_chain(*certificate())
        server = Server(("0.0.0.0", PORT), context)
    except Exception as err:
        print(json.dumps({"fatal": str(err)[:200]}), flush=True)
        return
    Handler.state = state
    kvm_files.sweep()
    threading.Thread(target=server.serve_forever, daemon=True).start()
    stop = threading.Event()
    threading.Thread(target=lambda: (sys.stdin.read(), stop.set()), daemon=True).start()
    signal.signal(signal.SIGTERM, lambda *_: stop.set())  # rendre à gamescope ses tampons avant de partir
    state.auth.save(kvm_control.FLAG)
    state.quit = stop
    boost.tell(False)
    while not stop.wait(1.0):
        state.emit()
        state.watch_video()
        if state.input:
            try:
                state.input.watch()
            except OSError as err:  # le clavier virtuel a disparu : la vidéo, elle, continue
                print(json.dumps({"progress": f"Saisie indisponible : {err}"}), file=sys.stderr, flush=True)
        if state.session and not state.session.closed and time.monotonic() - state.heard > SILENT_OFF_S:
            state.session.close()
        if state.session and state.session.closed and state.session.game:
            state.session.game = None  # plus personne ne joue : le Wi-Fi peut se reposer
            boost.tell(False)
        if state.session and state.session.connected:
            state.last_active = time.monotonic()
        if state.auth.burned or time.monotonic() - state.last_active > IDLE_OFF_S:
            if os.path.exists(kvm_control.FLAG):
                os.remove(kvm_control.FLAG)
            print(json.dumps({"fatal": "Arrêt : trop de codes faux" if state.auth.burned
                              else "Arrêt automatique : personne depuis 5 min"}), flush=True)
            break
    boost.quiet()
    if state.asked_to_quit:
        if os.path.exists(kvm_control.FLAG):
            os.remove(kvm_control.FLAG)
        print(json.dumps({"fatal": "Arrêté depuis la page web"}), flush=True)
    if not leave(state):
        capture_stall.hold()
        os._exit(1)  # parti sans rendre ses tampons : l'écran du bas demande alors à tout le monde de lâcher gamescope


if __name__ == "__main__":
    main()
