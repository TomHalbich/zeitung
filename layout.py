"""Setzt die Zeitung als PDF im Format des Paperwhite (6 Zoll)."""
import html
from datetime import date

import requests, trafilatura
from weasyprint import HTML

NAME = "Toms Tageblatt"
SCHRIFT = "9pt"   # größer, wenn es zu klein ist
F = "https://raw.githubusercontent.com/google/fonts/main/ofl/"
TAGE = ["Montag", "Dienstag", "Mittwoch", "Donnerstag", "Freitag", "Samstag", "Sonntag"]
e = html.escape

CSS = """
@font-face { font-family: Fraktur; src: url(%(f)sunifrakturmaguntia/UnifrakturMaguntia-Book.ttf); }
@font-face { font-family: Titel; src: url(%(f)splayfairdisplay/PlayfairDisplay%%5Bwght%%5D.ttf); }
@page { size: 90.8mm 122.6mm; margin: 6mm 5mm;
  @top-left { content: "%(n)s"; font: 8pt Fraktur; }
  @top-right { content: "%(d)s · S. " counter(page); font: 5.5pt serif; } }
@page :first { @top-left { content: none } @top-right { content: none } }
body { font: %(s)s/1.3 serif; margin: 0; hyphens: auto; }
h1, h2, h3 { font-family: Titel, serif; line-height: 1.1; margin: 1mm 0; hyphens: manual; }
.kopf { font: 27pt Fraktur; text-align: center; }
.datum { border-top: .5pt solid; border-bottom: 1.5pt solid; text-align: center; font-size: 6pt; padding: .6mm; }
.auf { font-size: 13pt; text-align: center; border-bottom: .5pt solid; padding-bottom: 1mm; }
table { width: 100%%; border-collapse: collapse; table-layout: fixed; }
td { vertical-align: top; padding: 0; }
.links { width: 66%%; padding-right: 2mm; border-right: .5pt solid; font-size: 7.5pt; text-align: justify; }
.rechts { padding-left: 2mm; font-size: 6.5pt; }
.rechts p { border-bottom: .3pt solid; margin: 0; padding: .7mm 0; }
img { width: 100%%; max-height: 32mm; object-fit: cover; filter: grayscale(1); }
article { break-before: page; }
.rubrik { font: bold 6.5pt sans-serif; text-transform: uppercase; letter-spacing: 1pt; border-top: 1.5pt solid; padding-top: 1mm; }
article h2 { font-size: 14pt; } h3 { font-size: 10pt; }
article p { margin: 0; text-indent: 3mm; text-align: justify; orphans: 2; widows: 2; }
article p.erster { text-indent: 0; }
a { color: black; text-decoration: none; }
"""


def wetter():
    try:
        d = requests.get("https://api.open-meteo.com/v1/forecast", timeout=20, params={
            "latitude": 51.34, "longitude": 12.37, "timezone": "Europe/Berlin", "forecast_days": 1,
            "daily": "temperature_2m_max,temperature_2m_min,precipitation_probability_max"}).json()["daily"]
        return (f"<h3>Leipzig</h3><p><b>{d['temperature_2m_max'][0]:.0f}° / "
                f"{d['temperature_2m_min'][0]:.0f}°</b><br>Regenrisiko "
                f"{d['precipitation_probability_max'][0]} %</p>")
    except Exception:
        return ""


def bild(url):
    try:
        meta = trafilatura.extract_metadata(requests.get(url, timeout=20).text)
        return f'<img src="{e(meta.image)}">' if meta and meta.image else ""
    except Exception:
        return ""


def baue_pdf(artikel, datei, datum):
    d = date.fromisoformat(datum)
    lang = f"{TAGE[d.weekday()]}, {d:%d.%m.%Y}"
    _, quelle, titel, link, text = artikel[0]
    foto = bild(link)
    anriss = " ".join(text.split()[:25 if foto else 60])
    inhalt = "".join(f'<p><a href="#a{i}"><b>{e(a[0])}</b><br>{e(a[2][:55])}</a></p>'
                     for i, a in enumerate(artikel[1:4], 1))
    seiten = (f'<div class="kopf">{NAME}</div><div class="datum">{lang} · Leipzig</div>'
              f'<h1 class="auf"><a href="#a0">{e(titel)}</a></h1><table><tr><td class="links">'
              f'{foto}<p><b>{e(quelle)}.</b> {e(anriss)} …</p></td>'
              f'<td class="rechts">{wetter()}<h3>Heute</h3>{inhalt}</td></tr></table>')
    for i, (rubrik, quelle, titel, link, text) in enumerate(artikel):
        absaetze = [a for a in text.split("\n") if a.strip()]
        koerper = "".join(
            f"<h3>{e(a.strip('= '))}</h3>" if a.startswith("==")
            else f'<p class="{"erster" if n == 0 else ""}">{e(a)}</p>'
            for n, a in enumerate(absaetze))
        seiten += (f'<article id="a{i}"><div class="rubrik">{e(rubrik)} · {e(quelle)}</div>'
                   f"<h2>{e(titel)}</h2>{koerper}</article>")
    css = CSS % {"f": F, "n": NAME, "d": lang, "s": SCHRIFT}
    HTML(string=f'<html lang="de"><meta charset="utf-8"><style>{css}</style>{seiten}</html>').write_pdf(datei)
