"""Create or configure the GCK Multibranch Pipeline through the Jenkins API."""
import argparse
import base64
import os
from pathlib import Path
import sys
import urllib.error
import urllib.request
import uuid
import xml.etree.ElementTree as ET

SERVER = "https://jenkins.rancher.tailscale.bnowakowski.pl"
REPO = "https://github.com/bnowakow/homelab.git"
SCRIPT = "taerar/gck/Jenkinsfile"


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def configuration(template, existing):
    job = ET.fromstring(template)
    source = job.find("./sources/data/jenkins.branch.BranchSource/source")
    factory = job.find("./factory/scriptPath")
    trigger = job.find("./triggers/com.cloudbees.hudson.plugins.folder.computed.PeriodicFolderTrigger")
    if source is None or source.find("remote") is None or factory is None or trigger is None:
        raise ValueError("Szablon cozadzban.pl nie ma oczekiwanej konfiguracji Git i skanowania")
    source.find("remote").text = REPO
    credential = source.find("credentialsId")
    if credential is not None:
        credential.text = os.environ.get("GCK_GIT_CREDENTIALS_ID", "")
    if existing is not None:
        previous = ET.fromstring(existing)
        if previous.tag != job.tag:
            raise ValueError("Istniejące zadanie gck ma inny typ")
        if previous.findtext("./sources/data/jenkins.branch.BranchSource/source/remote") not in (None, REPO):
            raise ValueError("Istniejące zadanie gck wskazuje inne repozytorium")
        source_id = previous.findtext("./sources/data/jenkins.branch.BranchSource/source/id")
    else:
        source_id = None
    source.find("id").text = source_id or str(uuid.uuid4())
    factory.text = SCRIPT
    job.find("description").text = "GCK · build i testy taerar/gck w bnowakow/homelab"
    return ET.tostring(job, encoding="utf-8", xml_declaration=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true", help="Zapisz konfigurację i zleć skan")
    args = parser.parse_args()
    token = os.environ.get("JENKINS_API_TOKEN")
    if not token:
        path = os.environ.get("JENKINS_API_TOKEN_FILE")
        if not path:
            raise ValueError("Ustaw JENKINS_API_TOKEN_FILE ze ścieżką do pliku tokena")
        token = Path(path).read_text().strip()
    if not token:
        raise ValueError("Token API Jenkinsa jest pusty")
    user = os.environ.get("JENKINS_API_USER", "sup")
    auth = base64.b64encode(f"{user}:{token}".encode()).decode()
    client = urllib.request.build_opener(NoRedirect())

    def request(path, data=None):
        headers = {"Authorization": f"Basic {auth}"}
        if data is not None:
            headers["Content-Type"] = "application/xml"
        with client.open(urllib.request.Request(SERVER + path, data, headers), timeout=15) as response:
            return response.read()

    template = request("/job/cozadzban.pl/config.xml")
    target = "/job/gck/config.xml"
    try:
        existing = request(target)
    except urllib.error.HTTPError as error:
        if error.code != 404:
            raise
        existing = None
    xml = configuration(template, existing)
    if not args.apply:
        print(f"Zadanie gck · {REPO} · {SCRIPT}. Dodaj --apply, aby zapisać konfigurację.")
        return
    request(target if existing is not None else "/createItem?name=gck", xml)
    saved = ET.fromstring(request(target))
    if (saved.findtext("./factory/scriptPath") != SCRIPT
            or saved.findtext("./sources/data/jenkins.branch.BranchSource/source/remote") != REPO):
        raise ValueError("Jenkins nie zapisał oczekiwanej konfiguracji")
    print(f"Zapisano i zweryfikowano {SERVER}/job/gck/")
    try:
        request("/job/gck/build", b"")
    except urllib.error.HTTPError as error:
        if error.code not in (302, 303):
            raise
    print("Zlecono skan gałęzi.")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, ET.ParseError) as error:
        sys.exit(f"Jenkins: {error}")
