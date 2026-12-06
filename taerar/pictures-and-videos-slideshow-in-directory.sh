#!/bin/bash
set -e

# Accept a directory argument, or use the default photo collection.
directory="${1:-$HOME/Pictures/2019-2026-fotoksiazka-plus-4-and-more-stars}"

if [[ "$directory" != --install-mpv && ! -d "$directory" ]]; then
    printf 'Directory not found: %s\n' "$directory" >&2
    exit 1
fi

install_mpv_app() (
    set -e
    applications="$HOME/Applications"
    staging="$(mktemp -d "${TMPDIR:-/tmp}/mpv-install.XXXXXXXX")" || exit 1
    trap 'rm -rf -- "$staging"' EXIT

    python3 - "$staging/mpv.zip" <<'PYINSTALL' || exit 1
import hashlib
import json
import re
import sys
import urllib.request

try:
    print("mpv installer: querying GitHub for the macOS 27 arm64 build", file=sys.stderr)
    with urllib.request.urlopen(
        "https://api.github.com/repos/mpv-player/mpv/releases/tags/git-release",
        timeout=30,
    ) as response:
        release = json.load(response)

    assets = release["assets"]
    matches = [
        asset for asset in assets
        if re.fullmatch(r"mpv-.*-macos-27-arm\.zip", asset["name"])
    ]
    if len(matches) != 1:
        names = ", ".join(asset["name"] for asset in assets) or "(none)"
        raise ValueError(f"expected one macOS 27 arm64 ZIP, found {len(matches)}; release assets: {names}")
    asset = matches[0]
    expected = asset["digest"]
    if not expected or not expected.startswith("sha256:"):
        raise ValueError("the release does not provide a SHA-256 digest")

    print(f"mpv installer: downloading {asset['name']}", file=sys.stderr)
    digest = hashlib.sha256()
    with urllib.request.urlopen(asset["browser_download_url"], timeout=60) as response:
        with open(sys.argv[1], "wb") as archive:
            while chunk := response.read(1024 * 1024):
                digest.update(chunk)
                archive.write(chunk)
    if "sha256:" + digest.hexdigest() != expected:
        raise ValueError("the downloaded archive checksum does not match")
except (OSError, KeyError, ValueError) as error:
    sys.exit(f"Could not download mpv: {error}")
PYINSTALL

    printf 'mpv installer: checksum verified, unpacking release ZIP\n' >&2
    ditto -x -k "$staging/mpv.zip" "$staging" || exit 1
    if [[ -f "$staging/mpv.tar.gz" ]]; then
        printf 'mpv installer: unpacking mpv.tar.gz inside the ZIP\n' >&2
        tar -xzf "$staging/mpv.tar.gz" -C "$staging" || exit 1
    fi
    if [[ ! -x "$staging/mpv.app/Contents/MacOS/mpv" ]]; then
        printf 'mpv installer: archive did not contain an executable mpv.app\n' >&2
        ls -la "$staging" >&2
        exit 1
    fi
    printf 'mpv installer: testing the extracted executable\n' >&2
    "$staging/mpv.app/Contents/MacOS/mpv" --version || exit 1
    printf 'mpv installer: installing into %s\n' "$applications" >&2
    mkdir -p "$applications" || exit 1
    mv -n "$staging/mpv.app" "$applications/" || exit 1
    if [[ -d "$staging/mpv.app" ]]; then
        printf 'mpv installer: %s/mpv.app already exists\n' "$applications" >&2
        exit 1
    fi
    "$applications/mpv.app/Contents/MacOS/mpv" --version >/dev/null
)

mpv="$(command -v mpv || true)"
for candidate in "$HOME/Applications/mpv.app/Contents/MacOS/mpv" \
    /Applications/mpv.app/Contents/MacOS/mpv /opt/local/bin/mpv; do
    if [[ -z "$mpv" && -x "$candidate" ]]; then
        mpv="$candidate"
    fi
done

if [[ "$directory" == --install-mpv ]]; then
    if [[ -n "$mpv" ]]; then
        exec "$mpv" --version
    fi
    install_mpv_app
    exit
fi

if [[ -z "$mpv" && "$(uname -s)" == Darwin && "$(uname -m)" == arm64 &&
    "$(sw_vers -productVersion)" == 27.* && -t 0 && -t 2 ]] &&
    command -v python3 >/dev/null 2>&1; then
    prompt='Download the mpv development build for macOS 27 from GitHub and install it in ~/Applications?'
    install_mpv=false
    if command -v dialog >/dev/null 2>&1; then
        if dialog --clear --defaultno --yesno "$prompt" 8 60; then
            install_mpv=true
        fi
    else
        printf '%s [y/N] ' "$prompt" >&2
        if read -r answer && [[ "$answer" == [yY] || "$answer" == [yY][eE][sS] ]]; then
            install_mpv=true
        fi
    fi

    if [[ "$install_mpv" == true ]]; then
        if install_mpv_app; then
            mpv="$HOME/Applications/mpv.app/Contents/MacOS/mpv"
        else
            printf 'mpv installation failed. Trying VLC.\n' >&2
        fi
    fi
fi

if [[ -z "$mpv" ]]; then
    printf 'mpv is unavailable. Using VLC. Install mpv from https://mpv.io/installation/\n' >&2
    vlc="/Applications/VLC.app/Contents/MacOS/VLC"
    if [[ ! -x "$vlc" ]]; then
        vlc="$(command -v vlc)" || {
            printf 'This slideshow requires mpv or VLC.\n' >&2
            exit 1
        }
    fi

    directory="$(cd -- "$directory" && pwd -P)"
    playlist="$(mktemp -d "${TMPDIR:-/tmp}/slideshow.XXXXXXXX")/media.m3u8"
    trap 'rm -f -- "$playlist"; rmdir -- "${playlist%/*}"' EXIT
    set -o pipefail

    {
        printf '#EXTM3U\n'
        find "$directory" -type f \( \
            -iname '*.jpg' -o -iname '*.jpeg' -o -iname '*.png' -o \
            -iname '*.webp' -o -iname '*.gif' -o -iname '*.bmp' -o \
            -iname '*.tif' -o -iname '*.tiff' -o -iname '*.heic' -o \
            -iname '*.mp4' -o -iname '*.mov' -o -iname '*.m4v' -o \
            -iname '*.mkv' -o -iname '*.avi' -o -iname '*.webm' \
        \) -print0 | LC_ALL=C sort -z | perl -0ne '
            chomp;
            s{([^A-Za-z0-9._~/-])}{sprintf("%%%02X", ord($1))}ge;
            print "file://$_\n";
        '
    } > "$playlist"

    if ! grep -q '^file://' "$playlist"; then
        printf 'No supported pictures or videos found in %s\n' "$directory" >&2
        exit 1
    fi

    "$vlc" --fullscreen --loop --playlist-autostart --image-duration=5 \
        --video-title-show --video-title-timeout=5000 -- "$playlist"
    exit
fi

options=(
    --fs                        # Start in fullscreen mode.
    --loop-playlist=inf          # Repeat the entire playlist indefinitely.
    --image-display-duration=5  # Display each still picture for five seconds.
    --directory-mode=recursive  # Include media from subdirectories recursively.
    --osd-level=1                # Enable basic on-screen status messages.
    '--osd-msg1=${filename}'     # Show the current filename in the on-screen display.
)

exec "$mpv" "${options[@]}" "$directory"
