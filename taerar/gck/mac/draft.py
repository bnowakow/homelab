import os
"""Prepare a reviewed GCK draft and verify its submission in Chrome."""
from contextlib import contextmanager
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo
from base64 import b64encode
import hashlib
import json
from pathlib import Path
import re
import sys
from time import monotonic, sleep
from urllib.parse import urlsplit
from playwright.sync_api import TimeoutError as PlaywrightTimeoutError, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
PRIVATE = ROOT.parents[2] / "cozadzban_non-public"
sys.path.insert(0, str(PRIVATE / "wspolne/skills/archiwizuj-zgloszenia-gck/scripts"))
import refresh_gck as gck

gck.SECRETS = ROOT / ".env"
FORM = "/mcity/incidents/add-problem/category.107"
# The portal can take tens of seconds to answer (login alone was measured at 18 s), so a short
# limit turns a slow day into a failed report. Attachments are large originals.
PORTAL_TIMEOUT = 90_000
DOWNLOAD_TIMEOUT = 180_000


def settings():
    return dict(line.split("=", 1) for line in gck.SECRETS.read_text().splitlines()
                if "=" in line and not line.startswith("#"))


def login(page, from_history=False):
    credentials = gck.read_credentials()
    if not credentials:
        raise ValueError("LOGIN/PASSWORD")
    gck.navigate(page, gck.REPORT_LIST if from_history else gck.LOGIN)
    if from_history and urlsplit(page.url).path.rstrip("/") == "/mcity/incidents/list/user":
        gck.open_report_list(page)
        return
    cookies = page.get_by_role("button", name="Akceptuję wymagane", exact=True)
    if cookies.is_visible():
        cookies.click()
    gck.submit_login(page, credentials)
    page.wait_for_url(lambda url: not url.startswith(gck.LOGIN), timeout=PORTAL_TIMEOUT)
    gck.open_report_list(page)


class HistoryError(ValueError):
    pass


def parse_portal_time(value):
    """Portal list time as UTC. A time without seconds means the end of that minute."""
    # The portal puts a comma between the date and time.
    text = " ".join(value.split()).replace(", ", " ", 1)
    try:
        parsed = datetime.fromisoformat(text)
    except ValueError:
        fmt = "%d.%m.%Y %H:%M:%S" if len(text) == 19 else "%d.%m.%Y %H:%M"
        try:
            parsed = datetime.strptime(text, fmt)
        except ValueError:
            raise HistoryError("Nieczytelna data w historii GCK") from None
    if parsed.tzinfo is None:
        # Use the later occurrence of an ambiguous local time in autumn.
        parsed = parsed.replace(tzinfo=ZoneInfo("Europe/Warsaw"), fold=1)
    if len(text) == 16:
        # The list hides seconds. Wait until the entire displayed minute has elapsed.
        parsed = parsed.replace(second=59, microsecond=999999)
    elif len(text) < 19:
        raise HistoryError("Nieczytelna data w historii GCK")
    return parsed.astimezone(timezone.utc)


def cooldown_active(dates, minutes, now):
    if minutes <= 0:
        raise HistoryError("Nieprawidłowy limit GCK")
    if not dates:
        raise HistoryError("Brak zgłoszeń do sprawdzenia")
    timestamps = [parse_portal_time(value) for value in dates]
    if timestamps != sorted(timestamps, reverse=True):
        raise HistoryError("Historia GCK nie jest posortowana od najnowszych")
    return now < timestamps[0] + timedelta(minutes=minutes)


def recent_report(page, minutes):
    gck.check_page(page, "/mcity/incidents/list/user")
    grid = page.locator(gck.REPORT_GRID)
    rows = grid.locator(gck.REPORT_ROWS).filter(has=page.locator(gck.DETAILS_LINK))
    try:
        rows.first.wait_for(state="attached", timeout=PORTAL_TIMEOUT)
    except PlaywrightTimeoutError:
        raise HistoryError("Brak zgłoszeń do sprawdzenia") from None
    dates = [gck.read_list_fields(row)["Data zgłoszenia"] for row in rows.all()]
    return cooldown_active(dates, minutes, datetime.now(timezone.utc))


def report_rows(page):
    gck.check_page(page, "/mcity/incidents/list/user")
    rows = page.locator(gck.REPORT_GRID).locator(gck.REPORT_ROWS).filter(has=page.locator(gck.DETAILS_LINK))
    rows.first.wait_for(state="attached", timeout=PORTAL_TIMEOUT)
    return [gck.read_list_fields(row) for row in rows.all()]


