"""The LLM tab opens on the Popular models collection: five much-uploaded oMLX models, one per size step, with their llama.cpp and
metered runs, without context sweeps or clusters, and far fewer points than Every model and context. Model chips
count what a click would show (not just the popular models) and override the popular filter once the user narrows the models."""
import asyncio, os, pathlib
HERE=pathlib.Path(__file__).resolve().parent
INDEX=(HERE.parent/'index.html').as_uri()
CHROME=os.environ.get('CHROME','/usr/bin/google-chrome')
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(executable_path=CHROME if os.path.exists(CHROME) else None,args=['--no-sandbox'])
        pg=await b.new_page(viewport={'width':1360,'height':1100}); errs=[]
        pg.on('pageerror',lambda e:errs.append(str(e)))
        E=pg.evaluate
        def need(c,msg):
            if not c: errs.append(msg)
        await pg.goto(INDEX+'#llm'); await pg.wait_for_timeout(800)
        need(await E("S.lmod")=='pop' and await E("document.getElementById('lmod').value")=='pop','opens on Popular models')
        n_pop=await E("S.pts.length")
        models=set(await E("[...new Set(S.pts.map(p=>mkey(p.r)))]"))
        print('popular',n_pop,len(models))
        need(await E("[...POP].every(m=>S.pts.some(p=>mkey(p.r)===m))"),'every popular model is shown')
        need(await E("S.pts.every(p=>p.r.set!=='sweep'&&p.r.set!=='cluster')"),'no context sweeps or clusters in Popular models')
        need(await E("ALL.filter(r=>r.w==='llm'&&!r.est&&POP.has(mkey(r))).every(r=>S.pts.some(p=>p.r===r))"),'metered runs of the popular models are shown')
        need(await E("S.pts.every(p=>POP.has(mkey(p.r)))"),'only popular models')
        need(len(models)<=6,f'at most six model keys by default ({sorted(models)})')
        need(await E("S.pts.filter(p=>/^omlx/.test(p.r.set||'')).every(p=>POP.has(mkey(p.r)))"),'only popular oMLX models')
        need(await E("+document.querySelector('[data-maker=\"Mistral\"] .n').textContent")>0,'maker chips count what a click shows')
        await pg.select_option('#lmod',''); await pg.wait_for_timeout(1000)
        n_all=await E("S.pts.length"); print('every model',n_all)
        need(n_pop*8<n_all,f'popular view should be much lighter ({n_pop} vs {n_all})')
        await pg.select_option('#lmod','pop'); await pg.wait_for_timeout(1000)
        await pg.click('[data-maker="Mistral"]'); await pg.wait_for_timeout(1000)
        need(await E("S.pts.length>0&&S.pts.every(p=>makerOf(mkey(p.r))==='Mistral')"),'a maker click shows that maker even outside the popular list')
        print('errors',errs); await b.close()
asyncio.run(main())
