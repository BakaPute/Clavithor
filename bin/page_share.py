"""Réglages → Partage : sauvegarde des réglages et échange avec une autre Thor. Partie de l'écran du bas (voir ui.ModernApp)."""
from __future__ import annotations

import glob
import os
import sys
import threading
import time

import i18n
import kvm_files
import peer
import settings_backup
import thor_app as core
import tuning
import ui as U  # utilisé seulement une fois ui chargé en entier

SETTINGS = os.path.dirname(core.CONFIG_PATH)


class SharePage:
    def _share_init(self) -> None:
        self.receiver = peer.Receiver(lambda: U.GLib.idle_add(self._redraw))
        self._backups: list[str] = []
        self._backup: str | None = None      # celle choisie dans la liste
        self._backups_at = 0.0
        self._files: list[tuple[str, str]] = []  # ce qu'on peut envoyer, cherché à côté : le disque peut être lent
        self._others: list[dict] = []        # les Thor trouvées
        self._other: str | None = None
        self._typed = ""                     # le code en cours de saisie
        self._parcel = "settings"
        self._busy = ""                      # ce qui se passe en ce moment

    # -- lignes -------------------------------------------------------------------------------------------
    def _page_share(self) -> list:
        if time.monotonic() - self._backups_at > 5:  # un fichier a pu arriver par la page web ou par l'autre Thor
            self._backups_at = time.monotonic()
            threading.Thread(target=self._look_backups, daemon=True).start()
        rows = self._r_note("backup_title", "Mes réglages")
        rows += self._r_button("backup_make", "Enregistrer tous mes réglages", self._backup_make, "primary")
        rows += self._r_note("backup_where", "Dans Téléchargements/OmniThor : la page web sait le télécharger.")
        if self._backups:
            rows += self._r_select("backup_pick", "Reprendre une sauvegarde", [(p, settings_backup.label(p)) for p in self._backups],
                                   lambda: self._backup, lambda v: setattr(self, "_backup", v))
            if self._backup in self._backups:
                rows += self._r_button("backup_use", "Remettre ces réglages", self._backup_use, "danger")
        rows += self._r_note("peer_title", "Entre deux Thor")
        rows += self._r_switch("peer_open", "Recevoir d'une autre Thor", lambda: self.receiver.open, self._flip_receiver)
        if self.receiver.open:
            code = f"{self.receiver.code[:3]} {self.receiver.code[3:]}"
            rows += self._r_shown("peer_code", "Code à taper sur l'autre Thor", code)
        if self.receiver.status:
            rows += self._r_note("peer_got", i18n.tf("Reçu : {}", self.receiver.status))
        if self.receiver.text:
            rows += self._r_button("peer_type", "Taper le texte reçu", self._type_received)
        if self._busy:
            return rows + self._r_note("peer_busy", self._busy, 60)
        rows += self._r_button("peer_find", "Envoyer : chercher l'autre Thor", self._find_others)
        if not self._others:
            return rows
        rows += self._r_select("peer_which", "Vers", [(o["address"], f"{o['name']} · {o['address']}") for o in self._others],
                               lambda: self._other, lambda v: setattr(self, "_other", v))
        rows += self._r_select("peer_what", "Quoi envoyer", self._parcels(), lambda: self._parcel, lambda v: setattr(self, "_parcel", v))
        shown = " ".join((self._typed + "______")[:6])
        rows += self._r_shown("peer_typed", "Code affiché par l'autre Thor", shown)
        for line in ("12345", "67890"):
            rows += [[U.Widget(f"peer_{d}", 0, 0, 0, 70, "button", d, lambda d=d: self._type_digit(d)) for d in line]]
        return rows

    def _r_button(self, wid: str, label: str, act, kind: str = "button") -> list:
        return [[U.Widget(wid, 0, 0, 0, 72, kind, label, act)]]

    def _r_shown(self, wid: str, label: str, value: str) -> list:
        return [[U.Widget(wid, 0, 0, 0, 80, "choice", label, lambda: None, lambda: value)]]

    def _parcels(self) -> list[tuple[str, str]]:
        return [("settings", "Mes réglages"), ("text", "Mon presse-papiers"), *self._files]

    @staticmethod
    def _look_files() -> list[tuple[str, str]]:
        """La dernière capture d'écran et les derniers fichiers reçus."""
        shots, found = [], []
        for path in (p for d in kvm_files.screenshot_dirs() for p in glob.glob(os.path.join(glob.escape(d), "*.jpg"))):
            try:
                shots.append((os.path.getmtime(path), path))
            except OSError:  # effacée entre-temps, lien cassé
                pass
        if shots:
            found.append((max(shots)[1], "Ma dernière capture d'écran"))
        try:
            entries = [e for e in kvm_files.listing("")["entries"] if not e["dir"]][:12]
        except OSError:
            entries = []
        return found + [(e["path"], e["name"]) for e in entries]

    # -- mes réglages -------------------------------------------------------------------------------------
    def _look_backups(self) -> None:
        try:
            found = settings_backup.listing(kvm_files.download_dir())
        except OSError:
            found = []
        files = self._look_files()
        if (found, files) != (self._backups, self._files):
            self._backups, self._files = found, files
            U.GLib.idle_add(self._redraw)

    def _backup_make(self) -> None:
        self.save_config()
        try:
            path = settings_backup.make(SETTINGS, kvm_files.download_dir())
        except OSError:
            self.say("Réglage non enregistré")
            return
        self._backups, self._backups_at = [path, *self._backups], time.monotonic()
        self.say("Réglages enregistrés dans Téléchargements/OmniThor", 5.0)

    def _backup_use(self) -> None:
        if not self._sure("backup", "Touche encore : tes réglages actuels seront remplacés"):
            return
        try:
            settings_backup.restore(self._backup, SETTINGS, self.game.lsfg)
        except (ValueError, OSError) as err:
            self.say(str(err), 6.0)
            return
        tuning.Store(SETTINGS).send()  # le ventilateur et les profils : appliqués par le module Decky
        self.say("Réglages remis, l'écran du bas redémarre")
        self.own.active = None  # ne plus rien écrire d'ici là
        U.GLib.timeout_add(500, self._start_again)

    def _start_again(self) -> bool:
        self.cleanup()
        os.execv(sys.executable, [sys.executable, *sys.argv])
        return False

    # -- l'autre Thor -------------------------------------------------------------------------------------
    def _flip_receiver(self) -> None:
        if self.receiver.open:
            self.receiver.stop()
            return
        try:
            self.receiver.start()
        except Exception as err:
            self.say(i18n.tf("Impossible : {}", str(err)[:80]), 6.0)

    def _type_received(self) -> None:
        import kvm_input
        strokes, _ = kvm_input.keystrokes(self.receiver.text)

        def work():
            for code, mod in strokes:
                if mod:
                    self.bridge.key(mod, True)
                self.bridge.key(code, True)
                time.sleep(0.01)
                self.bridge.key(code, False)
                if mod:
                    self.bridge.key(mod, False)
                time.sleep(0.01)
        self.say("Dans 3 secondes : place-toi dans le champ à remplir")
        threading.Timer(3.0, work).start()

    def _find_others(self) -> None:
        self._busy = "Recherche de l'autre Thor…"

        def work():
            try:
                found = peer.discover()
            except OSError:
                found = []
            self._others, self._other, self._typed, self._busy = found, found[0]["address"] if found else None, "", ""
            if not found:
                U.GLib.idle_add(self.say, "Aucune : active « Recevoir » sur l'autre Thor, sur le même Wi-Fi", 6.0)
            U.GLib.idle_add(self._redraw)
        threading.Thread(target=work, daemon=True).start()

    def _type_digit(self, digit: str) -> None:
        self._typed += digit
        other = next((o for o in self._others if o["address"] == self._other), None)
        if len(self._typed) < 6 or not other:
            return
        code, self._typed, self._busy = self._typed[:6], "", "Envoi…"
        threading.Thread(target=self._send, args=(other, code, self._parcel), daemon=True).start()

    def _send(self, other: dict, code: str, parcel: str) -> None:
        message = "Envoyé sur l'autre Thor"
        try:
            sender = peer.Sender(other["address"], other["port"])
            sender.login(code)
            if parcel == "text":
                import kvm_input
                text = kvm_input.paste_from_thor()
                if text:
                    sender.text(text)
                else:
                    message = "Presse-papiers vide ou illisible"
            else:
                path = settings_backup.make(SETTINGS, kvm_files.download_dir()) if parcel == "settings" else parcel
                sender.file(path, self._sent_part)
        except Exception as err:
            message = i18n.tf("Impossible : {}", i18n.tr(str(err)[:80]))
        self._busy = ""
        U.GLib.idle_add(self.say, message, 5.0)
        U.GLib.idle_add(self._redraw)

    def _sent_part(self, part: float) -> None:
        shown = i18n.tf("Envoi… {} %", int(part * 100))
        if shown != self._busy:
            self._busy = shown
            U.GLib.idle_add(self._redraw)
