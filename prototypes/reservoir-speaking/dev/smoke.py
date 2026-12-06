import asyncio,sys,pathlib
PAGE=(pathlib.Path(__file__).resolve().parent.parent/'reservoir-speaking.html').as_uri()
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(args=["--use-fake-ui-for-media-stream","--use-fake-device-for-media-stream"])
        errs=[]
        for w,name in [(1280,'desk'),(390,'phone')]:
            pg=await b.new_page(viewport={'width':w,'height':900})
            pg.on('pageerror',lambda e:errs.append(str(e)))
            pg.on('console',lambda m:errs.append('console:'+m.text) if m.type=='error' else None)
            await pg.goto(PAGE)
            await pg.wait_for_timeout(6000)
            print(name,'note:',await pg.inner_text('#trainnote'))
            print(name,'status:',await pg.inner_text('#status'))
            if name=='desk':
                await pg.click('#mic'); await pg.wait_for_timeout(3000)
                print('mic on:',await pg.get_attribute('#mic','class'),'| status',await pg.inner_text('#status'))
                # pad disturbance
                box=await pg.locator('#pad').bounding_box()
                await pg.mouse.move(box['x']+20,box['y']+20);await pg.mouse.down()
                for i in range(40):
                    await pg.mouse.move(box['x']+20+(i%10)*25,box['y']+20+(i%5)*15);await pg.wait_for_timeout(50)
                await pg.mouse.up();await pg.wait_for_timeout(3000)
            txt=await pg.inner_text('#tape')
            print(name,'tape chars',len(txt),'\n',txt[-500:])
            await pg.screenshot(path=f'shot_{name}.png',full_page=False)
            sw=await pg.evaluate('document.documentElement.scrollWidth')
            print(name,'scrollWidth',sw)
        print('ERRORS',errs)
        await b.close()
asyncio.run(main())
