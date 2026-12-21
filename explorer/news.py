"""-> data24.json  New measured data found 2026-11-21 to 2026-12-21, from news_rows.json (every value with the URL it was read from):
- Two Apple laptops Notebookcheck reviewed with wall power (external monitor) that the page did not carry: the MacBook Pro 14 M6
  (26 November 2026) and the MacBook Pro 14 PROLED XDR with the 18-core M5 Pro (5 November 2026). Measured rows as gen_data.py
  builds them: Cinebench 2024 all-core and single-thread (score over average wall power, the bar from minimum to maximum) and
  Cyberpunk 2077 1080p ultra (Notebookcheck's efficiency-chart fps per watt and the run's wall power).
- Their Baldur's Gate 3 and AC Shadows frame rates with the Cyberpunk power borrowed by games.py's rule, and their Geekbench 6.7
  and Cinebench 2026 scores with power borrowed by cpubench.py's rules (est + pe).
- Apple's published figures for both (environmental report idle, sleep and off at 115 V; adapter and battery), as model.py
  builds laptop entries.
- One SPECpower_ssj2008 result published since the November research (EPYC 9976, 1 December 2026), as server.py builds them.
What was searched for and not found is in `not_found` of the rows file."""
import json, math, re
D=json.load(open('data23.json')); J=json.load(open('news_rows.json'))
for k,v in J['sources'].items(): assert k not in D['sources'],k; D['sources'][k]=dict(v)
NBC='Notebookcheck measures the whole machine at the wall with an external monitor (internal display off); the bar is the minimum to maximum over the run.'
rows=[]; est=[]; apple=[]
# ---- measured rows (gen_data.py conventions)
for m in J['machines']:
    assert not any(r['chip']==m['chip'] and r['dev']==m['dev'] for r in D['rows']+D['est']),m['dev']
    base=dict(chip=m['chip'],dev=m['dev'],tier=m['tier'],form=m['form'])
    cb=m['cinebench2024']; m['cb']={}
    for w,k in (('cpu-all','multi'),('cpu-one','single')):
        c=cb[k]; S=c['score']; P0,P1,P2=c['p']; e=S/P0
        r=dict(w=w,**base,x=float(S),xlo=float(S),xhi=float(S),e=round(e,3),elo=round(e*P0/P2,3),ehi=round(e*P0/P1,3),p=P0,plo=P1,phi=P2,
               bench='Cinebench 2024',resc=False,raw=S,src=cb['src'],q='A',gen=m['gen'],
               note=f"Measured by Notebookcheck on a {m['unit']}: {S:,} points at {P0:g} W ({P1:g} to {P2:g} W). {NBC} {m['note']}")
        rows.append(r); m['cb'][w]=r
    c=m['cyberpunk']; P0,P1,P2=c['p']; e=c['eff']
    r=dict(w='gpu',**base,x=round(e*P0,2),e=e,p=P0,src=c['src'],q='A',bench='Cyberpunk 2077, 1080p ultra',resc=False,plo=P1,phi=P2,
           elo=round(e*P0/P2,4),ehi=round(e*P0/P1,4),gen=m['gen'],game='Cyberpunk 2077',psrc=c['src_power'],
           note=(f"Frame rate on Notebookcheck's efficiency basis ({e:g} fps per watt times the run's {P0:g} W), as for the other Apple machines; the review itself measured {c['review_fps']:g} fps. "
                 f"{NBC} {m['note']}"))
    rows.append(r); m['cp']=r
