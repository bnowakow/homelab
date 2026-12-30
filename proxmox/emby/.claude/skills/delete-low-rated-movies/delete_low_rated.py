#!/usr/bin/env python3
"""Delete low-rated Nubile movies from Whisparr, then finished Whisparr downloads.

Drives the signed-in Emby, Whisparr and Transmission tabs of an incognito Google
Chrome window through AppleScript, so no API key or password is read or stored.
Without --apply it only lists what would be deleted.
"""

import argparse
import json
import posixpath
import subprocess
import sys
import time

EMBY_URL = "https://nubile.proxmox3.tailscale.bnowakowski.pl/"
WHISPARR_URL = "https://whisparr.rancher.tailscale.bnowakowski.pl/"
TRANSMISSION_URL = "https://transmission.localdomain.bnowakowski.pl/"
DOWNLOAD_DIR = "/mnt/PlexPool/plex/whisparr"

APPLESCRIPT = """
on run argv
  tell application "Google Chrome"
    repeat with w in windows
      if mode of w is "incognito" then
        repeat with t in tabs of w
          if URL of t starts with (item 1 of argv) then return execute t javascript (item 2 of argv)
        end repeat
      end if
    end repeat
  end tell
  return "NOTAB"
end run
"""

EMBY_AUTH = """
var server=JSON.parse(localStorage.getItem('servercredentials3')).Servers[0];
var user=server.Users[server.Users.length-1];
"""

EMBY_LIB = EMBY_AUTH + """
var x=new XMLHttpRequest();
x.open('GET',location.origin+'/emby/Users/'+user.UserId+'/Items?IncludeItemTypes=Movie&Recursive=true&Fields=Path,CriticRating',false);
x.setRequestHeader('X-Emby-Token',user.AccessToken);x.send();
if(x.status!==200)throw new Error('Emby HTTP '+x.status);
return JSON.parse(x.responseText).Items.map(function(m){
  return {name:m.Name,path:m.Path,rating:m.CriticRating===undefined?null:m.CriticRating}});
"""

EMBY_SCAN = EMBY_AUTH + """
var x=new XMLHttpRequest();
x.open('POST',location.origin+'/emby/Library/Refresh',false);
x.setRequestHeader('X-Emby-Token',user.AccessToken);x.send();
if(x.status<200||x.status>299)throw new Error('Emby HTTP '+x.status);
return true;
"""

WHISPARR_LIB = """
var base=(window.Whisparr&&window.Whisparr.urlBase)||'';
function raw(method,url,key){var x=new XMLHttpRequest();x.open(method,url,false);
  if(key)x.setRequestHeader('X-Api-Key',key);x.send();return x}
var key=window.Whisparr&&window.Whisparr.apiKey;
if(!key){var i=raw('GET',base+'/initialize.json');if(i.status!==200)throw new Error('sign in to Whisparr first');
  key=JSON.parse(i.responseText).apiKey}
function call(method,path){var x=raw(method,base+'/api/v3/'+path,key);
  if(x.status<200||x.status>299)throw new Error('Whisparr HTTP '+x.status+' '+method+' '+path.split('?')[0]);
  return x.responseText?JSON.parse(x.responseText):null}
"""

LIBRARY = WHISPARR_LIB + """
return {roots:call('GET','rootfolder').map(function(r){return r.path}),
  movies:call('GET','movie').map(function(m){return {id:m.id,title:m.title,foreignId:m.foreignId,type:m.itemType,
    folder:m.path,file:m.movieFile?m.movieFile.path:null}})};
"""

DELETE = WHISPARR_LIB + """
var now=call('GET','movie/'+T.id);
if(!now.movieFile||now.movieFile.path!==T.file||now.path!==T.folder)throw new Error('changed since the preview');
call('DELETE','movie/'+T.id+'?deleteFiles=true&addImportExclusion=true');
return true;
"""

VERIFY = WHISPARR_LIB + """
var parent=T.folder.slice(0,T.folder.lastIndexOf('/')+1);
var listing=call('GET','filesystem?includeFiles=true&path='+encodeURIComponent(parent));
return {gone:raw('GET',base+'/api/v3/movie/'+T.id,key).status===404,
  excluded:call('GET','exclusions?type='+T.type).some(function(e){return e.foreignId===T.foreignId}),
  folderGone:!listing.directories.some(function(d){return d.path.replace(/\\/$/,'')===T.folder})};
"""

