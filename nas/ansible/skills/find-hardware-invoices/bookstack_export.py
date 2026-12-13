"""Prepare the existing BookStack section and a separate Portable ZIP export."""

import json
from pathlib import Path
import re
import tempfile
from zipfile import ZIP_DEFLATED, ZipFile

base = Path("nas/invoices/sprzedaz-serwerow")
output = base.with_name("sprzedaz-serwerow-bookstack.zip")
fragment = base.with_name("serwerownia-bookstack.txt")
share = "smb://nas.tailscale.bnowakowski.pl/home/sup/code/nas/invoices"


def section_html(body):
    """Nest the report under the existing h3 and keep the NAS path copyable."""
    def nest(match):
        return f"<{match[1]}h{int(match[2]) + 3}"

    section = re.sub(r"<(/?)h([1-3])\b", nest, body)
    if not section.startswith("<h4>") or not section.endswith("</table>"):
        raise ValueError("Check the first heading and final table before updating BookStack")
    heading, rest = section.split("</h4>", 1)
    heading = heading.replace("<h4>", '<h4 id="bkmrk-sprzedaz-serwerow">', 1)
    before, table, after = rest.rpartition("<table>")
    if not table or share in body:
        raise ValueError("Unexpected report table or duplicate NAS reference")
    return (
        f'{heading}</h4>\n<p>Faktury i dokumenty zakupu na NAS: '
        f'<a href="{share}">{share}</a></p>'
        f'{before}<table id="bkmrk-sprzedaz-serwerow-koniec">{after}\n'
    )


def export():
    html = base.with_suffix(".html").read_text(encoding="utf-8")
    body, closing, _ = html.partition("<body>")[2].partition("</body>")
    body = body.strip()
    if not closing or not body:
        raise ValueError("Missing BookStack page content")
    section = section_html(body)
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
        staged = Path(stage) / fragment.name
        staged.write_text(section, encoding="utf-8")
        staged.chmod(0o600)
        candidate.replace(output)
        staged.replace(fragment)
    print(output)
    print(fragment)


if __name__ == "__main__":
    export()
