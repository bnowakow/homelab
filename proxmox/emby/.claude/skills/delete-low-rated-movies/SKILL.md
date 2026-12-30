---
name: delete-low-rated-movies
description: Permanently delete Nubile Emby movies with a low critic rating (60 or less by default) from Whisparr, with their folders and list exclusions. Use when asked to clean up, purge or delete low-rated movies.
---

# Delete low-rated movies

Run from `proxmox/emby` on the Mac where the user browses:

```sh
make delete-low-rated                          # preview only
make delete-low-rated APPLY=1                  # delete
make delete-low-rated MAX_CRITIC_RATING=40     # another threshold
```

## Before running

The script uses the signed-in tabs of an **incognito** Google Chrome window:

- https://nubile.proxmox3.tailscale.bnowakowski.pl/
- https://whisparr.rancher.tailscale.bnowakowski.pl/

Ask the user to open both and sign in with 1Password, and to enable
**View > Developer > Allow JavaScript from Apple Events**. Do not enable it or
enter credentials yourself. Remind the user to turn it off afterwards.

## Procedure

1. Run the preview. Show the user the number to delete and every skipped movie.
2. Whisparr has no recycle bin configured, so deletion is permanent. Run with
   `APPLY=1` only when the user asked to delete; a request to check or list is
   not enough.
3. If the run stops, find out what happened before running it again. Never
   work around a failed check by deleting by title.

## Matching and checks

A movie is deleted only if exactly one Whisparr movie has the identical video
file path, its folder is under a Whisparr root folder, and no other movie shares
that folder. Names are printed side by side but are not used for matching.

Each deletion sets "Delete Movie Folder" and "Add List Exclusion", then waits
until the movie and folder are gone and the exclusion is listed. Whisparr lists
scene and movie exclusions separately (`exclusions?type=scene|movie`).

Emby keeps deleted movies until its next library scan. A later run reports them
as skipped with "0 Whisparr movies have this file".
