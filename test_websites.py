import pytest
from playwright.sync_api import Page

WEBSITES = [
    "https://www.buildingworld.ai/",
    "https://www.studioworld.ai/",
]

@pytest.mark.parametrize("url", WEBSITES)
def test_page_loads_successfully(page: Page, url: str):
    """Checks that the site returns HTTP 200 and loads within timeout."""
    response = page.goto(url, wait_until="networkidle", timeout=60000)
    assert response is not None, f"No response received from {url}"
    assert response.status == 200, f"Expected 200, got {response.status} for {url}"
    assert page.title().strip() != "", f"Page title is empty for {url}"


@pytest.mark.parametrize("url", WEBSITES)
def test_no_console_or_page_errors(page: Page, url: str):
    """Captures JavaScript console errors and uncaught page exceptions."""
    console_errors = []
    page_errors = []

    page.on("console", lambda msg: console_errors.append(msg.text) if msg.type == "error" else None)
    page.on("pageerror", lambda err: page_errors.append(str(err)))

    page.goto(url, wait_until="networkidle", timeout=60000)

    assert not console_errors, f"Console errors on {url}: {console_errors}"
    assert not page_errors, f"Page errors on {url}: {page_errors}"


@pytest.mark.parametrize("url", WEBSITES)
def test_images_loaded(page: Page, url: str):
    """Verifies that all visible <img> elements loaded properly."""
    page.goto(url, wait_until="networkidle", timeout=60000)

    broken_images = page.evaluate("""() => {
        return Array.from(document.querySelectorAll('img'))
            .filter(img => !img.complete || img.naturalWidth === 0)
            .map(img => img.src || img.alt || 'unnamed-image');
    }""")

    assert not broken_images, f"Broken images on {url}: {broken_images}"


@pytest.mark.parametrize("url", WEBSITES)
def test_internal_links_not_broken(page: Page, url: str):
    """Checks the first 20 unique http/https links for 4xx/5xx errors."""
    page.goto(url, wait_until="networkidle", timeout=60000)

    links = page.evaluate("""() => {
        const hrefs = Array.from(document.querySelectorAll('a[href]'))
            .map(a => a.href)
            .filter(h => h.startsWith('http://') || h.startsWith('https://'));
        return [...new Set(hrefs)].slice(0, 20);
    }""")

    broken_links = []
    for link in links:
        try:
            resp = page.request.head(link, timeout=10000)
            if resp.status >= 400:
                broken_links.append((link, resp.status))
        except Exception as e:
            broken_links.append((link, str(e)))

    assert not broken_links, f"Broken links on {url}: {broken_links}"


@pytest.mark.parametrize("url", WEBSITES)
def test_mobile_no_horizontal_overflow(page: Page, url: str):
    """Checks basic mobile responsiveness (390x844 viewport)."""
    page.set_viewport_size({"width": 390, "height": 844})
    page.goto(url, wait_until="networkidle", timeout=60000)

    overflow = page.evaluate(
        "() => document.documentElement.scrollWidth > document.documentElement.clientWidth"
    )
    assert not overflow, f"Horizontal overflow detected on mobile view for {url}"