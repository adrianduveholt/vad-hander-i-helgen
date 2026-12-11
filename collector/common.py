"""Gemensamma hjälpfunktioner för insamlingen: hämtning, JSON-LD, klassning av evenemang."""
from __future__ import annotations

import hashlib
import json
import re
import time
import urllib.robotparser
from datetime import date, datetime
from html import unescape
from urllib.parse import urlparse

import requests
from bs4 import BeautifulSoup

UA = 'vad-hander-i-helgen/1.0 (privat familjesida; +https://github.com/adrianduveholt/vad-hander-i-helgen)'
SESSION = requests.Session()
SESSION.headers.update({'User-Agent': UA, 'Accept-Language': 'sv-SE,sv;q=0.9'})
_robots: dict[str, urllib.robotparser.RobotFileParser | None] = {}


def tillatet(url: str) -> bool:
    """Respekterar robots.txt per värd."""
    u = urlparse(url)
    bas = f'{u.scheme}://{u.netloc}'
    if bas not in _robots:
        rp = urllib.robotparser.RobotFileParser()
        try:
            r = SESSION.get(bas + '/robots.txt', timeout=15)
            rp.parse(r.text.splitlines() if r.status_code == 200 else [])
        except requests.RequestException:
            rp.parse([])
        _robots[bas] = rp
    return _robots[bas].can_fetch(UA, url)


def hamta(url: str, *, som='text', **kw):
    if not tillatet(url):
        raise PermissionError(f'robots.txt stoppar {url}')
    for forsok in range(3):
        time.sleep(0.6 + forsok * 4)  # snäll mot servrarna, längre paus vid omförsök
        try:
            r = SESSION.get(url, timeout=30, **kw)
        except requests.RequestException:
            if forsok == 2:
                raise
            continue
        if r.status_code < 500:
            break
    r.raise_for_status()
    return r.json() if som == 'json' else r.text


def soppa(html: str) -> BeautifulSoup:
    return BeautifulSoup(html, 'html.parser')


def jsonld_events(html: str) -> list[dict]:
    """Plockar ut alla schema.org Event-objekt ur en HTML-sida."""
    ut = []
    for tag in soppa(html).find_all('script', type='application/ld+json'):
        try:
            data = json.loads(tag.string or tag.get_text() or 'null')
        except json.JSONDecodeError:
            continue
        stack = data if isinstance(data, list) else [data]
        while stack:
            o = stack.pop()
            if isinstance(o, list):
                stack.extend(o); continue
            if not isinstance(o, dict):
                continue
            if '@graph' in o:
                stack.extend(o['@graph'])
            typ = o.get('@type')
            typer = typ if isinstance(typ, list) else [typ]
            if any(isinstance(t, str) and t.endswith('Event') for t in typer):
                ut.append(o)
    return ut


def text(s) -> str:
    if s is None:
        return ''
    s = unescape(str(s))
    s = re.sub(r'<[^>]+>', ' ', s)
    return re.sub(r'\s+', ' ', s).strip()


def kort_text(s, n=280) -> str:
    s = text(s)
    return s if len(s) <= n else s[: n - 1].rsplit(' ', 1)[0] + '…'


def tidstampel(s) -> str | None:
    """Gör om olika datumformat till lokal 'YYYY-MM-DD' eller 'YYYY-MM-DDTHH:MM'."""
    if not s:
        return None
    s = str(s).strip()
    m = re.match(r'(\d{4}-\d{2}-\d{2})(?:[T ](\d{2}:\d{2}))?', s)
    if not m:
        return None
    if m.group(2):
        # Tider med zon räknas om till svensk tid
        if re.search(r'(Z|[+-]\d{2}:?\d{2})$', s):
            try:
                from zoneinfo import ZoneInfo
                dt = datetime.fromisoformat(s.replace('Z', '+00:00')).astimezone(ZoneInfo('Europe/Stockholm'))
                if dt.hour == 0 and dt.minute == 0:
                    return dt.strftime('%Y-%m-%d')
                return dt.strftime('%Y-%m-%dT%H:%M')
            except ValueError:
                pass
        if m.group(2) == '00:00':
            return m.group(1)
        return f'{m.group(1)}T{m.group(2)}'
    return m.group(1)


def stabilt_id(kalla: str, *delar) -> str:
    h = hashlib.sha1('|'.join(str(d) for d in delar).encode()).hexdigest()[:10]
    return f'{kalla}-{h}'


# --- Klassning -------------------------------------------------------------

