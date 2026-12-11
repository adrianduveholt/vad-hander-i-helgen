"""vastsverige.com – Västsveriges evenemangskalender, filtret "Barnvänligt", för Kungälv, Stenungsund och Tjörn.

Endpointen är den som sajtens egen sida anropar (inofficiell). Geo-filtret ignoreras av servern,
så avståndet tas från ortnamnet i City.
"""
import json
from urllib.parse import quote

import common
from common import stabilt_id, text

NAMN = 'Västsverige'
BAS = 'https://www.vastsverige.com'
SAJTER = {'Kungälv': ('330962', '330964'), 'Stenungsund': ('278069', '278071'), 'Tjörn': ('312794', '312802')}
FILTER = quote(quote(json.dumps([{'ID': 247, 'Cat': [248], 'CatObjects': [{'text': 'Barnvänligt', 'id': 248, 'categories': None}]}], ensure_ascii=False)))


def sida(site, settings, n):
    url = (f'{BAS}/sv/businesslist/list/?vgrform=1&includeCategories=true&page={n}&site={site}&settings={settings}'
           f'&sort=Date&lang=sv&dayrange=120&filter={FILTER}')
    return common.hamta(url, som='json')


def hamta():
    ut, sett = [], set()
    for kommun, (site, settings) in SAJTER.items():
        n, totalt = 1, 1
        while (n - 1) * 12 < totalt and n <= 10:
            d = sida(site, settings, n)
            totalt = d.get('totalHits') or 0
            for h in d.get('extendedHits') or []:
                if h['Id'] in sett:
                    continue
                sett.add(h['Id'])
                ut += omvandla(h, kommun)
            n += 1
    return ut


def omvandla(h, kommun):
    city = text(h.get('City'))
    delar = [x.strip() for x in city.split(',')]
    ort = delar[-1] if delar and common.ort_minuter(delar[-1]) else kommun
    plats = delar[0] if delar and delar[0] != ort else None
    bild = (h.get('ImageSizes') or {}).get('UrlW425')
    bas = {
        'titel': text(h.get('Heading')), 'plats': plats, 'ort': ort,
        'minuter': common.ort_minuter(city) or common.ort_minuter(kommun),
        'beskrivning': text(h.get('Tagline') or h.get('Intro') or h.get('Description')),
        'url': BAS + h['Url'].split('?')[0] if h.get('Url') else None,
        'bild': BAS + bild if bild and bild.startswith('/') else bild,
        '_familjekalla': True,
    }
    poster = []
    for d in h.get('Dates') or []:
        dag = (d.get('Date') or '')[:10]
        tider = d.get('Times') or []
        if tider:
            for t in tider[:1]:  # flera tider samma dag: visa första, texten på sidan har resten
                poster.append((f"{dag}T{t['Start']}", f"{dag}T{t['End']}" if t.get('End') else None))
        elif dag:
            poster.append((dag, None))
    if not poster:
        poster = [(common.tidstampel(h.get('Start')), common.tidstampel(h.get('End')))]
    return common.perioder(bas, 'vs', h['Id'], poster)
