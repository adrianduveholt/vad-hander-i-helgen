"""kungalv.se – kommunens evenemangskalender.

Listan hämtas från sajtens egen sök-endpoint (JSON), detaljer (datum, tid, plats, text) från varje
evenemangssida. Kategorin 70 = Barn och familj; övriga kategorier sållas på nyckelord.
Endpointen är inofficiell och kan ändras utan förvarning.
"""
import re
from datetime import date
from html import unescape

import common
from common import SESSION, soppa, stabilt_id, text

NAMN = 'Kungälvs kommun'
BAS = 'https://www.kungalv.se'
MANAD = {m: i + 1 for i, m in enumerate(['januari', 'februari', 'mars', 'april', 'maj', 'juni', 'juli', 'augusti',
                                          'september', 'oktober', 'november', 'december'])}


def post(path, body):
    if not common.tillatet(BAS + path):
        raise PermissionError(path)
    r = SESSION.post(BAS + path, json=body, timeout=30)
    r.raise_for_status()
    return r.json()


def lista():
    """Alla evenemang (max 50 per kategori) + hela Barn och familj-kategorin."""
    traffar = {}
    d = post('/Search/InitialSearch/', {'maxItemsPerCategory': 50, 'useCategorizedInitialResult': 'True', 'searchObjectType': 8, 'language': 'sv'})
    for kat, rader in (d.get('PageResultCategorized') or {}).items():
        for r in rader or []:
            traffar.setdefault(r['Url'].replace('http://www.kungalv.se', '').replace('https://www.kungalv.se', ''), (r, False))
    for sida in range(1, 6):
        d = post('/Search/Result/', {'search': '', 'getTotals': True, 'currentPage': sida, 'searchObjectType': 8,
                                    'restrictToType': [8], 'language': 'sv', 'categoryFilter': '70'})
        rader = d.get('PageResult') or []
        for r in rader:
            traffar[r['Url'].replace('http://www.kungalv.se', '')] = (r, True)
        if len(rader) < (d.get('RecordsPerPage') or 10):
            break
    return traffar


def datum_ur(s: str, idag: date):
    """'12 december, kl 13:00' / '11 december - 19 december, kl 11:00 - 15:00' → (start, slut)."""
    dagar = [(int(m[1]), MANAD[m[2].lower()], int(m[3]) if m[3] else None)
             for m in re.finditer(r'(\d{1,2})\s+(' + '|'.join(MANAD) + r')(?:\s+(\d{4}))?', s, re.I)]
    if not dagar:
        return None, None

    def till_datum(d, mo, y):
        return date(y or idag.year, mo, d)

    start = till_datum(*dagar[0])
    slut = till_datum(*dagar[-1]) if len(dagar) > 1 else None
    if slut and slut < start:
        slut = slut.replace(year=slut.year + 1)
    # Utan årtal: välj det år då evenemanget inte redan är över
    if dagar[0][2] is None and (slut or start) < date.fromordinal(idag.toordinal() - 60):
        start = start.replace(year=start.year + 1)
        slut = slut.replace(year=slut.year + 1) if slut else None
    tider = re.findall(r'(\d{1,2})[:.](\d{2})', s.split('kl', 1)[1]) if 'kl' in s else []
    st = start.isoformat()
    sl = slut.isoformat() if slut else None
    if tider and not slut:
        st += f'T{int(tider[0][0]):02d}:{tider[0][1]}'
        if len(tider) > 1:
            sl = f'{start.isoformat()}T{int(tider[1][0]):02d}:{tider[1][1]}'
    return st, sl


def detalj(path, idag):
    html = common.hamta(BAS + path)
    s = soppa(html)
    h1 = s.find('h1')
    vcard = s.find(class_='vcard')
    plats = datumtext = None
    if vcard:
        for li in vcard.find_all('li'):
            t = li.get_text(' ', strip=True)
            if t.startswith('Plats'):
                plats = t.split(':', 1)[-1].strip()
            elif t.startswith('Datum'):
                datumtext = t[5:].strip()
    stycken = []
    if h1:
        for p in h1.find_all_next('p', limit=12):
            if vcard and p in vcard.find_all_next('p'):
                break
            t = p.get_text(' ', strip=True)
            if t and 'Spara sidan' not in t and t not in stycken:
                stycken.append(t)
    start, slut = datum_ur(datumtext or '', idag)
    return start, slut, plats, '\n'.join(stycken[:6])


def hamta():
    idag = common.idag()
    ut = []
    for path, (r, familj) in lista().items():
        titel = text(unescape(r['Title']))
        beskr_kort = text(r.get('Description'))
        # Snabbsållning innan vi hämtar detaljsidan
        if not familj and not common.passar_smabarn({'titel': titel, 'beskrivning': beskr_kort}):
            continue
        try:
            start, slut, plats, beskr = detalj(path, idag)
        except Exception as ex:
            print('  kungalv: hoppar över', path, ex)
            continue
        if not start:
            continue
        bild = r.get('Image')
        ut.append({
            'id': stabilt_id('kungalv', r.get('BaseId') or path, start), 'titel': titel, 'start': start, 'slut': slut,
            'plats': plats, 'ort': 'Kungälv', 'url': BAS + path, 'beskrivning': beskr or beskr_kort,
            'bild': (BAS + bild.split('?')[0] + '?preset=large') if bild else None, '_familjekalla': familj,
        })
    return ut
