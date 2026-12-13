"""Package the private Polish resale report as one BookStack Portable ZIP page."""

import json
from pathlib import Path
import tempfile
from zipfile import ZIP_DEFLATED, ZipFile

base = Path("nas/invoices/sprzedaz-serwerow")
output = base.with_name("sprzedaz-serwerow-bookstack.zip")


def export():
    html = base.with_suffix(".html").read_text(encoding="utf-8")
    body = html.split("<body>", 1)[1].split("</body>", 1)[0].strip()
    if not body:
        raise ValueError("Missing BookStack page content")
    title = "Sprzedaż domowych serwerów"
    body = body.removeprefix(f"<h1>{title}</h1>").strip()
    attachments = []
    links = []
    for index, suffix in enumerate((".pdf", ".docx"), start=1):
        name = base.with_suffix(suffix).name
        attachments.append({"id": index, "name": name, "file": name})
        links.append(f'<a href="[[bsexport:attachment:{index}]]">{name}</a>')
    page = {"id": 1, "name": title, "attachments": attachments,
            "html": "<p>" + " · ".join(links) + "</p>" + body}
    with tempfile.TemporaryDirectory(dir=base.parent) as stage:
        candidate = Path(stage) / output.name
        with ZipFile(candidate, "w", compression=ZIP_DEFLATED) as archive:
            archive.writestr("data.json", json.dumps({"page": page}, ensure_ascii=False))
            for item in attachments:
                name = item["file"]
                archive.write(base.parent / name, "files/" + name)
        candidate.chmod(0o600)
        with ZipFile(candidate) as archive:
            if archive.testzip() or json.loads(archive.read("data.json"))["page"] != page:
                raise ValueError("Invalid BookStack archive")
        candidate.replace(output)
    print(output)


if __name__ == "__main__":
    export()
