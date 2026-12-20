#!/usr/bin/env bash
set -euo pipefail

usage() {
    printf 'Usage: sudo %s [-n count] [pool]\n' "$0" >&2
}

group_size=1
while getopts ':n:' option; do
    case $option in
        n)
            if [[ ! $OPTARG =~ ^[1-9][0-9]*$ ]] || (( ${#OPTARG} > 18 )); then
                printf 'The -n count must be a positive integer.\n' >&2
                usage
                exit 1
            fi
            group_size=$OPTARG
            ;;
        *)
            usage
            exit 1
            ;;
    esac
done
shift "$(( OPTIND - 1 ))"

if (( $# > 1 )); then
    usage
    exit 1
fi

pool=${1:-MargokPool}

if (( EUID != 0 )); then
    printf 'Run this script with sudo: sudo %s\n' "$0" >&2
    exit 1
fi

if ! command -v zfs >/dev/null 2>&1; then
    printf 'zfs is required.\n' >&2
    exit 1
fi

if ! snapshots=$(zfs list -Hpr -t snapshot -o name,creation,used -s creation "$pool"); then
    printf 'Could not list snapshots for %s.\n' "$pool" >&2
    exit 1
fi

if [[ -z $snapshots ]]; then
    printf 'No snapshots found in %s.\n' "$pool"
    exit 0
fi

if [[ ! -t 0 || ! -t 1 ]]; then
    printf 'An interactive terminal is required to confirm deletion. Nothing was deleted.\n' >&2
    exit 1
fi

if command -v dialog >/dev/null 2>&1; then
    prompt_tool=dialog
    prompt_options=(--defaultno)
    review_options=()
elif command -v whiptail >/dev/null 2>&1; then
    prompt_tool=whiptail
    prompt_options=(--defaultno --scrolltext)
    review_options=(--scrolltext)
else
    printf 'dialog or whiptail is required for confirmation. Nothing was deleted.\n' >&2
    exit 1
fi

now=$(date +%s)
skipped_zero=0
skipped_by_user=0
group_names=()
group_created=()
group_used=()

offer_group() {
    local index age_seconds age_days age_hours created_local used_human
    local total_bytes=0 details='' message prompt_status details_file
    local terminal_size terminal_rows terminal_cols review_height review_width

    for index in "${!group_names[@]}"; do
        age_seconds=$(( now - group_created[index] ))
        if (( age_seconds < 0 )); then
            printf 'Snapshot creation time is in the future.\n' >&2
            exit 1
        fi
        age_days=$(( age_seconds / 86400 ))
        age_hours=$(( age_seconds % 86400 / 3600 ))
        created_local=$(date -d "@${group_created[index]}" '+%Y-%m-%d %H:%M:%S %Z')
        used_human=$(numfmt --to=iec-i --suffix=B "${group_used[index]}")
        total_bytes=$(( total_bytes + group_used[index] ))
        details+="$(printf '%s. %s\n   %s (%s days, %s hours ago); %s\n' \
            "$(( index + 1 ))" "${group_names[index]}" "$created_local" "$age_days" "$age_hours" "$used_human")"$'\n'
    done

    used_human=$(numfmt --to=iec-i --suffix=B "$total_bytes")
    printf -v message 'Delete these %s snapshots?\n\nEstimated space freed: %s (%s bytes)\nThis sums current per-snapshot unique space; actual group savings may be higher.\nZero-saving snapshots skipped: %s\n\nNo shows the next group.' \
        "${#group_names[@]}" "$used_human" "$total_bytes" "$skipped_zero"
    printf '\n%s\n' "$message"

    terminal_size=$(stty size </dev/tty)
    read -r terminal_rows terminal_cols <<< "$terminal_size"
    if [[ ! $terminal_rows =~ ^[0-9]+$ || ! $terminal_cols =~ ^[0-9]+$ ]] ||
       (( terminal_rows < 12 || terminal_cols < 40 )); then
        printf 'The terminal is too small for snapshot review. Nothing was deleted.\n' >&2
        exit 1
    fi
    review_height=$(( terminal_rows - 2 ))
    review_width=$(( terminal_cols - 2 ))

    details_file=$(mktemp)
    printf 'Use Up/Down or Page Up/Page Down to scroll. Press Tab, then Enter to continue.\n\n%s\n%s\n' \
        "$details" "$message" > "$details_file"
    if ! "$prompt_tool" "${review_options[@]}" \
        --backtitle 'Up/Down or Page Up/Page Down: scroll | Tab, Enter: continue' \
        --title "Review $pool snapshots" --textbox "$details_file" \
        "$review_height" "$review_width" </dev/tty; then
        rm -f -- "$details_file"
        printf 'Review was interrupted. Nothing was deleted.\n' >&2
        exit 1
    fi
    rm -f -- "$details_file"

    if "$prompt_tool" "${prompt_options[@]}" --title "Delete $pool snapshots" --yesno "$message" \
        "$review_height" "$review_width" </dev/tty; then
        :
    else
        prompt_status=$?
        if (( prompt_status == 1 )); then
            (( skipped_by_user += ${#group_names[@]} ))
            return 1
        fi
        printf 'Confirmation was interrupted. Nothing was deleted.\n' >&2
        exit 1
    fi

    # Check every snapshot before deleting any in the group.
    for index in "${!group_names[@]}"; do
        if [[ $(zfs get -Hp -o value creation "${group_names[index]}") != "${group_created[index]}" || \
              $(zfs get -Hp -o value used "${group_names[index]}") != "${group_used[index]}" ]]; then
            printf 'A snapshot or its estimated savings changed before deletion. Nothing was deleted.\n' >&2
            exit 1
        fi
    done

    for index in "${!group_names[@]}"; do
        zfs destroy "${group_names[index]}"
        printf 'Deleted %s.\n' "${group_names[index]}"
    done
    return 0
}

while IFS= read -r row; do
    IFS=$'\t' read -r snapshot created_at used_bytes <<< "$row"
    if [[ -z $snapshot || ! $created_at =~ ^[0-9]+$ || ! $used_bytes =~ ^[0-9]+$ ]]; then
        printf 'Could not parse a snapshot from %s.\n' "$pool" >&2
        exit 1
    fi
    if (( used_bytes == 0 )); then
        (( skipped_zero += 1 ))
        continue
    fi

    group_names+=("$snapshot")
    group_created+=("$created_at")
    group_used+=("$used_bytes")
    if (( ${#group_names[@]} == group_size )); then
        if offer_group; then
            exit 0
        fi
        group_names=()
        group_created=()
        group_used=()
    fi
done <<< "$snapshots"

if (( ${#group_names[@]} > 0 )); then
    if offer_group; then
        exit 0
    fi
fi

printf 'No more snapshots with nonzero estimated savings in %s. Skipped %s zero-saving and %s declined snapshots. Nothing was deleted.\n' \
    "$pool" "$skipped_zero" "$skipped_by_user"
