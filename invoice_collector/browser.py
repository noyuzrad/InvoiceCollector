import base64
from pathlib import Path

from playwright.sync_api import sync_playwright, Page


class BrowserSession:
    """Launches a browser for manual-login services.

    Some future plugins may need browser automation for services
    that don't have APIs. This provides a simple browser session.

    Usage:
        with BrowserSession(start_url="https://example.com") as page:
            ...
    """

    def __init__(self, start_url: str = "about:blank"):
        self.start_url = start_url
        self._pw = None
        self._browser = None

    def __enter__(self) -> Page:
        print("Launching browser...")
        self._pw = sync_playwright().start()
        self._browser = self._pw.chromium.launch(headless=False)
        context = self._browser.new_context()
        self._page = context.new_page()

        print(f"Opening {self.start_url} ...")
        self._page.goto(self.start_url, wait_until="commit", timeout=30000)
        print("Page ready.\n")

        return self._page

    def __exit__(self, *args):
        if self._browser:
            self._browser.close()
        if self._pw:
            self._pw.stop()


def save_page_as_pdf(page: Page, path: Path) -> None:
    """Save the current page as a PDF file.

    Uses Chrome DevTools Protocol (CDP) because Playwright's page.pdf()
    only works in headless mode, and we need headed mode for manual login.
    """
    cdp = page.context.new_cdp_session(page)
    result = cdp.send("Page.printToPDF", {
        "printBackground": True,
        "preferCSSPageSize": True,
    })
    pdf_bytes = base64.b64decode(result["data"])
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_bytes(pdf_bytes)
    cdp.detach()
