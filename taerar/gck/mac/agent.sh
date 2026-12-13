#!/bin/bash
set -eu
cd "$(dirname "$0")/.."
umask 077
mkdir -p run
label=pl.bnowakowski.gck
domain=gui/$(id -u)
service="$domain/$label"

stop_agent() {
    if launchctl print "$service" >/dev/null 2>&1; then
        launchctl bootout --wait "$service"
    fi
}

wait_for_panel() {
    for ((attempt=0; attempt<45; attempt++)); do
        if launchctl print "$service" 2>/dev/null | grep -q 'state = running' &&
           curl --noproxy '*' --silent --fail --max-time 2 --output /dev/null http://127.0.0.1:8876/queue; then
            echo "GCK działa pod http://127.0.0.1:8876/"
            return 0
        fi
        sleep 1
    done
    echo "Panel GCK nie odpowiada. Sprawdź make status i make logs." >&2
    return 1
}

case "$1" in
  start)
    java_home=$(/usr/libexec/java_home -v 17)
    test -x "$java_home/bin/java"
    # Build and stage the replacement while the running JVM still owns its old JAR.
    stage=$(mktemp -d "$PWD/run/stage.XXXXXXXX")
    trap 'rm -f "$stage/gck.plist" "$stage/gck.jar"; rmdir "$stage"' EXIT
    cp build/libs/gck.jar "$stage/gck.jar"
    python3 - "$PWD" "$label" "$java_home/bin/java" "$stage/gck.plist" <<'PY'
import os, plistlib, sys
root, label, java, destination = sys.argv[1:]
with open(destination,"wb") as file:
    plistlib.dump(dict(Label=label, WorkingDirectory=root,
        ProgramArguments=[java,"-Duser.timezone=UTC","-jar",root+"/run/gck.jar"],
        EnvironmentVariables={"PATH":os.environ["PATH"]},
        StandardOutPath=root+"/run/gck.log", StandardErrorPath=root+"/run/gck.log",
        RunAtLoad=True, KeepAlive={"SuccessfulExit":False}, ThrottleInterval=60, Umask=63),file)
PY
    plutil -lint "$stage/gck.plist"
    stop_agent
    mv -f "$stage/gck.jar" run/gck.jar
    mv -f "$stage/gck.plist" run/gck.plist
    touch run/gck.log
    chmod 600 run/gck.log
    launchctl bootstrap "$domain" "$PWD/run/gck.plist"
    wait_for_panel
    ;;
  stop) stop_agent ;;
  status) launchctl print "$service" ;;
  *) echo "Użycie: $0 start|stop|status" >&2; exit 2 ;;
esac
