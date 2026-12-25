"""Optional data-only updater. The greeting never imports this module."""

import json
import os
import re
import subprocess
import sys
import tempfile
import time
from datetime import date, timedelta
from http.client import HTTPException
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, build_opener

ROOT = Path(__file__).resolve().parent
LIMIT = 512 * 1024
USAGE = ("funfact check [source] | update [source] | updates "
         "[manual|notify|auto [source]] | reset")


def validate(raw):
    """Reject the entire collection if even one entry is malformed."""
    if not raw.endswith(b"\n") or len(raw) > LIMIT:
        raise ValueError("Expected a complete LF-terminated collection up to 512 KiB.")
    ids, greetings = {}, set()
    for n, line in enumerate(raw[:-1].split(b"\n"), 1):
        fields = line.decode("ascii").split("\t")
        if len(fields) != 5 or not all(s.isprintable() and s.strip() == s and s for s in fields):
            raise ValueError(f"Bad fields or non-printable text on line {n}.")
        key, topic, text, detail, url = fields
        if (not re.fullmatch("[a-z0-9-]{1,64}", key) or key in ids or
                text.casefold() in greetings or len(topic) > 14 or
                len(topic) + len(text) + 4 > 76 or len(detail) > 220 or
                len(url) > 1024 or not https(url)):
            raise ValueError(f"Duplicate or invalid entry on line {n}.")
        ids[key] = n
        greetings.add(text.casefold())
    return list(ids)


def https(url):
    if not re.fullmatch(r"https://[!-~]+", url) or "\\" in url:
        return False
    parsed = urlsplit(url)
    return bool(parsed.hostname and parsed.username is None and parsed.port != 0)


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        raise ValueError("Use a direct HTTPS source without redirects.")


def fetch(source):
    if https(source):
        with build_opener(NoRedirect).open(source, timeout=8) as response:
            if response.status != 200:
                raise ValueError("The server did not return a complete collection.")
            size = response.headers.get("Content-Length")
            data = response.read(LIMIT + 1)
            if size is not None and int(size) != len(data):
                raise ValueError("Incomplete or oversized download.")
            return data
    path = Path(source)
    if not path.is_absolute() or not path.is_file():
        raise ValueError("Use a direct HTTPS URL or an absolute path to a local TSV file.")
    return read(path)


def read(path):
    with path.open("rb") as f:
        return f.read(LIMIT + 1)


def atomic(path, data):
    # Keep the last working version visible until every byte has been written.
    tmp = tempfile.NamedTemporaryFile(dir=path.parent, delete=False)
    try:
        with tmp:
            tmp.write(data)
        os.replace(tmp.name, path)
    finally:
        Path(tmp.name).unlink(missing_ok=True)


def github_source():
    def git(*args):
        return subprocess.run(["git", "-C", str(ROOT), *args], timeout=4, text=True,
                              capture_output=True).stdout.strip()

    if (ROOT / ".git").exists():
        remote = git("config", "--local", "--get", "remote.origin.url")
        match = re.fullmatch(r"(?:https://github\.com/|git@github\.com:)"
                             r"([\w.-]+/[\w.-]+?)(?:\.git)?/?", remote)
        if match:
            ref = git("symbolic-ref", "--short", "refs/remotes/origin/HEAD")
            branch = ref.removeprefix("origin/") or "main"
            return f"https://raw.githubusercontent.com/{match[1]}/{branch}/facts.tsv"
    raise ValueError("No public GitHub origin. Supply a trusted HTTPS URL or absolute TSV path.")


def refresh(folder, source, apply, notify=False, one_time=False):
    bundle = ROOT / "facts.tsv"
    cache = folder / "facts.tsv"
    current = read(bundle)
    if cache.is_file() and cache.stat().st_mtime_ns >= bundle.stat().st_mtime_ns:
        current = read(cache)
    old = validate(current)
    incoming = fetch(source)
    new = validate(incoming)
    if new[:len(old)] != old:
        raise ValueError("Update rejected. Existing IDs must be preserved in order.")
    added = len(new) - len(old)
    notice = folder / "notice"
    if incoming == current:
        notice.unlink(missing_ok=True)
        return f"Up to date. {len(old)} discoveries."
    if apply:
        atomic(cache, incoming)
        notice.unlink(missing_ok=True)
        return f"Collection updated. {added} new, {len(new)} total."
    if notify:
        atomic(notice, f"{added}\n".encode())
    what = "Corrections" if not added else f"{added} new discoveries"
    if added == 1:
        what = "1 new discovery"
    suffix = " with the same source" if one_time else ""
    return f"{what} available. Run funfact update{suffix}."


