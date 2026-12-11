"""Göteborgs bibliotek – "Bibliotekens aktiviteter för barn" (serverrenderad HTML, allt är gratis)."""
import re
from datetime import date

import common
from common import soppa, text

NAMN = 'Göteborgs bibliotek'
BAS = 'https://goteborg.se'
URL = BAS + '/wps/portal/start/uppleva-och-gora/bibliotek/for-barn/bibliotekens-aktiviteter-for-barn?page={}'
MANAD = {m: i + 1 for i, m in enumerate(['januari', 'februari', 'mars', 'april', 'maj', 'juni', 'juli', 'augusti',
                                          'september', 'oktober', 'november', 'december'])}


def dag_ur(s, idag):
    m = re.search(r'(\d{1,2})\s+(' + '|'.join(MANAD) + r')(?:\s+(\d{4}))?', s, re.I)
    if not m:
        return None
    d = date(int(m[3]) if m[3] else idag.year, MANAD[m[2].lower()], int(m[1]))
    if not m[3] and d < date.fromordinal(idag.toordinal() - 30):
        d = d.replace(year=d.year + 1)
    return d


def ledig_dag(d: date) -> bool:
    """Helg, röd dag eller jul-/nyårsveckorna. Vardagsaktiviteter är inte relevanta för sidan."""
    return d.weekday() >= 5 or (d.month == 12 and d.day >= 21) or (d.month == 1 and d.day <= 6) \
        or (d.month, d.day) in {(5, 1), (6, 6)}


def hamta():
    idag = common.idag()
    rader = {}
    for n in range(0, 20):
        kort = soppa(common.hamta(URL.format(n))).select('[data-testid="kalendarium-activity"]')
        if not kort:
            break
        for k in kort:
            a = k.select_one('[data-testid="activity-link"]')
            if not a:
                continue
            if 'inställd' in k.get_text(' ', strip=True).lower():
                continue
            falt = {dt.get_text(strip=True): dd.get_text(' ', strip=True) for dt, dd in zip(k.select('dt'), k.select('dd'))}
            dag = dag_ur(falt.get('Datum', ''), idag)
            if not dag or not ledig_dag(dag):
                continue
            tider = re.findall(r'(\d{1,2}):(\d{2})', falt.get('Tid', ''))
            start = f'{dag}T{int(tider[0][0]):02d}:{tider[0][1]}' if tider else str(dag)
            slut = f'{dag}T{int(tider[1][0]):02d}:{tider[1][1]}' if len(tider) > 1 else None
            titel = text(a.get_text())
            bibliotek = text((k.select_one('.c-card__byline') or a).get_text())
            img = k.select_one('img')
            nyckel = (titel, bibliotek)
            r = rader.setdefault(nyckel, {'bas': {
                'titel': titel, 'plats': bibliotek, 'ort': bibliotek.replace('bibliotek', '').strip() or 'Göteborg',
                'minuter': common.ort_minuter(bibliotek) or 20, 'gratis': True, 'pris': 'Gratis', 'miljo': 'inne',
                'kategori': 'bibliotek' if not re.search(r'teater|film|konsert|musik', titel, re.I) else None,
                'url': BAS + a['href'], 'bild': img['src'] if img and img.get('src', '').startswith('http') else None,
                '_familjekalla': True,
            }, 'poster': []})
            r['poster'].append((start, slut))
    ut = []
    for (titel, bibliotek), r in rader.items():
        bas = {k: v for k, v in r['bas'].items() if v is not None}
        ut += common.perioder(bas, 'gbib', f'{titel}|{bibliotek}', r['poster'], sla_ihop=False)
    return ut
