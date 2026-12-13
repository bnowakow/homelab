#!/bin/bash
set -eu
cd "$(dirname "$0")/.."
umask 077
mkdir -p run
label=pl.bnowakowski.gck
domain=gui/$(id -u)
case "$1" in
  start)
    python3 - "$PWD" "$label" "$(/usr/libexec/java_home -v 17)/bin/java" <<'PY'
import os, plistlib, sys
root, label, java = sys.argv[1:]
with open("run/gck.plist","wb") as file:
    plistlib.dump(dict(Label=label, WorkingDirectory=root,
        ProgramArguments=[java,"-Duser.timezone=UTC","-jar",root+"/build/libs/gck.jar"],
        EnvironmentVariables={"PATH":os.environ["PATH"]},
        StandardOutPath=root+"/run/gck.log", StandardErrorPath=root+"/run/gck.log",
        RunAtLoad=True, KeepAlive={"SuccessfulExit":False}, ThrottleInterval=60, Umask=63),file)
PY
    plutil -lint run/gck.plist
    launchctl bootout "$domain/$label" 2>/dev/null || true
    launchctl bootstrap "$domain" "$PWD/run/gck.plist"
    ;;
  stop) launchctl bootout "$domain/$label" ;;
  status) launchctl print "$domain/$label" ;;
esac
