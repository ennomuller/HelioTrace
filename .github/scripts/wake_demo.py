"""
Keep the Streamlit Community Cloud demo awake.

Community Cloud hibernates apps after 12 hours without traffic. A plain HTTP request
is not enough: the sleeping page also answers with status 200, and waking the app
requires a click. This script opens the demo in a real browser, wakes it if needed,
and only succeeds once the HelioTrace home page has actually rendered.

Run locally:
    uv run --no-project --with playwright python .github/scripts/wake_demo.py
"""

from __future__ import annotations

import os
import sys
import time

from playwright.sync_api import Error, Page, Response, sync_playwright

DEMO_URL = os.environ.get("DEMO_URL", "https://heliotrace.streamlit.app/")
WAKE_BUTTON = '[data-testid^="wakeup-button"]'
TIMEOUT_S = 10 * 60  # four attempts; a cold start reinstalls dependencies and is slow
POLL_S = 3
RETRY_S = 150  # reload and try again if a wake-up attempt has not worked by then
VISIT_S = 15  # stay connected briefly so the visit counts as real traffic


def app_is_rendered(page: Page) -> bool:
    """Return True once any frame shows the HelioTrace title (the app runs in an iframe)."""
    for frame in page.frames:
        try:
            if frame.locator("h1", has_text="HelioTrace").first.is_visible():
                return True
        except Error:
            continue  # frame navigated or detached while we looked at it
    return False


def log_resume(response: Response) -> None:
    """Log Streamlit's answer to the wake-up request, so failures are easy to diagnose."""
    if response.url.endswith("/app/resume"):
        print(f"Wake-up request answered with HTTP {response.status}", flush=True)


def main() -> int:
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel="chrome")
        page = browser.new_page()
        page.on("response", log_resume)
        started = time.monotonic()
        attempts = 0

        while time.monotonic() - started < TIMEOUT_S:
            attempt_started = time.monotonic()
            clicked = False
            page.goto(DEMO_URL, wait_until="domcontentloaded", timeout=60_000)

            while time.monotonic() - attempt_started < RETRY_S:
                if app_is_rendered(page):
                    elapsed = time.monotonic() - started
                    page.wait_for_timeout(VISIT_S * 1000)
                    state = f"woken up (attempt {attempts})" if attempts else "already awake"
                    print(f"OK: demo {state} after {elapsed:.0f} s")
                    return 0
                button = page.locator(WAKE_BUTTON)
                if not clicked and button.count() > 0:
                    attempts += 1
                    print(f"Demo is asleep, wake-up attempt {attempts}", flush=True)
                    button.first.click()
                    clicked = True
                page.wait_for_timeout(POLL_S * 1000)

        page.screenshot(path="wake-demo-failure.png")
        print(f"FAILED: demo did not render after {attempts} wake-up attempts")
        return 1


if __name__ == "__main__":
    sys.exit(main())
