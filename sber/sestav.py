"""Sestaví statický web do složky web/ z otevřených dat Sněmovny.

Použití:  python3 sber/sestav.py [složka se ZIPy]   (bez složky data stáhne)
"""
import collections as C, html, json, math, os, shutil, statistics as S, sys, tempfile
import data as DATA

KOREN = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); WEB = KOREN + '/web'
REPO = 'https://github.com/jkubita/jak-pracuji'; PSP = 'https://www.psp.cz'; SE = 'https://www.senat.cz'
e = lambda s: html.escape(str(s), quote=True)
OBVODY = dict(enumerate('Karlovy Vary;Sokolov;Cheb;Most;Chomutov;Louny;Plzeň-město;Rokycany;Plzeň-město;Český Krumlov;Domažlice;Strakonice;Tábor;České Budějovice;Pelhřimov;Beroun;Praha 12;Příbram;Praha 11;Praha 4;Praha 5;Praha 10;Praha 8;Praha 9;Praha 6;Praha 2;Praha 1;Mělník;Litoměřice;Kladno;Ústí nad Labem;Teplice;Děčín;Liberec;Jablonec nad Nisou;Česká Lípa;Jičín;Mladá Boleslav;Trutnov;Kutná Hora;Benešov;Kolín;Pardubice;Chrudim;Hradec Králové;Ústí nad Orlicí;Náchod;Rychnov nad Kněžnou;Blansko;Svitavy;Žďár nad Sázavou;Jihlava;Třebíč;Znojmo;Brno-město;Břeclav;Vyškov;Brno-město;Brno-město;Brno-město;Olomouc;Prostějov;Přerov;Bruntál;Šumperk;Litovel;Nový Jičín;Opava;Frýdek-Místek;Ostrava-město;Ostrava-město;Ostrava-město;Frýdek-Místek;Karviná;Karviná;Kroměříž;Vsetín;Zlín;Hodonín;Zlín;Uherské Hradiště'.split(';'), 1))
MES = ['led', 'úno', 'bře', 'dub', 'kvě', 'čvn', 'čvc', 'srp', 'zář', 'říj', 'lis', 'pro']
VYSL = {'souhlas': 'závěrečné schválení', 'setrváno': 'přehlasování Senátu nebo prezidenta', 'nepřijat': 'zákon nepřijat', 'vrácen': 'vráceno', 'pozm. přijat': 'přijato ve znění Senátu', 'schváleno': 'závěrečné schválení', 'odvozeno': 'nejspíš závěrečné schválení'}


# stránky výborů na webu Sněmovny; dokumenty mají číslo o 2 vyšší
VYB_K = dict(HV=3500, KV=3600, MIV=3700, ORGV=3800, RV=3400, ÚPV=4000, VB=4900, VEZ=500, VLPP=3900, VMK=4100, VO=5000, VSP=4300, VVVMS=8800, VSR=4400, VZ=3200, VŽP=4600, ZAV=3300, ZEV=4700)


def cislo(x, d=0): return f'{x:,.{d}f}'.replace(',', '\u00a0').replace('.', ',')
def proc(x): return '–' if x is None else cislo(x, 0 if x >= 99.95 or x == 0 else 1) + '\u00a0%'
def den(d): return f'{d.day}.\u00a0{d.month}.\u00a0{d.year}' if d else ''
def skl(n, a, b, c): return a if n == 1 else b if 1 < n < 5 else c
def stupen(u): return 1 if u < 50 else 2 if u < 65 else 3 if u < 80 else 4 if u < 90 else 5


def stranka(cesta, titul, telo, popis='', hl='', do=0):
    k = '../' * do
    nav = ''.join(f'<a href="{k}{h}"{" aria-current=page" if h == hl else ""}>{t}</a>' for h, t in
                  [('poslanci.html', 'Poslanci'), ('senatori.html', 'Senátoři'), ('vybory.html', 'Výbory'), ('hlasovani.html', 'Hlasování'), ('zakony.html', 'Zákony'), ('metodika.html', 'Jak to počítáme')])
    s = f'''<!DOCTYPE html><html lang="cs"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{e(titul)}</title><meta name="description" content="{e(popis)}"><meta property="og:title" content="{e(titul)}"><meta property="og:description" content="{e(popis)}"><link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Cpath d='M2 25a14 14 0 0 1 28 0h-7a7 7 0 0 0-14 0z' fill='%2330856a'/%3E%3C/svg%3E"><link rel="stylesheet" href="{k}styl.css"></head><body><header><div class="w"><a class="znacka" href="{k}index.html">Jak pracují</a><nav aria-label="Hlavní">{nav}</nav></div></header><main class="w">{telo}</main><footer><div class="w"><p>Nezávislý neziskový přehled, není to web Parlamentu. Data: <a href="{PSP}/sqw/hp.sqw?k=1300">Poslanecká sněmovna</a>, stav k {STAV}. Výpočty jsou vlastní, <a href="{k}metodika.html">postup je popsaný</a>. Našli jste chybu? <a href="{REPO}/issues">Napište nám</a>.</p></div></footer><script src="{k}web.js" defer></script></body></html>'''
    os.makedirs(os.path.dirname(f'{WEB}/{cesta}') or WEB, exist_ok=True)
    open(f'{WEB}/{cesta}', 'w', encoding='utf-8').write(s)


def sal(lide, kluby):
    """Půlkruh se 200 křesly: skupiny podle klubu, sytost podle účasti."""
    rady = 8; r0, r1 = 190, 470; R = [r0 + (r1 - r0) * i / (rady - 1) for i in range(rady)]
    n = len(lide); poc = [round(n * r / sum(R)) for r in R]; poc[-1] += n - sum(poc)
    mista = sorted(((math.pi * (1 - (j + .5) / p)), r) for r, p in zip(R, poc) for j in range(p))[::-1]
    por = sorted(lide, key=lambda x: (kluby.index(x['klub']), -(x['ucast'] or 0)))
    o, uhly = [], C.defaultdict(list)
    for (a, r), x in zip(mista, por):
        uhly[x['klub']].append(a); u = x['ucast'] or 0
        o.append(f'<a href="poslanec/{x["slug"]}.html" aria-label="{e(x["jmeno"])} ({e(x["klub"])}): u {proc(u)} hlasování{", člen vlády" if x["je_vlada"] else ""}"><circle class="u{stupen(u)}" cx="{500 + r * math.cos(a):.0f}" cy="{505 - r * math.sin(a):.0f}" r="14.5"/></a>')
    for k, a in uhly.items():
        if len(a) < 3: continue
        m = (min(a) + max(a)) / 2; x, y = 500 + 497 * math.cos(m), 505 - 497 * math.sin(m)
        o.append(f'<text class="klt" x="{x:.0f}" y="{y:.0f}" text-anchor="{"end" if x < 430 else "start" if x > 570 else "middle"}">{e(k)}</text>')
    return f'<svg viewBox="-95 -22 1190 552" role="group" aria-label="Účast poslanců na hlasováních podle klubů">{"".join(o)}</svg>'


