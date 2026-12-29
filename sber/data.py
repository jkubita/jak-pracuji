"""Načte otevřená data Poslanecké sněmovny a spočítá ukazatele.

Zdroj: https://www.psp.cz/sqw/hp.sqw?k=1300 (ZIP s tabulkami UNL, windows-1250).
Jen standardní knihovna Pythonu.
"""
import collections as C, datetime as dt, html, io, os, re, statistics, sys, time, unicodedata, urllib.request, zipfile

OBDOBI, OBDOBI_ROK, SENAT = '174', '2025', None   # 10. volební období; Senát se najde sám
SOUBORY = ['poslanci', 'hl-2025ps', 'tisky', 'steno', 'schuze', 'sd']
ZAKLAD = 'https://www.psp.cz/eknih/cdrom/opendata/'


def stahni(slozka):
    os.makedirs(slozka, exist_ok=True)
    for s in SOUBORY:
        for pokus in range(4):
            try:
                r = urllib.request.Request(ZAKLAD + s + '.zip', headers={'User-Agent': 'jak-pracuji (github.com/jkubita/jak-pracuji)'})
                b = urllib.request.urlopen(r, timeout=90).read()
                zipfile.ZipFile(io.BytesIO(b)).testzip()
                open(f'{slozka}/{s}.zip', 'wb').write(b)
                break
            except Exception as e:
                print('pokus', pokus + 1, s, e, file=sys.stderr); time.sleep(10 * (pokus + 1))
        else:
            sys.exit(f'Soubor {s} se nepodařilo stáhnout, web zůstává beze změny.')


def slug(t):
    t = unicodedata.normalize('NFKD', t).encode('ascii', 'ignore').decode().lower()
    return re.sub(r'[^a-z0-9]+', '-', t).strip('-')


def datum(s):   # 'DD.MM.YYYY' nebo 'YYYY-MM-DD ...' -> date
    if not s: return None
    m = re.match(r'(\d{4})-(\d\d)-(\d\d)', s)
    if m: return dt.date(*map(int, m.groups()))
    m = re.match(r'(\d\d)\.(\d\d)\.(\d{4})', s)
    return dt.date(int(m[3]), int(m[2]), int(m[1])) if m else None


def cisty(s): return re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', html.unescape(html.unescape(s or '')))).strip()


ZKRATKY = [(r'(?<=\S)\*+(?=\S)', ' '), (r'^Vl\. ?n\. ústav\. ', 'Vládní návrh ústavního '), (r'^Sml\. ?', 'Smlouva '), (r'^Doh\. ?', 'Dohoda '), (r'^Úml\. ?', 'Úmluva '),
           (r'^Vl\. ?n\. ?z\. ?', 'Vládní návrh zákona '), (r'^Vl\.? n\. ?z\. ?', 'Vládní návrh zákona '), (r'^N\. ?z\. ?', 'Návrh zákona '), (r'^Vl\. ?návrh ', 'Vládní návrh '),
           (r'^Novela z\. ?', 'Novela zákona '), (r'^Zpr\. ', 'Zpráva '), (r'^Inf\. ', 'Informace '), (r'^Náv\. ', 'Návrh '), (r'\*+$', ''), (r' - EU$', ' (EU)'), (r' -$', ''), (r'\*+$', '')]


MESICE = {m: i for i, m in enumerate('ledna února března dubna května června července srpna září října listopadu prosince'.split(), 1)}


def ze_dne(s):   # „… ze dne 3. září 2026 …“ -> date
    m = re.search(r'ze dne (\d{1,2})\. ?(\w+) (\d{4})', s)
    return dt.date(int(m[3]), MESICE[m[2]], int(m[1])) if m and m[2] in MESICE else None


def nazev(s):
    s = cisty(s)
    for a, b in ZKRATKY: s = re.sub(a, b, s).strip()
    return s.replace(' ,', ',')


