"""Offline integration tests. Run with Python 3.9+ and one or more shell names."""

import os
import re
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DECK = (ROOT / "facts.tsv").read_bytes()
ROWS = [line.split("\t") for line in DECK.decode("ascii").splitlines()]


def greeting(row):
    return f"# {row[1]}  {row[2]}"


def check_deck():
    assert DECK.endswith(b"\n") and b"\r" not in DECK
    assert len(ROWS) >= 30
    for row in ROWS:
        key, topic, text, detail, url = row
        assert all(s.isprintable() and s.strip() == s and s for s in row), key
        assert re.fullmatch("[a-z0-9-]{1,64}", key), key
        assert len(topic) <= 14 and len(greeting(row)) <= 76, key
        assert len(detail) <= 220 and re.fullmatch(r"https://\S+", url), key
    for field in (0, 2):
        assert len({row[field] for row in ROWS}) == len(ROWS)
    print(f"PASS  {len(ROWS)} entries, {max(map(len, map(greeting, ROWS)))} columns max")


def check_shell(name, home):
    ps = name in ("powershell", "pwsh")
    script = "funfact.ps1" if ps else "funfact.sh"
    shutil.copy(ROOT / script, home)
    deck = home / "facts.tsv"
    deck.write_bytes(DECK)
    state = home / ".first-comment-state"
    lock = home / ".first-comment-state.lock"
    env = dict(os.environ, HOME=str(home), FUNFACT_HOME=str(home), ZDOTDIR=str(home),
               FUNFACT_MODE="session", NO_COLOR="1", CI="", TERM="xterm-256color")
    for var in ("BASH_ENV", "ENV", "PROMPT_COMMAND", "CDPATH"):
        env.pop(var, None)
    if ps:
        flags = ["-NoLogo", "-NoProfile", "-NonInteractive"]
        if name == "powershell":
            flags += ["-ExecutionPolicy", "RemoteSigned"]
        prefix = [name, *flags, "-Command"]
        start = "Set-StrictMode -Version Latest; $ErrorActionPreference='Stop'; . ./funfact.ps1"
    else:
        flags = ["--noprofile", "--norc"] if name == "bash" else ["-d"]
        prefix = [name, *flags, "-c"]
        start = "set -eu; . ./funfact.sh"
        if name == "zsh" and env.get("ZSH_MODULE_DIR"):
            (home / ".zshenv").write_text('module_path=("$ZSH_MODULE_DIR" $module_path)\n')

    def run(commands="", mode="session"):
        p = subprocess.run(prefix + [start + "; " + commands], cwd=home,
                           env=dict(env, FUNFACT_MODE=mode), capture_output=True,
                           text=True, timeout=20)
        assert not p.returncode and not p.stderr, (name, p.stdout, p.stderr)
        return p.stdout.splitlines()

    # Loading a profile in a script must be silent. Explicit draws still work.
    assert run() == [] and not state.exists()
    assert run("funfact why") == ["Run funfact first to see a comment."]
    assert run("funfact; funfact why; " * len(ROWS)) == [
        part for row in ROWS for part in (greeting(row), row[3], row[4])]
    assert run("funfact") == [greeting(ROWS[0])]
    assert run("funfact --startup; funfact --startup; funfact", "daily") == [
        greeting(ROWS[1]), greeting(ROWS[2])]
    assert state.read_text().strip() == ROWS[2][0] + " " + date.today().isoformat()
    assert run("funfact --startup", "daily") == []
    state.write_text(ROWS[2][0] + " 2000-01-01\n")
    assert run("funfact --startup", "daily") == [greeting(ROWS[3])]
    for bad in ("not a state", "retired-id -"):
        state.write_text(bad)
        assert run("funfact") == [greeting(ROWS[0])]

    # Another tab advances the shared cursor but must not change this tab's why.
    change = ("[IO.File]::WriteAllText($env:FUNFACT_HOME+'/.first-comment-state','other -')"
              if ps else "printf 'other -' > .first-comment-state")
    assert run(f"funfact; {change}; funfact why") == [greeting(ROWS[1]), *ROWS[1][3:]]
    lock.touch()
    assert run("funfact --startup") == [] and lock.exists()
    lock.unlink()
    with ThreadPoolExecutor(max_workers=4) as pool:
        attempts = pool.map(lambda _: run("funfact --startup", "daily"), range(4))
        assert [line for batch in attempts for line in batch] == [greeting(ROWS[0])]
    assert not lock.exists()

    # A deck is data. Skip malformed records and keep shell syntax literal.
    payload = '$(echo surprise) $HOME %s "hello"'
    deck.write_bytes(b"bad\nx\tT\t\x1b[2J\tNo\thttps://example.org\n" +
                     f"literal\tTest\t{payload}\tDetails\thttps://example.org\r\n".encode())
    assert run("funfact") == ["# Test  " + payload]
    deck.unlink()
    assert run("funfact --startup") == [] and not lock.exists()
    deck.write_bytes(DECK)
    state.unlink()

    if not ps and os.name == "posix":
        check_terminal(name, home, env, state)
    print(f"PASS  {name}")


def check_terminal(name, home, env, state):
    import pty
    import select
    # Use genuine interactive startup files and a private terminal, no user rc.
    rc = home / (".bashrc" if name == "bash" else ".zshrc")
    rc.write_text('printf "<begin>"\nPS1="custom> "\n. ./funfact.sh\n. ./funfact.sh\n'
                  'printf "<%s>" "$PS1"\nexit\n')
    cmd = [name, "--noprofile", "-i"] if name == "bash" else [name, "-d", "-i"]

    def open_tab(**settings):
        master, slave = pty.openpty()
        try:
            process = subprocess.run(cmd, cwd=home, env=dict(env, **settings), stdin=slave,
                                     stdout=slave, stderr=subprocess.PIPE, check=True, timeout=5)
            assert select.select([master], [], [], 1)[0], process.stderr
            # Ignore distribution greetings emitted before the user's profile.
            return os.read(master, 4096).decode().replace("\r", "").partition("<begin>")[2]
        finally:
            os.close(slave)
            os.close(master)

    prompt = "<custom> >"
    assert open_tab(CI="1") == prompt and not state.exists()
    assert open_tab(FUNFACT_MODE="manual") == prompt and not state.exists()
    assert open_tab() == greeting(ROWS[0]) + "\n" + prompt
    assert open_tab(FUNFACT_MODE="daily") == prompt
    assert open_tab(NO_COLOR="") == "\033[2m# " + ROWS[1][1] + "\033[0m  " + ROWS[1][2] + "\n" + prompt


if __name__ == "__main__":
    if not __debug__:
        sys.exit("Run without -O to enable assertions.")
    check_deck()
    shells = ("bash", "zsh", "pwsh", "powershell")
    targets = sys.argv[1:] or [s for s in shells if shutil.which(s) and
                              (os.name != "nt" or s in ("pwsh", "powershell"))]
    if not targets:
        sys.exit("No supported shell on PATH.")
    for shell in targets:
        if shell not in shells:
            sys.exit(f"Unknown shell {shell}")
        with tempfile.TemporaryDirectory(prefix="first comment ") as folder:
            check_shell(shell, Path(folder))