def photos_match(downloaded, expected):
    """A report is ours when it holds at least one of the exact photos we uploaded."""
    return bool(set(downloaded) & set(expected))


def attachments(page, number):
    """Read the downloadable originals from the verified report preview."""
    path = f"/mcity/incidents/preview/id.{number}/view.horizontal"
    gck.navigate(page, gck.ORIGIN + path)
    gck.check_page(page, path)
    page.get_by_text(f"Podgląd zgłoszenia #{number}", exact=True).first.wait_for(timeout=PORTAL_TIMEOUT)
    urls = dict.fromkeys(page.locator("#attachmentsContainer a.attachment-download")
                         .evaluate_all("links => links.map(link => link.href)"))
    files = []
    for url in urls:
        if (urlsplit(url).scheme, urlsplit(url).netloc) != ("https", "zglos.gdansk.pl"):
            raise HistoryError("Załącznik spoza portalu GCK")
        response = page.request.get(url, max_redirects=0, timeout=DOWNLOAD_TIMEOUT)
        try:
            if not response.ok:
                raise HistoryError(f"Nie udało się odczytać załącznika GCK (HTTP {response.status})")
            body = response.body()
            if not body or "text/html" in response.headers.get("content-type", "").lower():
                raise HistoryError("GCK nie zwróciło pliku załącznika")
            files.append(body)
        finally:
            response.dispose()
    return files


def attachment_hashes(page, number):
    return [hashlib.sha256(body).hexdigest() for body in attachments(page, number)]


def file_hashes(files):
    return [hashlib.sha256(Path(file).read_bytes()).hexdigest() for file in files]


def confirmed_report(page, baseline, hashes):
    """The preview has no plate field, so a new report is recognised by its photos."""
    gck.open_report_list(page)
    matches = [report["Numer"] for report in report_rows(page)
               if int(report["Numer"]) > baseline and photos_match(attachment_hashes(page, report["Numer"]), hashes)]
    return matches[0] if len(matches) == 1 else None


def photo_signature(canvas, data):
    # Decode locally in a blank tab. The image bytes never go to the portal.
    return canvas.evaluate("""async encoded => {
        const bytes = Uint8Array.from(atob(encoded), char => char.charCodeAt(0));
        let image;
        try {
            image = await createImageBitmap(new Blob([bytes]));
        } catch {
            return null;
        }
        try {
            const canvas = new OffscreenCanvas(64, 64);
            const ctx = canvas.getContext('2d');
            ctx.imageSmoothingQuality = 'high';
            ctx.drawImage(image, 0, 0, 64, 64);
            return [image.width / image.height, Array.from(ctx.getImageData(0, 0, 64, 64).data)];
        } finally {
            image.close();
        }
    }""", b64encode(data).decode("ascii"))


def same_photo(first, second):
    if first is None or second is None or abs(first[0] / second[0] - 1) > 0.01:
        return False
    differences = [abs(x - y) for x, y in zip(first[1], second[1], strict=True)]
    return sum(differences) <= 4 * len(differences) and sum(d > 20 for d in differences) <= len(differences) / 20


def diagnostic(message):
    """Write structured operational details, without URLs, photos or message text."""
    try:
        log_path = Path(__file__).resolve().parents[1] / "run" / "gck-verification.log"
        log_path.parent.mkdir(mode=0o700, exist_ok=True)
        if log_path.exists() and log_path.stat().st_size >= 512 * 1024:
            log_path.replace(log_path.with_suffix(".log.1"))
        with open(log_path, "a", opener=lambda path, flags: os.open(path, flags, 0o600)) as log:
            print(f"{datetime.now(timezone.utc).isoformat()} pid={os.getpid()} {message}", file=log)
    except OSError:
        print("GCK: nie udało się zapisać osobnego logu weryfikacji", file=sys.stderr)


class Trace:
    """Timed stages of one run, so a slow or failing portal step can be told apart later."""

    def __init__(self, mode):
        self.mode, self.incident = mode, "-"
        self.stage = "Chrome"
        self.started = self.since = monotonic()

    def log(self, message):
        diagnostic(f"incident={self.incident} mode={self.mode} {message}")

    def enter(self, stage):
        now = monotonic()
        self.log(f"stage-done step={self.stage} seconds={now - self.since:.1f}")
        self.stage, self.since = stage, now
        return stage

    def elapsed(self):
        return f"stage_seconds={monotonic() - self.since:.1f} total_seconds={monotonic() - self.started:.1f}"


