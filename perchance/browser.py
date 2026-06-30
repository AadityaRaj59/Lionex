from playwright.async_api import async_playwright

playwright = None
browser = None
context = None
page = None


async def get_page():
    global playwright, browser, context, page

    if page:
        return page

    playwright = await async_playwright().start()

    browser = await playwright.chromium.launch(
        headless=False
    )

    context = await browser.new_context()

    page = await context.new_page()

    await page.goto(
        "https://perchance.org/ai-text-to-image-generator",
        wait_until="networkidle"
    )

    print("Perchance Ready")

    return page


async def close_browser():
    global playwright, browser, context

    if context:
        await context.close()

    if browser:
        await browser.close()

    if playwright:
        await playwright.stop()
