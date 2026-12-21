"""Rows from news.py (news_rows.json): the MacBook Pro 14 M6 and the MacBook Pro 14 PROLED XDR (M5 Pro) are measured points on the
Cinebench 2024 tabs and in Cyberpunk 2077 (wall power, efficiency-chart frame rate), speed-measured points with borrowed power in
Baldur's Gate 3, AC Shadows, Geekbench 6 and Cinebench 2026, carry Apple's environmental-report figures in the tooltip, and cite
their sources; the EPYC 9976 SPECpower result is a measured server point; the M6 matrix CPU cells now come from the MacBook Pro."""
import asyncio, json, os, pathlib
HERE=pathlib.Path(__file__).resolve().parent
INDEX=(HERE.parent/'index.html').as_uri()
CHROME=os.environ.get('CHROME','/usr/bin/google-chrome')
from playwright.async_api import async_playwright
J=json.load(open(HERE.parent/'news_rows.json'))
URLS={v['url'] for v in J['sources'].values()}|{r['url'] for r in J['specpower']}
async def pick(pg,box,v):
    if await pg.locator(f'#{box} [role=radio]').count(): await pg.click(f'#{box} [data-opt="{v}"]'); return
    if await pg.locator(f'#{box} .showall.on').count(): await pg.click(f'#{box} .showall')
    if v!='': await pg.click(f'#{box} [data-opt="{v}"]')
PT="""([c,d])=>S.pts.filter(p=>p.r.chip===c&&p.r.dev===d).map(p=>({x:p.r.x,p:p.r.p,e:p.r.e,est:!!p.r.est,pe:!!p.r.pe,q:p.r.q,game:p.r.game||'',bm:p.r.bm||'',url:(SRC[p.r.src]||{}).url||''}))"""
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(executable_path=CHROME if os.path.exists(CHROME) else None,args=['--no-sandbox'])
        pg=await b.new_page(viewport={'width':1360,'height':1100}); errs=[]
        pg.on('pageerror',lambda e:errs.append(str(e)))
        await pg.goto(INDEX); await pg.wait_for_timeout(400)
        for m in J['machines']:
            c,d=m['chip'],m['dev']
            for tab,k in (('cpu-all','multi'),('cpu-one','single')):
                await pg.click(f'.tab[data-w="{tab}"]'); await pg.wait_for_timeout(250); await pg.select_option('#base','')
                for bm in ('Cinebench 2024','Geekbench 6','Cinebench 2026'):
                    await pick(pg,'lbmw',bm); await pg.wait_for_timeout(250)
                    got=await pg.evaluate(PT,[c,d]); print(tab,bm,d,got and {k2:v for k2,v in got[0].items() if k2!='url'})
                    if len(got)!=1: errs.append(f'{tab} {bm} {d}: {len(got)} points'); continue
                    g=got[0]
                    if bm=='Cinebench 2024':
                        cb=m['cinebench2024'][k]
                        if g['x']!=cb['score'] or g['p']!=cb['p'][0] or g['est'] or g['q']!='A': errs.append(f'{tab} {d}: Cinebench 2024 should be measured {cb["score"]} at {cb["p"][0]} W, got {g}')
                    else:
                        want=[x['value'] for x in m['cpubench'] if x['w']==tab and x['bm']==bm]
                        if [g['x']]!=want or not (g['est'] and g['pe']): errs.append(f'{tab} {bm} {d}: expected est+pe {want}, got {g}')
                    if g['url'] not in URLS: errs.append(f'{tab} {bm} {d}: source {g["url"]} not from news_rows.json')
            # games: Cyberpunk measured on the efficiency basis, the other two with the Cyberpunk power borrowed
            await pg.click('.tab[data-w="gpu"]'); await pg.wait_for_timeout(300); await pick(pg,'lgamew',''); await pg.wait_for_timeout(300)
            got={g['game']:g for g in await pg.evaluate(PT,[c,d])}; print('games',d,{k2:(v['x'],v['p'],v['est']) for k2,v in got.items()})
            cp=got.get('Cyberpunk 2077')
            if not cp or cp['est'] or abs(cp['x']-m['cyberpunk']['eff']*m['cyberpunk']['p'][0])>0.01 or cp['p']!=m['cyberpunk']['p'][0]: errs.append(f'{d}: Cyberpunk row wrong {cp}')
            for g,name in (('bg3',"Baldur's Gate 3"),('acs',"Assassin's Creed Shadows")):
                r=got.get(name); want=[x['fps'] for x in m['games'] if x['game']==g]
                if not r or [r['x']]!=want or not (r['est'] and r['pe']) or r['p']!=m['cyberpunk']['p'][0]: errs.append(f'{d} {name}: {r} expected {want} fps at the Cyberpunk power')
            # Apple's figures in the tooltip
            await pg.click('.tab[data-w="cpu-all"]'); await pg.wait_for_timeout(250); await pick(pg,'lbmw','Cinebench 2024'); await pg.wait_for_timeout(250)
            tip=await pg.evaluate("""([c,d])=>{const p=S.pts.find(p=>p.r.chip===c&&p.r.dev===d);pin(p.r);showTip(p,'hover');return document.getElementById('tip').innerText}""",[c,d])
            a=m['apple']; line=[l for l in tip.split('\n') if l.startswith('Apple')]; print('apple',d,line)
            for s in (f"idle {a['idle_display_on_w']:g} W (display on",f"{a['adapter_w']:g} W adapter",f"{a['battery_wh']:g} Wh battery"):
                if s not in tip: errs.append(f'{d}: tooltip lacks "{s}"')
        # SPECpower: the EPYC 9976 is a measured server point
        await pick(pg,'lbmw','SPECpower_ssj2008'); await pg.wait_for_timeout(800)
        r=await pg.evaluate("S.pts.filter(p=>p.r.chip==='AMD EPYC 9976').map(p=>({x:p.r.x,p:p.r.p,est:!!p.r.est,form:p.r.form,url:SRC[p.r.src].url}))"); print('EPYC 9976',r)
        sp=J['specpower'][0]
        if len(r)!=1 or r[0]['est'] or r[0]['form']!='server' or r[0]['p']!=sp['p_wall_w'] or abs(r[0]['x']-sp['x']/1000)>0.06 or r[0]['url']!=sp['url']: errs.append(f'EPYC 9976 SPECpower point wrong: {r}')
        # matrix: the M6 CPU cells now come from the MacBook Pro 14 (higher measured efficiency than the Mac mini); Cyberpunk stays on the Mac mini
        await pg.click('.tab[data-w="all"]'); await pg.wait_for_timeout(300)
        mm=await pg.evaluate("(()=>{const m=MROWS.find(m=>m.c==='M6');return m?Object.fromEntries(m.cells.map(x=>[x.k,x.r?x.r.dev:null])):null})()"); print('matrix M6',mm)
        if not mm or mm.get('cpu-all')!='MacBook Pro 14' or mm.get('cpu-one')!='MacBook Pro 14' or mm.get('gpu')!='Mac mini': errs.append(f'matrix M6 cells {mm}')
        if await pg.evaluate("[...document.querySelectorAll('#matrix td.cell')].some(td=>/ssj/.test(td.textContent+td.title))"): errs.append('matrix picked up SPECpower units')
        print('errors',errs); await b.close()
asyncio.run(main())
