import os
from playwright.sync_api import sync_playwright, expect

with sync_playwright() as p:
    browser = p.chromium.launch()
    for width, height in [(1440, 900), (390, 844)]:
        page = browser.new_page(viewport={"width": width, "height": height})
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.goto("http://127.0.0.1:8000/", wait_until="networkidle")
        page.locator("#username").fill("ci-admin")
        page.locator("#password").fill(os.environ["CI_ADMIN_PASSWORD"])
        with page.expect_response(lambda r: r.url.endswith("/auth/login")) as response:
            page.get_by_role("button", name="Sign in").click()
        assert response.value.ok
        result = page.request.get("http://127.0.0.1:8000/health")
        assert result.ok
        page.wait_for_load_state("networkidle")
        page.screenshot(path=f"release-browser-{width}.png", full_page=True)
        assert not errors, errors
        page.close()
    browser.close()
