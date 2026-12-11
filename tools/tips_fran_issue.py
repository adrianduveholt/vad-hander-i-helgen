"""Läser ett issue-formulär (env ISSUE_BODY) och lägger tipset i data/tips.yaml. Skriver titel=... för Actions."""
import os
import re
from pathlib import Path

import yaml

FIL = Path(__file__).resolve().parent.parent / 'data' / 'tips.yaml'
body = os.environ['ISSUE_BODY']
falt = {}
for rubrik, varde in re.findall(r'^### (.+?)\s*\n+(.*?)(?=\n### |\Z)', body, re.S | re.M):
    varde = varde.strip()
    if varde and varde != '_No response_':
        falt[rubrik.strip()] = varde

datum = falt['Datum'].strip()
assert re.fullmatch(r'\d{4}-\d{2}-\d{2}', datum), f'Datum ska vara ÅÅÅÅ-MM-DD, fick {datum!r}'
tips = {'titel': falt['Vad'][:120], 'start': datum}
m = re.match(r'(\d{1,2})[:.](\d{2})(?:\s*[–-]\s*(\d{1,2})[:.](\d{2}))?', falt.get('Tid', ''))
if m:
    tips['start'] = f'{datum}T{int(m[1]):02d}:{m[2]}'
    if m[3]:
        tips['slut'] = f'{datum}T{int(m[3]):02d}:{m[4]}'
if re.fullmatch(r'\d{4}-\d{2}-\d{2}', falt.get('Slutdatum', '')):
    tips['slut'] = falt['Slutdatum']
for nyckel, rubrik in [('plats', 'Plats'), ('ort', 'Ort'), ('url', 'Länk'), ('pris', 'Pris'), ('beskrivning', 'Om evenemanget')]:
    if falt.get(rubrik):
        tips[nyckel] = falt[rubrik]
miljo = {'Inne': 'inne', 'Ute': 'ute', 'Både och': 'blandat'}.get(falt.get('Inne eller ute', ''))
if miljo:
    tips['miljo'] = miljo
tips['id'] = f"tips-{os.environ.get('ISSUE_NR', '0')}"
if 'Facebook' in tips.get('url', '') or 'fb.me' in tips.get('url', '') or 'facebook.com' in tips.get('url', ''):
    tips['kalla'] = 'Facebook (tips)'

data = yaml.safe_load(FIL.read_text(encoding='utf-8')) if FIL.exists() else None
data = data or {}
data.setdefault('tips', []).append(tips)
FIL.write_text(yaml.safe_dump(data, allow_unicode=True, sort_keys=False, width=200), encoding='utf-8')
print(f"titel={tips['titel'].replace(chr(10), ' ')}")