def main():
    global STAV
    if len(sys.argv) > 1: slozka = sys.argv[1]
    else: slozka = tempfile.mkdtemp(); DATA.stahni(slozka)
    d = DATA.spocitej(slozka); DATA.kontrola(d); STAV = den(d['stav'].date())
    shutil.rmtree(WEB, ignore_errors=True); shutil.copytree(KOREN + '/staticke', WEB); os.makedirs(WEB + '/data')
    hl, tisky, klic = d['hl'], d['tisky'], d['klic']
    L = [x for x in d['lide'] if x['aktivni']]; kl_n = C.Counter(x['klub'] for x in L)
    kluby = [k for k, _ in kl_n.most_common() if k != 'Nezařazení'] + ['Nezařazení']
    rad = [x for x in L if not x['je_vlada'] and x['n'] >= 500]     # srovnávací skupina
    med = {k: S.median(x[k] for x in rad if x[k] is not None) for k in ('ucast', 'oml', 'neoml', 'odch_p')}
    med |= {k: S.median(f(x) for x in rad) for k, f in dict(vyst=lambda x: len(x['vyst']), navrhy=lambda x: len(x['navrhy']) + len(x['spolu']), pozm=lambda x: sum(x['pozm'].values()), zprav=lambda x: len(x['zprav']), interp=lambda x: len(x['interp'])).items()}
    tl = lambda i, k='': f'<a href="{k}zakon/{tisky[i]["ct"]}.html">{e(tisky[i]["nazev"])}</a>'
    h_n = lambda i: hl[i]['nazev'] or 'Procedurální hlasování'
    VY = sorted(d['vybory'].values(), key=lambda v: DATA.slug(v['nazev']))
    # zákony mají stránku u nás, ostatní tisky na webu Sněmovny
    tt = lambda i, k='': tl(i, k) if tisky[i]['druh'] in '123' else f'<a href="{PSP}/sqw/historie.sqw?o=10&amp;t={tisky[i]["ct"]}">{e(tisky[i]["nazev"])}</a>'
    us = lambda i, l: ', '.join(f'<a href="{PSP}/sqw/text/tiskt.sqw?o=10&amp;ct={tisky[i]["ct"]}&amp;ct1={u["za"]}">č. {e(u["cislo"])}</a>' + (f' ({den(u["datum"])})' if u['datum'] else '') for u in sorted(l, key=lambda u: u['za']))
    zv = sorted(klic, key=lambda i: int(i), reverse=True)

    # hlasování pro prohlížeč
    hl_ct = {h: int(t['ct']) for t in tisky.values() for h in t['vse']}
    H = sorted(hl, key=int, reverse=True); poradi = d['lide']; nazvy = ['']; ni = {'': 0}
    for i in H:
        if hl[i]['nazev'] not in ni: ni[hl[i]['nazev']] = len(nazvy); nazvy.append(hl[i]['nazev'])
    json.dump(dict(nazvy=nazvy, kluby=kluby, lide=[[x['jmeno'], x['klub'], x['slug'] if x['aktivni'] else ''] for x in poradi],
        hl=[[h['id'], h['schuze'], h['cislo'], den(h['datum']), h['cas'], ni[h['nazev']], int(h['ok']), h['pro'], h['proti'], h['prihl'], h['kvorum'], VYSL.get(klic[i][1], klic[i][1]) if i in klic else '', hl_ct.get(i, 0)] for i, h in ((i, hl[i]) for i in H)]),
        open(WEB + '/data/hlasovani.json', 'w'), ensure_ascii=False, separators=(',', ':'))
    open(WEB + '/data/hlasy.txt', 'w').write('\n'.join(''.join(d['hlasy'][i].get(x['p'], '-') for x in poradi) for i in H))
    json.dump({x['slug']: sorted((int(o[0]) for o in x['odch']), reverse=True) for x in L}, open(WEB + '/data/odchylky.json', 'w'), separators=(',', ':'))
    json.dump([[x['jmeno'], ('poslankyně' if x['zena'] else 'poslanec') + ', ' + x['klub'], f"poslanec/{x['slug']}.html"] for x in L] +
              [[s['jmeno'], ('senátorka' if s['zena'] else 'senátor') + f", obvod {OBVODY[s['obvod']]}", 'senatori.html?q=' + s['jmeno'].replace(' ', '+')] for s in d['senat']], open(WEB + '/data/lide.json', 'w'), ensure_ascii=False, separators=(',', ':'))
    # souhrn ke stažení
    with open(WEB + '/data/poslanci.csv', 'w', encoding='utf-8-sig') as f:
        f.write('jmeno;klub;kraj;clen_vlady;hlasovani;ucast_pct;omluven_pct;neprihlasen_bez_omluvy_pct;odchylka_od_klubu_pct;vystoupeni;navrhy_hlavni;navrhy_spolupodepsane;pozmenovaci_navrhy;zpravodaj_tisku;pisemne_interpelace\n')
        for x in L:
            z = lambda v: '' if v is None else cislo(v, 1).replace('\u00a0', '')
            f.write(';'.join(map(str, [x['jmeno'], x['klub'], x['kraj'], 'ano' if x['je_vlada'] else 'ne', x['n'], z(x['ucast']), z(x['oml']), z(x['neoml']), z(x['odch_p']), len(x['vyst']), len(x['navrhy']), len(x['spolu']), sum(x['pozm'].values()), len(x['zprav']), len(x['interp'])])) + '\n')

    # --- úvod ---
    sen = d['senat']
    prvni = min(h['datum'] for h in hl.values())
    stranka('index.html', 'Jak pracují poslanci a senátoři', f'''<div class="hlava"><h1>Jak pro vás pracují poslanci a&nbsp;senátoři</h1><p class="perex">Kdo chodí hlasovat, kdo navrhuje zákony a&nbsp;kdo na schůzích vystupuje. Sněmovna od {den(prvni)} hlasovala {cislo(len(hl))}krát a&nbsp;tady je vidět každý hlas.</p>
<div class="vyber"><label>Poslanci podle strany<select data-jdi="poslanci.html?klub="><option value="">Vyberte stranu</option>{"".join(f'<option value="{e(k)}">{e(k)} ({kl_n[k]})</option>' for k in kluby)}</select></label><label>Senátor za můj obvod<select data-jdi="senatori.html?obvod="><option value="">Vyberte obvod</option>{"".join(f'<option value="{s["obvod"]}">{e(OBVODY[s["obvod"]])} (č. {s["obvod"]})</option>' for s in sorted(sen, key=lambda s: (DATA.slug(OBVODY[s["obvod"]]), s["obvod"])))}</select></label></div><form class="naseptavac" action="poslanci.html" data-zdroj="data/lide.json"><label for="jmeno">Nebo napište jméno politika</label><input type="search" id="jmeno" name="q" autocomplete="off" placeholder="příjmení poslance nebo senátora"><ul class="nabidka" aria-live="polite" hidden></ul></form></div>
<section class="sal"><h2>Kolik hlasování kdo stihl</h2><p class="tl">Každé kolečko je jeden poslanec. Čím sytější, tím častěji byl přihlášený k&nbsp;hlasování.</p>{sal(L, kluby)}<div class="leg"><span><i class="u1"></i>pod 50 %</span><span><i class="u2"></i>50 až 65 %</span><span><i class="u3"></i>65 až 80 %</span><span><i class="u4"></i>80 až 90 %</span><span><i class="u5"></i>nad 90 %</span></div><p class="bublina" aria-live="polite">Běžný poslanec se účastnil {proc(med['ucast'])} hlasování.</p><p class="m tl">Členové vlády hlasují méně často, protože mají i&nbsp;práci na ministerstvech. Nízká účast sama o&nbsp;sobě neznamená, že někdo nepracuje. <a href="metodika.html">Co čísla říkají a&nbsp;co ne</a></p></section>
<div class="dv"><section><h2>Najděte konkrétní zákon</h2><p class="tl">Napište, čeho se týká, a&nbsp;uvidíte, jak o&nbsp;něm kdo hlasoval.</p><form class="naseptavac" action="zakony.html" data-zdroj="data/zakony.json" data-kmen="1"><label for="zakon">Název nebo číslo zákona</label><input type="search" id="zakon" name="q" autocomplete="off" placeholder="například stavební zákon"><ul class="nabidka" aria-live="polite" hidden></ul></form><p class="m tl zkus">Zkuste: <button type="button">důchodové pojištění</button> <button type="button">školský zákon</button> <button type="button">státní rozpočet</button></p></section>
<section><h2>Kam dál</h2><ul class="r"><li><a href="poslanci.html">Srovnat všech {len(L)} poslanců</a><small>podle stran, účast, vystoupení, návrhy, odchylky od klubu</small></li><li><a href="hlasovani.html">Najít konkrétní hlasování</a><small>a zjistit, kdo jak hlasoval</small></li><li><a href="zakony.html">Projít navržené zákony</a><small>kdo je podal a kde uvízly</small></li><li><a href="vybory.html">Podívat se do výborů</a><small>kdo v nich sedí a které zákony projednávají</small></li><li><a href="senatori.html">Najít senátora</a><small>s odkazy na jeho hlasování a projevy</small></li><li><a href="data/poslanci.csv">Stáhnout data v tabulce</a><small>CSV pro Excel, volně k použití s uvedením zdroje</small></li></ul></section></div>''',
        f'Účast na hlasováních, vystoupení a návrhy zákonů všech {len(L)} poslanců a odkazy na práci senátorů. Z otevřených dat, obnovováno denně.')

    # --- tabulka poslanců ---
    def radek(x):
        c = lambda v, t=None: f'<td class="c" data-v="{-1 if v is None else round(v, 3)}">{t or v}</td>'
        st = 'vláda' if x['je_vlada'] else 'vedení Sněmovny' if x['vedeni'] else ''
        return f'<tr data-h="{e(x["jmeno"] + " " + x["klub"])}" data-klub="{e(x["klub"])}" data-role="{"v" if x["je_vlada"] else ""}"><td data-v="{e(x["prijmeni"] + " " + x["krestni"])}"><a href="poslanec/{x["slug"]}.html">{e(x["prijmeni"])} {e(x["krestni"])}</a>{f"<br><span class=st>{st}</span>" if st else ""}</td><td data-v="{kluby.index(x["klub"])} {e(x["prijmeni"])}">{e(x["klub"])}</td>' + c(x['ucast'], proc(x['ucast'])) + c(x['oml'], proc(x['oml'])) + c(x['neoml'], proc(x['neoml'])) + c(x['odch_p'], proc(x['odch_p'])) + c(len(x['vyst'])) + c(len(x['navrhy']) + len(x['spolu'])) + c(sum(x['pozm'].values())) + c(len(x['zprav'])) + '</tr>'
    th = ''.join(f'<th class="c" scope="col"><button>{t}</button></th>' for t in ['Účast', 'Omluven', 'Bez omluvy', 'Jinak než klub', 'Vystou\u00adpení', 'Návrhy zákonů', 'Pozmě\u00adňovací návrhy', 'Zpravo\u00addaj'])
    stranka('poslanci.html', 'Poslanci: účast, vystoupení a návrhy', f'''<div class="hlava"><h1>Poslanci</h1><p class="perex">Seřazení podle stran od nejpočetnějšího klubu. Kliknutím na záhlaví pořadí změníte. Mandát od voleb v&nbsp;říjnu 2025, data k&nbsp;{STAV}.</p></div><div class="vyber" data-filtr=".lide tbody tr"><label>Jméno<input type="search" id="hledej" autocomplete="off"></label><label>Strana<select data-k="klub"><option value="">Všechny strany</option>{"".join(f"<option>{e(k)}</option>" for k in kluby)}</select></label><label>Členové vlády<select data-k="role"><option value="">Zobrazit</option><option value="bez">Skrýt</option></select></label></div><p class="tl m">Zobrazeno poslanců: <span id="pocet">{len(L)}</span></p><div class="tab lide"><table class="raz"><thead><tr><th scope="col"><button>Jméno</button></th><th scope="col" aria-sort="ascending"><button>Strana</button></th>{th}</tr></thead><tbody>{"".join(map(radek, sorted(L, key=lambda x: kluby.index(x["klub"]))))}</tbody></table></div><p class="m tl">Účast znamená přihlášení k&nbsp;hlasovacímu zařízení. Návrhy zákonů zahrnují i&nbsp;spolupodepsané. „Jinak než klub“ je podíl hlasování, kdy poslanec podpořil návrh, který většina jeho klubu nepodpořila, nebo naopak. <a href="metodika.html">Podrobný postup</a></p>''',
        'Srovnání všech poslanců: účast na hlasováních, omluvy, vystoupení, návrhy zákonů a odchylky od klubu.', 'poslanci.html')

    # --- profily ---
    for x in L:
        z = x['zena']; m = C.OrderedDict()
        for i in sorted(hl, key=int):
            v = d['hlasy'][i].get(x['p'])
            if v and v != 'W': c = m.setdefault((hl[i]['datum'].year, hl[i]['datum'].month), [0, 0]); c[1] += 1; c[0] += v in 'ABK'
        mes = ''.join(f'<div title="{a} z {b} hlasování"><span>{round(100 * a / b)}</span><i style="height:{78 * a / b:.0f}%"></i><span>{MES[k[1] - 1]}</span></div>' for k, (a, b) in m.items())
        role = ', '.join(x['vlada']) or (x['vedeni'][0].capitalize() + ' Sněmovny' if x['vedeni'] else '')
        cis = lambda v, t, s, u='': f'<a href="{u}"><b>{v}</b><span>{t}</span><small>{s}</small></a>' if u and v not in (0, '0') else f'<div><b>{v}</b><span>{t}</span><small>{s}</small></div>'
        Q = f'{PSP}/sqw/'; o = x['o']
        md = lambda k: f'běžný poslanec {cislo(med[k])}'
        org = lambda t, l: f'<h3>{t}</h3><ul class="r">' + ''.join(f'<li>{e(n)}{f"<small>{e(f)}</small>" if f else ""}</li>' for n, f in l) + '</ul>' if l else ''
        vyb_l = ''.join(f'<li><a href="../vybor/{d["vybory"][i]["slug"]}.html">{e(d["vybory"][i]["nazev"])}</a><small>{e(f + ", " if f else "")}od {den(od)}</small></li>' for i, f, od in sorted(x['v_id'], key=lambda q: DATA.slug(d['vybory'][q[0]]['nazev'])))
        zpl = [f'<li>{tt(i, "../")}<small>tisk {tisky[i]["ct"]}, ' + (e(', '.join(sorted(d['vybory'][q]['nazev'] for q in x['zprav_v'][i]))) if i in x['zprav_v'] else 'zpravodaj' + ('ka' if z else '') + ' pro schůzi Sněmovny') + '</small></li>' for i in sorted(x['zprav'], key=lambda i: -int(tisky[i]['ct']))]
        zp = f'<h2>Které návrhy {"měla" if z else "měl"} na starosti jako zpravodaj{"ka" if z else ""} ({len(zpl)})</h2><p class="m tl">Zpravodaj návrh prostuduje a&nbsp;předkládá k&nbsp;němu stanovisko výboru nebo Sněmovně.</p><ul class="r">{"".join(zpl[:8])}</ul>' + (f'<details><summary>Dalších {len(zpl) - 8}</summary><ul class="r">{"".join(zpl[8:])}</ul></details>' if len(zpl) > 8 else '') if zpl else ''
        zak = lambda t, l: f'<h3>{t} ({len(l)})</h3><ul class="r">' + ''.join(f'<li>{tl(i, '../')}<small>podáno {den(tisky[i]["datum"])}, {e(("zákon č. " + tisky[i]["sb"] + " Sb.") if tisky[i]["sb"] else "projednávání skončilo" if tisky[i]["konec"] else "stav: " + tisky[i]["stav"])}</small></li>' for i in sorted(l, key=lambda i: -int(tisky[i]['ct']))) + '</ul>' if l else ''
        SL = {'A': 'pro', 'B': 'proti', 'K': 'zdržel' + ('a' if z else '') + ' se', 'M': 'omluven' + ('a' if z else ''), '@': 'nepřihlášen' + ('a' if z else '')}
        zav = ''.join(f'<li><a href="../hlasovani.html#h{i}">{e(tisky[klic[i][0]]["nazev"])}</a><small>{den(hl[i]["datum"])}: <span class="{v if v != "@" else "X"}">{SL[v]}</span></small></li>' for i in zv[:12] if (v := d['hlasy'][i].get(x['p'])) in SL)
        od = sorted((o for o in x['odch'] if hl[o[0]]['bod'] > 0 and hl[o[0]]['nazev'] not in ('', 'Pořad schůze')), key=lambda o: -int(o[0]))[:8]
        odl = ''.join(f'<li><a href="../hlasovani.html#h{i}">{e(h_n(i))}</a><small>{den(hl[i]["datum"])}, hlasování č. {hl[i]["cislo"]}: {"poslankyně" if z else "poslanec"} <span class="{v}">{SL[v]}</span>, většina klubu {"pro" if vk else "návrh nepodpořila"}</small></li>' for i, v, vk in od)
        vys = sorted(x['vyst'], key=lambda v: (v['schuze'], v['turn']), reverse=True); sk = C.OrderedDict()
        for v in vys: sk.setdefault((v['schuze'], v['den'], v['bod']), []).append(v)
        vl = ''.join(f'<li><a href="{PSP}/eknih/2025ps/stenprot/{s:03d}schuz/s{s:03d}{q[-1]["turn"]:03d}.htm">{e(b or "Vystoupení mimo pojmenovaný bod")}</a><small>{den(dd)}, {len(q)} {skl(len(q), "vystoupení", "vystoupení", "vystoupení")}</small></li>' for (s, dd, b), q in list(sk.items())[:8])
        poz = f'<div class="poz"><p><strong>{"Je členkou" if z else "Je členem"} vlády</strong> ({e(", ".join(x["vlada"]))}). Na hlasování proto chodí méně často než řadoví poslanci a&nbsp;ve Sněmovně vystupuje i&nbsp;za svůj úřad. S&nbsp;ostatními {"ji" if z else "ho"} podle těchto čísel srovnávat nejde.</p></div>' if x['je_vlada'] else f'<div class="poz"><p>Patří do vedení Sněmovny. Řízení schůzí se do počtu vystoupení nezapočítává.</p></div>' if x['vedeni'] else ''
        if x['n'] < len(hl) * .95: poz += f'<div class="poz"><p>Mandát {"získala" if z else "získal"} až v&nbsp;průběhu volebního období, čísla jsou z&nbsp;{cislo(x["n"])} hlasování.</p></div>'
        stranka(f'poslanec/{x["slug"]}.html', f'{x["jmeno"]} ({x["klub"]}): jak pracuje ve Sněmovně', f'''<div class="prof"><img src="{PSP}/eknih/cdrom/2025ps/eknih/2025ps/poslanci/i{x["o"]}.jpg" alt="" onerror="this.style.visibility='hidden'"><div><h1>{e(x["jmeno"])}</h1><p class="perex">{e(x["klub"])}, {e(x["kraj"])}{" kraj" if x["kraj"].endswith("ý") else ""}{", " + e(role) if role else ""}</p><p class="tl" style="margin-top:8px">{"Poslankyně" if z else "Poslanec"} {f"{x['obdobi']}. volební období" if x["obdobi"] > 1 else "poprvé"}. <a href="{PSP}/sqw/detail.sqw?id={x["o"]}&amp;o=10">Oficiální stránka</a></p></div></div>{poz}
<h2>Účast na hlasováních: {proc(x["ucast"])}</h2><div class="pruh" role="img" aria-label="Přihlášen {proc(x["ucast"])}, omluven {proc(x["oml"])}, bez omluvy {proc(x["neoml"])}"><span class="p-a" style="width:{x["ucast"]:.2f}%"></span><span class="p-m" style="width:{x["oml"]:.2f}%"></span><span class="p-x" style="width:{x["neoml"]:.2f}%"></span></div><div class="leg"><span><i class="p-a"></i>{"přihlášena" if z else "přihlášen"} {cislo(x["A"] + x["B"] + x["K"])}×</span><span><i class="p-m"></i>{"omluvena" if z else "omluven"} {cislo(x["M"])}×</span><span><i class="p-x"></i>bez omluvy {cislo(x["X"])}×</span></div><p class="tl m" style="margin-top:10px">Běžný poslanec: účast {proc(med["ucast"])}, omluven {proc(med["oml"])}, bez omluvy {proc(med["neoml"])}. <a href="{PSP}/sqw/hlasovani.sqw?id={x["o"]}&amp;o=10">Hlasování na webu Sněmovny</a></p><h3>Účast po měsících (v&nbsp;%)</h3><div class="mes">{mes}</div>
<h2>Práce v&nbsp;číslech</h2><p class="m tl">Číslo vás dovede přímo na příslušný seznam na webu Sněmovny, u&nbsp;hlasování jinak než klub na náš přehled.</p><div class="cisla">{cis(cislo(len(x["vyst"])), "vystoupení na schůzích", md("vyst") + f", mluvil{'a' if z else ''} v {x['vyst_dny']} {skl(x['vyst_dny'], 'dni', 'dnech', 'dnech')}", f"{PSP}/eknih/2025ps/rejstrik/jmenny/{o}.html")}{cis(len(x["navrhy"]) + len(x["spolu"]), "návrhů zákonů", f"z toho {len(x['navrhy'])} jako hlavní předkladatel{'ka' if z else ''}, " + md("navrhy"), f"{Q}tisky.sqw?o=10&amp;nz={o}")}{cis(cislo(sum(x["pozm"].values())), "pozměňovacích návrhů", f"k {len(x['pozm'])} {skl(len(x['pozm']), 'tisku', 'tiskům', 'tiskům')}, " + md("pozm"), f"{Q}ppn.sqw?o=10&amp;id={o}")}{cis(len(x["zprav"]), "tisků jako zpravodaj" + ("ka" if z else ""), md("zprav"), f"{Q}tisky.sqw?o=10&amp;sn={o}")}{cis(len(x["interp"]), "písemných interpelací na schůzi", "jen ty, kde poslanci nestačila odpověď", f"{Q}tisky.sqw?o=10&amp;pi={o}")}{cis(proc(x["odch_p"]), "hlasování jinak než klub", "běžný poslanec " + proc(med["odch_p"]), f"../hlasovani.html?poslanec={x['slug']}&amp;jen=jinak")}</div>
<div class="dv"><section><h2>Jak {"hlasovala" if z else "hlasoval"} o&nbsp;zákonech</h2><ul class="r">{zav or "<li>Zatím žádné závěrečné hlasování.</li>"}</ul><p style="margin-top:14px"><a href="../hlasovani.html?poslanec={x["slug"]}">Všechna hlasování</a></p></section><section><h2>Kdy {"hlasovala" if z else "hlasoval"} jinak než klub</h2><p class="m tl">Často jde o&nbsp;dílčí nebo pozměňovací návrh, ne o&nbsp;celý zákon.</p><ul class="r">{odl or "<li>Žádná taková věcná hlasování v datech nejsou.</li>"}</ul>{f'<p style="margin-top:14px"><a href="../hlasovani.html?poslanec={x["slug"]}&amp;jen=jinak">Všech {len(x["odch"])} případů</a></p>' if x["odch"] else ""}</section></div>
<div class="dv"><section><h2>O&nbsp;čem {"mluvila" if z else "mluvil"} naposledy</h2><ul class="r">{vl or "<li>Na schůzi zatím " + ("nevystoupila" if z else "nevystoupil") + ".</li>"}</ul><p style="margin-top:14px"><a href="{PSP}/eknih/2025ps/rejstrik/jmenny/{x["o"]}.html">Rejstřík všech vystoupení</a></p></section><section><h2>Kde {"zasedá" if z else "zasedá"}</h2>{f"<h3>Výbory</h3><ul class=r>{vyb_l}</ul>" if vyb_l else ""}{org("Komise", x["komise"])}{org("Stálé delegace", x["delegace"])}{org("Podvýbory", x["podvybory"])}{"" if x["vybory"] or x["komise"] or x["delegace"] else "<p>V žádném výboru ani komisi.</p>"}</section></div>
{zp}<h2>Zákony, pod kterými je {"podepsaná" if z else "podepsaný"}</h2>{zak("Hlavní předkladatel" + ("ka" if z else ""), x["navrhy"])}{zak("Spolupodepsané", x["spolu"])}{"" if x["navrhy"] or x["spolu"] else "<p>Zatím žádný poslanecký návrh zákona.</p>"}''',
            f'{x["jmeno"]}, {x["klub"]}: účast na hlasováních {proc(x["ucast"])}, {len(x["vyst"])} vystoupení, {len(x["navrhy"]) + len(x["spolu"])} návrhů zákonů.', 'poslanci.html', 1)

    # --- hlasování ---
    stranka('hlasovani.html', 'Hlasování Sněmovny: kdo jak hlasoval', f'''<div class="hlava"><h1>Kdo jak hlasoval</h1><p class="perex">Všech {cislo(len(hl))} platných hlasování Sněmovny od {den(prvni)}. Kliknutím na název uvidíte hlasy jednotlivých poslanců. O&nbsp;jednom zákoně se hlasuje víckrát, většinou o&nbsp;dílčích návrzích.</p></div><section id="detail" hidden></section><div class="vyber"><label>Hledat v&nbsp;názvu<input type="search" id="hledej" placeholder="například stavební" autocomplete="off"></label><label>Druh<select id="jen"><option value="">Všechna hlasování</option><option value="vecna">Jen k pojmenovaným bodům</option><option value="zakon">Jen závěrečná o zákonech</option><option value="jinak">Jen jinak než klub (vyberte poslance)</option></select></label><label>Ukázat hlas poslance<select id="kdo"><option value="">Nikoho</option></select></label></div><p class="tl m">Nalezeno hlasování: <span id="pocet"></span></p><div id="hlasovani"><p>Načítám hlasování…</p></div><noscript><p>Seznam potřebuje JavaScript. Data jsou i&nbsp;v&nbsp;<a href="{PSP}/sqw/hlasovani.sqw">oficiálním přehledu Sněmovny</a>.</p></noscript>''', 'Vyhledávání ve všech hlasováních Poslanecké sněmovny po jménech.', 'hlasovani.html')

    # --- zákony ---
    zk = sorted((t for t in tisky.values() if t['druh'] in '123'), key=lambda t: -int(t['ct']))
    slugy = {x['o']: x for x in L}; NAV = {'2': 'poslanec', '3': 'poslanci', '4': 'Senát'}
    def kdo(t, k=''):
        if t['druh'] in '13': return 'vláda' + (f' ({t["kdo"]})' if t['kdo'] else '')
        o = (t['podpisy'] or [(0, 0, t['osoba'])])[0][2]
        if t['navrh'] in '23' and o in slugy: return f'<a href="{k}poslanec/{slugy[o]["slug"]}.html">{e(slugy[o]["jmeno"])}</a>' + (f' a další ({len(t["podpisy"]) - 1})' if len(t['podpisy']) > 1 else '')
        return NAV.get(t['navrh']) or (e(t['kdo']) or 'kraj')
    skup = lambda t: 'vláda' if t['druh'] in '13' else {'2': 'poslanci', '3': 'poslanci', '4': 'Senát'}.get(t['navrh'], 'kraje')
    stavt = lambda t: f've Sbírce č. {t["sb"]}' if t['sb'] else 'projednávání skončilo' if t['konec'] else t['stav'].replace(' - ob. rozprava', '').replace(' - obecná rozprava', '')
    # běžně užívané zkratky, aby je hledání našlo
    bezne = lambda t: ''.join(' ' + z for s, z in [('přidané hodnoty', 'DPH'), ('evidenci tržeb', 'EET'), ('evidence tržeb', 'EET'), ('silničním provozu', 'řidiči řidičák'), ('daních z příjmů', 'daň z příjmu DPFO DPPO'), ('České televizi', 'ČT koncesionářské poplatky')] if s in t['nazev'] + t['dlouhy'])
    pc = C.Counter(map(skup, zk)); pp = C.Counter(skup(t) for t in zk if t['sb'])
    stranka('zakony.html', 'Navržené zákony: kdo je podal a kde jsou', f'''<div class="hlava"><h1>Navržené zákony</h1><p class="perex">Vláda podala {pc["vláda"]} návrhů, poslanci {pc["poslanci"]}, Senát {pc["Senát"]} a&nbsp;kraje {pc["kraje"]}. Ve Sbírce zákonů z&nbsp;nich je {sum(pp.values())}.</p></div><div class="vyber" data-filtr="tbody tr"><label>Název nebo číslo zákona<input type="search" id="hledej" data-kmen="1" autocomplete="off"></label><label>Navrhovatel<select data-k="nav"><option value="">Všichni</option>{"".join(f"<option>{k}</option>" for k in ("vláda", "poslanci", "Senát", "kraje"))}</select></label></div><p class="tl m">Zobrazeno návrhů: <span id="pocet">{len(zk)}</span></p><div class="tab"><table><thead><tr><th>Tisk</th><th>Návrh</th><th>Kdo podal</th><th>Podáno</th><th>Kde je</th></tr></thead><tbody>''' +
        ''.join(f'<tr data-h="{e(t["nazev"] + " " + t["dlouhy"] + " tisk " + t["ct"] + bezne(t))}" data-nav="{skup(t)}"><td>{t["ct"]}</td><td>{tl(t["id"])}{"".join(f"<br><a class=m href=hlasovani.html#h{h}>hlasování {den(hl[h]["datum"])}</a>" for h, _ in t["hlas"])}</td><td>{kdo(t)}</td><td>{den(t["datum"]).replace(chr(160) + str(t["datum"].year), chr(160) + str(t["datum"].year))}</td><td>{e(stavt(t))}</td></tr>' for t in zk) + '</tbody></table></div>', 'Návrhy zákonů v tomto volebním období, jejich předkladatelé a stav projednávání.', 'zakony.html')

    json.dump([[t['nazev'], f"tisk {t['ct']}, {stavt(t)}", f"zakon/{t['ct']}.html", t['dlouhy'] + bezne(t)] for t in zk], open(WEB + '/data/zakony.json', 'w'), ensure_ascii=False, separators=(',', ':'))
    NZ = [('A', 'pro'), ('B', 'proti'), ('K', 'zdrželi se'), ('M', 'omluveni'), ('@', 'nepřihlášeni')]
    def rozpis(i):
        s = C.defaultdict(lambda: C.defaultdict(list))
        for x in d['lide']:
            v = d['hlasy'][i].get(x['p'])
            if v in 'ABKM@' if v else False: s[v][x['klub']].append(x)
        r = ''.join(f'<tr><td>{e(k)}</td>' + ''.join(f'<td class="c">{len(s[v][k]) or "–"}</td>' for v, _ in NZ) + '</tr>' for k in kluby if any(s[v][k] for v, _ in NZ))
        j = ''.join(f'<details{" open" if v in "AB" else ""}><summary><strong class="{v if v != "@" else "X"}">{n}</strong> ({sum(map(len, s[v].values()))})</summary><ul class="jm">' + ''.join(f'<li>{f"<a href=../poslanec/{x["slug"]}.html>{e(x["jmeno"])}</a>" if x["aktivni"] else e(x["jmeno"])} <span class="tl m">{e(k)}</span></li>' for k in kluby for x in s[v][k]) + '</ul></details>' for v, n in NZ if s[v])
        return f'<div class="tab"><table><thead><tr><th>Strana</th>{"".join(f"<th class=c>{n}</th>" for _, n in NZ)}</tr></thead><tbody>{r}</tbody></table></div>{j}'
    def cesta(t):
        r = []
        for v in VY:
            z, u = v['prik'].get(t['id']), v['usn'].get(t['id'], [])
            if not z and not u: continue
            zs = [slugy[o] for o in z['zprav'] if o in slugy] if z else []
            kus = ['výbor návrh projednal navíc' if z and z['navic'] else f'přikázáno {den(z["datum"])}' if z and z['datum'] else '', 'zpravodaj: ' + ', '.join(f'<a href="../poslanec/{x["slug"]}.html">{e(x["jmeno"])}</a> ({e(x["klub"])})' for x in zs) if zs else '', 'usnesení ' + us(t['id'], u) if u else 'usnesení v datech není']
            r.append((z['datum'] if z and z['datum'] else d['stav'].date(), f'<li><a href="../vybor/{v["slug"]}.html">{e(v["nazev"])}</a><small>{"; ".join(filter(None, kus))}</small></li>'))
        return f'<h2>Cesta výbory</h2><ul class="r">{"".join(x for _, x in sorted(r))}</ul>' if r else ''
    for t in zk:
        fin = sorted(t['hlas'], key=lambda h: int(h[0]), reverse=True); fi = {h for h, _ in fin}; dil = [h for h in reversed(t['vse']) if h not in fi]
        zf = ''.join(f'<section><h2>{e(VYSL.get(a, a).capitalize())}</h2><p><strong>{"Přijato" if hl[h]["ok"] else "Nepřijato"}</strong> {den(hl[h]["datum"])}: {hl[h]["pro"]} pro, {hl[h]["proti"]} proti, k&nbsp;přijetí bylo třeba {hl[h]["kvorum"]} hlasů. <a href="{PSP}/sqw/hlasy.sqw?g={h}&amp;l=cz">Oficiální záznam</a></p>{"<p class='m tl'>Sněmovna toto hlasování k&nbsp;zákonu v&nbsp;datech zatím nepřiřadila. Bereme poslední přijaté hlasování k&nbsp;zákonu v&nbsp;den schválení, správnost ověřte v&nbsp;oficiálním záznamu.</p>" if a == "odvozeno" else ""}{rozpis(h)}</section>' for h, a in fin)
        if not fin: zf = f'<div class="poz"><p><strong>O&nbsp;celém zákoně se zatím závěrečně nehlasovalo,</strong> nebo takové hlasování v&nbsp;datech Sněmovny není. Návrh je ve stavu: {e(stavt(t))}.</p></div>'
        zd = f'<h2>{"Další hlasování k&nbsp;návrhu" if fin else "Dosavadní hlasování k&nbsp;návrhu"} ({len(dil)})</h2><p class="m tl">Hlavně o&nbsp;postupu a&nbsp;pozměňovacích návrzích. Co přesně bylo předmětem, je ve stenozáznamu.</p><ul class="r">' + ''.join(f'<li><a href="../hlasovani.html#h{h}">Hlasování č. {hl[h]["cislo"]} na {hl[h]["schuze"]}. schůzi</a><small>{den(hl[h]["datum"])}: {"přijato" if hl[h]["ok"] else "nepřijato"}, {hl[h]["pro"]} pro, {hl[h]["proti"]} proti</small></li>' for h in dil) + '</ul>' if dil else ''
        stranka(f'zakon/{t["ct"]}.html', f'{t["nazev"]}: kdo jak hlasoval', f'<div class="hlava"><h1 class="mensi">{e(t["nazev"])}</h1><p class="perex">{e(t["dlouhy"]) if t["dlouhy"] != t["nazev"] else ""}</p><p style="margin-top:14px">Podal{"a" if t["druh"] in "13" else "i" if t["navrh"] == "3" else ""}: {kdo(t, "../")}, {den(t["datum"])}. Stav: <strong>{e(stavt(t))}</strong>. <a href="{PSP}/sqw/historie.sqw?o=10&amp;t={t["ct"]}">Sněmovní tisk {t["ct"]}</a></p></div>{zf}{cesta(t)}{zd}', f'Jak poslanci hlasovali: {t["nazev"]}. {stavt(t)}.', 'zakony.html', 1)

    # --- výbory ---
    def clenove(v):
        POR = lambda f: 0 if f.startswith('předsed') else 1 if 'místopředsed' in f else 2
        return sorted(v['clenove'], key=lambda c: (POR(c[1]), kluby.index(c[0]['klub']), DATA.slug(c[0]['prijmeni'])))
    pred = lambda v: next((x for x, f, _ in clenove(v) if f.startswith('předsed')), None)
    odk = lambda x, k='': f'<a href="{k}poslanec/{x["slug"]}.html">{e(x["jmeno"])}</a> <span class="tl m">{e(x["klub"])}</span>'
    # čeká = výbor návrh dostal, usnesení k němu v datech není a projednávání neskončilo
    ceka = lambda v: [i for i in v['prik'] if not v['prik'][i]['navic'] and not v['usn'].get(i) and not tisky[i]['konec'] and not tisky[i]['sb']]
    prid = lambda v: sum(not z['navic'] for z in v['prik'].values())
    vb_r = lambda v: f'<tr><td data-v="{e(v["nazev"])}"><a href="vybor/{v["slug"]}.html">{e(v["nazev"])}</a></td><td>{odk(pred(v)) if pred(v) else "–"}</td><td class="c" data-v="{len(v["clenove"])}">{len(v["clenove"])}</td><td class="c" data-v="{prid(v)}">{prid(v)}</td><td class="c" data-v="{sum(map(len, v["usn"].values()))}">{sum(map(len, v["usn"].values()))}</td><td class="c" data-v="{len(ceka(v))}">{len(ceka(v))}</td></tr>'
    stranka('vybory.html', 'Výbory Sněmovny: kdo v nich sedí a co projednávají', f'''<div class="hlava"><h1>Výbory Sněmovny</h1><p class="perex">Ve výborech se zákony rozebírají dřív, než o&nbsp;nich hlasuje celá Sněmovna. Tady je, kdo v&nbsp;nich sedí a&nbsp;co mají na stole.</p></div><div class="tab lide"><table class="raz"><thead><tr><th scope="col" aria-sort="ascending"><button>Výbor</button></th><th scope="col"><button>V&nbsp;čele</button></th>{"".join(f'<th class="c" scope="col"><button>{t}</button></th>' for t in ("Členů", "Přidělených tisků", "Usnesení k&nbsp;tiskům", "Zatím bez usnesení"))}</tr></thead><tbody>{"".join(map(vb_r, VY))}</tbody></table></div><p class="m tl">Tisk je návrh zákona, smlouva nebo zpráva, kterou Sněmovna výboru přikázala. Výbory jednají i&nbsp;o&nbsp;jiných věcech, ty v&nbsp;datech nejsou. Počet tisků proto není měřítkem práce výboru.</p><div class="poz"><p><strong>Kdo na výbor chodí a&nbsp;jak tam hlasuje?</strong> Zákon ukládá uvést v&nbsp;zápisu, jak kdo hlasoval o&nbsp;závěrečném usnesení. Sněmovna ale zápisy vydává jen jako jednotlivé dokumenty a&nbsp;jejich automatické stahování zakazuje. Na stránce každého výboru proto najdete odkaz, kde si je otevřete sami.</p></div>''', 'Složení výborů Poslanecké sněmovny, přidělené návrhy zákonů, zpravodajové a usnesení.', 'vybory.html')
    for v in VY:
        k = VYB_K.get(v['zkr']); url = f'{PSP}/sqw/hp.sqw?k={k or 194}'; dok = f'{PSP}/sqw/hp.sqw?k={k + 2}' if k else url
        kc = C.Counter(x['klub'] for x, _, _ in v['clenove']); w = ceka(v)
        # mandátový a organizační výbor oddíl se zápisy na webu Sněmovny nemají
        dk = f'<p>Zápisy ze schůzí tento výbor na obvyklém místě nezveřejňuje. Podívejte se na <a href="{dok}">jeho dokumenty</a> nebo na <a href="{url}">oficiální stránku výboru</a>.</p>' if v['zkr'] in ('MIV', 'ORGV') else f'<p><strong>Kdo přišel a&nbsp;jak hlasoval</strong> mají ukázat zápisy ze schůzí. <a href="{dok}">Pozvánky, zápisy a&nbsp;zvukové záznamy</a> jsou na webu Sněmovny, stejně jako <a href="{url}">oficiální stránka výboru</a>.</p>'
        por = sorted(set(v['prik']) | set(v['usn']), key=lambda i: -int(tisky[i]['ct']))
        def tr(i):
            z = v['prik'].get(i, dict(datum=None, zprav=[], navic=False))
            zs = ', '.join(f'<a href="../poslanec/{slugy[o]["slug"]}.html">{e(slugy[o]["jmeno"])}</a>' if o in slugy else e(next((x['jmeno'] for x in d['lide'] if x['o'] == o), '')) for o in z['zprav'])
            return f'<tr data-h="{e(tisky[i]["nazev"] + " " + tisky[i]["dlouhy"] + " tisk " + tisky[i]["ct"])}" data-ceka="{"ano" if i in w else "ne"}"><td>{tisky[i]["ct"]}</td><td>{tt(i, "../")}</td><td>{zs or "–"}</td><td>{"projednal navíc" if z["navic"] else den(z["datum"]) or "–"}</td><td>{us(i, v["usn"].get(i, [])) or ("zatím žádné" if i in w else "v datech není")}</td></tr>'
        tab = f'''<h2>Co výbor dostal na stůl</h2><div class="vyber" data-filtr="#tisky tbody tr"><label>Název nebo číslo tisku<input type="search" id="hledej" data-kmen="1" autocomplete="off"></label><label>Usnesení<select data-k="ceka"><option value="">Všechny tisky</option><option value="ano">Zatím bez usnesení ({len(w)})</option></select></label></div><p class="tl m">Zobrazeno tisků: <span id="pocet">{len(por)}</span></p><div class="tab" id="tisky"><table><thead><tr><th>Tisk</th><th>Název</th><th>Zpravodaj</th><th>Přikázáno</th><th>Usnesení výboru</th></tr></thead><tbody>{"".join(map(tr, por))}</tbody></table></div><p class="m tl">Číslo usnesení vede na jeho text na webu Sněmovny. Výbor může k&nbsp;jednomu návrhu přijmout víc usnesení.</p>''' if por else '<h2>Co výbor dostal na stůl</h2><p>Tomuto výboru Sněmovna v&nbsp;tomto období podle dat žádný tisk nepřikázala. Neznamená to, že nepracuje, jeho agenda je jiná.</p>'
        pv = ''.join(f'<li>{e(q["nazev"])}<small>{q["pocet"]} {skl(q["pocet"], "člen", "členové", "členů")}{", v čele " + e(q["predseda"]["jmeno"]) + " (" + e(q["predseda"]["klub"]) + ")" if q["predseda"] else ""}</small></li>' for q in v['podvybory'])
        cl_l = ''.join(f'<li>{odk(x, "../")}{f"<small>{e(f)}</small>" if f else ""}</li>' for x, f, _ in clenove(v))
        stranka(f'vybor/{v["slug"]}.html', f'{v["nazev"]}: členové a projednávané zákony', f'''<div class="hlava"><h1 class="mensi">{e(v["nazev"])}</h1><p class="perex">{len(v["clenove"])} {skl(len(v["clenove"]), "člen", "členové", "členů")}: {", ".join(f"{e(q)}&nbsp;({kc[q]})" for q in kluby if kc[q])}.</p></div><div class="poz">{dk}</div><h2>Kdo ve výboru sedí</h2><ul class="jm cl">{cl_l}</ul>{tab}{f"<h2>Podvýbory ({len(v['podvybory'])})</h2><ul class=r>{pv}</ul>" if pv else ""}''', f'{v["nazev"]} Poslanecké sněmovny: členové, přidělené tisky, zpravodajové a usnesení.', 'vybory.html', 1)

    # --- senátoři ---
    X = SE + '/xqw/xervlet/pssenat/'; ob = d['senat_obdobi']
    def karta(s):
        v = len(s['vyst']); i = s['sid']
        return f'''<article data-h="{e(s["jmeno"] + " " + OBVODY[s["obvod"]] + " " + s["strana"])}" data-obvod="{s["obvod"]}" data-strana="{e(s["strana"])}"><h3>{e(s["jmeno"])}</h3><p class="tl m">Obvod {s["obvod"]}, {e(OBVODY[s["obvod"]])}. {"Bez politické příslušnosti" if s["strana"] == "BEZPP" else e(s["strana"])}. V&nbsp;Senátu {"nově" if s["novy"] else "nepřetržitě"} od roku {s["od"]}.{f" Ve Sněmovně vystoupil{'a' if s['zena'] else ''} {v}×." if v else ""}</p><p class="od m"><a href="{X}hlas?O={ob}&amp;ID={i}">Jak hlasuje</a><a href="{X}vystoupeni?O={ob}&amp;S=&amp;PID={i}">Projevy</a><a href="{X}finddoc?navrh={i}">Návrhy zákonů</a><a href="{X}finddoc?zprav={i}">Zpravodaj</a><a href="{SE}/senatori/index.php?lng=cz&amp;par_3={i}">Profil</a></p></article>'''
    strany = sorted({s['strana'] for s in sen}, key=DATA.slug)
    stranka('senatori.html', 'Senátoři: hlasování, projevy a návrhy', f'''<div class="hlava"><h1>Senátoři</h1><p class="perex">U&nbsp;každého z&nbsp;{len(sen)} senátorů najdete přímou cestu k&nbsp;tomu, jak hlasuje, co říká a&nbsp;co navrhuje.</p></div><div class="poz"><p><strong>Proč tu nejsou čísla jako u&nbsp;poslanců?</strong> Senát hlasování i&nbsp;projevy zveřejňuje, ale jen jako webové stránky. Automatické čtení svého webu zakazuje všem kromě vyhledávačů Seznamu a&nbsp;Googlu. Účast a&nbsp;počty vystoupení proto spočítáme, až Senát data otevře nebo s&nbsp;jejich čtením vysloví souhlas.</p></div><div class="vyber" data-filtr=".sen article"><label>Jméno nebo město<input type="search" id="hledej" autocomplete="off"></label><label>Obvod<select data-k="obvod"><option value="">Všechny obvody</option>{"".join(f'<option value="{s["obvod"]}">{s["obvod"]} – {e(OBVODY[s["obvod"]])}</option>' for s in sorted(sen, key=lambda s: s["obvod"]))}</select></label><label>Politická příslušnost<select data-k="strana"><option value="">Všechny</option>{"".join(f'<option value="{e(k)}">{"bez příslušnosti" if k == "BEZPP" else e(k)}</option>' for k in strany)}</select></label></div><p class="tl m">Zobrazeno senátorů: <span id="pocet">{len(sen)}</span></p><div class="sen">{"".join(map(karta, sen))}</div>''', 'Přehled senátorů podle obvodů s odkazy na jejich hlasování, projevy a návrhy zákonů.', 'senatori.html')

    # --- metodika ---
    stranka('metodika.html', 'Jak to počítáme a co čísla neříkají', f'''<div class="hlava"><h1>Jak to počítáme</h1><p class="perex">Všechna čísla pocházejí z&nbsp;otevřených dat Poslanecké sněmovny. Nikoho neznámkujeme a&nbsp;pro všechny kluby platí stejná pravidla.</p></div>
<h2>Co znamenají ukazatele</h2><div class="tab"><table><thead><tr><th>Ukazatel</th><th>Jak vzniká</th><th>Na co si dát pozor</th></tr></thead><tbody>
<tr><td><strong>Účast</strong></td><td>Podíl hlasování, při nichž byl poslanec přihlášený k&nbsp;hlasovacímu zařízení. Zmatečná hlasování se nepočítají.</td><td>Poslanec může být v&nbsp;sále a&nbsp;nepřihlásit se. Práci ve výboru ani v&nbsp;kraji ukazatel nezahrnuje.</td></tr>
<tr><td><strong>Omluven</strong></td><td>Nebyl přihlášený a&nbsp;čas hlasování spadá do omluvy, kterou eviduje Sněmovna.</td><td>Omluvy se doplňují zpětně, čísla se mohou změnit. Důvod omluvy se neposuzuje.</td></tr>
<tr><td><strong>Bez omluvy</strong></td><td>Nebyl přihlášený a&nbsp;omluva v&nbsp;evidenci není.</td><td>Může jít o&nbsp;protest, dohodu klubů nebo krátkou nepřítomnost.</td></tr>
<tr><td><strong>Jinak než klub</strong></td><td>Podíl hlasování, kdy podpořil návrh, který většina jeho klubu nepodpořila, nebo naopak. „Zdržel se“ a „proti“ se berou stejně, protože mají ve Sněmovně stejný účinek.</td><td>U&nbsp;volných hlasování jde o&nbsp;běžný jev. Nezařazení poslanci ukazatel nemají.</td></tr>
<tr><td><strong>Vystoupení</strong></td><td>Počet vystoupení ve stenozáznamech. Projev přes více záznamů se počítá jednou, řízení schůze vůbec.</td><td>Počet neříká nic o&nbsp;délce ani o&nbsp;kvalitě. Započítává se i&nbsp;krátká poznámka a&nbsp;obstrukce.</td></tr>
<tr><td><strong>Návrhy zákonů</strong></td><td>Poslanecké návrhy, pod kterými je podepsaný. Hlavní předkladatel je první v&nbsp;seznamu.</td><td>Podpis pod návrhem neznamená, že ho poslanec psal.</td></tr>
<tr><td><strong>Pozměňovací návrhy</strong></td><td>Písemné pozměňovací návrhy vložené poslancem.</td><td>Jeden poslanec často vkládá návrhy i&nbsp;za kolegy.</td></tr>
<tr><td><strong>Zpravodaj</strong></td><td>Počet tisků, u&nbsp;nichž byl určen zpravodajem pro schůzi nebo výbor.</td><td>Zpravodaje určuje předseda, organizační výbor nebo výbory.</td></tr>
<tr><td><strong>Přidělené tisky výboru</strong></td><td>Tisky, které byly výboru přikázány. Pouhé doporučení organizačního výboru se nepočítá, ani tisky, které výbor projednal navíc.</td><td>Výbory mají různou agendu, počet tisků neměří jejich práci. Kontroly, slyšení ani petice v&nbsp;něm nejsou.</td></tr>
<tr><td><strong>Zatím bez usnesení</strong></td><td>Tisk výbor dostal, usnesení k&nbsp;němu v&nbsp;datech není a&nbsp;projednávání neskončilo.</td><td>Výbor ho mohl mít na programu a&nbsp;odročit, nebo ho dostal teprve nedávno.</td></tr>
<tr><td><strong>Písemné interpelace</strong></td><td>Interpelace, které Sněmovna eviduje jako samostatný tisk.</td><td>Jen ty, u&nbsp;nichž poslanec nebyl spokojený s&nbsp;odpovědí. Vyřízené interpelace chybějí.</td></tr></tbody></table></div>
<p>„Běžný poslanec“ je medián poslanců mimo vládu, tedy hodnota, nad kterou i&nbsp;pod kterou je polovina z&nbsp;nich. Závěrečná hlasování o&nbsp;zákonech přebíráme tak, jak je Sněmovna přiřadila k&nbsp;jednotlivým tiskům. Kde přiřazení ještě chybí, bereme poslední přijaté hlasování k&nbsp;zákonu v&nbsp;den schválení a&nbsp;označujeme ho „nejspíš závěrečné schválení“.</p>
<h2>Co stát neukazuje</h2><ul class="r"><li><strong>Čísla o&nbsp;senátorech.</strong> Senát nemá otevřená data o&nbsp;hlasování a&nbsp;pravidla jeho webu automatické čtení zakazují.<small><a href="{SE}/robots.txt">Pravidla webu Senátu pro roboty</a></small></li><li><strong>Docházku a&nbsp;hlasování ve výborech.</strong> Zákon jména hlasujících v&nbsp;zápisu vyžaduje, Sněmovna je ale vydává jen jako jednotlivé dokumenty a&nbsp;jejich automatické stahování zakazuje.<small><a href="{PSP}/robots.txt">Pravidla webu Sněmovny pro roboty</a>, § 43 <a href="{PSP}/docs/laws/1995/90.html">jednacího řádu</a></small></li><li><strong>Ústní interpelace.</strong> Zveřejněný soubor končí dubnem 2025, za toto volební období v&nbsp;něm nic není.</li><li><strong>Délku projevů.</strong> Data neuvádějí, jak dlouho kdo mluvil.</li><li><strong>Náhrady a&nbsp;asistenty.</strong> Sněmovna je vydává jen v&nbsp;odpovědích na žádosti o&nbsp;informace.</li></ul>
<h2>Kontrola a&nbsp;opravy</h2><p>Data se obnovují každou noc. Před zveřejněním se u&nbsp;každého hlasování ověřuje, že součet jednotlivých hlasů odpovídá oficiálnímu výsledku. Když kontrola neprojde, zůstane na webu předchozí verze.</p><p>Chybu nahlaste na <a href="{REPO}/issues">GitHubu</a>, kde je i&nbsp;celý program. Zpracovávají se jen údaje o&nbsp;výkonu veřejné funkce, které zveřejnila Sněmovna.</p>''', 'Vysvětlení ukazatelů, jejich omezení a toho, co stát o práci poslanců a senátorů neukazuje.', 'metodika.html')
    print('hotovo:', sum(len(f) for _, _, f in os.walk(WEB)), 'souborů')


if __name__ == '__main__': main()
