"""The diagnostic log is shared by the Decky plugin (administrator) and the bottom screen (the user)."""
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import debug_codes  # noqa: E402
from debug_codes import DebugCode, DebugLogger  # noqa: E402


def test_the_user_can_still_write_after_the_administrator_created_the_log(tmp_path, monkeypatch):
    log, given = tmp_path / "log", []
    monkeypatch.setattr(debug_codes, "LOG_PATH", str(log))
    monkeypatch.setattr(debug_codes, "USER", os.getuid() + 1, raising=False)
    monkeypatch.setattr(debug_codes.os, "getuid", lambda: 0)
    monkeypatch.setattr(debug_codes.os, "fchown", lambda fd, uid, gid: given.append(uid))
    DebugLogger("plugin").log(DebugCode.OK, "un")
    assert given == [debug_codes.USER] and "un" in log.read_text()


def test_an_existing_log_is_opened_without_asking_to_create_it(tmp_path, monkeypatch):
    """In /tmp the system refuses « create » on someone else's file, even to the administrator."""
    log, asked = tmp_path / "log", []
    log.write_text("avant\n")
    monkeypatch.setattr(debug_codes, "LOG_PATH", str(log))
    real = os.open
    monkeypatch.setattr(debug_codes.os, "open", lambda path, flags, *a, **k: asked.append(flags) or real(path, flags, *a, **k))
    DebugLogger("core").log(DebugCode.OK, "deux")
    assert "deux" in log.read_text() and asked and not asked[0] & os.O_CREAT


def test_the_log_never_follows_a_link_nor_waits(tmp_path, monkeypatch):
    target = tmp_path / "secret"
    target.write_text("")
    (tmp_path / "log").symlink_to(target)
    monkeypatch.setattr(debug_codes, "LOG_PATH", str(tmp_path / "log"))
    DebugLogger("core").log(DebugCode.OK, "trois")
    assert target.read_text() == ""
    os.mkfifo(tmp_path / "pipe")
    monkeypatch.setattr(debug_codes, "LOG_PATH", str(tmp_path / "pipe"))
    DebugLogger("core").log(DebugCode.OK, "quatre")


def test_a_refused_change_of_owner_does_not_lose_the_line(tmp_path, monkeypatch):
    log = tmp_path / "log"
    monkeypatch.setattr(debug_codes, "LOG_PATH", str(log))
    monkeypatch.setattr(debug_codes, "USER", os.getuid() + 1)
    monkeypatch.setattr(debug_codes.os, "getuid", lambda: 0)

    def refused(*a):
        raise PermissionError
    monkeypatch.setattr(debug_codes.os, "fchown", refused)
    DebugLogger("plugin").log(DebugCode.OK, "cinq")
    assert "cinq" in log.read_text()