def spocitej(slozka):
    zipy = {s: zipfile.ZipFile(f'{slozka}/{s}.zip') for s in SOUBORY}

    def T(z, n):
        with zipy[z].open(n + '.unl') as f:
            for l in io.TextIOWrapper(f, 'cp1250', newline='\n'):
                yield l.rstrip('\r\n').split('|')

    dnes = max(datetime_z(i) for z in zipy.values() for i in z.infolist())
    org = {r[0]: r for r in T('poslanci', 'organy')}
    typ = {r[0]: r[2] for r in T('poslanci', 'typ_organu')}
    fce = {r[0]: r for r in T('poslanci', 'funkce')}
    osoby = {r[0]: r for r in T('poslanci', 'osoby')}
    zar = list(T('poslanci', 'zarazeni'))
    t_org = lambda i: typ.get(org[i][2], '') if i in org else ''
    pos = {r[0]: r for r in T('poslanci', 'poslanec') if r[4] == OBDOBI}
    jmeno = lambda o: (osoby[o][3] + ' ' + osoby[o][2]).strip()

    clen = C.defaultdict(list)      # osoba -> [(orgán, od, do)]
    funkce = C.defaultdict(list)    # osoba -> [(orgán, název funkce)] platné dnes
    for r in zar:
        od, do = datum(r[3]), datum(r[4])
        if r[2] == '0' and r[1] in org: clen[r[0]].append((r[1], od, do))
        elif r[2] == '1' and r[1] in fce and not do:
            f = fce[r[1]]
            if f[1] in org: funkce[r[0]].append((f[1], f[3]))
    aktivni = {o for o, v in clen.items() if any(i == OBDOBI and not do for i, _, do in v)}
    vlada = {o for o, v in clen.items() if any(t_org(i) == 'Vláda' and not do for i, _, do in v)}
    kluby = {i for i in org if t_org(i) == 'Klub' and org[i][1] == OBDOBI}
    klub_v = lambda o, den: next((i for i, od, do in clen[o] if i in kluby and od <= den and (not do or den <= do)), None)
    zkr = {'ANO2011': 'ANO', 'MS': 'Motoristé', 'TOP09': 'TOP 09', 'Nezařaz': 'Nezařazení'}
    klub_n = lambda i: zkr.get(org[i][3], org[i][3]) if i else 'Nezařazení'

    # --- hlasování -------------------------------------------------------
    zmatecne = {r[0] for r in T('hl-2025ps', 'zmatecne')}
    hl = {}
    for r in T('hl-2025ps', 'hl2025s'):
        if r[1] != OBDOBI or r[0] in zmatecne: continue
        hl[r[0]] = dict(id=int(r[0]), schuze=int(r[2]), cislo=int(r[3]), bod=int(r[4] or 0), datum=datum(r[5]), cas=r[6],
                        pro=int(r[7]), proti=int(r[8]), prihl=int(r[11]), kvorum=int(r[12]), ok=r[14] == 'A', nazev=nazev(r[15]))
    oml = C.defaultdict(list)
    for r in T('hl-2025ps', 'omluvy'):
        if r[0] == OBDOBI: oml[(r[1], datum(r[2]))].append((r[3] or '00:00', r[4] or '23:59'))
    hlasy = C.defaultdict(dict)      # hlasování -> {id_poslanec: znak}
    casti = [n[:-4] for n in zipy['hl-2025ps'].namelist() if re.match(r'hl2025h\d+\.unl', n)]
    for c in casti:
        for r in T('hl-2025ps', c):
            h = hl.get(r[1])
            if not h: continue
            v = {'N': 'B', 'C': 'K', 'F': 'K'}.get(r[2], r[2])
            if v == '@' and any(a <= h['cas'] <= b for a, b in oml.get((r[0], h['datum']), ())): v = 'M'
            hlasy[r[1]][r[0]] = v
    ucast = C.defaultdict(C.Counter); odch = C.defaultdict(list); shoda_n = C.Counter()
    for hid, h in hl.items():
        sk = C.defaultdict(C.Counter); kl = {}
        for p, v in hlasy[hid].items():
            if v == 'W': continue
            ucast[p][v] += 1
            o = pos[p][1]; kl[p] = klub_v(o, h['datum'])
            if v in 'ABK' and kl[p] and org[kl[p]][3] != 'Nezařaz': sk[kl[p]][v] += 1
        # odchylka = byl pro, když většina klubu pro nebyla, nebo naopak
        # („zdržel se“ a „ne“ mají ve Sněmovně stejný účinek)
        vet = {}
        for k, c in sk.items():
            pro, ne = c['A'], c['B'] + c['K']
            if pro + ne >= 3 and pro != ne: vet[k] = pro > ne
        for p, v in hlasy[hid].items():
            if v in 'ABK' and kl.get(p) in vet:
                shoda_n[p] += 1
                if (v == 'A') != vet[kl[p]]: odch[p].append((hid, v, vet[kl[p]]))

    # --- tisky -----------------------------------------------------------
    stavy = {r[0]: r for r in T('tisky', 'stavy')}; tstav = {r[0]: r[1] for r in T('tisky', 'typ_stavu')}
    akce = {r[0]: r[1] for r in T('tisky', 'typ_akce')}; prech = {r[0]: r for r in T('tisky', 'prechody')}
    tisky = {}
    for r in T('tisky', 'tisky'):
        if r[7] != OBDOBI: continue
        tisky[r[0]] = dict(id=r[0], druh=r[1], ct=r[3], navrh=r[5], osoba=r[8], kdo=cisty(r[9]), nazev=nazev(r[10]), dlouhy=cisty(r[15]) or nazev(r[10]),
                           datum=datum(r[11]) or datum(r[12]), stav=tstav.get(stavy.get(r[2], ['', ''])[1], ''), konec=stavy.get(r[2], ['', ''])[1] == '6', podpisy=[], hlas=[], vse=[], sb='')
    for i, o, por, ty in ((r[0], r[1], r[2], r[3]) for r in T('tisky', 'predkladatel')):
        if i in tisky: tisky[i]['podpisy'].append((ty == '1', int(por or 0), o))
    # všechna hlasování k bodu, pod kterým se tisk projednával
    schuze_c = {r[0]: int(r[2]) for r in T('schuze', 'schuze') if r[1] == OBDOBI}; bod_t = C.defaultdict(set)
    for r in T('schuze', 'bod_schuze'):
        if r[1] in schuze_c and not r[9] and r[4] and tisky.get(r[2], {}).get('druh') in ('1', '2', '3'): bod_t[schuze_c[r[1]], int(r[4])].add(r[2])
    for h in sorted(hl, key=int):
        for t in bod_t.get((hl[h]['schuze'], hl[h]['bod']), ()) if hl[h]['bod'] > 0 else (): tisky[t]['vse'].append(h)
    zprav = C.defaultdict(set); klic = {}
    for r in T('tisky', 'hist'):
        t = tisky.get(r[1])
        if not t: continue
        for p in (r[8], r[9]):
            if p in pos: zprav[pos[p][1]].add(r[1])
        if r[11] and r[13]: t['sb'] = f"{r[13]}/{datum(r[2]).year}"
        if r[3] in hl and t['druh'] in '123':
            a = akce.get(prech.get(r[4], ['', '', '', ''])[3], '')
            t['hlas'].append((r[3], a)); klic[r[3]] = (r[1], a)
        elif not r[3] and t['druh'] in '123' and tstav.get(stavy.get(prech.get(r[4], ['', ''])[1], ['', ''])[1]) == '3. čtení' and akce.get(prech[r[4]][3]) == 'souhlas':
            # Sněmovna hlasování ještě nepřiřadila: bereme poslední přijaté k tomuto bodu v den schválení
            k = [h for h in t['vse'] if hl[h]['datum'] == datum(r[2]) and hl[h]['ok']]
            if k: h = max(k, key=int); t['hlas'].append((h, 'odvozeno')); klic[h] = (r[1], 'odvozeno')
    # výbory: přikázané tisky, zpravodajové a usnesení
    vyb = {i: dict(id=i, zkr=org[i][3], nazev=cisty(org[i][4]), slug=slug(org[i][4]), prik={}, usn=C.defaultdict(list)) for i in org if t_org(i) == 'Výbor' and org[i][1] == OBDOBI}
    kdy = {r[0]: datum(r[2]) for r in T('tisky', 'hist') if r[1] in tisky}
    zprav_v = C.defaultdict(lambda: C.defaultdict(set))
    for r in T('tisky', 'hist_vybory'):
        if r[0] not in tisky: continue
        o = pos[r[4]][1] if r[4] in pos else None
        if o: zprav[o].add(r[0])
        # typ 1 je jen doporučení organizačního výboru, 2 přikázání, 3 = výbor tisk projednal navíc
        if r[1] in vyb and r[2] in '23':
            z = vyb[r[1]]['prik'].setdefault(r[0], dict(datum=kdy.get(r[3]), zprav=[], navic=True))
            if r[2] == '2': z['navic'] = False
            z['datum'] = max(filter(None, (z['datum'], kdy.get(r[3]))), default=None)
            if o:
                if o not in z['zprav']: z['zprav'].append(o)
        if r[1] in vyb and o: zprav_v[o][r[0]].add(r[1])
    for r in T('tisky', 'tisky_za'):
        if r[0] in tisky and r[3] in ('8', '50') and r[7] in vyb:
            vyb[r[7]]['usn'][r[0]].append(dict(za=int(r[1]), cislo=r[8], datum=ze_dne(r[5]), garancni=r[3] == '50'))
    navrhy, spolu, interp = C.defaultdict(list), C.defaultdict(list), C.defaultdict(list)
    for i, t in tisky.items():
        # hlavní předkladatel někdy v seznamu podpisů chybí
        if t['osoba'] and t['osoba'] not in {o for _, _, o in t['podpisy']}: t['podpisy'].append((False, 0, t['osoba']))
        t['podpisy'].sort()
        lide = [o for _, _, o in t['podpisy']]
        if t['druh'] == '2' and t['navrh'] in '23':
            for n, o in enumerate(dict.fromkeys(lide)): (navrhy if n == 0 else spolu)[o].append(i)
        elif t['druh'] == '6' and t['osoba']: interp[t['osoba']].append(i)
    ct_id = {t['ct']: i for i, t in tisky.items() if t['druh'] in '123456'}
    pozm = C.defaultdict(C.Counter)
    for r in T('sd', 'sd_dokument'):
        if r[1] == OBDOBI and r[3] == '13' and r[7]: pozm[r[7]][r[6]] += 1

    # --- vystoupení ------------------------------------------------------
    turn = {r[0]: r for r in T('steno', 'steno') if r[1] == OBDOBI}
    body = {r[0]: cisty(r[5]) for r in T('schuze', 'bod_schuze')}
    rec = [r for r in T('steno', 'rec') if r[0] in turn]
    rec.sort(key=lambda r: (int(turn[r[0]][2]), int(turn[r[0]][3]), int(r[2] or 0)))
    vyst = C.defaultdict(list); posl = None
    for r in rec:
        t = turn[r[0]]; klic_t = (int(t[2]), int(t[3]))
        recnik = r[4] in ('3', '5')
        # projev přes hranici stenozáznamu se počítá jednou
        pokrac = recnik and posl and posl[0] == r[1] and posl[1] == (klic_t[0], klic_t[1] - 1)
        if recnik and not pokrac:
            vyst[r[1]].append(dict(schuze=klic_t[0], turn=klic_t[1], den=datum(t[4]), bod=body.get(r[3], ''), a=r[2]))
        posl = (r[1], klic_t) if recnik else None

    # --- poslanci --------------------------------------------------------
    lide = []
    for p, r in pos.items():
        o = r[1]; u = ucast[p]; n = sum(u.values()); v = vyst[o]
        orgs = [(i, t_org(i)) for i, od, do in clen[o] if not do]
        fn = C.defaultdict(list)
        for i, f in funkce[o]: fn[i].append(f.lower())
        cl = lambda *ts: sorted([(org[i][4] and cisty(org[i][4]), ', '.join(fn[i])) for i, t in orgs if t in ts and (org[i][1] == OBDOBI or t == 'Delegace')])
        ved = [f for f in fn.get(OBDOBI, []) if 'předsed' in f]
        k = klub_v(o, dnes.date()) if o in aktivni else next((i for i, _, _ in reversed(clen[o]) if i in kluby), None)
        lide.append(dict(o=o, p=p, jmeno=jmeno(o), prijmeni=osoby[o][2], krestni=osoby[o][3], zena=osoby[o][6] != 'M', slug=slug(jmeno(o)) + '-' + o,
            aktivni=o in aktivni, vlada=[f for i, f in funkce[o] if t_org(i) == 'Vláda'] if o in vlada else [], je_vlada=o in vlada, vedeni=ved,
            klub=klub_n(k), kraj=org[r[2]][4], od=min((od for i, od, _ in clen[o] if i == OBDOBI), default=None),
            obdobi=len({i for i, _, _ in clen[o] if t_org(i) == 'Poslanecká sněmovna'}),
            n=n, A=u['A'], B=u['B'], K=u['K'], M=u['M'], X=u['@'], ucast=100 * (u['A'] + u['B'] + u['K']) / n if n else None,
            oml=100 * u['M'] / n if n else None, neoml=100 * u['@'] / n if n else None,
            odch=odch[p], odch_n=shoda_n[p], odch_p=100 * len(odch[p]) / shoda_n[p] if shoda_n[p] else None,
            vyst=v, vyst_dny=len({x['den'] for x in v}), navrhy=navrhy[o], spolu=spolu[o], interp=interp[o], pozm=pozm[o], zprav=zprav[o],
            zprav_v=zprav_v[o], v_id=[(i, ', '.join(fn[i]), od) for i, od, do in clen[o] if not do and i in vyb],
            vybory=cl('Výbor'), komise=cl('Komise'), podvybory=cl('Podvýbor'), delegace=cl('Delegace'), web=r[5]))
    lide.sort(key=lambda x: slug(x['prijmeni'] + ' ' + x['krestni']))

    for i, v in vyb.items():
        v['clenove'] = [(x, f, od) for x in lide if x['aktivni'] for j, f, od in x['v_id'] if j == i]
        v['podvybory'] = [
            dict(nazev=cisty(org[j][4]), pocet=sum(x['aktivni'] and any(a == j and not do for a, _, do in clen[x['o']]) for x in lide),
                 predseda=next((x for x in lide if x['aktivni'] and any(a == j and f == 'Předseda' for a, f in funkce[x['o']])), None))
            for j in sorted(org, key=lambda j: slug(org[j][4])) if org[j][1] == i and t_org(j) == 'Podvýbor' and not org[j][7]]

    # --- Senát (jen to, co je v datech Sněmovny) -------------------------
    sen_org = sorted((i for i in org if t_org(i) == 'Senát'), key=lambda i: datum(org[i][6]))
    ted, sen = sen_org[-1], []
    ext = {(r[0], r[1]): r for r in T('poslanci', 'osoba_extra') if r[2] == '1'}
    for o in {o for o, v in clen.items() if any(i == ted and not do for i, _, do in v)}:
        e = ext.get((o, ted))
        if not e: continue
        # první nepřerušené funkční období Senátu
        ma = {i for i, _, _ in clen[o] if i in sen_org}; j = len(sen_org) - 1
        while j > 0 and sen_org[j - 1] in ma: j -= 1
        sen.append(dict(o=o, jmeno=jmeno(o), prijmeni=osoby[o][2], zena=osoby[o][6] != 'M', obvod=int(e[3]), strana=e[4], sid=e[5], novy=j == len(sen_org) - 1,
            od=datum(org[sen_org[j]][6]).year, vyst=vyst[o], skupiny=sorted(cisty(org[i][4]) for i, _, do in clen[o] if not do and i in org and t_org(i) in ('Delegace', 'Dozorčí komise', 'Dozorčí rada', 'Komise'))))
    sen.sort(key=lambda s: slug(s['prijmeni'] + s['jmeno']))
    return dict(stav=dnes, hl=hl, hlasy=hlasy, pos=pos, lide=lide, tisky=tisky, klic=klic, senat=sen, senat_obdobi=len(sen_org), ct_id=ct_id, vybory=vyb)


def datetime_z(i): return dt.datetime(*i.date_time)


def kontrola(d):
    """Zastaví sestavení, když data nevypadají důvěryhodně."""
    a = [x for x in d['lide'] if x['aktivni']]
    chyby = []
    if not 190 <= len(a) <= 200: chyby.append(f'aktivních poslanců {len(a)}')
    if not 70 <= len(d['senat']) <= 81: chyby.append(f"senátorů {len(d['senat'])}")
    if sum(len(v['clenove']) for v in d['vybory'].values()) < 150: chyby.append('chybějí členové výborů')
    vad = 0
    for i, h in d['hl'].items():
        c = C.Counter(d['hlasy'][i].values())
        if d['hlasy'][i] and (c['A'] != h['pro'] or c['B'] != h['proti'] or c['A'] + c['B'] + c['K'] != h['prihl']): vad += 1
    print(f"kontrola: {len(d['hl'])} hlasování, {vad} se nesčítá s oficiálním součtem; poslanců {len(a)}, senátorů {len(d['senat'])}")
    if vad > len(d['hl']) * .01: chyby.append(f'{vad} hlasování nesedí')
    if chyby: sys.exit('Kontrola neprošla: ' + '; '.join(chyby))
