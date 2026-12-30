"""Regression: captions describe the chart axes and model-matched table ratios."""
import asyncio
import os
import pathlib

from playwright.async_api import async_playwright

INDEX = (pathlib.Path(__file__).resolve().parent.parent / "index.html").as_uri()
CHROME = os.environ.get("CHROME", "/usr/bin/google-chrome")


async def main():
    errors = []
    async with async_playwright() as p:
        browser = await p.chromium.launch(
            executable_path=CHROME if os.path.exists(CHROME) else None,
            args=["--no-sandbox"],
        )
        for width in (1360, 390):
            page = await browser.new_page(
                viewport={"width": width, "height": 1000}, reduced_motion="reduce"
            )
            page.on("pageerror", lambda e: errors.append(str(e)))
            await page.goto(INDEX + "#cpu-all")
            await page.click('.tab[data-w="cpu-all"]')
            await page.select_option("#base", "M4|Mac mini")
            await page.click('#pvb [data-pv="eff"]')
            assert await page.locator("#basel").inner_text() == "Relative to"
            selected = await page.locator("#base").input_value()
            ratio_count = await page.evaluate("visible().filter(r=>relOf(r)).length")
            assert ratio_count > 0
            await page.click('#pvb [data-pv="pow"]')
            assert await page.evaluate("G.PV && G.k === 1")
            if await page.locator("#basel").inner_text() != "Baseline":
                errors.append(f"{width}: absolute power axes still labelled Relative to")
            if not await page.locator("#basex").is_visible() or "absolute" not in await page.locator("#basex").inner_text():
                errors.append(f"{width}: absolute power explanation missing")
            assert await page.locator("#base").input_value() == selected
            assert await page.evaluate("visible().filter(r=>relOf(r)).length") == ratio_count
            await page.click('#pvb [data-pv="eff"]')
            assert await page.locator("#basel").inner_text() == "Relative to"

            await page.click('.tab[data-w="llm"]')
            await page.select_option("#lmod", "pop")
            await page.select_option("#base", "Ampere AmpereOne A192-32X|")
            assert await page.evaluate("visible().filter(r=>relOf(r)).length") == 0
            if "no reading" not in await page.locator("#wnote").inner_text():
                errors.append(f"{width}: no-match explanation absent for popular models")
            # A matrix hover previews another baseline for the plot but does
            # not rebuild the table. The table's explanatory note stays tied
            # to the selected baseline, not this temporary preview.
            await page.evaluate("S.preview={chip:'M4',dev:null};render()")
            assert "no reading" in await page.locator("#wnote").inner_text()
            await page.evaluate("S.preview=null;render()")
            await page.select_option("#lmod", "")
            await page.locator('.mkp:has([data-maker="DeepSeek"]) .mkx').click()
            await page.locator('[data-model="DeepSeek R1 671B"]').click()
            assert await page.evaluate("visible().length") == 2
            assert await page.evaluate("visible().filter(r=>relOf(r)).length") == 2
            assert await page.evaluate("G.k === 1")
            assert await page.locator("#table thead button").filter(has_text="vs baseline").count() == 1
            if "no reading" in await page.locator("#wnote").inner_text():
                errors.append(f"{width}: matching DeepSeek rows contradicted by no-reading note")
            await page.select_option("#base", "")
            assert await page.locator("#table thead button").filter(has_text="vs baseline").count() == 0
            assert "Not shown against" not in await page.locator("#wnote").inner_text()
            await page.close()
        await browser.close()
    print("errors", errors)
    assert not errors


asyncio.run(main())
