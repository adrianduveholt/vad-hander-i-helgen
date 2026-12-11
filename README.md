# Vad händer i helgen?

Familjesida med utflyktstips och evenemang runt Kungälv (ca 30 min med bil), helg för helg,
anpassad för små barn. Publiceras med GitHub Pages: https://adrianduveholt.github.io/vad-hander-i-helgen/

## Så funkar det

| Del | Var | Vad |
|---|---|---|
| Sidan | `app/` | Statisk HTML/JS utan byggsteg. Läser `app/data/*.json`. |
| Insamling | `collector/` | Python-skript som hämtar från öppna evenemangskalendrar + SMHI. |
| Tips | `data/tips.yaml` | Handinlagda evenemang, t.ex. från Facebook. Fylls via "Tipsa"-knappen. |
| Finjustering | `data/justeringar.yaml` | Dölj evenemang eller markera "Helgens tips". |
| Utflyktsmål | `app/data/platser.json` | "Alltid bra"-listan, redigeras för hand. |
| Framåtblick | `app/data/kalender.json` | Skollov i Kungälv och återkommande årliga evenemang. |

`Publicera`-workflowen kör insamlingen två gånger per dygn, sparar ny data i repot och publicerar.
`Tips`-workflowen tar ett ifyllt issue-formulär (bara från repoägaren eller inbjudna medarbetare),
lägger det i `data/tips.yaml` och publicerar om.

Facebook hämtas inte automatiskt: det finns inget API för publika evenemang och skrapning bryter mot
villkoren. Tipsa i stället om evenemanget med knappen längst ned på sidan.

## Lokalt

```powershell
py -m pip install -r collector/requirements.txt
$env:PYTHONIOENCODING='utf-8'; py collector/collect.py
py -m http.server 8141 --directory app
```

`?idag=2027-02-20` i adressen låtsas att det är ett annat datum, bra för att testa lov och högtider.

## Lägga till en källa

Skapa `collector/sources/<namn>.py` med `NAMN = 'Visningsnamn'` och `def hamta() -> list[dict]`.
Varje evenemang är en dict med `titel`, `start` (ISO-datum eller datum+tid), och gärna `slut`, `plats`,
`ort`, `lat`/`lon`, `pris`, `beskrivning`, `url`, `bild`. Sätt `_familjekalla: True` om källan
redan bara innehåller barn-/familjeevenemang; annars sållar `common.passar_smabarn` på nyckelord.
En källa som kraschar stoppar inte de andra; dess senaste data behålls.

## Fristående fil (sparad HTML)

`tools/bygg_fristaende.py` bakar ihop hela sidan till `app/helgen.html`: css, js, typsnitt, ikoner och en
kopia av datan i en enda fil. Publiceringen bygger den varje gång, och den laddas ned via "Spara som fil"
längst ned på sidan. Den sparade filen hämtar färsk data från den publicerade sidan när den har nät, och
visar den inbakade kopian när den saknar nät. Filen ligger inte i git.
