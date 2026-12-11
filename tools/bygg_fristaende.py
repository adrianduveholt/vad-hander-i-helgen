"""Bygger app/helgen.html: hela sidan i EN fil (css, js, typsnitt, ikoner och en datakopia inbakade).

Filen går att spara på telefonen eller datorn och öppna utan server. När den är online hämtar
den färsk data från den publicerade sidan; offline visas kopian från byggtillfället.
Körs i publicera.yml efter insamlingen. Lokalt: py tools/bygg_fristaende.py
"""
import base64, json, re
from pathlib import Path

APP = Path(__file__).resolve().parent.parent / 'app'
BAS = 'https://adrianduveholt.github.io/vad-hander-i-helgen/'
DATAFILER = ['data/events.json', 'data/platser.json', 'data/kalender.json', 'data/vader.json']


def las(rel):
    return (APP / rel).read_text(encoding='utf-8')


def data_uri(rel, mime):
    return f'data:{mime};base64,' + base64.b64encode((APP / rel).read_bytes()).decode()


def baka_in_url(css, mapp):
    """Ersätt url("fil.woff2") med data-URI, relativt css-filens mapp."""
    def byt(m):
        namn = m.group(1)
        return f'url("{data_uri(f"{mapp}/{namn}", "font/woff2")}")'
    return re.sub(r'url\("\.?/?([\w-]+\.woff2)"\)', byt, css)


def main():
    html = las('index.html')
    typsnitt = baka_in_url(las('fonts/fonts.css'), 'fonts')
    ikoner = baka_in_url(las('vendor/phosphor/regular.css'), 'vendor/phosphor') + baka_in_url(las('vendor/phosphor/fill.css'), 'vendor/phosphor')
    stil = las('styles.css').replace("@import url('fonts/fonts.css');", '')
    css = typsnitt + ikoner + stil

    # Länkar till externa filer bort, stilen in.
    html = re.sub(r'\s*<link rel="(?:preload|manifest|apple-touch-icon|stylesheet)"[^>]*>', '', html)
    html = html.replace('<link rel="icon" href="icons/icon.svg" type="image/svg+xml">',
                        f'<link rel="icon" href="{data_uri("icons/icon.svg", "image/svg+xml")}" type="image/svg+xml">')
    # I den sparade filen behövs ingen nedladdningslänk.
    html = re.sub(r'\s*<a id="spara-fil"[^>]*>.*?</a>', '', html)
    html = html.replace('</head>', f'<style>\n{css}\n</style>\n</head>')

    data = {f: json.loads(las(f)) for f in DATAFILER}
    fri = json.dumps({'bas': BAS, 'data': data}, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')
    skript = f'<script>window.HELGEN_FRISTAENDE = {fri};</script>\n<script>\n{las("config.js")}\n</script>\n<script>\n{las("app.js")}\n</script>'
    html = re.sub(r'<script src="config.js"></script>\s*<script src="app.js"></script>', lambda m: skript, html)
    assert 'src="app.js"' not in html and 'href="styles.css"' not in html

    ut = APP / 'helgen.html'
    ut.write_text(html, encoding='utf-8')
    print(f'{ut} ({ut.stat().st_size // 1024} kB)')


if __name__ == '__main__':
    main()
