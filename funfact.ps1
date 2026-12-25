# Dot-source this file in your PowerShell profile. See README.md for setup.
if ($ExecutionContext.SessionState.LanguageMode -ne 'FullLanguage') { return }
if ($ExecutionContext.SessionState.InvokeProvider.Item.Exists('Function:funfact') -or
    $ExecutionContext.SessionState.InvokeProvider.Item.Exists('Alias:funfact')) { return }

# Only the rotation is shared. Keep the explanation tied to this terminal.
$global:__FirstComment = @{ Last = $null }

function funfact {
    $auto = $args.Count -eq 1 -and $args[0] -eq '--startup'
    $last = $global:__FirstComment.Last
    if ($args.Count -eq 1 -and $args[0] -eq 'why') {
        if ($null -eq $last) { return 'Run funfact first to see a comment.' }
        return $last[3], $last[4]
    }
    if ($args.Count -and !$auto) {
        return 'funfact       Show another comment.', 'funfact why   Explain this one and print its source.'
    }

    $folder = if ($env:FUNFACT_HOME) { $env:FUNFACT_HOME } else { $HOME }
    $lock = $null
    try {
        if (![IO.Path]::IsPathRooted($folder)) { throw 'FUNFACT_HOME must be an absolute path.' }
        $state = [IO.Path]::Combine($folder, '.first-comment-state')
        $deck = [IO.Path]::Combine($PSScriptRoot, 'facts.tsv')
        $today = [DateTime]::Now.ToString('yyyy-MM-dd', [Globalization.CultureInfo]::InvariantCulture)
        $previous = ''
        $day = '-'

        # Exclusive creation avoids waiting behind another opening tab.
        $lock = [IO.File]::Open("$state.lock", 'CreateNew', 'Write', 'None')
        if ([IO.File]::Exists($state)) {
            $info = [IO.FileInfo]$state
            if ($info.Attributes -band [IO.FileAttributes]::ReparsePoint) { throw 'Unsafe state path.' }
            if ($info.Length -le 128) {
                $saved = [IO.File]::ReadAllText($state).TrimEnd([char[]]"`r`n")
                if ($saved -cmatch '^([a-z0-9-]+) (-|[0-9]{4}-[0-9]{2}-[0-9]{2})$') {
                    $previous = $Matches[1]
                    $day = $Matches[2]
                }
            }
        }
        if ($auto -and $env:FUNFACT_MODE -eq 'daily' -and $day -eq $today) { return }
        if ($auto) { $day = $today }

        # The first valid entry is also the fallback for an obsolete ID.
        $first = $null
        $pick = $null
        $takeNext = $false
        foreach ($line in [IO.File]::ReadAllLines($deck)) {
            if ($line -cnotmatch '^[a-z0-9-]+\t[ -~]{1,14}\t[ -~]+\t[ -~]+\thttps://[!-~]+$') { continue }
            $entry = $line.Split([char]9)
            if ($null -eq $first) { $first = $entry }
            if ($takeNext -or !$previous) { $pick = $entry; break }
            $takeNext = $entry[0] -ceq $previous
        }
        if ($null -eq $pick) { $pick = $first }
        if ($null -eq $pick) { throw 'No usable entries.' }
        [IO.File]::WriteAllText($state, "$($pick[0]) $day`n")
    } catch {
        if (!$auto) { 'First Comment could not read facts.tsv or update its state. See README.md.' }
        return
    } finally {
        if ($null -ne $lock) {
            $lock.Dispose()
            try { [IO.File]::Delete("$state.lock") } catch {}
        }
    }

    $global:__FirstComment.Last = $pick
    $prefix = "# $($pick[1])"
    if (!$env:NO_COLOR -and $env:TERM -ne 'dumb' -and ![Console]::IsOutputRedirected -and
        $Host.UI.PSObject.Properties['SupportsVirtualTerminal'] -and $Host.UI.SupportsVirtualTerminal) {
        $prefix = "$([char]27)[2m$prefix$([char]27)[0m"
    }
    "$prefix  $($pick[2])"
}

# A profile also runs for scripts and one-shot commands, sometimes on a TTY.
# Editor terminals can explicitly request a prompt after their setup command.
& {
    if ($env:CI -or $env:FUNFACT_MODE -eq 'manual' -or $Host.Name -ne 'ConsoleHost' -or
        [Console]::IsInputRedirected -or [Console]::IsOutputRedirected) { return }
    $argv = [Environment]::GetCommandLineArgs()
    $keepOpen = $false
    for ($i = 1; $i -lt $argv.Length; $i++) {
        switch -Regex ($argv[$i]) {
            '^[-/](noexit|noe)$' { $keepOpen = $true }
            '^[-/](nologo|nol|noprofile|nop|sta|mta|login|l)$' {}
            '^[-/](executionpolicy|ep|workingdirectory|wd|windowstyle)$' { $i++ }
            '^[-/]noni' { return }
            default {
                if (!$keepOpen) { return }
                $i = $argv.Length
            }
        }
    }
    funfact --startup
}