def manage(folder, args):
    command, *options = args
    config = folder / "settings.json"
    due = folder / "due"
    notice = folder / "notice"
    if command == "reset" or (command == "updates" and options == ["manual"]):
        for name in (due, config, notice):
            name.unlink(missing_ok=True)
        if command == "reset":
            (folder / "facts.tsv").unlink(missing_ok=True)
            return "Using the bundled collection. Automatic checks are off."
        return "Automatic checks are off. Keeping the installed collection."

    settings = json.loads(config.read_text("utf-8")) if config.exists() else {}
    if not isinstance(settings, dict) or (settings and
            (settings.get("mode") not in ("auto", "notify") or not isinstance(settings.get("source"), str))):
        raise ValueError("Invalid settings. Run funfact updates manual to clear them.")
    mode = settings.get("mode", "manual")
    if command == "updates" and not options:
        when = due.read_text("ascii").strip() if due.exists() else "off"
        return "Manual updates only." if mode == "manual" else f"Weekly {mode}. Next check on or after {when}."
    if command == "scheduled":
        if mode == "manual" or not due.exists() or due.read_text().strip() > date.today().isoformat():
            return
        source = settings["source"]
        # A failed check falls back to the local collection. Retry tomorrow.
        schedule(due, 1)
        result = refresh(folder, source, mode == "auto", notify=mode == "notify")
    elif command == "updates":
        mode = options[0]
        if mode not in ("auto", "notify") or len(options) > 2:
            raise ValueError(USAGE)
        source = options[1] if len(options) == 2 else settings.get("source") or github_source()
        result = refresh(folder, source, mode == "auto")
        atomic(config, json.dumps(dict(mode=mode, source=source)).encode())
        notice.unlink(missing_ok=True)
        result = f"Weekly {mode} enabled. {result}"
    else:
        source = options[0] if options else settings.get("source") or github_source()
        return refresh(folder, source, command == "update", one_time=bool(options))
    schedule(due, 7)
    return result


def schedule(path, days):
    when = date.today() + timedelta(days=days)
    atomic(path, f"{when}\n".encode())


def main(args):
    if (not args or args[0] not in ("check", "update", "updates", "reset", "scheduled")
            or len(args) > {"updates": 3, "check": 2, "update": 2}.get(args[0], 1)):
        raise ValueError(USAGE)
    home = Path(os.environ.get("FUNFACT_HOME") or Path.home())
    folder = home / ".first-comment-data"
    if not home.is_absolute() or folder.is_symlink():
        raise ValueError("Use an absolute home directory with a local data folder.")
    folder.mkdir(mode=0o700, exist_ok=True)
    lock = folder / "busy"
    # A killed background process must not disable updates permanently.
    if lock.is_file() and time.time() - lock.stat().st_mtime > 3600:
        lock.unlink(missing_ok=True)
    try:
        lock.touch(exist_ok=False)
    except FileExistsError:
        raise ValueError("An update is already running.") from None
    try:
        return manage(folder, args)
    finally:
        lock.unlink(missing_ok=True)


if __name__ == "__main__":
    quiet = sys.argv[1:2] == ["scheduled"]
    try:
        result = main(sys.argv[1:])
        if not quiet:
            print(result)
    except (OSError, HTTPException, ValueError, subprocess.SubprocessError) as exc:
        if not quiet:
            print("First Comment:", str(exc) if isinstance(exc, ValueError) and
                  not isinstance(exc, UnicodeError) else "Cannot load the source or data folder.",
                  file=sys.stderr)
        sys.exit(1)
