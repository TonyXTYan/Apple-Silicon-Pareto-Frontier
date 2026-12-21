"""oMLX sets added on 2026-12-21 (every remaining base model with a plain 4-bit MLX build on eight chips or more): each set exists with
one speed-measured point per chip and the expected chip count, sits in the expected set ('omlxq' small from llm6.py, 'omlxl' mid-size and
large from llm5.py), uses the chip's Llama 2 7B power estimate, falls under the expected maker chip and size chip, appears in its
Collection-menu entry, and cites the oMLX run pages it comes from."""
import asyncio, os, pathlib
HERE=pathlib.Path(__file__).resolve().parent
INDEX=(HERE.parent/'index.html').as_uri()
CHROME=os.environ.get('CHROME','/usr/bin/google-chrome')
from playwright.async_api import async_playwright
# model -> (chips, set, maker, size chip)
NEW={'Llama 3.1 8B (oMLX)':(17,'omlxq','Llama','M'),'Llama 3 8B (oMLX)':(8,'omlxq','Llama','M'),'Mistral 7B (oMLX)':(11,'omlxq','Mistral','M'),
 'Ministral 3 8B (oMLX)':(8,'omlxq','Mistral','M'),'Qwen3 4B 4-bit (oMLX)':(17,'omlxq','Qwen','S'),'Qwen3 8B 4-bit (oMLX)':(18,'omlxq','Qwen','M'),
 'Qwen2.5 7B (oMLX)':(17,'omlxq','Qwen','M'),'Qwen2.5 1.5B (oMLX)':(8,'omlxq','Qwen','XS'),'Qwen2.5-Coder 7B (oMLX)':(19,'omlxq','Qwen','M'),
 'Qwen2.5-Coder 1.5B (oMLX)':(11,'omlxq','Qwen','XS'),'Qwen2.5-VL 7B (oMLX)':(14,'omlxq','Qwen','M'),'Qwen3-VL 8B (oMLX)':(17,'omlxq','Qwen','M'),
 'Qwen3-VL 4B (oMLX)':(15,'omlxq','Qwen','S'),'DeepSeek R1 0528 Qwen3 8B (oMLX)':(18,'omlxq','DeepSeek','M'),'DeepSeek R1 7B (oMLX)':(14,'omlxq','DeepSeek','M'),
 'Granite 4.1 8B (oMLX)':(13,'omlxq','Granite','M'),'Ornith 1.5 9B (oMLX)':(17,'omlxq','Ornith','M'),'LFM2.5 8B-A1B (oMLX)':(17,'omlxq','LFM','M'),
 'LFM3 1.7B (oMLX)':(14,'omlxq','LFM','XS'),'LFM2.5 1.2B (oMLX)':(12,'omlxq','LFM','XS'),'SmolLM3 3B (oMLX)':(9,'omlxq','SmolLM','S'),
 'Phi-4-mini-reasoning 3.8B (oMLX)':(9,'omlxq','Phi','S'),
 'Muse-Glimmer 30B (oMLX)':(14,'omlxl','Muse','L'),'Muse-Glimmer 1.5 30B (oMLX)':(16,'omlxl','Muse','L'),'LFM2.5 24B-A2B (oMLX)':(15,'omlxl','LFM','L'),
 'Nemotron 3.5 Lightning 30B-A3B (oMLX)':(16,'omlxl','Nemotron','L'),'Nemotron 3 Nano 30B-A3B (oMLX)':(16,'omlxl','Nemotron','L'),
 'Qwen3-VL 30B-A3B (oMLX)':(14,'omlxl','Qwen','L'),'Qwen2.5-Coder 14B (oMLX)':(19,'omlxl','Qwen','L'),'Inkling 2 Mini 26B-A3B (oMLX)':(14,'omlxl','Inkling','L'),
 'gpt-oss 120B (oMLX)':(8,'omlxl','gpt-oss','XL'),'Llama 3.3 70B (oMLX)':(10,'omlxl','Llama','XL'),'DeepSeek R1 70B (oMLX)':(8,'omlxl','DeepSeek','XL'),
 'Qwen3-Next 80B-A3B (oMLX)':(10,'omlxl','Qwen','XL'),'Qwen3-Coder-Next 80B-A3B (oMLX)':(11,'omlxl','Qwen','XL'),'Qwen3.8 Flash Next 125B-A6B (oMLX)':(8,'omlxl','Qwen','XL')}
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(executable_path=CHROME if os.path.exists(CHROME) else None,args=['--no-sandbox'])
        pg=await b.new_page(viewport={'width':1360,'height':1100}); errs=[]
        pg.on('pageerror',lambda e:errs.append(str(e)))
        await pg.goto(INDEX); await pg.wait_for_timeout(400); await pg.evaluate("document.querySelector('.tab[data-w=\"llm\"]').click()"); await pg.wait_for_timeout(200)
        await pg.select_option('#lmod',''); await pg.wait_for_timeout(250)  # the every-model collection (the page opens on popular models)
        names=list(NEW)
        r=await pg.evaluate("""names=>{const ll={};for(const r of ALL)if(r.w==='llm'&&r.model==='Llama 2 7B Q4_0'&&r.src==='llamacpp')ll[r.chip]=r.p;
          const out={};for(const m of names){const v=ALL.filter(r=>r.w==='llm'&&r.model===m);
            out[m]={n:v.length,chips:new Set(v.map(r=>r.chip)).size,sets:[...new Set(v.map(r=>r.set))],mk:[...new Set(v.map(r=>makerOf(mkey(r))))],
              size:[...new Set(v.map(r=>psize(r)))],pe:v.every(r=>r.pe&&r.est&&r.plo&&/oMLX/.test(r.note)&&r.p===ll[r.chip]),
              src:[...new Set(v.map(r=>r.src))],url:v.length?(DATA.sources[v[0].src]||{}).url||'':''}}
          return out}""",names)
        for m,(n,st,mk,sz) in NEW.items():
            v=r[m]
            if v['n']!=n or v['chips']!=n: errs.append(f"{m}: {v['n']} points on {v['chips']} chips, expected {n}")
            if v['sets']!=[st]: errs.append(f"{m}: set {v['sets']}, expected {st}")
            if v['mk']!=[mk]: errs.append(f"{m}: maker {v['mk']}, expected {mk}")
            if v['size']!=[sz]: errs.append(f"{m}: size chip {v['size']}, expected {sz}")
            if not v['pe']: errs.append(m+': a point is not speed measured with the 7B power estimate')
            if len(v['src'])!=1 or not v['url'].startswith('https://omlx.ai/benchmarks/performance?model='): errs.append(f"{m}: source {v['src']} {v['url']}")
        print({m:(v['n'],v['mk'][0] if v['mk'] else None,v['size']) for m,v in r.items()})
        # each Collection entry shows its new models
        for sv in ('omlxq','omlxl'):
            await pg.select_option('#lmod','set:'+sv); await pg.wait_for_timeout(250)
            got=set(await pg.evaluate("names=>[...new Set(S.pts.filter(p=>names.includes(p.r.model)).map(p=>p.r.model))]",names))
            want={m for m,v in NEW.items() if v[1]==sv}
            if got!=want: errs.append(f'set:{sv}: missing {sorted(want-got)}, extra {sorted(got-want)}')
        print('errors',errs); await b.close()
asyncio.run(main())
