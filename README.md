# First Comment

A tiny programming discovery before your first prompt.

```text
# Python  ["red" "blue"] becomes ["redblue"]. One missing comma, no error.
~/sketch $ funfact why
Python joins adjacent string literals. Try len(["red" "blue"]) and see what happens when you put the comma back.
https://docs.python.org/3/reference/expressions.html#string-literal-concatenation
~/sketch $
```

Every fresh interactive shell gets one comment. Keep typing, or follow a hunch.

- **`funfact`** shows another comment.
- **`funfact why`** explains the last one in this tab and prints its source.
- **`funfact help`** lists the commands.

Version 0.2 includes **100 [discoveries](facts.tsv) across 54 topics**. The order mixes language quirks, debugging tricks, short quotes and software history. You see each entry before the rotation repeats.

The default experience works entirely offline. No account, analytics, background service or package installation. [Collection updates](#get-new-discoveries) are optional.

**Upgrading from the 30-entry release?** Update the whole clone once or replace the installation directory with the new release. Leave your personal state file in place and start a fresh terminal. The original 30 IDs are unchanged. If you just saw entry 30, the next one is 31. From now on you can update the collection independently.

## Try it

Clone into your home directory so the profile examples below work as written. The same commands work in PowerShell, Bash and Zsh.

```sh
git clone https://github.com/asperry78/first-comment.git "$HOME/first-comment"
cd "$HOME/first-comment"
```

Read the [PowerShell script](funfact.ps1) or [shell script](funfact.sh) before sourcing it. Like any profile code, it runs with your user's permissions.

In **PowerShell** run

```powershell
. ./funfact.ps1
funfact why
```

In **Bash, Git Bash or Zsh** run

```sh
. ./funfact.sh
funfact why
```

The first command loads the greeting for this session. If you have already seen today's comment in daily mode, use `funfact` for another. The second command prints an explanation and link. Nothing opens or executes the examples for you.

## Make it automatic

Add **one** of the following lines near the end of your personal shell profile. Use the actual path if you cloned elsewhere. Open a fresh terminal to try it.

### PowerShell

Enter `$PROFILE` to see the path for the current host. If the file is missing, create it with the following command.

```powershell
if (!(Test-Path -LiteralPath $PROFILE)) { New-Item -ItemType File -Path $PROFILE -Force | Out-Null }
```

Add this line to that file.

```powershell
if (Test-Path -LiteralPath "$HOME/first-comment/funfact.ps1") { . "$HOME/first-comment/funfact.ps1" }
```

Windows PowerShell 5.1 and PowerShell 7 have separate profiles. Use a console that allows local profile scripts. If scripts are blocked by policy, use an allowed shell such as Git Bash.

### Bash and Zsh

Add this line to `~/.bashrc` for Bash or `~/.zshrc` for Zsh. If you set `ZDOTDIR`, use the `.zshrc` there.

```sh
if [ -r "$HOME/first-comment/funfact.sh" ]; then . "$HOME/first-comment/funfact.sh"; fi
```

Bash login shells, including some Git Bash setups, load a login profile instead. If yours already sources `.bashrc`, you're done. Otherwise put the same line in the login file you already use, such as `~/.bash_profile`. With Powerlevel10k instant prompt, put the greeting **above** the instant prompt block.

The shell script uses the system's `unlink` and, on Zsh and older Bash, `date`. In WSL, prefer a clone in your Linux home directory for faster file access.

### Editor terminals and coding agents

The greeting appears in a new terminal that loads your profile, including an editor's integrated terminal. It leaves your prompt alone. Opening another chat in a running shell, restoring a tab or opening a standalone app won't trigger it. A full-screen program may cover the previous terminal output.

No changes to Codex, Claude Code, Copilot or Antigravity are needed. First Comment doesn't read your projects, shell history, prompts or transcripts. Automatic output is skipped for noninteractive shells, redirected input or output, and sessions with a nonempty `CI` variable.

## Choose the frequency

Default is one per session. To change it, add one line **before** the profile line.

| Frequency | Bash or Zsh | PowerShell |
| --- | --- | --- |
| First shell of each local day | `FUNFACT_MODE=daily` | `$env:FUNFACT_MODE = 'daily'` |
| Only on request | `FUNFACT_MODE=manual` | `$env:FUNFACT_MODE = 'manual'` |

Remove that setting to return to session mode. Manual draws always work, even after today's greeting. Set `NO_COLOR` to a nonempty value for plain text.

## Get new discoveries

The optional updater needs Python 3.9 or newer on PATH (`python` on Windows and `python3` elsewhere). It uses the standard library. Normal greetings, `funfact` and `funfact why` never require Python.

With a public GitHub clone, use one of these commands. The updater reads the clone's GitHub origin and fetches only `facts.tsv` from the default branch. A fork uses the fork's collection.

| Command | Behavior |
| --- | --- |
| `funfact check` | Check for discoveries without installing them. |
| `funfact update` | Validate and install the latest collection. |
| `funfact updates` | Show your update preference and next check date. |
| `funfact updates notify` | Check now, then check weekly and show a notice when new entries arrive. |
| `funfact updates auto` | Install now and apply future collections automatically each week. |
| `funfact updates manual` | Stop automatic checks and forget the saved source. Keep installed discoveries. This is the default mode. |
| `funfact reset` | Remove the installed collection and return to the bundled one. Disable automatic checks. |

### ZIP, Git bundle or custom source

Supply a trusted **absolute file path** or a **direct HTTPS URL** as the final argument. A one-time check or update uses the specified source once. Weekly modes remember the source on this computer. For example, if you saved a new collection to Downloads, run

```sh
funfact check "$HOME/Downloads/facts.tsv"
funfact update "$HOME/Downloads/facts.tsv"
```

For a shared collection that someone periodically updates, use `funfact updates notify "$HOME/shared/facts.tsv"`. A normal `funfact update` then uses that same file. To follow the official collection from a ZIP or Git bundle, run

```sh
funfact updates notify https://raw.githubusercontent.com/asperry78/first-comment/main/facts.tsv
```

Use public URLs without credentials, tokens or redirects.

### When checks happen

Weekly modes are opt-in. After the first automatic greeting on or after the due date, a separate process checks the source and exits. Your terminal never waits for a download. No timer runs between sessions. If you set `FUNFACT_MODE=manual`, there is no automatic greeting to trigger a check. You can still run `funfact check` and `funfact update`.

In notify mode, the next greeting after a successful check shows a one-time message such as

```text
  12 new discoveries available. Run funfact update.
```

Automatic mode makes new entries available on subsequent draws. The rotation continues from the current ID. A failed scheduled check leaves your collection in place and retries on a later day.

### What gets downloaded

The updater accepts a complete plain-text collection up to 512 KiB. It checks the row format, HTTPS source links, lengths, duplicates and existing ID order before replacing the local copy. Corrections to existing entries are allowed. The file is treated as text throughout. No script, shell profile or Git working tree is updated. Format checks cannot verify the truth of a claim or the identity of its author. Choose a source you trust.

## State and removal

First Comment keeps the last entry ID and the date of the last automatic greeting in `$HOME/.first-comment-state`. Shells sharing a home share this rotation. Set `FUNFACT_HOME` to another existing absolute directory before loading to keep state elsewhere.

When tabs open simultaneously, a busy tab may skip a greeting. If the shell was killed during a write and greetings have stopped, check for a leftover `.first-comment-state.lock` beside the state file. Remove that empty lock file when no other copy is running. To reset the rotation, remove just the state file. Use `funfact` for a visible error if your profile stays quiet. If a function or alias named `funfact` already exists, First Comment leaves it alone.

Optional updates keep a cached collection and scheduling information in `.first-comment-data` beside the state file. A newer bundled file takes precedence over an older cache. Use `funfact reset` to revert to the bundled collection, or `funfact update` to refresh it. An interrupted update lock expires after an hour.

For software upgrades to a clone with a Git remote, review incoming changes and pull when ready.

```sh
git -C "$HOME/first-comment" fetch
git -C "$HOME/first-comment" diff 'HEAD..@{upstream}'
git -C "$HOME/first-comment" pull --ff-only
```

To uninstall, remove the profile line and any optional settings. New shells will no longer load it. You can then remove the clone, state file and `.first-comment-data` directory.

## Add a discovery

What surprised you enough to try it twice? [Share a discovery](https://github.com/asperry78/first-comment/issues/new?template=discovery.yml), or append a row to [facts.tsv](facts.tsv) and open a pull request. Keep existing IDs in their original order. Use five fields separated by tabs, no header, printable ASCII and LF line endings.

1. A stable, unique lowercase ID with letters, digits and hyphens, up to 64 characters.
2. A topic up to 14 characters.
3. A self-contained greeting. Keep `# Topic  greeting` within 76 columns.
4. A short explanation or safe experiment, up to 220 characters.
5. An HTTPS link to a primary source, up to 1,024 characters.

Verify the example and mention versions when behavior changes. For a quote, check the original wording and attribution. For news, find the detail that will still be interesting next year. A reviewer should be able to explain what made the entry worth keeping.

## Maintainer research

[The optional workflow](.github/workflows/editorial.yml) can research up to five candidates each Monday at 09:17 UTC or on manual dispatch. It is disabled by default. Only the maintainer needs an API key. Users of the greeting never need one.

1. On the GitHub repository, add an Actions secret named `OPENAI_API_KEY`. Set the repository variable `OPENAI_MODEL` to a model available to you that supports [Responses API web search](https://developers.openai.com/api/docs/guides/tools-web-search) and [structured outputs](https://developers.openai.com/api/docs/guides/structured-outputs).
2. Allow GitHub Actions to push a branch and create pull requests in your repository. The workflow requests write access to contents and pull requests. Keep human review required on your default branch.
3. Set the repository variable `FIRST_COMMENT_RESEARCH` to `enabled` to opt in. Run **First Comment editorial review** from Actions on the default branch for an initial trial. Remove the variable to disable future research. API and web search charges may apply.

The job sends the existing topics and greetings to the research model. It checks each proposed source URL against the returned search evidence, rejects malformed and duplicate entries, runs the Bash suite, and opens a **draft** if any suggestions survive. It never merges. Verify each claim, attribution and example yourself. The research job never runs suggested code. Merging reviewed entries makes them available to users who follow that branch.

For a local preview, set the same model and API key in your environment and run `python3 -B editorial.py`. This uses the live API. On a working branch, `--write` appends the candidates to your local collection for review.

## Tests

The tests use Python 3.9+ with the standard library, copied scripts and disposable home directories. No external requests or secrets are needed. Run `python -B tests/check.py` for locally available shells, or select shells explicitly.

```sh
python3 -B tests/check.py bash zsh
python3 -B tests/test_release.py
```

```powershell
python -B tests/check.py pwsh powershell
python -B tests/test_release.py
```

The suite covers rotation, daily mode, concurrent tabs, literal rendering, the 30-entry upgrade, weekly checks, malformed downloads, interrupted writes and simulated editorial results. On Unix it launches interactive Bash and Zsh sessions in a private terminal. The Windows PowerShell 5.1 test requests RemoteSigned for the test process only.

## License

[MIT](LICENSE). Quotations are attributed to their respective authors in the collection.
