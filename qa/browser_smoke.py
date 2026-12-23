"""Run a real-browser smoke check against an already running local app."""

from __future__ import annotations

import os
from pathlib import Path
from uuid import uuid4

from playwright.sync_api import sync_playwright


ROOT = Path(__file__).resolve().parents[1]
BASE_URL = os.environ.get("UPI_SHIELD_BASE_URL", "http://127.0.0.1:5055")
BROWSER_PATH = os.environ.get(
    "UPI_SHIELD_BROWSER_PATH",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
)
SCREENSHOT_DIR = ROOT / "reports" / "screenshots"


def ensure(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


def main() -> None:
    SCREENSHOT_DIR.mkdir(parents=True, exist_ok=True)
    page_errors: list[str] = []

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True, executable_path=BROWSER_PATH)
        page = browser.new_page(viewport={"width": 1440, "height": 960}, device_scale_factor=1)
        page.on("pageerror", lambda error: page_errors.append(str(error)))

        response = page.goto(f"{BASE_URL}/auth/register", wait_until="networkidle")
        ensure(response is not None and response.status == 200, "Registration page did not load")
        run_id = uuid4().hex[:8]
        page.locator("#username").fill(f"BrowserQA{run_id}")
        page.locator("#email").fill(f"browser-qa-{run_id}@example.com")
        page.locator("#password").fill("BrowserQAPass123")
        page.locator("#confirm_password").fill("BrowserQAPass123")
        page.locator("input[type=submit]").click()
        try:
            page.get_by_role("heading", name="Good to see you").wait_for(timeout=10_000)
        except Exception:
            body = page.locator("body").inner_text().encode("ascii", "backslashreplace").decode("ascii")
            print(f"Registration smoke step stopped at {page.url}: {body}")
            raise

        page.locator('a.nav-item[href="/transactions/new"]').click()
        page.locator("#step").fill("743")
        page.locator("#transaction_type").select_option("CASH_OUT")
        page.locator("#amount").fill("250000.00")
        page.get_by_role("button", name="Run model analysis").click()
        page.get_by_role("heading", name="Analysis result").wait_for(timeout=10_000)
        ensure("CASH_OUT" in page.locator("body").inner_text(), "PaySim type was not shown in the result")
        page.screenshot(path=str(SCREENSHOT_DIR / "transaction-result-desktop.png"), full_page=True)

        routes = [
            ("/transactions/history", "Transaction history"),
            ("/analytics/", "Fraud analytics"),
            ("/alerts/", "Risk alerts"),
            ("/model/performance", "Model performance"),
            ("/profile/", "Profile & settings"),
        ]
        for path, text in routes:
            response = page.goto(f"{BASE_URL}{path}", wait_until="networkidle")
            ensure(response is not None and response.status == 200, f"Route failed: {path}")
            ensure(text.lower() in page.locator("body").inner_text().lower(), f"Page text missing for {path}")
            if path == "/analytics/":
                page.wait_for_function(
                    "window.Chart && window.Chart.getChart(document.getElementById('trendChart'))",
                    timeout=15_000,
                )

        response = page.goto(BASE_URL, wait_until="networkidle")
        ensure(response is not None and response.status == 200, "Dashboard did not reload")
        page.screenshot(path=str(SCREENSHOT_DIR / "dashboard-desktop.png"), full_page=True)

        page.set_viewport_size({"width": 390, "height": 844})
        page.reload(wait_until="networkidle")
        dimensions = page.evaluate(
            "({viewport: window.innerWidth, document: document.documentElement.scrollWidth})"
        )
        ensure(
            dimensions["document"] <= dimensions["viewport"],
            f"Mobile layout overflows horizontally: {dimensions}",
        )
        page.locator("[data-menu-toggle]").click()
        ensure(page.locator("#sidebar.open").count() == 1, "Mobile navigation did not open")
        page.locator("[data-menu-toggle]").click()
        page.screenshot(path=str(SCREENSHOT_DIR / "dashboard-mobile.png"), full_page=True)

        browser.close()

    ensure(not page_errors, f"Browser JavaScript errors: {page_errors}")
    print("Browser smoke check passed: registration, model analysis, routes, charts, and mobile navigation.")
    print(f"Screenshots: {SCREENSHOT_DIR}")


if __name__ == "__main__":
    main()