def diagnostic_error(step, error, context=""):
    raw = str(error)
    operation = re.match(r"^(Page|Locator|BrowserContext|APIRequestContext)\.([A-Za-z_]+):", raw)
    network = re.search(r"net::ERR_[A-Z_0-9]+", raw)
    if "Failed to open a new tab" in raw:
        category = "new-tab-failed"
    elif "Target page, context or browser has been closed" in raw:
        category = "browser-closed"
    else:
        category = network[0] if network else "unknown"
    name = operation[0][:-1] if operation else "-"
    limit = re.search(r"Timeout (\d+)ms", raw)
    diagnostic(f"failure step={step} type={type(error).__name__} operation={name} category={category}"
               f" timeout_ms={limit[1] if limit else '-'} {context}".rstrip())


def all_photos_match(expected, downloaded, signature):
    """Match each distinct source photo to a distinct attachment."""
    missing = expected.keys() - downloaded.keys()
    if not missing:
        return True
    if len(downloaded) < len(expected):
        return False

    candidates = [signature(data) for digest, data in downloaded.items() if digest not in expected]
    sources = [signature(expected[digest]) for digest in sorted(missing)]
    edges = [[index for index, candidate in enumerate(candidates) if same_photo(source, candidate)]
             for source in sources]
    owners = {}

    def assign(source, visited):
        for index in edges[source]:
            if index in visited:
                continue
            visited.add(index)
            if index not in owners or assign(owners[index], visited):
                owners[index] = source
                return True
        return False

    return all(assign(source, set()) for source in range(len(sources)))


def report_from_mail_candidates(page, files, candidates):
    """Use a mail reference only after all selected photos match the portal originals."""
    if not files or not candidates:
        return None
    expected = {hashlib.sha256(data).hexdigest(): data for data in files}
    matches = []
    diagnostic(f"mail-compare start candidates={len(candidates)} photos={len(files)}")
    try:
        preview = page.context.new_page()
    except Exception as error:
        diagnostic_error("mail-preview-new-page", error)
        raise
    canvas = None
    try:
        canvas = page.context.new_page()
        for index, number in enumerate(candidates, 1):
            if type(number) is not int or number <= 0:
                continue
            try:
                actual = {hashlib.sha256(data).hexdigest(): data for data in attachments(preview, number)}
                matched = all_photos_match(expected, actual, lambda data: photo_signature(canvas, data))
                diagnostic(f"mail-candidate index={index} attachments={len(actual)} match={matched}")
                if matched:
                    matches.append(number)
            except Exception as error:
                diagnostic_error(f"mail-candidate-{index}", error)
                print(f"GCK: sprawdzenie załączników kandydata z Mail: {type(error).__name__}", file=sys.stderr)
    finally:
        if canvas is not None:
            canvas.close()
        preview.close()
    if len(matches) > 1:
        raise HistoryError("Kilka zgłoszeń z Apple Mail pasuje do szkicu")
    return matches[0] if matches else None


def report_since(page, files, since, observed):
    """Search the account history for the photos, including earlier reports of the same observation."""
    expected = {hashlib.sha256(data).hexdigest(): data for data in files}
    if not expected:
        raise HistoryError("Brak zdjęć wybranych do porównania")
    earliest = min(since, observed)
    current = []
    older = []
    previous = None
    preview = page.context.new_page()
    canvas = page.context.new_page()
    signatures = {}
    try:
        for rows in gck.report_pages(page):
            scan_complete = False
            for row in rows.all():
                report = gck.read_list_fields(row)
                sent = parse_portal_time(report["Data zgłoszenia"])
                if previous is not None and sent > previous:
                    raise HistoryError("Historia GCK nie jest posortowana od najnowszych")
                previous = sent
                if sent < earliest or (sent < since and current):
                    scan_complete = True
                    continue
                number = report["Numer"]
                downloaded = {hashlib.sha256(data).hexdigest(): data for data in attachments(preview, number)}
                exact = expected.keys() & downloaded.keys()
                if sent >= since and exact:
                    current.append(number)
                    continue
                # Earlier submissions may have been resized or recompressed before upload.
                # Require every selected photo to have its own counterpart in one report.
                if len(downloaded) < len(expected):
                    continue
                remaining = [photo_signature(canvas, data) for digest, data in downloaded.items() if digest not in exact]
                for digest in expected.keys() - exact:
                    if digest not in signatures:
                        signatures[digest] = photo_signature(canvas, expected[digest])
                    index = next((i for i, candidate in enumerate(remaining)
                                  if same_photo(signatures[digest], candidate)), None)
                    if index is None:
                        break
                    remaining.pop(index)
                else:
                    (current if sent >= since else older).append(number)
            if scan_complete:
                break
    finally:
        canvas.close()
        preview.close()
    matches = current or older
    if len(matches) > 1:
        raise HistoryError("Kilka zgłoszeń pasuje do szkicu")
    return matches[0] if matches else None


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


