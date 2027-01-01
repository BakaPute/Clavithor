"""L'image de l'écran du haut s'est bloquée : la débloquer.

gamescope n'a que quatre tampons, partagés par tous ceux qui filment l'écran. Un tampon se perd quand un programme qui
filme est tué net, ou quand gamescope prend du retard pendant un jeu lourd. Une fois tous perdus, plus aucune image ne
sort, pour personne, jusqu'à ce que tout le monde lâche la capture en même temps : ce rendez-vous passe par un fichier.
"""
from __future__ import annotations

import json
import os
import subprocess
import time

SILENCE_S = 0.5      # un jeu envoie une image bien plus souvent
POKE_S = 0.25
FIRST_S = 6.0
POKES = 3            # demandes de redessin sans réponse avant de conclure
LATE_S = 0.15        # un écran immobile répond tout de suite ; plus tard, c'est une image rescapée
HOLD_S = 0.3         # gamescope finit l'image en cours
PAUSE_S = 0.8        # tout le monde a lâché
CALM_S = (1.0, 2.0, 5.0, 10.0)           # écran vraiment immobile : le redemander de moins en moins souvent
AGAIN_S = (4.0, 8.0, 16.0, 32.0, 60.0)   # ça n'a rien changé : ne pas insister


def path() -> str:
    return os.path.join(os.environ.get("XDG_RUNTIME_DIR", "/run/user/1000"), "omnithor-capture-reset")


def asked_at() -> float:
    """Le dernier rendez-vous (heure du système), 0 sinon."""
    try:
        return os.stat(path()).st_mtime
    except OSError:
        return 0.0


def ask() -> None:
    try:
        with open(path(), "w"):
            pass
        os.utime(path())
    except OSError:
        pass


BOTTOM_WIDTH = 1240   # la largeur de l'image de l'écran du bas


def _width(info: dict) -> int:
    return (((info.get("params") or {}).get("EnumFormat") or [{}])[0].get("size") or {}).get("width", 0)


def hold(bottom: bool = True) -> None:
    """Met en pause les flux de gamescope avant de tuer un programme qui filme. bottom : il filme aussi l'écran du bas.

    Tué pendant que gamescope dessine pour lui, il peut le faire planter, et le jeu avec. Mesuré sur une Thor : un plantage
    au bout de quatre fois sans la pause, aucun en trente fois avec. Le flux repart quand on s'y branche de nouveau : voir ask()."""
    try:
        dump = subprocess.run(["pw-dump"], capture_output=True, text=True, timeout=3).stdout
        found = [o for o in json.JSONDecoder().raw_decode(dump.lstrip())[0] if str(o.get("type")).endswith("Node")]
        films = [str(o["id"]) for o in found if o["info"]["props"].get("node.name") == "gamescope" and o["info"]["state"] == "running"
                 and (bottom or _width(o["info"]) != BOTTOM_WIDTH)]
        for ident in films:
            subprocess.run(["pw-cli", "send-command", ident, "Pause", "{}"], capture_output=True, timeout=2)
        if films:
            time.sleep(HOLD_S)
    except (OSError, subprocess.SubprocessError, ValueError, KeyError, TypeError, AttributeError):
        pass


def kill(proc, bottom: bool = True) -> None:
    """Tue un programme qui filme et ne répond plus. Peut prendre quelques secondes : pas dans le fil de l'affichage."""
    try:
        hold(bottom)
    finally:
        proc.kill()
    ask()  # il emporte des tampons de gamescope : tout le monde repart avec des neufs


class Watch:
    """saw() à chaque vraie image, step() environ quatre fois par seconde : rend vrai quand il faut lâcher la capture."""

    def __init__(self, poke, clock=time.monotonic, asked=asked_at, ask=ask) -> None:
        self.poke, self.clock, self.asked, self.ask = poke, clock, asked, ask
        self.known = asked()
        self.last = None       # dernière image ; None : aucune depuis le départ, l'appelant s'en occupe
        self.stalls = 0        # déblocages de suite sans que l'image reparte vraiment
        self._pokes, self._poke_at, self._calm, self._frames = 0, 0.0, 0, 0
        self._poked_at, self._late = 0.0, 0
        self._ask_at, self._since = 0.0, clock()

    def saw(self) -> None:
        now = self.clock()
        if self._pokes:
            late = now - self._poked_at > LATE_S
            self._pokes, self._frames = 0, 0
            if late:                         # presque tous les tampons perdus : il en passe encore une par seconde
                self._late += 1
            else:                            # l'écran était seulement immobile
                self._calm, self._late = self._calm + 1, 0
        else:
            self._frames += 1
            if self._frames > 10:
                self._calm = self._late = self.stalls = 0
        self.last = now

    def step(self) -> bool:
        now, asked = self.clock(), self.asked()
        if asked != self.known:              # un autre programme a donné rendez-vous
            self.known = asked
            return self._leave()
        if self.last is None:                # l'appelant demande déjà des redessins : toujours rien au bout de 6 s ?
            return now - self._since > FIRST_S and now >= self._ask_at and self._meet(now)
        wait = CALM_S[min(self._calm, len(CALM_S)) - 1] if self._calm else SILENCE_S
        if now - self.last < wait or now - self._poke_at < POKE_S:
            return False
        if self._late > 1 and now >= self._ask_at:
            return self._meet(now)
        if self._pokes < POKES:
            self._poked_at = self._poked_at if self._pokes else now
            self._pokes, self._poke_at = self._pokes + 1, now
            try:
                self.poke()
            except Exception:
                pass
            return False
        return now >= self._ask_at and self._meet(now)

    def _meet(self, now: float) -> bool:
        self._ask_at = now + AGAIN_S[min(self.stalls, len(AGAIN_S) - 1)]
        self.stalls += 1
        self.ask()
        self.known = self.asked()
        return self._leave()

    def _leave(self) -> bool:
        self.last, self._pokes, self._frames, self._late, self._since = None, 0, 0, 0, self.clock()
        return True

    @property
    def waiting(self) -> bool:
        """Une image a été demandée, et ne vient pas encore."""
        return self._pokes > 0

    def pause(self) -> float:
        """Le temps à attendre avant de reprendre, le même pour tous."""
        return max(0.05, min(PAUSE_S, self.known + PAUSE_S - time.time()))


def poker():
    """Fait redessiner l'écran du haut, avec sa propre connexion."""
    waker = None

    def poke() -> None:
        nonlocal waker
        if waker is None:
            import kvm_gamescope
            waker = kvm_gamescope.Waker()
        waker.poke()
    return poke
