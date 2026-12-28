"""Jednorázové stažení surových dat pro vývoj (větev surova-data)."""
import os, re, time, gzip, urllib.request, concurrent.futures as cf, datetime as dt
UA={'User-Agent':'jak-pracuji/1.0 (+https://github.com/jkubita/jak-pracuji)'}
os.makedirs('surova/psp',exist_ok=True); os.makedirs('surova/senat',exist_ok=True)
def get(u,n=3):
    for i in range(n):
        try:
            with urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=60) as r: return r.read()
        except Exception as e:
            err=e; time.sleep(3*(i+1))
    print('CHYBA',u,err); return b''
for f in 'poslanci hl-2025ps tisky interp steno schuze sd sbirka se_tisk'.split():
    b=get(f'https://www.psp.cz/eknih/cdrom/opendata/{f}.zip'); print(f,len(b)); open(f'surova/psp/{f}.zip','wb').write(b)
X='https://www.senat.cz/xqw/xervlet/pssenat/'
def save(n,u):
    b=get(u); gzip.open(f'surova/senat/{n}.gz','wb').write(b); time.sleep(.2); return b
d=dt.date.today().strftime('%d.%m.%Y')
a=save('seznam16',f'https://www.senat.cz/senatori/index.php?ke_dni={d}&O=16&lng=cz&par_2=2')
b=save('seznam15','https://www.senat.cz/senatori/index.php?ke_dni=01.10.2026&O=15&lng=cz&par_2=2')
ids=sorted(set(re.findall(rb'par_3=(\d+)',a))); print('senatoru',len(ids),len(a),len(b))
jobs=[]
for i in ids:
    i=i.decode()
    jobs+= [(f'profil_{i}',f'https://www.senat.cz/senatori/index.php?lng=cz&par_3={i}'),(f'vyst15_{i}',X+f'vystoupeni?O=15&S=&PID={i}'),(f'vyst16_{i}',X+f'vystoupeni?O=16&S=&PID={i}'),(f'navrh_{i}',X+f'finddoc?navrh={i}'),(f'zprav_{i}',X+f'finddoc?zprav={i}')]
gs=[]
for o in (15,16):
    form=save(f'form{o}',X+f'hlas?O={o}').decode('cp1250','replace')
    sel=re.search(r'<select[^>]*name="S".*?</select>',form,re.S).group(0)
    for s in re.findall(r'value="(\d+)"',sel):
        t=save(f'sez{o}_{s}',X+f'hlasa?O={o}&S={s}&K=&H=&N=&ID=').decode('cp1250','replace')
        g=[int(x) for x in re.findall(r'hlasy\?G=(\d+)',t)]
        m=re.search(r'\[(\d+)\]\s*</span>',t); n=int(m.group(1)) if m else len(set(g))
        print(o,s,n,min(g,default=0),max(g,default=0))
        if g: gs+=[(o,x) for x in range(max(g)-n+1,max(g)+1)]
print('hlasovani',len(gs)); jobs+=[(f'hl{o}_{g}',X+f'hlasy?G={g}&O={o}') for o,g in gs]
with cf.ThreadPoolExecutor(3) as ex: list(ex.map(lambda j:save(*j),jobs))