QUEUE = WHISPARR_LIB + """
var records=[],page=1,part;
do{part=call('GET','queue?pageSize=500&includeUnknownMovieItems=true&page='+page++);
  records=records.concat(part.records)}while(part.records.length&&records.length<part.totalRecords);
return records.map(function(r){return (r.downloadId||'').toLowerCase()});
"""

TRANSMISSION_LIB = """
var session='';
function rpc(method,args){var x=new XMLHttpRequest();
  x.open('POST',location.origin+'/transmission/rpc',false);
  x.setRequestHeader('X-Transmission-Session-Id',session);
  x.send(JSON.stringify({method:method,arguments:args}));
  if(x.status===409){session=x.getResponseHeader('X-Transmission-Session-Id');return rpc(method,args)}
  if(x.status!==200)throw new Error('Transmission HTTP '+x.status);
  var reply=JSON.parse(x.responseText);
  if(reply.result!=='success')throw new Error('Transmission: '+reply.result);
  return reply.arguments}
"""

TORRENTS = TRANSMISSION_LIB + """
return rpc('torrent-get',{fields:['hashString','name','downloadDir','percentDone',
  'leftUntilDone','sizeWhenDone']}).torrents;
"""

# Transmission treats a missing id list as "all torrents", so refuse an empty one.
REMOVE = TRANSMISSION_LIB + """
if(!H.length)throw new Error('no torrents given');
rpc('torrent-remove',{ids:H,'delete-local-data':true});
return true;
"""


def run_js(tab_url, body):
    js = ("(function(){try{return JSON.stringify({ok:(function(){%s})()})}"
          "catch(e){return JSON.stringify({error:e.message})}})()" % body)
    result = subprocess.run(["osascript", "-", tab_url, js], input=APPLESCRIPT,
                            capture_output=True, text=True)
    out = result.stdout.strip()
    if result.returncode:
        sys.exit("Chrome: %s\nEnable View > Developer > Allow JavaScript from Apple Events."
                 % result.stderr.strip())
    if out == "NOTAB":
        sys.exit("Open %s in an incognito Chrome window and sign in." % tab_url)
    try:
        data = json.loads(out)
    except ValueError:
        sys.exit("No result from the tab %s; reload it and try again." % tab_url)
    if "error" in data:
        raise RuntimeError(data["error"])
    return data["ok"]


def plan(emby, whisparr, max_rating):
    """Return (deletable, skipped). A match needs the identical video file path."""
    by_file = {}
    for movie in whisparr["movies"]:
        if movie["file"]:
            by_file.setdefault(movie["file"], []).append(movie)
    roots = {root.rstrip("/") for root in whisparr["roots"]}
    delete, skipped = [], []
    for item in emby:
        if item["rating"] is None or item["rating"] > max_rating:
            continue
        matches = by_file.get(item["path"], [])
        if len(matches) != 1:
            skipped.append((item, "%d Whisparr movies have this file" % len(matches)))
            continue
        movie = matches[0]
        folder = movie["folder"].rstrip("/")
        inside = folder + "/"
        if (folder in roots or not any(folder.startswith(r + "/") for r in roots)
                or posixpath.dirname(movie["file"]) != folder):
            skipped.append((item, "unexpected movie folder: " + folder))
        elif any(o["id"] != movie["id"] and (o["folder"].rstrip("/") + "/").startswith(inside)
                 for o in whisparr["movies"]):
            skipped.append((item, "folder is shared with another Whisparr movie"))
        elif any(o["path"] != item["path"] and o["path"].startswith(inside) for o in emby):
            skipped.append((item, "folder holds another Emby movie"))
        else:
            delete.append(dict(movie, folder=folder, name=item["name"], rating=item["rating"]))
    return delete, skipped


def verify(tab_url, target, attempts=30):
    """Whisparr can finish the exclusion and folder removal after it answers."""
    for _ in range(attempts):
        check = run_js(tab_url, "var T=%s;" % json.dumps(target) + VERIFY)
        if all(check.values()):
            break
        time.sleep(1)
    return check


def scan_library(emby_url):
    """Start a library scan so Emby drops the deleted movies."""
    try:
        run_js(emby_url, EMBY_SCAN)
    except RuntimeError as error:
        print("Emby library scan not started (%s); start it in Emby." % error)
    else:
        print("Started the Emby library scan.")


