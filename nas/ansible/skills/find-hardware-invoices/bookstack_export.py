"""Prepare the existing BookStack section and a separate Portable ZIP export."""

import argparse
import json
from pathlib import Path
import re
import tempfile
from zipfile import ZIP_DEFLATED, ZipFile

base = Path("nas/invoices/sprzedaz-serwerow")
output = base.with_name("sprzedaz-serwerow-bookstack.zip")
fragment = base.with_name("serwerownia-bookstack.txt")
share = "smb://nas.tailscale.bnowakowski.pl/home/sup/code/nas/invoices"


def format_table(match, anchors):
    """Style native editable cells so the layout survives removal of the HTML head."""
    rows = re.findall(r"<tr>(.*?)</tr>", match[1], re.S)
    headers = re.findall(r"<th>(.*?)</th>", rows[0], re.S) if rows else []
    labels = [re.sub("<[^>]+>", "", cell).strip() for cell in headers]
    if not labels or len(rows) < 2:
        raise ValueError("Expected a header and data rows in the report table")
    if len(re.findall(r"<t[dh]\b", match[1])) != len(rows) * len(labels):
        raise ValueError("Unexpected report cell markup")
    result = ['<table style="width: 100%; border-collapse: collapse;">', '<thead>']
    for index, row in enumerate(rows):
        if index == 1:
            result.append('</thead><tbody>')
        tag = 'td' if index else 'th'
        cells = re.findall(fr"<{tag}>(.*?)</{tag}>", row, re.S)
        if len(cells) != len(labels):
            raise ValueError("Inconsistent report table columns")
        # Blend with the current BookStack theme and inherit its text and link colors.
        shade = 'background-color: rgba(128, 148, 168, 0.22); ' if not index else ''
        if index and index % 2 == 0:
            shade = 'background-color: rgba(128, 148, 168, 0.09); '
        result.append('<tr>')
        for label, value in zip(labels, cells):
            align = 'left'
            if label in ('Wystaw za', 'Zakres', 'Za szt.', 'Razem', 'Cena źródłowa'):
                align = 'right'
            elif label in ('Ilość', 'ID', 'Link'):
                align = 'center'
            if index and label == 'Serwer i model':
                name, br, model = value.partition('<br>')
                if name in anchors:
                    value = f'<a href="#{anchors[name]}"><strong>{name}</strong></a>{br}{model}'
            if index and label in ('Wystaw za', 'Razem') and 'zł' in value:
                value = f'<strong>{value}</strong>'
            if align == 'right':
                value = re.sub(r'(?<=\d) (?=\d{3}\b|zł)', '&nbsp;', value)
            style = (f'{shade}text-align: {align}; '
                     'vertical-align: top; padding: 7px 9px;')
            result.append(f'<{tag} style="{style}">{value}</{tag}>')
        result.append('</tr>')
    return '\n'.join(result + ['</tbody></table>'])


def section_html(body):
    """Render the report under Serwerownia without depending on external CSS."""
    if not body.startswith("<h1>") or not body.endswith("</table>") or share in body:
        raise ValueError("Check the first heading, final table and NAS reference")
    title, rest = body[4:].split("</h1>", 1)
    anchors = {}
    names = set(re.findall(r'<td>([\w.-]+)<br>', rest.split('</table>', 1)[0]))

    def heading(match):
        level, text = match.groups()
        name = text.split(' — ', 1)[0]
        if level == '2' and name in names and name not in anchors:
            anchors[name] = f'bkmrk-serwer-{name}'
            return f'<hr><h5 id="{anchors[name]}" style="font-size: 1.4rem;"><strong>{text}</strong></h5>'
        if level == '2' and name not in anchors:
            return f'<hr><h5 style="font-size: 1.25rem;"><strong>{text}</strong></h5>'
        size = '1.15rem' if level == '2' else '1rem'
        return f'<h6 style="font-size: {size};"><strong>{text}</strong></h6>'

    rest = re.sub(r'<h([23])>(.*?)</h\1>', heading, rest)
    rest = re.sub(r'<table>(.*?)</table>', lambda m: format_table(m, anchors), rest, flags=re.S)
    rest = re.sub(r'<p>((?:Wystaw za |Łącznie: )[^<]+? zł\.?)(.*?)</p>',
                  r'<p class="callout success"><strong style="font-size: 1.15rem;">\1</strong>\2</p>', rest)
    rest = re.sub(r'((?:Tytuł|Opis) do skopiowania</strong></h6>\s*)(<p>.*?</p>)',
                  r'\1<blockquote>\2</blockquote>', rest, flags=re.S)
    rest = re.sub(r'<p>([^<>.:]{2,36}:) ', r'<p><strong>\1</strong> ', rest)
    before, table, after = rest.rpartition("<table ")
    if not table or '<table>' in rest:
        raise ValueError("Unexpected report table")
    return (
        f'<h4 id="bkmrk-sprzedaz-serwerow" style="font-size: 1.6rem;">{title}</h4>\n'
        f'<p class="callout info"><strong>Faktury i dokumenty zakupu na NAS:</strong><br>'
        f'<a href="{share}" style="overflow-wrap: anywhere;">{share}</a></p>'
        f'{before}<table id="bkmrk-sprzedaz-serwerow-koniec" {after}\n'
    )


def report_body():
    html = base.with_suffix(".html").read_text(encoding="utf-8")
    body, closing, _ = html.partition("<body>")[2].partition("</body>")
    body = body.strip()
    if not closing or not body:
        raise ValueError("Missing BookStack page content")
    return body


def save_fragment(section):
    with tempfile.TemporaryDirectory(dir=fragment.parent) as stage:
        staged = Path(stage) / fragment.name
        staged.write_text(section, encoding="utf-8")
        staged.chmod(0o600)
        staged.replace(fragment)
    print(fragment)


def export():
    body = report_body()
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
        candidate.replace(output)
    print(output)
    save_fragment(section)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--section-only", action="store_true", help="Build just the editable section from HTML")
    if parser.parse_args().section_only:
        save_fragment(section_html(report_body()))
    else:
        export()
