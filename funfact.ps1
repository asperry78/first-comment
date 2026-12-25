# Dot-source this file in your PowerShell profile. See README.md for setup.
if ($ExecutionContext.SessionState.LanguageMode -ne 'FullLanguage') { return }
if ($ExecutionContext.SessionState.InvokeProvider.Item.Exists('Function:funfact') -or
    $ExecutionContext.SessionState.InvokeProvider.Item.Exists('Alias:funfact')) { return }

# Only the rotation is shared. Keep the explanation tied to this terminal.
$global:__FirstComment = @{ Last = $null }

function funfact {
    $auto = $args.Count -eq 1 -and $args[0] -eq '--startup'
    $last = $global:__FirstComment.Last
    $python = if ($env:OS -eq 'Windows_NT') { 'python.exe' } else { 'python3' }
    if ($args.Count -and $args[0] -cin 'check', 'update', 'updates', 'reset') {
        & $python -I -B "$PSScriptRoot/update.py" @args
        return
    }
    if ($args.Count -eq 1 -and $args[0] -eq 'why') {
        if ($null -eq $last) { return 'Run funfact first to see a comment.' }
        return $last[3], $last[4]
    }
    if ($args.Count -and !$auto) {
        return 'funfact       Show another comment.', 'funfact why   Explain this one and print its source.',
            'funfact check [source]     Check for new entries.',
            'funfact update [source]    Install a collection.',
            'funfact updates [manual|notify|auto [source]]',
            'funfact reset              Use the bundled collection and disable checks.'
    }

    $folder = if ($env:FUNFACT_HOME) { $env:FUNFACT_HOME } else { $HOME }
    $lock = $null
    try {
        if (![IO.Path]::IsPathRooted($folder)) { throw 'FUNFACT_HOME must be an absolute path.' }
        $state = [IO.Path]::Combine($folder, '.first-comment-state')
        $deck = [IO.Path]::Combine($PSScriptRoot, 'facts.tsv')
        $store = [IO.Path]::Combine($folder, '.first-comment-data')
        $cache = "$store/facts.tsv"
        if ([IO.File]::Exists($cache)) {
            $file = [IO.FileInfo]$cache
            if ($file.Length -gt 0 -and !($file.Attributes -band [IO.FileAttributes]::ReparsePoint) -and
                $file.LastWriteTimeUtc -ge [IO.File]::GetLastWriteTimeUtc($deck)) { $deck = $cache }
        }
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
    if ($auto -and [IO.Directory]::Exists($store)) {
        # Only read local markers here. The optional weekly job has no console.
        try {
            if ([IO.File]::Exists("$store/notice")) {
                $count = [IO.File]::ReadAllText("$store/notice").Trim()
                if ($count -eq '0') { '  Corrections available. Run funfact update.' }
                elseif ($count -eq '1') { '  1 new discovery available. Run funfact update.' }
                elseif ($count -match '^[0-9]{1,6}$') { "  $count new discoveries available. Run funfact update." }
                [IO.File]::Delete("$store/notice")
            }
            if ([IO.File]::Exists("$store/due")) {
                $due = [IO.File]::ReadAllText("$store/due").Trim()
                if ($due -match '^[0-9]{4}-[0-9]{2}-[0-9]{2}$' -and $due -le $today) {
                    $job = [Diagnostics.ProcessStartInfo]::new()
                    $job.FileName = (Get-Command $python -CommandType Application -ErrorAction Stop)[0].Source
                    $job.Arguments = '-I -B "' + $PSScriptRoot + '/update.py" scheduled'
                    $job.UseShellExecute = $false
                    $job.CreateNoWindow = $true
                    [Diagnostics.Process]::Start($job).Dispose()
                }
            }
        } catch { return }
    }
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
