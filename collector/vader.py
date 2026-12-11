"""Dagsprognos för Kungälv från SMHI:s öppna API (snow1g, ca 10 dygn framåt)."""
from collections import Counter, defaultdict
from datetime import datetime
from zoneinfo import ZoneInfo

from common import hamta

URL = 'https://opendata-download-metfcst.smhi.se/api/category/snow1g/version/1/geotype/point/lon/11.98/lat/57.87/data.json'
TZ = ZoneInfo('Europe/Stockholm')

SYMBOL = {
    1: ('☀️', 'Klart'), 2: ('🌤️', 'Nästan klart'), 3: ('⛅', 'Växlande moln'), 4: ('⛅', 'Halvklart'),
    5: ('☁️', 'Molnigt'), 6: ('☁️', 'Mulet'), 7: ('🌫️', 'Dimma'), 8: ('🌦️', 'Lätta regnskurar'),
    9: ('🌦️', 'Regnskurar'), 10: ('🌧️', 'Kraftiga regnskurar'), 11: ('⛈️', 'Åska'), 12: ('🌨️', 'Lätta snöblandade skurar'),
    13: ('🌨️', 'Snöblandade skurar'), 14: ('🌨️', 'Kraftiga snöblandade skurar'), 15: ('🌨️', 'Lätta snöbyar'),
    16: ('🌨️', 'Snöbyar'), 17: ('🌨️', 'Kraftiga snöbyar'), 18: ('🌧️', 'Lätt regn'), 19: ('🌧️', 'Regn'),
    20: ('🌧️', 'Kraftigt regn'), 21: ('⛈️', 'Åska'), 22: ('🌨️', 'Lätt snöblandat regn'), 23: ('🌨️', 'Snöblandat regn'),
    24: ('🌨️', 'Kraftigt snöblandat regn'), 25: ('❄️', 'Lätt snöfall'), 26: ('❄️', 'Snöfall'), 27: ('❄️', 'Kraftigt snöfall'),
}


def hamta_vader() -> dict:
    d = hamta(URL, som='json')
    temp, ned, sym = defaultdict(list), defaultdict(float), defaultdict(Counter)
    for ts in d['timeSeries']:
        t = datetime.fromisoformat(ts['time'].replace('Z', '+00:00')).astimezone(TZ)
        dag = t.date().isoformat()
        v = ts['data']
        if 'air_temperature' in v:
            temp[dag].append(v['air_temperature'])
        if 8 <= t.hour <= 18:
            ned[dag] += max(0.0, v.get('precipitation_amount_mean') or 0)
            if v.get('symbol_code'):
                sym[dag][int(v['symbol_code'])] += 1
    dagar = {}
    for dag, ts in temp.items():
        if not sym[dag]:
            continue
        # Välj den "blötaste" vanliga symbolen så att regn inte försvinner bakom moln
        vanliga = sym[dag].most_common(3)
        kod = max(vanliga, key=lambda x: (x[0] >= 8) * 10 + x[1])[0]
        ikon, beskr = SYMBOL.get(kod, ('·', ''))
        dagar[dag] = {'tmax': round(max(ts), 1), 'tmin': round(min(ts), 1), 'nederbord': round(ned[dag], 1), 'ikon': ikon, 'text': beskr}
    return {'uppdaterad': d.get('createdTime'), 'kalla': 'SMHI', 'dagar': dagar}
