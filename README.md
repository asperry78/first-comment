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

The 30 [entries](facts.tsv) include language quirks, debugging tricks, short quotes and software history. The order mixes topics and cycles only after the last entry. No account, network calls, analytics, background service or package installation.

## Try it

Clone this repository into a stable directory. Replace `REPO_URL` with its Git clone URL or the path to a local Git bundle.

```sh
git clone REPO_URL "$HOME/first-comment"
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

## State, updates and removal

First Comment keeps the last entry ID and the date of the last automatic greeting in `$HOME/.first-comment-state`. Shells sharing a home share this rotation. Set `FUNFACT_HOME` to another existing absolute directory before loading to keep state elsewhere.

When tabs open simultaneously, a busy tab may skip a greeting. If the shell was killed during a write and greetings have stopped, check for a leftover `.first-comment-state.lock` beside the state file. Remove that empty lock file when no other copy is running. To reset the rotation, remove just the state file. Use `funfact` for a visible error if your profile stays quiet. If a function or alias named `funfact` already exists, First Comment leaves it alone.

For a clone with a remote, review incoming changes and update when you want new entries.

```sh
git -C "$HOME/first-comment" fetch
git -C "$HOME/first-comment" diff 'HEAD..@{upstream}'
git -C "$HOME/first-comment" pull --ff-only
```

To uninstall, remove the profile line and any optional settings. New shells will no longer load it. You can then delete the clone and the state file.

## Add a discovery

What surprised you enough to try it twice? Send a pull request with a row in [facts.tsv](facts.tsv). Use five fields separated by tabs, no header, printable ASCII and LF line endings.

1. A stable, unique lowercase ID with letters, digits and hyphens.
2. A topic up to 14 characters.
3. A self-contained greeting. Keep `# Topic  greeting` within 76 columns.
4. A short explanation or safe experiment, up to 220 characters.
5. An HTTPS link to a primary source.

Verify the example and mention versions when behavior changes. For a quote, check the original wording and attribution. For news, find the detail that will still be interesting next year. A reviewer should be able to explain what made the entry worth keeping.

## Tests

Only the tests require Python 3.9+. They use the standard library, copied scripts and disposable home directories. Run `python tests/check.py` to check locally available shells, or select shells explicitly.

```sh
python3 tests/check.py bash zsh
```

```powershell
python tests/check.py pwsh powershell
```

The suite validates the collection, exercises rotation and daily mode, races simultaneous launches and checks that example text stays literal. On Unix it also launches real interactive Bash and Zsh sessions in a private terminal. The Windows PowerShell 5.1 test requests RemoteSigned for the test process only.

## License

[MIT](LICENSE). Quotations are attributed to their respective authors in the collection.