def choose_street(page, street):
    label = page.get_by_text(re.compile(r"^Ulica\s*:\s*\*?$"))
    group = label.locator(
        "xpath=ancestor::*[.//*[@role='combobox'] or .//*[contains(@class,'select2-choice')]][1]"
    )
    box = group.locator("[role=combobox]:visible, .select2-choice:visible").first
    street_text = r"(?:ul\.\s*)?" + re.escape(street)
    selected = box.filter(has_text=re.compile(r"^\s*(?:[×✕]\s*)?" + street_text + r"\s*$", re.I))
    detail = "otwarcie listy"
    try:
        if selected.count():
            return
        box.click(timeout=10000)
        detail = "pole wyszukiwania"
        search = page.locator(
            "input.select2-input:visible, input.select2-search__field:visible, input[type=search]:visible"
        ).first
        search.fill("", timeout=10000)
        search.fill(street, timeout=10000)
        detail = "wynik wyszukiwania"
        name = re.compile(r"^\s*" + street_text + r"\s*$", re.I)
        options = page.locator("[role=option]:visible, .select2-result-selectable:visible").filter(has_text=name)
        selected.or_(options).first.wait_for(state="visible", timeout=15000)
        if not selected.count():
            try:
                options.first.click(timeout=3000)
            except PlaywrightTimeoutError:
                # A sole result can be selected while the click is waiting.
                if not selected.count():
                    raise
        detail = "potwierdzenie wybranej ulicy"
        selected.first.wait_for(state="visible", timeout=5000)
    except Exception:
        raise FormFieldError("Ulica w GCK · nie udało się: " + detail) from None


def date_value(iso, hint):
    current = date.fromisoformat(iso)
    hint = hint.lower()
    if hint.startswith(("dd", "d-", "d.", "d/")):
        separator = next((s for s in ".-/" if s in hint), ".")
        return current.strftime(separator.join(("%d", "%m", "%Y")))
    return iso


def fill_offence_date(page, iso):
    field = control(page, "Data wykroczenia")
    hint = field.get_attribute("data-date-format") or field.get_attribute("placeholder") or ""
    value = date_value(iso, "" if field.get_attribute("type") == "date" else hint)
    # Date pickers can display a typed value without registering the selected day.
    picker_value = field.evaluate("""(element, iso) => {
        const [year, month, day] = iso.split('-').map(Number);
        const date = new Date(year, month - 1, day);
        if (element._flatpickr) {
            element._flatpickr.setDate(date, true);
            return element.value || element._flatpickr.input.value;
        }
        if (window.jQuery) {
            const input = window.jQuery(element);
            if (input.data('datepicker') && typeof input.datepicker === 'function') {
                input.datepicker('setDate', date);
                return input.val();
            }
        }
        return null;
    }""", iso, timeout=10000)
    if picker_value is None:
        field.fill(value, timeout=10000)
    elif not picker_value:
        raise ValueError("Date picker did not select a day")
    field.dispatch_event("change")
    field.blur()
    actual = field.input_value()
    expected = picker_value if picker_value is not None else value
    if actual != expected or not field.evaluate("element => element.validity.valid"):
        raise ValueError("Date field rejected the selected day")


class FormFieldError(ValueError):
    pass