# ---- Baldur's Gate 3 and AC Shadows (games.py: Cyberpunk power, widened 12%; frame-rate spread 3%)
GAMES={'bg3':("Baldur's Gate 3","Baldur's Gate 3, 1080p Ultra, AA:T"),'acs':("Assassin's Creed Shadows","Assassin's Creed Shadows, 1080p Ultra High")}
EXTRA_G=0.12; SXG=0.03
for m in J['machines']:
    b=m['cp']
    for g in m['games']:
        game,bench=GAMES[g['game']]; fps=g['fps']; P=b['p']; sP=math.sqrt((math.log(b['phi']/b['plo'])/2)**2+EXTRA_G**2); s=math.sqrt(sP*sP+SXG*SXG); e=fps/P
        k=g['game']+'_'+m['key']; D['sources'][k]=dict(name=J['sources'][g['src']]['name']+' ('+game+')',url=J['sources'][g['src']]['url'])
        note=(f'Frame rate measured by Notebookcheck. Wall power is this machine\'s Cyberpunk 2077 reading ({P:g} W, {b["plo"]:g} to {b["phi"]:g} W), '
              f'because no wall power was published for {game}; it was measured in Cyberpunk, not this game, so the range is widened by about {EXTRA_G*100:.0f}%.')
        est.append(dict(w='gpu',game=game,chip=m['chip'],ck=m['chip'],gen=m['gen'],dev=m['dev'],tier=m['tier'],form=m['form'],
             x=fps,xlo=round(fps*math.exp(-SXG),3),xhi=round(fps*math.exp(SXG),3),e=round(e,5),elo=round(e*math.exp(-s),5),ehi=round(e*math.exp(s),5),
             p=P,plo=round(P*math.exp(-sP),1),phi=round(P*math.exp(sP),1),q='E',est=1,pe=1,seen=True,src=k,resc=False,bench=bench,note=note))
# ---- Geekbench 6 and Cinebench 2026 (cpubench.py rules)
SX=0.02; EXTRA=0.10; GLO,GHI=0.8,0.95; GF=math.sqrt(GLO*GHI); SG=math.log(GHI/GLO)/2
for m in J['machines']:
    for c in m['cpubench']:
        w,bm,x=c['w'],c['bm'],c['value']; b=m['cb'][w]; hw=math.log(b['phi']/b['plo'])/2
        if w=='cpu-all' and bm=='Geekbench 6':
            P=GF*b['p']; sP=math.sqrt(hw*hw+SG*SG)
            pw=f"0.8 to 0.95 times (central {GF:.2f}) this machine's Cinebench 2024 all-core wall power ({b['p']:g} W, {b['plo']:g} to {b['phi']:g} W): Geekbench 6 multi-core is short and bursty and does not keep every core busy the whole time, so it should draw a little less than a sustained render"
        else:
            P=b['p']; sP=math.sqrt(hw*hw+EXTRA*EXTRA)
            pw=f"this machine's Cinebench 2024 {'single-thread' if w=='cpu-one' else 'all-core'} wall power ({b['p']:g} W, {b['plo']:g} to {b['phi']:g} W), with the range widened by 10%"+(", since one busy thread draws about the same in either benchmark" if w=='cpu-one' else ", since both are sustained all-core renders")
        s=math.sqrt(sP*sP+SX*SX); e=x/P
        k=('gb_' if bm.startswith('Geekbench') else 'cb26_')+c['src']
        D['sources'].setdefault(k,dict(name=J['sources'][c['src']]['name']+' ('+bm+' scores; power estimated on this page)',url=J['sources'][c['src']]['url']))
        th='multi' if w=='cpu-all' else 'single'
        note=f"Score measured by Notebookcheck on this review unit ({c['test']}, {x:,}). No wall power was published for {bm.replace('Geekbench 6','Geekbench')}: power is estimated as {pw}."
        if m['key']=='m5pro_14oled' and w=='cpu-all': note+=' The adapter caps this laptop near 96 W, which the Cinebench all-core run reached at its peak.'
        est.append(dict(w=w,bm=bm,chip=m['chip'],dev=m['dev'],tier=m['tier'],form=m['form'],x=round(float(x),1),xlo=round(x*math.exp(-SX),1),xhi=round(x*math.exp(SX),1),
             e=round(e,3),elo=round(e*math.exp(-s),3),ehi=round(e*math.exp(s),3),p=round(P,1),plo=round(P*math.exp(-sP),1),phi=round(P*math.exp(sP),1),
             q='E',est=1,pe=1,seen=True,src=k,resc=False,bench=f"{'Geekbench 6.7' if bm=='Geekbench 6' else bm} {th}-core",note=note))
