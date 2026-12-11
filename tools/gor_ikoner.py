"""Ritar PNG-ikonerna i app/icons (samma motiv som icon.svg). Kör: py tools/gor_ikoner.py"""
from pathlib import Path
from PIL import Image, ImageDraw

ROT = Path(__file__).resolve().parent.parent / 'app' / 'icons'
S = 1024
k = S / 512

def p(*xy):
    return [v * k for v in xy]

im = Image.new('RGBA', (S, S), (0, 0, 0, 0))
mask = Image.new('L', (S, S), 0)
ImageDraw.Draw(mask).rounded_rectangle([0, 0, S - 1, S - 1], radius=int(112 * k), fill=255)
bg = Image.new('RGBA', (S, S), (47, 93, 70, 255))
d = ImageDraw.Draw(bg)
d.ellipse(p(282, 100, 422, 240), fill=(240, 181, 60))
# Kullar som polygoner av sinuskurvor
import math
def kulle(y0, amp, fas, farg):
    pts = [(x * k, (y0 + amp * math.sin(x / 512 * 2 * math.pi + fas)) * k) for x in range(0, 513, 8)]
    d.polygon(pts + [(S, S), (0, S)], fill=farg)
kulle(320, 30, 2.6, (220, 235, 223))
kulle(400, 18, 2.2, (246, 241, 231))
d.polygon(p(120, 330, 160, 240, 200, 330), fill=(29, 58, 44))
d.polygon(p(150, 300, 180, 230, 210, 300), fill=(29, 58, 44))
d.ellipse(p(314, 359, 346, 391), fill=(226, 103, 74)); d.rounded_rectangle(p(318, 390, 342, 424), radius=10 * k, fill=(226, 103, 74))
d.ellipse(p(361, 379, 383, 401), fill=(61, 111, 158)); d.rounded_rectangle(p(363, 401, 381, 425), radius=8 * k, fill=(61, 111, 158))
im.paste(bg, (0, 0), mask)
for s in (512, 192, 180):
    im.resize((s, s), Image.LANCZOS).save(ROT / f'icon-{s}.png')
    print('skrev', s)