def fill(page, row, cfg):
    gck.check_page(page, FORM)
    label = "Ulica"
    try:
        choose_street(page, row.get("street") or cfg["STREET"])
        for label, value in [
            ("Numer budynku", row["building"]), ("Opis", cfg["DESCRIPTION"]),
            ("Adres korespondencyjny", cfg["ADDRESS"]), ("Marka pojazdu", row["brand"]),
            ("Numer rejestracyjny", row["plate"]), ("Godzina wykroczenia", row["hours"])
        ]:
            if not value:
                raise ValueError(label)
            control(page, label, "input:not([type=hidden]), textarea").fill(value, timeout=10000)
        if row["side"]:
            label = "Szczegóły lokalizacji"
            control(page, label).fill(row["side"], timeout=10000)
        label = "Data wykroczenia"
        fill_offence_date(page, row["date"])
        for label, key in [("Rodzaj wykroczenia", "OFFENCE"), ("Czy o zdarzeniu", "POLICE"),
                           ("Załączone zdjęcie", "PERSONAL")]:
            choose(page, label, cfg[key])
    except FormFieldError:
        raise
    except Exception:
        raise FormFieldError("Pole formularza GCK: " + label) from None


class AttachmentError(ValueError):
    pass


def attach(page, files):
    gck.check_page(page, FORM)
    if not 1 <= len(files) <= 5:
        raise AttachmentError("Załączniki · wymagane od jednego do pięciu zdjęć")
    picker = page.get_by_role("button", name="wybierz", exact=True)
    try:
        with page.expect_file_chooser(timeout=10000) as chooser:
            picker.click(timeout=10000)
        chooser.value.set_files(files, timeout=15000)
    except PlaywrightTimeoutError:
        raise AttachmentError("Załączniki · nie udało się wybrać plików") from None
    try:
        outcome = page.wait_for_function("""names => {
            const visible = element => element.getClientRects().length > 0;
            const errors = document.querySelectorAll('.dz-error, .file-error-message');
            if ([...errors].some(visible)) return 'rejected';
            // The preview links can appear before the portal finishes uploading.
            const completed = [...document.querySelectorAll('form *')].some(node =>
                node.textContent.trim() === 'Wgrywanie ukończone' && visible(node));
            if (!completed) return false;
            const links = [...document.querySelectorAll('a[href^="blob:"]')].filter(visible);
            const linked = name => links.some(link => {
                const labels = [link.textContent, link.getAttribute('aria-label'), link.title,
                    ...Array.from(link.querySelectorAll('img[alt]'), img => img.alt)];
                return labels.some(label => [name, 'Załącznik ' + name].includes(label?.trim()));
            });
            if (names.every(linked)) return 'accepted';
            return false;
        }""", arg=[Path(file).name for file in files], timeout=100000).json_value()
    except PlaywrightTimeoutError:
        raise AttachmentError("Załączniki · portal nie potwierdził wszystkich zdjęć") from None
    if outcome == "rejected":
        raise AttachmentError("Załączniki · portal odrzucił co najmniej jedno zdjęcie")


def submit_report(page):
    gck.check_page(page, FORM)
    page.get_by_role("button", name="Zgłoś", exact=True).click(timeout=10000)
    question = page.get_by_text("Czy na pewno wysłać zgłoszenie?", exact=True)
    question.wait_for(state="visible", timeout=PORTAL_TIMEOUT)
    dialog = question.locator(
        "xpath=ancestor::*[@role='dialog' or contains(concat(' ',normalize-space(@class),' '),' modal-content ')][1]"
    )
    confirm = dialog.get_by_role("button", name="Wyślij", exact=True)
    confirm.click(timeout=10000)


@contextmanager
def open_gck_browser(interactive):
    # Use a fresh session with the app credentials, independent of the archive browser.
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel="chrome", headless=not interactive)
        try:
            # Reconciliation needs sibling tabs in the same authenticated context.
            context = browser.new_context(locale="pl-PL")
            context.set_default_timeout(PORTAL_TIMEOUT)
            yield context.new_page()
        finally:
            browser.close()


