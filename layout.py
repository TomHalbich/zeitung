"""Setzt die Zeitung als E-Book mit anklickbarer Titelseite."""
import html, io
from datetime import date

import requests, trafilatura
from ebooklib import epub
from PIL import Image, ImageDraw, ImageFont

NAME = "Newspaper"
SCHRIFTART = ("https://raw.githubusercontent.com/google/fonts/main/ofl/"
              "unifrakturmaguntia/UnifrakturMaguntia-Book.ttf")
TAGE = ["Montag", "Dienstag", "Mittwoch", "Donnerstag", "Freitag", "Samstag", "Sonntag"]
e = html.escape

CSS = """
body { font-family: serif; margin: 0 2%; }
img { width: 100%; }
h1, h2 { line-height: 1.15; hyphens: none; text-align: left; }
.datum { border-top: 1px solid; border-bottom: 3px solid; text-align: center; font-size: .75em; }
.auf { text-align: center; font-size: 1.5em; margin: .4em 0; }
.meldung { border-top: 1px solid; padding: .4em 0; margin: 0; text-indent: 0; }
.rubrik { font-family: sans-serif; font-size: .7em; font-weight: bold; text-transform: uppercase;
          border-top: 3px solid; }
.text p { margin: 0; text-indent: 1.2em; text-align: justify; }
a { color: black; text-decoration: none; }
"""


def als_jpg(bild):
    puffer = io.BytesIO()
    bild.convert("L").save(puffer, "JPEG", quality=85)
    return puffer.getvalue()


def zeitungskopf():
    try:
        schrift = ImageFont.truetype(io.BytesIO(requests.get(SCHRIFTART, timeout=20).content), 190)
        bild = Image.new("L", (1072, 250), 255)
        ImageDraw.Draw(bild).text((536, 125), NAME, font=schrift, fill=0, anchor="mm")
        return als_jpg(bild)
    except Exception as fehler:
        print(f"Zeitungskopf ohne Frakturschrift: {fehler}")
        return None


def foto(url):
    try:
        meta = trafilatura.extract_metadata(requests.get(url, timeout=20).text)
        bild = Image.open(io.BytesIO(requests.get(meta.image, timeout=20).content))
        bild.thumbnail((1000, 650))
        return als_jpg(bild)
    except Exception:
        return None


def baue_zeitung(artikel, datei, datum):
    d = date.fromisoformat(datum)
    lang = f"{TAGE[d.weekday()]}, {d:%d.%m.%Y}"
    buch = epub.EpubBook()
    buch.set_identifier("newspaper-" + datum)
    buch.set_title(f"{NAME} {datum}")
    buch.set_language("de")
    buch.add_author(NAME)
    stil = epub.EpubItem(uid="stil", file_name="stil.css", media_type="text/css", content=CSS)
    buch.add_item(stil)

    def bild(name, daten):
        if not daten:
            return ""
        buch.add_item(epub.EpubItem(uid=name, file_name=name + ".jpg",
                                    media_type="image/jpeg", content=daten))
        return f'<img src="{name}.jpg" alt=""/>'

    def seite(name, titel, inhalt):
        s = epub.EpubHtml(title=titel, file_name=name + ".xhtml", lang="de")
        s.content = inhalt
        s.add_item(stil)
        buch.add_item(s)
        return s

    _, quelle, titel, link, text = artikel[0]
    kopf = bild("kopf", zeitungskopf()) or f"<h1>{NAME}</h1>"
    anriss = " ".join(text.split()[:35])
    meldungen = "".join(
        f'<p class="meldung"><a href="a{i}.xhtml"><b>{e(a[2])}</b><br/>'
        f"<small>{e(a[0])} · {e(a[1])}</small></a></p>"
        for i, a in enumerate(artikel[1:5], 1))
    titelseite = seite("titel", "Titelseite",
        f'{kopf}<p class="datum">{lang} · Leipzig</p>'
        f'<h1 class="auf"><a href="a0.xhtml">{e(titel)}</a></h1>'
        f'<a href="a0.xhtml">{bild("aufmacher", foto(link))}</a>'
        f"<p><b>{e(quelle)}.</b> {e(anriss)} … "
        f'<a href="a0.xhtml"><u>weiterlesen</u></a></p>{meldungen}')

    kapitel = []
    for i, (rubrik, quelle, titel, link, text) in enumerate(artikel):
        koerper = "".join(
            f"<h3>{e(a.strip('= '))}</h3>" if a.startswith("==") else f"<p>{e(a)}</p>"
            for a in text.split("\n") if a.strip())
        kapitel.append(seite(f"a{i}", titel,
            f'<p class="rubrik">{e(rubrik)} · {e(quelle)}</p><h2>{e(titel)}</h2>'
            f'<div class="text">{koerper}</div>'
            f'<p><a href="titel.xhtml"><u>‹ Zur Titelseite</u></a></p>'))

    buch.toc = [titelseite] + kapitel
    buch.add_item(epub.EpubNcx())
    buch.add_item(epub.EpubNav())
    buch.spine = [titelseite] + kapitel
    buch.guide = [{"type": "text", "href": "titel.xhtml", "title": "Titelseite"}]
    epub.write_epub(datei, buch)
