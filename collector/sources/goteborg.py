"""goteborg.com – Göteborg & Co:s evenemang, taggen Barn & familj (2508).

Datan ligger i sidans __NUXT_DATA__ (Nuxt/devalue: en platt lista där värden pekar på index).
cms.goteborg.com har Disallow: / i robots.txt, så vi läser bara den publika sidan.
"""
import json
import re
from datetime import date

import common

from common import hamta as hamta_url, stabilt_id, text

NAMN = 'goteborg.com'
URL = 'https://www.goteborg.com/evenemang?tags=2508&page={}'
SPECIAL = ('Reactive', 'ShallowReactive', 'Ref', 'ShallowRef', 'EmptyRef', 'Set', 'Map', 'NuxtError')


def avkoda(a: list):
    cache = {}

    def r(i, djup=0):
        if not isinstance(i, int) or i < 0 or i >= len(a) or djup > 60:
            return i
        if i in cache:
            return cache[i]
        v = a[i]
        if isinstance(v, list):
            if v and isinstance(v[0], str) and v[0] in SPECIAL + ('Date',):
                ut = v[1] if v[0] == 'Date' else (r(v[1], djup + 1) if len(v) > 1 else None)
            else:
                ut = [r(x, djup + 1) for x in v]
        elif isinstance(v, dict):
            ut = {k: r(x, djup + 1) for k, x in v.items()}
        else:
            ut = v
        cache[i] = ut
        return ut

    return r(0)


def events_i(o, ut):
    if isinstance(o, dict):
        if o.get('type') == 'event' and isinstance(o.get('information'), dict) and 2508 in (o.get('tags') or []):
            ut.append(o)
        for x in o.values():
            events_i(x, ut)
    elif isinstance(o, list):
        for x in o:
            events_i(x, ut)


def hamta():
    ut, sett = [], set()
    for sida in range(1, 6):
        try:
            html = hamta_sida(sida)
        except Exception:
            if sida == 1:
                raise
            break  # sidan efter den sista ger 404
        m =re.search(r'<script[^>]*id="__NUXT_DATA__"[^>]*>(.*?)</script>', html, re.S)
        if not m:
            break
        hittade = []
        events_i(avkoda(json.loads(m.group(1))), hittade)
        nya = 0
        for e in hittade:
            if e.get('id') in sett:
                continue
            sett.add(e['id']); nya += 1
            ut += omvandla(e)
        if not nya:
            break
    return ut


def hamta_sida(n):
    return hamta_url(URL.format(n))


def omvandla(e):
    inf = e.get('information') or {}
    titel = e['title']['rendered'] if isinstance(e.get('title'), dict) else e.get('title')
    plats = (inf.get('place') or {}).get('title')
    pris = inf.get('pricing') or {}
    gratis = bool(pris.get('free')) if isinstance(pris, dict) else False
    datum = [d for d in (inf.get('dates') or []) if isinstance(d, dict) and d.get('start')]
    beskr = text((e.get('excerpt') or {}).get('rendered') if isinstance(e.get('excerpt'), dict) else '')
    innehall = text((e.get('content') or {}).get('rendered')) if isinstance(e.get('content'), dict) else ''
    if innehall and len(beskr) < 200:
        beskr = (beskr + ' ' + innehall).strip()
    bild = None
    try:
        storlekar = e['_embedded']['wp:featuredmedia'][0]['media_details']['sizes']
        bild = (storlekar.get('medium') or storlekar.get('large'))['source_url']
    except (KeyError, IndexError, TypeError):
        pass
    loc = ((inf.get('contact') or {}).get('location')) or {}
    if not isinstance(loc, dict):
        loc = {}
    bas = {
        'titel': text(titel), 'plats': text(plats) if plats else None, 'ort': loc.get('city') or 'Göteborg', 'url': e.get('link'),
        'lat': loc.get('lat'), 'lon': loc.get('lng'), '_taggar': [str((inf.get('labels') or {}).get('category_heading') or '')],
        'gratis': gratis, 'pris': 'Gratis' if gratis else None, 'beskrivning': beskr, 'bild': bild,
        '_familjekalla': True,
    }
    # Datum som ligger dag efter dag slås ihop till en period, så att t.ex. "dagligen 25 nov–20 dec"
    # eller "fre–sön" blir ett kort i stället för ett per dag.
    idag = str(common.idag())
    datum = sorted((d for d in datum if (d.get('end') or d['start'])[:10] >= idag), key=lambda d: d['start'])
    grupper = []
    for d in datum:
        dag = date.fromisoformat(d['start'][:10])
        if grupper and (dag - grupper[-1][-1][0]).days <= 1:
            grupper[-1].append((dag, d))
        else:
            grupper.append([(dag, d)])
    # Två datum med upp till 45 dagars mellanrum är i listdatan en period (första och sista dag),
    # t.ex. "Jul på Aeroseum 26 dec–10 jan". Många perioder (permanenta utställningar) blir en enda.
    if len(datum) == 2 and 2 <= (grupper[-1][0][0] - grupper[0][0][0]).days <= 45 or len(grupper) > 6:
        grupper = [[x for g in grupper for x in g]]
    ut = []
    for g in grupper:
        forsta, sista = g[0][1], g[-1][1]
        if len(g) == 1 or g[0][0] == g[-1][0]:
            for _, d in g:
                ut.append({**bas, 'id': stabilt_id('gbg', e['id'], d['start']), 'start': d['start'], 'slut': d.get('end')})
        else:
            slut = (sista.get('end') or sista['start'])[:10]
            ut.append({**bas, 'id': stabilt_id('gbg', e['id'], 'p', slut), 'start': forsta['start'][:10], 'slut': slut})
    return ut
