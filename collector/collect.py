"""Samlar evenemang från alla källor och skriver app/data/events.json + vader.json.

Kör lokalt:  py -I collector/collect.py   (eller python collector/collect.py i Actions)
Flaggor:     --bara kungalv,goteborg   kör bara vissa källor
             --torr                   skriv inget, visa bara sammanfattning
"""
from __future__ import annotations

import argparse
import importlib
import json
import pkgutil
import sys
import traceback
from datetime import datetime, timedelta
from pathlib import Path

ROT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))

import yaml  # noqa: E402

import common  # noqa: E402
import sources  # noqa: E402
from vader import hamta_vader  # noqa: E402

UT = ROT / 'app' / 'data'
DATA = ROT / 'data'
FALT = ['id', 'titel', 'start', 'slut', 'plats', 'ort', 'lat', 'lon', 'minuter', 'pris', 'gratis', 'miljo', 'alder',
        'kategori', 'beskrivning', 'url', 'kalla', 'bild', 'toppval', 'tips']


def las_json(p: Path, standard):
    try:
        return json.loads(p.read_text(encoding='utf-8'))
    except (FileNotFoundError, json.JSONDecodeError):
        return standard


def las_yaml(p: Path, standard):
    try:
        return yaml.safe_load(p.read_text(encoding='utf-8')) or standard
    except FileNotFoundError:
        return standard


def stada(e: dict) -> dict | None:
    e['start'] = common.tidstampel(e.get('start'))
    e['slut'] = common.tidstampel(e.get('slut')) if e.get('slut') else None
    if not e.get('titel') or not e['start']:
        return None
    if e['slut'] and e['slut'] <= e['start'][:10] and len(e['slut']) == 10:
        e['slut'] = None
    e['titel'] = common.text(e['titel'])[:120]
    if e.get('beskrivning'):
        e['beskrivning'] = common.kort_text(e['beskrivning'], 420)
    common.berika(e)
    if e.get('lat') and e.get('lon') and not e.get('minuter'):
        e['minuter'] = common.minuter(e['lat'], e['lon'])
        e['lat'], e['lon'] = round(float(e['lat']), 4), round(float(e['lon']), 4)
    if not e.get('minuter'):
        e['minuter'] = common.ort_minuter(e.get('ort')) or common.ort_minuter(e.get('plats'))
    return {k: e[k] for k in FALT if e.get(k) not in (None, '', [])} | ({'gratis': e['gratis']} if 'gratis' in e else {})


def tips() -> list[dict]:
    ut = []
    for i, t in enumerate(las_yaml(DATA / 'tips.yaml', {}).get('tips') or []):
        t = dict(t)
        t.setdefault('kalla', 'Tips')
        t['tips'] = True
        t.setdefault('id', common.stabilt_id('tips', t.get('titel'), t.get('start')))
        t['_familjekalla'] = True
        ut.append(t)
    return ut


def nyckel(e: dict) -> str:
    """För dubblettkontroll: samma titel samma dag."""
    import re
    t = re.sub(r'[^a-zåäö0-9]', '', e['titel'].lower())[:30]
    return f"{t}|{e['start'][:10]}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--bara', default='')
    ap.add_argument('--torr', action='store_true')
    args = ap.parse_args()
    bara = {s for s in args.bara.split(',') if s}

    tidigare = las_json(UT / 'events.json', {'events': []})
    idag = common.idag()
    horisont = idag + timedelta(days=400)
    status, alla = [], []

    for mod in pkgutil.iter_modules(sources.__path__):
        if bara and mod.name not in bara:
            continue
        m = importlib.import_module(f'sources.{mod.name}')
        namn = getattr(m, 'NAMN', mod.name)
        try:
            lista = m.hamta()
            for e in lista:
                e.setdefault('kalla', namn)
                e['_kallmodul'] = mod.name
            alla += lista
            status.append({'kalla': namn, 'antal': len(lista), 'ok': True})
            print(f'✓ {namn}: {len(lista)} st')
        except Exception as ex:  # en trasig källa får inte stoppa resten
            traceback.print_exc()
            gamla = [e for e in tidigare['events'] if e.get('_mod') == mod.name or e.get('kalla') == namn]
            alla += gamla
            status.append({'kalla': namn, 'antal': len(gamla), 'ok': False, 'fel': str(ex)[:200]})
            print(f'✗ {namn}: {ex} (behåller {len(gamla)} gamla)')

    alla += tips()
    just = las_yaml(DATA / 'justeringar.yaml', {})
    dolj, toppval = set(just.get('dolj') or []), set(just.get('toppval') or [])

    ut, sett = [], {}
    for raw in alla:
        mod = raw.get('_kallmodul')
        common.berika(raw)  # ålder m.m. behövs för sållningen
        if not raw.get('tips') and not common.passar_smabarn(raw):
            continue
        e = stada(dict(raw))
        if not e or e['id'] in dolj:
            continue
        slut = (e.get('slut') or e['start'])[:10]
        if slut < idag.isoformat() or e['start'][:10] > horisont.isoformat():
            continue
        if e.get('minuter') and e['minuter'] > 40:
            continue
        if e['id'] in toppval:
            e['toppval'] = True
        if mod:
            e['_mod'] = mod
        k = nyckel(e)
        if k in sett:  # dubblett: behåll tipset eller den med mest info
            old = sett[k]
            if e.get('tips') or len(json.dumps(e)) > len(json.dumps(old)) and not old.get('tips'):
                ut[ut.index(old)] = e; sett[k] = e
            continue
        sett[k] = e
        ut.append(e)

    ut.sort(key=lambda e: (e['start'], e['titel']))
    print(f'\nTotalt {len(ut)} evenemang efter sållning ({len(alla)} innan).')
    if args.torr:
        return

    UT.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().astimezone().isoformat(timespec='minutes')
    (UT / 'events.json').write_text(json.dumps({'uppdaterad': stamp, 'kallor': status, 'events': ut}, ensure_ascii=False, indent=1), encoding='utf-8')
    try:
        v = hamta_vader()
        (UT / 'vader.json').write_text(json.dumps(v, ensure_ascii=False, indent=1), encoding='utf-8')
        print(f"Väder: {len(v['dagar'])} dagar")
    except Exception as ex:
        print('Väder misslyckades:', ex)


if __name__ == '__main__':
    main()