def main():
    cfg = settings()
    stage = "Chrome"
    trace = Trace(sys.argv[1] if sys.argv[1].startswith("--") else "draft")
    row = None
    try:
        if sys.argv[1] != "--login":
            row = json.load(sys.stdin)
            trace.incident = row.get("id", "-")
        with open_gck_browser(interactive=sys.argv[1] == "--login") as page:
            stage = trace.enter("logowanie")
            # Portal answers, without query strings: status and time of every page load.
            page.on("response", lambda response: response.request.is_navigation_request() and trace.log(
                f"response status={response.status} path={urlsplit(response.url).path} {trace.elapsed()}"))
            login(page, from_history=sys.argv[1] == "--reconcile")
            if sys.argv[1] == "--login":
                print("GCK OK")
                return
            if sys.argv[1] == "--reconcile":
                diagnostic("reconcile start authenticated")
                # Read-only: tells the app whether an interrupted draft was accepted by GCK.
                since = datetime.fromisoformat(row["since"]).astimezone(timezone.utc).replace(second=0, microsecond=0)
                stage = trace.enter("porównanie zdjęć w historii")
                observed = datetime.fromisoformat(row["observed"]).astimezone(timezone.utc)
                files = [Path(file).read_bytes() for file in row["files"]]
                stage = trace.enter("porównanie zdjęć zgłoszeń wskazanych przez Apple Mail")
                number = report_from_mail_candidates(page, files, row.get("mailCandidates", []))
                if number is None:
                    print("GCK: brak zgodności kandydatów z Mail; sprawdzam całą historię", file=sys.stderr)
                    stage = trace.enter("porównanie zdjęć w pełnej historii")
                    number = report_since(page, files, since, observed)
                diagnostic(f"reconcile complete matched={number is not None}")
                print(number or "NO_MATCH")
                return
            stage = trace.enter("czas ostatniego zgłoszenia")
            if recent_report(page, row.get("minutes", int(cfg.get("GCK_MIN_INTERVAL_MINUTES", "65")))):
                sys.exit(75)
            baseline = max(int(report["Numer"]) for report in report_rows(page))
            stage = trace.enter("kategoria")
            gck.navigate(page, gck.ORIGIN + "/mcity/incidents/category")
            gck.check_page(page, "/mcity/incidents/category")
            page.get_by_role("button", name=re.compile(re.escape(cfg["CATEGORY"]), re.I)).click()
            page.get_by_role("link", name=re.compile(re.escape(cfg["SUBCATEGORY"]), re.I)).click()
            page.wait_for_url(gck.ORIGIN + FORM + "*")
            stage = trace.enter("pola formularza")
            fill(page, row, cfg)
            stage = trace.enter("załączniki")
            attach(page, row["files"])
            Path(sys.argv[1], "ready").touch()
            # Once submission is attempted, leave the case in DRAFT until verified.
            # Do not retry the click if its outcome is uncertain.
            try:
                trace.enter("wysyłka")
                submit_report(page)
                trace.log(f"submit clicked {trace.elapsed()}")
            except Exception as error:
                diagnostic_error("wysyłka", error, f"incident={trace.incident} {trace.elapsed()}")
                print("GCK: kliknięcie wysyłki nie dało potwierdzenia; sprawdzam historię", file=sys.stderr)
            # After three checks, the scheduler takes over reconciliation of the DRAFT.
            hashes = file_hashes(row["files"])
            history = page.context.new_page()
            trace.enter("potwierdzenie w historii")
            for attempt in range(1, 4):
                sleep(30)
                try:
                    number = confirmed_report(history, baseline, hashes)
                    trace.log(f"confirm attempt={attempt} matched={bool(number)} {trace.elapsed()}")
                    if number:
                        marker = Path(sys.argv[1], "confirmed.tmp")
                        marker.write_text(number)
                        marker.replace(Path(sys.argv[1], "confirmed"))
                        return
                except Exception as error:
                    diagnostic_error(f"potwierdzenie-{attempt}", error, f"incident={trace.incident} {trace.elapsed()}")
                    print(f"GCK: sprawdzenie historii nie powiodło się ({type(error).__name__})", file=sys.stderr)
    except Exception as error:
        if isinstance(error, (HistoryError, FormFieldError, AttachmentError)):
            stage = str(error)
        diagnostic_error(stage, error, f"incident={trace.incident} mode={trace.mode} {trace.elapsed()}")
        if sys.argv[1] in ("--login", "--reconcile"):
            # Playwright may include portal URLs and form data in the exception.
            # Keep only the operation name, never the exception payload.
            operation = re.match(r"^(Page|Locator|BrowserContext|APIRequestContext)\.([A-Za-z_]+):", str(error))
            detail = f", {operation[1]}.{operation[2]}" if operation else ""
            print(f"GCK: błąd etapu {stage} ({type(error).__name__}{detail})", file=sys.stderr)
            sys.exit(1)
        if Path(sys.argv[1], "ready").exists():
            return
        Path(sys.argv[1], "failed-stage").write_text(stage)
        print("GCK: błąd etapu " + stage, file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