BARN = re.compile(r'\b(barn|bebis|baby|familj|små ?barn|förskol|sagostund|sago|knatte|kids|junior|0[–-]\d|1[–-]\d|2[–-]\d|3[–-]\d|bäbis|rytmik|babyrytmik|tomte|lucia|pyssel|lekland|lek)\w*', re.I)
VUXEN = re.compile(r'\b(18 ?år|20 ?år|vuxna|pensionär|seniorer|vinprovning|ölprovning|whisky|afterwork|stand[- ]?up|nattklubb|föreläsning|konstvandring för vuxna|språkcafé|it-hjälp|digital hjälp|släktforsk|bokcirkel|julbord|afternoon tea|stick & stygn|tjejcamp|dja\b|spela i band|skrivarworkshop|smycken|prata/skapa|läsklubb|mattehjälp|läxhjälp|schack|pokémon|manga|bokklubb|k-pop|after school|mellanstadie|animation|quiz)\w*', re.I)

KATEGORIER = [
    ('jul', r'jul|tomte|lucia|advent|pepparkak|gran|nissar'),
    ('bibliotek', r'bibliotek|sagostund|högläsning|bokprat|läsning'),
    ('teater', r'teater|föreställning|dockteater|cirkus|trolleri|magi|clown'),
    ('musik', r'konsert|musik|sång|rytmik|kör|orkester|disco'),
    ('film', r'\bfilm|bio\b|kortfilm'),
    ('skapa', r'pyssel|skapa|verkstad|workshop|måla|rita|lera|bygg'),
    ('marknad', r'marknad|loppis|mässa|torgdag'),
    ('museum', r'museum|museet|utställning|dinosaur|science|universeum'),
    ('djur', r'djur|bondgård|gård|getter|häst|ponny|zoo|akvari'),
    ('bad', r'\bbad|simhall|äventyrsbad|plask'),
    ('sport', r'skridsko|skid|pulka|fotboll|idrott|klätter|gympa|sport|åka skidor'),
    ('natur', r'natur|skog|vandring|promenad|reservat|friluft|strand|park'),
    ('fest', r'fest|karneval|firande|nyår|påsk|valborg|midsommar|nationaldag'),
    ('lek', r'lek|lekland|lekplats|bus'),
]


def kategori(s: str) -> str:
    for namn, rx in KATEGORIER:
        if re.search(rx, s, re.I):
            return namn
    return 'ovrigt'


def miljo(s: str) -> str | None:
    s = s.lower()
    ute = re.search(r'utomhus|\bute\b|promenad|vandring|skog|park|torg|pulka|skridsko|fästning|strand|brasa|fackeltåg', s)
    inne = re.search(r'inomhus|bibliotek|museum|museet|teater|salong|scen|hall|kyrka|aula|biograf|kulturhus|sal\b', s)
    if ute and inne:
        return 'blandat'
    return 'ute' if ute else 'inne' if inne else None


def alder(s: str) -> list[int] | None:
    m = re.search(r'(\d{1,2})\s*[–-]\s*(\d{1,2})\s*år', s)
    if m:
        a, b = int(m.group(1)), int(m.group(2))
        if a <= b <= 19:
            return [a, b]
    m = re.search(r'från\s*(\d{1,2})\s*år', s, re.I)
    if m:
        return [int(m.group(1)), 99]
    m = re.search(r'(\d{1,2})\s*år\s*(och|&)\s*uppåt', s, re.I)
    if m:
        return [int(m.group(1)), 99]
    return None


def gratis(s: str, pris: str | None = None) -> bool:
    p = (pris or '') + ' ' + s
    return bool(re.search(r'\bgratis\b|fri entré|fritt inträde|kostnadsfri|\b0 ?kr\b|ingen avgift', p, re.I))


def passar_smabarn(e: dict) -> bool:
    """Grov sållning: behåll barn/familj, släng tydligt vuxeninriktat och sena kvällar."""
    s = f"{e.get('titel', '')} {e.get('beskrivning', '')} {' '.join(e.get('_taggar', []))}"
    if e.get('alder') and e['alder'][0] > 4:
        return False
    start = str(e.get('start') or '')
    if len(start) >= 16 and start[11:13] >= '19':  # kvällsföreställningar passar inte småbarn
        return False
    if VUXEN.search(s) and not BARN.search(s):
        return False
    return bool(BARN.search(s)) or e.get('_familjekalla', False)


def berika(e: dict) -> dict:
    s = f"{e.get('titel', '')} {e.get('beskrivning', '')} {e.get('plats', '')} {' '.join(e.get('_taggar', []))}"
    e.setdefault('kategori', kategori(s))
    if not e.get('miljo'):
        e['miljo'] = miljo(s)
    if not e.get('alder'):
        e['alder'] = alder(s)
    if not e.get('alder') and re.search(r'bebis|baby|bäbis|babyrytmik', e.get('titel', ''), re.I):
        e['alder'] = [0, 2]
    if 'gratis' not in e:
        e['gratis'] = gratis(s, e.get('pris'))
    return e