# ---- Apple's published figures (model.py laptop entries)
for m in J['machines']:
    a=m['apple']; u=a['url_power']; stem=u.rsplit('/',1)[1].replace('.pdf',''); pk='per_'+stem; t,dt=stem.split('_PER_')
    D['sources'].setdefault(pk,dict(name='Apple, '+t.replace('_',' ')+' Product Environmental Report ('+re.sub(r'([A-Za-z])(\d)',r'\1 \2',dt)+')',url=u))
    sk='specs_'+a['url_specs'].rsplit('/',1)[1]; D['sources'].setdefault(sk,dict(name='Apple, technical specifications (support article '+a['url_specs'].rsplit('/',1)[1]+')',url=a['url_specs']))
    v=a['v230']; notes=[f"At 230 V Apple lists idle {v['idle_display_on']:g} W, sleep {v['sleep']:g} W and off {v['off']:g} W."]
    if m['key']=='m5pro_14oled': notes.insert(0,'One table covers every M5 Pro and M5 Max configuration of the 14-inch PROLED XDR model.')
    assert not any(x['chip']==m['chip'] and x['dev']==m['dev'] for x in D['apple'])
    apple.append(dict(chip=m['chip'],dev=m['dev'],kind='laptop',idle_on=a['idle_display_on_w'],sleep=a['sleep_w'],off=a['off_w'],adapter=a['adapter_w'],battery=a['battery_wh'],src=pk,specs=sk,note=' '.join(notes)))
# ---- SPECpower_ssj2008 (server.py conventions)
SPECN=('SPECpower_ssj2008 is a Java server-transaction workload (integer, cache and memory heavy, no vector floating point), so it is not a proxy for Cinebench. '
  'Power is the average AC input of the whole server at 100% target load, measured by a SPEC-accepted power analyser (power-supply losses, fans, BMC, disks and network cards included); '
  'submissions are vendor-tuned (BIOS, JVM, often one DIMM per channel and one power supply), so deployed servers draw more. ')
for r in J['specpower']:
    chip=r['vendor']+' '+r['chip']; so=r['sockets']; dev=r['device']+(f' ({so} sockets)' if so>1 else ''); sd=r['sd']+(' 2P' if so>1 else '')
    assert not any(x.get('bm')=='SPECpower_ssj2008' and x['chip']==chip and x['dev']==dev for x in D['rows'])
    k='srv_'+str(len([k for k in D['sources'] if k.startswith('srv_')])); D['sources'][k]=dict(name=r['src_name'],url=r['url'])
    x=round(r['x']/1000,1); P=r['p_wall_w']; idle=r['idle_w']
    note=(f"{r['x']:,.0f} ssj_ops at 100% load at {P:g} W, {r['ops_per_w_100']:,} ssj_ops per watt (shown here in thousands). "
          f"SPEC's official metric, which averages ten load levels and active idle, is {r['overall_ssj_ops_per_w']:,.0f} overall ssj_ops per watt; active idle {idle:g} W ({idle/P*100:.0f}% of full-load power). "
          f"{so} socket{'s' if so>1 else ''}, {r['cores']} cores, {r['memory_gb']:g} GB. "+SPECN+
          f"Published {r['published']}, after the page's November research. The EPYC 9976 is taken as named in the disclosure; its generation is not stated there. The BIOS ran the Efficiency profile with Core Performance Boost disabled.")
    rows.append(dict(w='cpu-all',chip=chip,dev=dev,tier=r['vendor'],form='server',x=x,src=k,q='A',bench=f"SPECpower_ssj2008, 100% target load ({so}P, {r['cores']} cores)",
                     resc=False,note=note.strip(),sl=r['chip'],sd=sd,srv=1,bm='SPECpower_ssj2008',e=round(x/P,4),p=float(P)))
D['rows']+=rows; D['est']+=est; D['apple']+=apple
json.dump(D,open('data24.json','w'),separators=(',',':'))
for r in rows+est:
    print(f"{r['w']:7} {(r.get('bm') or r.get('game') or ''):24} {r['chip']:14} {r['dev']:30} x={r['x']:<9} P={r['p']:<6} e={r['e']} [{r.get('elo')},{r.get('ehi')}] {'pe' if r.get('pe') else 'measured'}")
print(len(rows),'measured rows,',len(est),'pe rows,',len(apple),'Apple entries')
