"""GCK login and report history helpers adapted from the GCK archive adapter."""

from pathlib import Path
import re
from time import sleep
from urllib.parse import urlsplit

SECRETS = Path(__file__).resolve().parents[1] / ".env"

ORIGIN = "https://zglos.gdansk.pl"
REPORT_LIST = f"{ORIGIN}/mcity/incidents/list/user"
REPORT_GRID = "#mcityPublicGrid"
LOGIN = f"{ORIGIN}/surfer/index/login"
PAGE_RANGE = re.compile(r"Pozycje od\s+\d+\s+do\s+(\d+)\s+z\s+(\d+)\s+łącznie")
DETAILS_LINK = "a.details-trigger"
REPORT_ROWS = "tbody tr, .card.ss-card-view-item"
LIST_ROW = """row => [
    Array.from(row.closest('table').querySelectorAll('thead th'), cell => cell.innerText.trim()),
    Array.from(row.cells, cell => cell.innerText.trim())
]"""
LIST_CARD = r"""card => {
    const text = selector => card.querySelector(selector)?.innerText.trim() ?? "";
    const address = Array.from(card.querySelectorAll("strong")).find(
        label => label.innerText.trim() === "Adres:"
    );
    return {
        "Numer": text(".card-top strong").replace(/^#/, ""),
        "Kategoria": text(".card-top .fw-medium"),
        "Data zgłoszenia": text("span.text-nowrap"),
        "Status": text(".card-body > div:nth-child(2) .badge"),
        "Lokalizacja": address ? address.parentElement.innerText.trim().replace(/^Adres:\s*/, "") : "",
        "Opis": text("p.card-text"),
        "Akcje": text("a.details-trigger"),
    };
}"""


class LoginRequired(RuntimeError):
    """The GCK portal needs a new interactive session."""


def check_http_status(response):
    if not response or response.ok:
        return
    retry_after = response.headers.get("retry-after")
    retry = f" Retry-After: {retry_after}." if retry_after else ""
    unavailable = " The portal is temporarily unavailable. Try again later." if response.status >= 500 else ""
    raise RuntimeError(f"GCK portal returned HTTP {response.status}.{unavailable}{retry}")


def navigate(page, url):
    from playwright.sync_api import Error

    failed_response = None

    def record_failure(response):
        nonlocal failed_response
        if response.status >= 400 and response.request.is_navigation_request() and response.frame == page.main_frame:
            failed_response = response

    page.on("response", record_failure)
    try:
        response = page.goto(url, wait_until="domcontentloaded")
    except Error:
        # Chrome can abort navigation after receiving a main document HTTP error.
        check_http_status(failed_response)
        raise
    finally:
        page.remove_listener("response", record_failure)
    check_http_status(response)


def check_page(page, expected_path):
    target = urlsplit(page.url)
    if (target.scheme, target.netloc, target.path.rstrip("/")) == ("https", "zglos.gdansk.pl", "/surfer/index/login"):
        raise LoginRequired("GCK session expired. Run make login-gck, then retry.")
    if (target.scheme, target.netloc, target.path.rstrip("/")) != ("https", "zglos.gdansk.pl", expected_path):
        raise RuntimeError("GCK portal returned an unexpected page. Check for a login or verification prompt.")


def read_list_fields(row):
    if row.evaluate("row => row.matches('tr')"):
        labels, values = row.evaluate(LIST_ROW)
        if len(labels) != len(values):
            raise RuntimeError("Could not verify the columns of the GCK report list.")
        fields = dict(zip(labels, values))
    else:
        fields = row.evaluate(LIST_CARD)
    number = fields.get("Numer", "")
    href = row.locator(DETAILS_LINK).get_attribute("href") or ""
    if not re.fullmatch(r"[0-9]+", number) or urlsplit(href).path != f"/mcity/incidents/preview/id.{number}/view.horizontal":
        raise RuntimeError("Could not verify a GCK number on the report list.")
    return fields


def open_report_list(page):
    from playwright.sync_api import TimeoutError

    navigate(page, REPORT_LIST)
    check_page(page, "/mcity/incidents/list/user")
    page.get_by_role("heading", name="Moje zgłoszenia", exact=True).wait_for()
    required_cookies = page.locator(".gdprcookie").get_by_role("button", name="Akceptuję wymagane", exact=True)
    try:
        required_cookies.wait_for(timeout=4000)
    except TimeoutError:
        return
    required_cookies.click()


def report_pages(page):
    open_report_list(page)
    grid = page.locator(REPORT_GRID)
    counter = page.locator(f"{REPORT_GRID}_info, {REPORT_GRID} .fn-grid-footer > .col-md-4").filter(has_text=PAGE_RANGE)
    counter.wait_for(state="attached")
    while True:
        position = PAGE_RANGE.search(counter.inner_text())
        if position is None:
            raise RuntimeError("Could not verify GCK list pagination.")
        yield grid.locator(REPORT_ROWS).filter(has=page.locator(DETAILS_LINK))
        if position[1] == position[2]:
            return
        page.locator(f"{REPORT_GRID}_paginate").get_by_role("link", name="Następna", exact=True).click()
        next_range = re.compile(rf"Pozycje od\s+{int(position[1]) + 1}\s+do")
        counter.filter(has_text=next_range).wait_for(state="attached")
        sleep(1)


def read_credentials():
    values = {}
    try:
        lines = SECRETS.read_text(encoding="utf-8-sig").splitlines()
    except (OSError, UnicodeError):
        return None
    for line in lines:
        key, separator, value = line.strip().removeprefix("export ").partition("=")
        key = key.strip()
        if separator and key in {"LOGIN", "PASSWORD"}:
            value = value.strip()
            if len(value) >= 2 and value[0] in "\"'" and value[-1] == value[0]:
                value = value[1:-1]
            values[key] = value
    if values.get("LOGIN") and values.get("PASSWORD"):
        return values["LOGIN"], values["PASSWORD"]
    return None


def submit_login(page, credentials):
    from playwright.sync_api import Error

    target = urlsplit(page.url)
    if target._replace(query="", fragment="").geturl() != LOGIN:
        raise LoginRequired("GCK did not open the expected login page.")
    try:
        login = page.locator('input[type="email"]')
        password = page.locator('input[type="password"]')
        button = page.get_by_role("button", name=re.compile(r"^zaloguj$", re.IGNORECASE))
        form = page.locator("form").filter(has=login).filter(has=password).filter(has=button)
        if form.count() != 1 or form.locator(login).count() != 1 or form.locator(password).count() != 1:
            raise LoginRequired("Could not verify the GCK login form.")
        submit = form.locator(button)
        if submit.count() != 1 or not submit.evaluate(
            """(button, origin) => {
                const form = button.form;
                if (!form) return false;
                const method = button.getAttribute('formmethod') || form.method;
                const action = new URL(button.getAttribute('formaction') || form.action, document.baseURI);
                return location.origin === origin && method.toLowerCase() === 'post' && action.origin === origin;
            }""",
            ORIGIN,
        ):
            raise LoginRequired("Could not verify the destination of the GCK login form.")
        form.locator(login).fill(credentials[0], timeout=5000)
        form.locator(password).fill(credentials[1], timeout=5000)
        submit.click(timeout=10000)
    except Error:
        raise LoginRequired("Could not submit the GCK login form automatically.") from None
