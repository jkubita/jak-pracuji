# Jak pracují

Statický web o práci poslanců a senátorů: účast na hlasováních, jmenovité hlasy, vystoupení, návrhy zákonů. Neziskový projekt, nejde o web Parlamentu.

- **Zdroj:** [otevřená data Poslanecké sněmovny](https://www.psp.cz/sqw/hp.sqw?k=1300), nic jiného se nestahuje.
- **Senát:** `robots.txt` na senat.cz automatické čtení zakazuje (kromě Seznamu a Googlu). Web proto u senátorů jen odkazuje na jejich oficiální stránky.
- **Obnova:** každou noc přes GitHub Actions (`.github/workflows/web.yml`). Když data neprojdou kontrolou, zůstane předchozí verze.

## Spuštění

```
python3 sber/sestav.py            # stáhne data a sestaví web/
python3 sber/sestav.py slozka     # použije už stažené ZIPy
```

Stačí Python 3.12+, bez dalších knihoven. Výpočty jsou v `sber/data.py`, stránky v `sber/sestav.py`, vzhled ve `staticke/`.

Při dalším volebním období se změní `OBDOBI`, název souboru `hl-2025ps` a cesty `2025ps`.

Písmo Schibsted Grotesk: licence SIL OFL, viz `staticke/pismo-LICENCE.txt`.
