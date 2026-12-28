"""Run from the Go smoke test with the local game servers available."""
import asyncio,sys,os,json
from pathlib import Path
from playwright.async_api import async_playwright

async def check_audio(page, game):
    # Check actual Web Audio scheduling, even in scenes with no sound assets.
    await page.evaluate("""() => {
        window.soundStats = {blocks:0, peak:0}
        const start = AudioBufferSourceNode.prototype.start
        AudioBufferSourceNode.prototype.start = function(...args) {
            for (const sample of this.buffer.getChannelData(0))
                soundStats.peak = Math.max(soundStats.peak, Math.abs(sample))
            soundStats.blocks++
            return start.apply(this,args)
        }
    }""")
    button = page.locator('#sound')
    if await button.get_attribute('aria-pressed') != 'true':
        await button.tap()
    await page.wait_for_function('soundStats.blocks >= 3', timeout=10000)
    await button.tap()
    await page.wait_for_selector('#sound[aria-pressed=false]', timeout=3000)
    count = await page.evaluate('soundStats.blocks')
    await page.wait_for_timeout(350)
    assert await page.evaluate('soundStats.blocks') == count, game+' did not mute'
    await button.tap()
    await page.wait_for_function('n => soundStats.blocks > n', arg=count, timeout=10000)
    print(game, 'audio', await page.evaluate('soundStats'), flush=True)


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
        games=json.loads(Path(__file__).with_name('games.json').read_text())
        selected=os.getenv('REMOTELIVE_TEST_GAMES')
        for game in selected.split(',') if selected else games:
            if game not in games:
                raise ValueError(f'Unknown game {game}')
            await page.locator(f'a[href="/{game}"]').tap()
            await page.wait_for_url('**/'+game)
            landscape = games[game].get('landscape')
            if landscape:
                await page.set_viewport_size({'width':844,'height':390})
            await menu.wait_for_selector(f'a[href="/{game}"] .state:is([data-state="waiting"],[data-state="starting"],[data-state="playing"])',timeout=30000)
            await menu.screenshot(path=out/(game+'-status.png'))
            await page.wait_for_function("(!waiting && frameId > 25) || document.body.innerText.includes('Unity kon het spel niet starten')",timeout=530000)
            assert await page.evaluate('!waiting && frameId > 25'), game+' failed to start Unity'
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
            elif game=='brain':
                cdp=await page.context.new_cdp_session(page)
                for phase,x in [('touchStart',195),('touchMove',138),('touchMove',109),('touchEnd',0)]:
                    await cdp.send('Input.dispatchTouchEvent',dict(type=phase,touchPoints=[dict(x=x,y=610)] if x else []))
                    await page.wait_for_timeout(120)
                await page.wait_for_timeout(600)
                await page.screenshot(path=out/'drag.png')
            elif game=='wordfitt':
                # A warm session can still be on the board. Start from the menu when visible.
                if await page.evaluate('ctx.getImageData(70,450,1,1).data[0] > 230'):
                    await page.touchscreen.tap(190,400)
                await page.wait_for_function('ctx.getImageData(110,530,1,1).data[0] > 210',timeout=8000)
                selected = """() => {
                    const pixels = ctx.getImageData(52,612,64,60).data
                    let green = 0
                    for(let i=0;i<pixels.length;i+=4)
                        if(pixels[i]<100 && pixels[i+1]>145 && pixels[i+1]>pixels[i+2]) green++
                    return green > 1000
                }"""
                if await page.evaluate(selected):
                    await page.touchscreen.tap(60,540)
                    await page.wait_for_function('() => !('+selected+')()',timeout=5000)
                await page.touchscreen.tap(195,705)
                await page.wait_for_timeout(2500)
                await page.screenshot(path=out/'wordfitt-roll.png')
                await page.touchscreen.tap(60,540)
                await page.wait_for_function(selected,timeout=6000)
                await page.screenshot(path=out/'wordfitt-letter.png')
            else:
                await page.wait_for_timeout(1600)
                await page.screenshot(path=out/(game+'-before.png'))
                if game=='driftgear':
                    startButton="""() => {
                        const [r,g,b] = ctx.getImageData(165,600,1,1).data
                        return r>210 && g>80 && g<180 && b<100
                    }"""
                    if await page.evaluate(startButton):
                        await page.touchscreen.tap(194,512)
                        await page.wait_for_function('() => !('+startButton+')()',timeout=10000)
                        await page.wait_for_timeout(1700)
                # A short drag in the play area exercises down, move and release.
                cdp=await page.context.new_cdp_session(page)
                for phase,x in [('touchStart',185),('touchMove',210),('touchMove',244),('touchEnd',0)]:
                    await cdp.send('Input.dispatchTouchEvent',dict(type=phase,touchPoints=[dict(x=x+227 if landscape else x,y=195 if landscape else 429)] if x else []))
                    await page.wait_for_timeout(130)
                await page.wait_for_timeout(1000)
                await page.screenshot(path=out/(game+'-after.png'))
                assert await page.evaluate('''() => {
                    const pixels=ctx.getImageData(0,0,canvas.width,canvas.height).data
                    const colors=new Set()
                    for(let i=0;i<pixels.length;i+=388)
                        colors.add((pixels[i]>>4)*256+(pixels[i+1]>>4)*16+(pixels[i+2]>>4))
                    return colors.size>8
                }'''), game+' has no recognizable frame'
            await check_audio(page,game)
            await page.wait_for_timeout(5500)
            await page.locator('#home').tap()
            await page.wait_for_url(sys.argv[1]+'/')
            if landscape:
                await page.set_viewport_size({'width':390,'height':844})
            await page.wait_for_selector(f'a[href="/{game}"] .state[data-state="ready"]',timeout=12000)
            await page.screenshot(path=out/'ready.png')
        await browser.close()
asyncio.run(main())