HEM = (57.8706, 11.9805)  # Kungälvs centrum


def minuter(lat, lon) -> int | None:
    """Grov restid med bil från Kungälvs centrum (samma formel som sidan)."""
    import math
    try:
        lat, lon = float(lat), float(lon)
    except (TypeError, ValueError):
        return None
    r = math.radians
    a = math.sin(r(lat - HEM[0]) / 2) ** 2 + math.cos(r(HEM[0])) * math.cos(r(lat)) * math.sin(r(lon - HEM[1]) / 2) ** 2
    km = 2 * 6371 * math.asin(math.sqrt(a)) * 1.3
    return round(km / (40 if km < 8 else 70) * 60 + 4)


def idag() -> date:
    from zoneinfo import ZoneInfo
    return datetime.now(ZoneInfo('Europe/Stockholm')).date()


# Ungefärlig restid med bil från Kungälvs centrum för orter utan koordinater (samma idé som app/config.js).
ORTER = {
    'kungälv': 5, 'ytterby': 8, 'kareby': 10, 'kode': 15, 'diseröd': 15, 'marstrand': 30, 'instön': 25, 'tjuvkil': 20,
    'hålta': 12, 'romelanda': 12, 'lycke': 20, 'kärna': 15, 'solberga': 15, 'nordiska folkhögskolan': 5,
    'nödinge': 15, 'nol': 15, 'alafors': 15, 'älvängen': 18, 'surte': 15, 'bohus': 12, 'skepplanda': 22, 'ale': 15,
    'lilla edet': 30, 'göta': 28, 'stenungsund': 25, 'jörlanda': 18, 'ucklum': 30, 'svenshögen': 28, 'spekeröd': 28,
    'göteborg': 20, 'hisingen': 15, 'backa': 15, 'tuve': 15, 'säve': 12, 'torslanda': 22, 'lindholmen': 18,
    'lundby': 18, 'kyrkbyn': 18, 'biskopsgården': 18, 'kville': 17, 'länsmansgården': 18, 'kärra': 12, 'skogome': 15,
    'angered': 25, 'hjällbo': 22, 'hammarkullen': 25, 'gunnared': 25, 'kortedala': 25, 'bergsjön': 28, 'majorna': 25,
    'linnéstaden': 22, 'frölunda': 30, 'askim': 35, 'tynnered': 32, 'högsbo': 30, 'götaplatsen': 20, 'stadsbiblioteket': 20,
    'myggenäs': 30, 'höviksnäs': 32, 'sundsby': 36, 'kållekärr': 38, 'skärhamn': 45, 'rönnäng': 50, 'klädesholmen': 50,
    'tjörn': 40, 'öckerö': 45, 'hönö': 45, 'lysekil': 60, 'uddevalla': 45,
}


def ort_minuter(ort: str | None) -> int | None:
    if not ort:
        return None
    for del_ in ort.lower().split(','):  # "Marstrand, Kungälv": första delen är mest specifik
        for namn, m in ORTER.items():
            if re.search(rf'\b{namn}\b', del_):
                return m
    return None


def perioder(bas: dict, prefix: str, nyckel, poster: list[tuple[str, str | None]], sla_ihop: bool = True) -> list[dict]:
    """Gör en lista (start, slut) till evenemang. Dag-efter-dag-datum slås ihop till perioder,
    och fler än sex perioder (t.ex. "varje helg i flera månader") blir en enda lång period."""
    i_dag = idag().isoformat()
    poster = sorted({(s, e) for s, e in poster if s and (e or s)[:10] >= i_dag})
    grupper = []
    for s, e in poster:
        dag = date.fromisoformat(s[:10])
        if grupper and (dag - date.fromisoformat(grupper[-1][-1][0][:10])).days <= 1:
            grupper[-1].append((s, e))
        else:
            grupper.append([(s, e)])
    if sla_ihop and len(grupper) > 6:
        grupper = [[x for g in grupper for x in g]]
    ut = []
    for g in grupper[:12]:
        if g[0][0][:10] == g[-1][0][:10]:
            for s, e in g:
                ut.append({**bas, 'id': stabilt_id(prefix, nyckel, s), 'start': s, 'slut': e})
        else:
            slut = (g[-1][1] or g[-1][0])[:10]  # id efter slutdatum: startdatum flyttas fram när dagar passeras
            ut.append({**bas, 'id': stabilt_id(prefix, nyckel, 'p', slut), 'start': g[0][0][:10], 'slut': slut})
    return ut
