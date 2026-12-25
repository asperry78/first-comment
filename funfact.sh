# Source from .bashrc or .zshrc. Keep the user's prompt and shell options intact.
# Ask the shell directly. Searching every directory on PATH can be slow on WSL.
if alias funfact >/dev/null 2>&1 || typeset -f funfact >/dev/null 2>&1; then return 0; fi
if [[ -n ${ZSH_VERSION-} ]]; then
    # Zsh expands %x to this file even when a profile sources it indirectly.
    # shellcheck disable=SC2296
    __first_comment_file=${(%):-%x}
else
    __first_comment_file=${BASH_SOURCE[0]}
fi
[[ $__first_comment_file == /* ]] || __first_comment_file=$PWD/$__first_comment_file
__first_comment_file=${__first_comment_file%/*}/facts.tsv

# Called with the state lock held. Return the chosen record in the caller's row.
__first_comment_next() {
    local LC_ALL=C
    local previous='' day=- line first='' take_next='' saved='' data
    local schema=$'^[a-z0-9-]+\t[ -~]{1,14}\t[ -~]+\t[ -~]+\thttps://[!-~]+$'
    [[ $state == /* && ! -L $state && -r $__first_comment_file ]] || return 1
    [[ ! -e $state || -f $state ]] || return 1
    if [[ -f $state ]]; then
        saved=$(< "$state") || return 1
        if [[ $saved =~ ^[a-z0-9-]+\ (-|[0-9]{4}-[0-9]{2}-[0-9]{2})$ ]]; then
            previous=${saved%% *}
            day=${saved#* }
        fi
    fi
    if [[ $1 == --startup ]]; then
        if [[ -n ${BASH_VERSION-} ]] && (( BASH_VERSINFO[0] >= 5 )); then
            printf -v today '%(%Y-%m-%d)T' -1
        else
            today=$(command -p date +%Y-%m-%d) || return 1
        fi
        [[ ${FUNFACT_MODE-} == daily && $day == "$today" ]] && return 0
        day=$today
    fi

    # A missing or retired ID starts at the first valid row. The last wraps.
    # Read in bulk, then split on newlines only. Never expand globs from data.
    local deck=$__first_comment_file
    if [[ -s $store/facts.tsv && ! -L $store/facts.tsv && ! $deck -nt $store/facts.tsv ]]; then
        deck=$store/facts.tsv
    fi
    data=$(< "$deck") || return 1
    local IFS=$'\n' restore_glob=''
    if [[ -n ${ZSH_VERSION-} ]]; then setopt localoptions shwordsplit; fi
    if [[ $- != *f* ]]; then set -f; restore_glob=1; fi
    # shellcheck disable=SC2086
    set -- $data
    if [[ $restore_glob ]]; then set +f; fi
    for line in "$@"; do
        line=${line%$'\r'}
        [[ $line =~ $schema ]] || continue
        [[ -n $first ]] || first=$line
        if [[ -n $take_next || -z $previous ]]; then first=$line; break; fi
        if [[ ${line%%$'\t'*} == "$previous" ]]; then take_next=1; fi
    done
    [[ -n $first ]] || return 1
    printf '%s %s\n' "${first%%$'\t'*}" "$day" >| "$state" || return 1
    row=$first
}

__first_comment_update() {
    local python=python3
    case ${OSTYPE-} in msys*|cygwin*) python=python ;; esac
    FUNFACT_HOME="${FUNFACT_HOME:-$HOME}" command "$python" -I -B \
        "${__first_comment_file%/*}/update.py" "$@"
}

__first_comment_news() {
    local count due
    if [[ -f $store/notice ]] && IFS= read -r count < "$store/notice"; then
        if [[ $count == 0 ]]; then
            printf '%s\n' '  Corrections available. Run funfact update.'
        elif [[ $count == 1 ]]; then
            printf '%s\n' '  1 new discovery available. Run funfact update.'
        elif [[ $count =~ ^[0-9]{1,6}$ ]]; then
            printf '  %s new discoveries available. Run funfact update.\n' "$count"
        fi
        command -p unlink "$store/notice" 2>/dev/null || :
    fi
    if [[ -f $store/due ]] && IFS= read -r due < "$store/due" &&
        [[ $due =~ ^[0-9]{4}-[0-9]{2}-[0-9]{2}$ && ! $due > $today ]]; then
        # No waiting on a server, job announcements or inherited terminal handles.
        ( __first_comment_update scheduled & ) </dev/null >/dev/null 2>&1
    fi
}

funfact() {
    if [[ -n ${ZSH_VERSION-} ]]; then emulate -L zsh; fi
    local row='' _id topic message detail url state="${FUNFACT_HOME:-$HOME}/.first-comment-state"
    local today='' store="${FUNFACT_HOME:-$HOME}/.first-comment-data"
    case ${1-} in
        update|check|updates|reset) __first_comment_update "$@"; return ;;
    esac
    if [[ $# == 1 && $1 == why ]]; then
        if [[ -n ${__first_comment_why-} ]]; then
            printf '%s\n' "$__first_comment_why"
        else
            printf '%s\n' 'Run funfact first to see a comment.'
        fi
        return 0
    fi
    if (( $# )) && [[ $# != 1 || $1 != --startup ]]; then
        printf '%s\n' 'funfact       Show another comment.' 'funfact why   Explain this one and print its source.' \
            'funfact check [source]     Check for new entries.' \
            'funfact update [source]    Install a collection.' \
            'funfact updates [manual|notify|auto [source]]' \
            'funfact reset              Use the bundled collection and disable checks.'
        return 0
    fi
    # Exclusive create without forking a subshell or changing the user's options.
    local lock=$state.lock restore='' failed=''
    if [[ $state != /* || -e $lock || -L $lock ]]; then
        failed=1
    else
        if [[ ! -o noclobber ]]; then set -C; restore=1; fi
        { true > "$lock"; } 2>/dev/null || failed=1
        if [[ $restore ]]; then set +C; fi
        if [[ -z $failed ]]; then
            __first_comment_next "${1-}" 2>/dev/null || failed=1
            command -p unlink "$lock" 2>/dev/null || failed=1
        fi
    fi
    if [[ $failed ]]; then
        [[ ${1-} == --startup ]] && return 0
        printf '%s\n' 'First Comment could not read facts.tsv or update its state. See README.md.' >&2
        return 1
    fi
    [[ -n $row ]] || return 0
    IFS=$'\t' read -r _id topic message detail url <<< "$row"
    __first_comment_why=$detail$'\n'$url
    if [[ -t 1 && -z ${NO_COLOR-} && ${TERM-} != dumb ]]; then
        printf '\033[2m# %s\033[0m  %s\n' "$topic" "$message"
    else
        printf '# %s  %s\n' "$topic" "$message"
    fi
    if [[ -n $today && -d $store ]]; then __first_comment_news; fi
}

if [[ $- == *i* && -t 0 && -t 1 && -z ${CI-} && ${FUNFACT_MODE-} != manual &&
      -z ${BASH_EXECUTION_STRING-} && -z ${ZSH_EXECUTION_STRING-} ]]; then
    funfact --startup
fi
