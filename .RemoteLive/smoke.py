"""Run from the Go smoke test with both local game servers available."""
import asyncio,sys,os
from pathlib import Path
from playwright.async_api import async_playwright

async def main():
    out=Path(os.environ['LOCALAPPDATA'])/'RemoteLive'
    async with async_playwright() as pw:
        browser=await pw.chromium.launch(channel='chrome',headless=True)
        page=await browser.new_page(viewport={'width':390,'height':844},has_touch=True,is_mobile=True)
        page.on('pageerror',lambda e: print('Page error',e))
        await page.goto(sys.argv[1])
        await page.wait_for_selector('.state[data-state]')
        await page.screenshot(path=out/'home.png')
        menu=await browser.new_page(viewport={'width':390,'height':844},has_touch=True,is_mobile=True)
        await menu.goto(sys.argv[1])
        for game in ('party','brain'):
            await page.locator(f'a[href="/{game}"]').tap()
            await page.wait_for_url('**/'+game)
            await menu.wait_for_selector(f'a[href="/{game}"] .state:is([data-state="starting"],[data-state="playing"])',timeout=12000)
            await menu.screenshot(path=out/(game+'-status.png'))
            await page.wait_for_function('!waiting && frameId > 25',timeout=330000)
            print(game,await page.evaluate('[frameId,canvas.width,canvas.height]'),flush=True)
            await menu.wait_for_selector(f'a[href="/{game}"] .state[data-state="playing"]',timeout=12000)
            await page.screenshot(path=out/(game+'.png'))
            if game=='party':
                await page.touchscreen.tap(96,525)
                await page.wait_for_timeout(900)
                await page.screenshot(path=out/'football.png')
                # The pitch artwork in the setup page and the pitch in a match are green.
                async def green(x,y):
                    return await page.evaluate("""([x,y])=>{
                        const [r,g,b]=ctx.getImageData(x,y,1,1).data
                        return g>r*1.12 && g>b*1.12
                    }""",[x,y])
                assert await green(425,310), 'Football setup did not open'
                await page.touchscreen.tap(190,700)
                await page.wait_for_timeout(2700)
                await page.screenshot(path=out/'match.png')
                assert await green(285,330), 'Football pitch did not load'
                await page.touchscreen.tap(60,129)
                await page.wait_for_timeout(700)
                await page.screenshot(path=out/'back.png')
            else:
                cdp=await page.context.new_cdp_session(page)
                for phase,x in [('touchStart',195),('touchMove',138),('touchMove',109),('touchEnd',0)]:
                    await cdp.send('Input.dispatchTouchEvent',dict(type=phase,touchPoints=[dict(x=x,y=610)] if x else []))
                    await page.wait_for_timeout(120)
                await page.wait_for_timeout(600)
                await page.screenshot(path=out/'drag.png')
            await page.wait_for_timeout(5500)
            await page.locator('#home').tap()
            await page.wait_for_url(sys.argv[1]+'/')
            await page.wait_for_selector(f'a[href="/{game}"] .state[data-state="ready"]',timeout=12000)
            await page.screenshot(path=out/'ready.png')
        await browser.close()
asyncio.run(main())
