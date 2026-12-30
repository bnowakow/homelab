#!/usr/bin/env python3
"""Delete Nubile Emby movies with a low critic rating from Whisparr.

Drives the signed-in Emby and Whisparr tabs of an incognito Google Chrome window
through AppleScript, so no API key or password is read or stored. Without
--apply it only lists what would be deleted.
"""

import argparse
import json
import posixpath
import subprocess
import sys
import time

EMBY_URL = "https://nubile.proxmox3.tailscale.bnowakowski.pl/"
WHISPARR_URL = "https://whisparr.rancher.tailscale.bnowakowski.pl/"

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

EMBY_LIB = """
var server=JSON.parse(localStorage.getItem('servercredentials3')).Servers[0];
var user=server.Users[server.Users.length-1];
var x=new XMLHttpRequest();
x.open('GET',location.origin+'/emby/Users/'+user.UserId+'/Items?IncludeItemTypes=Movie&Recursive=true&Fields=Path,CriticRating',false);
x.setRequestHeader('X-Emby-Token',user.AccessToken);x.send();
if(x.status!==200)throw new Error('Emby HTTP '+x.status);
return JSON.parse(x.responseText).Items.map(function(m){
  return {name:m.Name,path:m.Path,rating:m.CriticRating===undefined?null:m.CriticRating}});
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


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--max-rating", type=float, default=60,
                        help="delete at or below this critic rating (default: 60)")
    parser.add_argument("--apply", action="store_true", help="delete; the default only lists")
    parser.add_argument("--emby-url", default=EMBY_URL)
    parser.add_argument("--whisparr-url", default=WHISPARR_URL)
    args = parser.parse_args()

    try:
        emby = run_js(args.emby_url, EMBY_LIB)
        whisparr = run_js(args.whisparr_url, LIBRARY)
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
        print("Preview only; nothing was deleted.")
        return

    for number, movie in enumerate(delete, 1):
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


if __name__ == "__main__":
    main()