def plan_torrents(torrents, queued, download_dir):
    """Return (removable, kept) for finished torrents saved under download_dir."""
    def data(torrent):
        return torrent["downloadDir"].rstrip("/"), torrent["name"]

    root = download_dir.rstrip("/")
    finished = [t for t in torrents
                if (data(t)[0] + "/").startswith(root + "/")
                and t["percentDone"] == 1 and t["leftUntilDone"] == 0 and t["sizeWhenDone"] > 0]
    waiting = [t for t in finished if t["hashString"].lower() in queued]
    remove = [t for t in finished if t not in waiting]
    kept = [(t, "Whisparr has not imported it yet") for t in waiting]
    # Trashing data would also break any torrent that stays and shares it.
    while True:
        staying = {data(t) for t in torrents if t not in remove}
        shared = [t for t in remove if data(t) in staying]
        if not shared:
            return remove, kept
        remove = [t for t in remove if t not in shared]
        kept += [(t, "shares its files with a torrent that stays") for t in shared]


def read_torrents(args):
    torrents = run_js(args.transmission_url, TORRENTS)
    queued = set(run_js(args.whisparr_url, QUEUE))
    return plan_torrents(torrents, queued, args.download_dir)


def show_torrents(remove, kept):
    size = sum(t["sizeWhenDone"] for t in remove) / 1e9
    print("Finished downloads to trash: %d (%.1f GB)" % (len(remove), size))
    for torrent in remove:
        print("  " + torrent["name"])
    print("Finished downloads kept: %d" % len(kept))
    for torrent, reason in kept:
        print("  %s: %s" % (torrent["name"], reason))


def remove_torrents(args):
    """Trash data and remove from list, using a fresh reading."""
    try:
        remove, kept = read_torrents(args)
        show_torrents(remove, kept)
        if not remove:
            return
        hashes = [t["hashString"] for t in remove]
        run_js(args.transmission_url, "var H=%s;" % json.dumps(hashes) + REMOVE)
        left = {t["hashString"] for t in run_js(args.transmission_url, TORRENTS)}
    except RuntimeError as error:
        sys.exit("Downloads: %s" % error)
    if left.intersection(hashes):
        sys.exit("Downloads still listed: %d" % len(left.intersection(hashes)))
    print("Trashed and removed %d downloads." % len(hashes))


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--max-rating", type=float, default=60,
                        help="delete at or below this critic rating (default: 60)")
    parser.add_argument("--apply", action="store_true", help="delete; the default only lists")
    parser.add_argument("--emby-url", default=EMBY_URL)
    parser.add_argument("--whisparr-url", default=WHISPARR_URL)
    parser.add_argument("--transmission-url", default=TRANSMISSION_URL)
    parser.add_argument("--download-dir", default=DOWNLOAD_DIR,
                        help="trash finished downloads saved here (default: %(default)s)")
    args = parser.parse_args()

    try:
        emby = run_js(args.emby_url, EMBY_LIB)
        whisparr = run_js(args.whisparr_url, LIBRARY)
        # Read before deleting anything, so a missing sign-in shows up first.
        downloads = read_torrents(args)
    except RuntimeError as error:
        sys.exit(str(error))
    delete, skipped = plan(emby, whisparr, args.max_rating)

    print("To delete: %d" % len(delete))
    for movie in delete:
        print("  [%g] %s  ->  %s" % (movie["rating"], movie["name"], movie["title"]))
    print("Skipped: %d" % len(skipped))
    for item, reason in skipped:
        print("  [%g] %s: %s" % (item["rating"], item["name"], reason))
    if not args.apply:
        show_torrents(*downloads)
        print("Preview only; nothing was deleted.")
        return

    attempted = False
    try:
        for number, movie in enumerate(delete, 1):
            attempted = True
            target = {k: movie[k] for k in ("id", "file", "folder", "foreignId", "type")}
            try:
                run_js(args.whisparr_url, "var T=%s;" % json.dumps(target) + DELETE)
                check = verify(args.whisparr_url, target)
            except RuntimeError as error:
                sys.exit("Stopped at %d/%d (%s): %s" % (number, len(delete), movie["title"], error))
            if not all(check.values()):
                sys.exit("Stopped at %d/%d (%s): verification failed %s"
                         % (number, len(delete), movie["title"], check))
            print("Deleted %d/%d: %s" % (number, len(delete), movie["title"]), flush=True)
    finally:
        # Also after a stopped run: earlier movies are already deleted.
        if attempted:
            scan_library(args.emby_url)
    remove_torrents(args)


if __name__ == "__main__":
    main()
