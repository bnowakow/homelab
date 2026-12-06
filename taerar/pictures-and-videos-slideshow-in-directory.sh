#!/bin/bash
set -e

# Accept a directory argument, or use the default photo collection.
directory="${1:-$HOME/Pictures/2019-2026-fotoksiazka-plus-4-and-more-stars}"

if [[ ! -d "$directory" ]]; then
    printf 'Directory not found: %s\n' "$directory" >&2
    exit 1
fi

if ! command -v mpv >/dev/null 2>&1; then
    vlc="/Applications/VLC.app/Contents/MacOS/VLC"
    if [[ ! -x "$vlc" ]]; then
        vlc="$(command -v vlc)" || {
            printf 'This slideshow requires mpv or VLC.\n' >&2
            exit 1
        }
    fi

    exec "$vlc" --fullscreen --loop --recursive=expand --image-duration=5 \
        --video-title-show --video-title-timeout=5000 -- "$directory"
fi

options=(
    --fs                        # Start in fullscreen mode.
    --loop-playlist=inf          # Repeat the entire playlist indefinitely.
    --image-display-duration=5  # Display each still picture for five seconds.
    --directory-mode=recursive  # Include media from subdirectories recursively.
    --osd-level=1                # Enable basic on-screen status messages.
    '--osd-msg1=${filename}'     # Show the current filename in the on-screen display.
)

exec mpv "${options[@]}" "$directory"
