"""Open a single, reviewed GCK draft in a separate Chrome window."""
from datetime import date
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
PRIVATE = ROOT.parents[2] / "cozadzban_non-public"
sys.path.insert(0, str(PRIVATE / "wspolne/skills/archiwizuj-zgloszenia-gck/scripts"))
import refresh_gck as gck

gck.SECRETS = ROOT / ".env"
FORM = "/mcity/incidents/add-problem/category.107"


def settings():
    return dict(line.split("=", 1) for line in gck.SECRETS.read_text().splitlines()
                if "=" in line and not line.startswith("#"))


def login(page):
    credentials = gck.read_credentials()
    if not credentials:
        raise ValueError("LOGIN/PASSWORD")
    gck.navigate(page, gck.LOGIN)
    cookies = page.get_by_role("button", name="Akceptuję wymagane", exact=True)
    if cookies.is_visible():
        cookies.click()
    gck.submit_login(page, credentials)
    page.wait_for_url(lambda url: not url.startswith(gck.LOGIN))
    gck.open_report_list(page)


def control(page, name, selector="input:not([type=hidden]), textarea, select"):
    label = page.locator("label").filter(has_text=re.compile(r"^\s*" + re.escape(name), re.I))
    if label.count() == 1:
        target = label.get_attribute("for")
        if target:
            field = page.locator('[id=' + json.dumps(target) + ']')
            if field.count() == 1:
                return field
        parent = label.locator("..")
        for _ in range(3):
            candidates = parent.locator(selector)
            if candidates.count() == 1:
                return candidates
            parent = parent.locator("..")
    return page.get_by_label(re.compile("^" + re.escape(name), re.I))


def choose(page, name, text):
    field = control(page, name, "select")
    # Select2 may fetch the street list only after typing.
    if field.evaluate("e => e.tagName === 'SELECT'"):
        labels = field.locator("option").all_text_contents()
        matches = [i for i, label in enumerate(labels) if label.strip().casefold() == text.casefold()]
        if len(matches) == 1:
            field.select_option(index=matches[0], force=True)
            return
    box = field.locator("xpath=..").get_by_role("combobox").last
    box.click()
    search = page.locator("input.select2-search__field:visible, input[role=searchbox]:visible").first
    if search.is_visible():
        search.fill(text)
    page.get_by_role("option", name=re.compile(r"^\s*" + re.escape(text) + r"\s*$", re.I)).click()


def date_value(iso, hint):
    current = date.fromisoformat(iso)
    hint = hint.lower()
    if hint.startswith(("dd", "d-", "d.", "d/")):
        separator = next((s for s in ".-/" if s in hint), ".")
        return current.strftime(separator.join(("%d", "%m", "%Y")))
    return iso


def fill(page, row, cfg):
    gck.check_page(page, FORM)
    choose(page, "Ulica", cfg["STREET"])
    for label, value in [
        ("Numer budynku", row["building"]), ("Opis", cfg["DESCRIPTION"]),
        ("Adres korespondencyjny", cfg["ADDRESS"]), ("Marka pojazdu", row["brand"]),
        ("Numer rejestracyjny", row["plate"]), ("Godzina wykroczenia", row["hours"])
    ]:
        if not value:
            raise ValueError(label)
        control(page, label, "input:not([type=hidden]), textarea").fill(value)
    if row["side"]:
        control(page, "Szczegóły lokalizacji").fill(row["side"])
    field = control(page, "Data wykroczenia")
    hint = field.get_attribute("data-date-format") or field.get_attribute("placeholder") or ""
    value = date_value(row["date"], "" if field.get_attribute("type") == "date" else hint)
    field.fill(value)
    field.blur()
    if field.input_value() != value:
        raise ValueError("date")
    choose(page, "Rodzaj wykroczenia", cfg["OFFENCE"])
    choose(page, "Czy o zdarzeniu", cfg["POLICE"])
    choose(page, "Załączone zdjęcie", cfg["PERSONAL"])


def attach(page, files):
    gck.check_page(page, FORM)
    if not 1 <= len(files) <= 5:
        raise ValueError("files")
    upload = page.locator('input[type="file"]')
    upload.set_input_files(files)
    page.wait_for_function("""n => {
        const previews = document.querySelectorAll('.dz-preview');
        if (previews.length) return previews.length === n &&
            [...previews].every(e => e.classList.contains('dz-success'));
        return [...document.querySelectorAll('input[type=file]')].some(e => e.files.length === n);
    }""", arg=len(files), timeout=60000)
    if page.locator(".dz-error, .file-error-message:visible").count():
        raise ValueError("upload")


def main():
    cfg = settings()
    stage = "Chrome"
    try:
        with gck.open_portal(headless=False) as page:
            stage = "logowanie"
            login(page)
            if sys.argv[1] == "--login":
                print("GCK OK")
                return
            row = json.load(sys.stdin)
            stage = "kategoria"
            gck.navigate(page, gck.ORIGIN + "/mcity/incidents/category")
            gck.check_page(page, "/mcity/incidents/category")
            page.get_by_role("button", name=re.compile(re.escape(cfg["CATEGORY"]), re.I)).click()
            page.get_by_role("link", name=re.compile(re.escape(cfg["SUBCATEGORY"]), re.I)).click()
            page.wait_for_url(gck.ORIGIN + FORM + "*")
            stage = "pola formularza"
            fill(page, row, cfg)
            stage = "załączniki"
            attach(page, row["files"])
            Path(sys.argv[1], "ready").touch()
            # Keep Chrome alive until the operator closes the draft.
            page.wait_for_event("close", timeout=0)
    except Exception:
        if sys.argv[1] != "--login" and Path(sys.argv[1], "ready").exists():
            return
        print("GCK: błąd etapu " + stage, file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
