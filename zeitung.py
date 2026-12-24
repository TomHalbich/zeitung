import calendar, collections, html, json, os, random, re, smtplib, ssl, sys, time
from datetime import datetime
from email.message import EmailMessage
from zoneinfo import ZoneInfo

import feedparser, requests, trafilatura, yaml
from ebooklib import epub
from layout import baue_pdf

CFG = yaml.safe_load(open("config.yaml", encoding="utf-8"))
UA = {"User-Agent": "PrivateZeitung/1.0 (persönlicher Gebrauch)"}
PAYWALL = re.compile(r'isAccessibleForFree"?\s*:\s*"?false', re.I)
SEEN = "gelesen.json"


def treffer(text, woerter):
    # kurze Abkürzungen (EU, EZB) nur als ganzes Wort
    return sum(bool(re.search(r"\b" + re.escape(w) + (r"\b" if len(w) <= 3 else ""),
                              text, re.I)) for w in woerter)


def kandidaten(gesehen):
    liste = []
    for quelle, url in CFG["quellen"].items():
        try:
            feed = feedparser.parse(requests.get(url, headers=UA, timeout=20).content)
        except Exception as e:
            print(f"FEHLER {quelle}: {e}")
            continue
        print(f"{quelle}: {len(feed.entries)} Einträge")
        for e in feed.entries[:40]:
            link, titel = e.get("link"), e.get("title", "")
            datum = e.get("published_parsed") or e.get("updated_parsed")
            if not link or link in gesehen:
                continue
            if datum and time.time() - calendar.timegm(datum) > CFG["max_alter_stunden"] * 3600:
                continue
            text = titel + " " + e.get("summary", "")
            if treffer(text, CFG["ausschluss"]):
                continue
            punkte = {r: treffer(text, w) for r, w in CFG["stichwoerter"].items()}
            rubrik = max(punkte, key=punkte.get)
            if punkte[rubrik]:
                liste.append((sum(punkte.values()), rubrik, quelle, titel, link))
    random.shuffle(liste)
    return sorted(liste, key=lambda x: -x[0])


def ohne_menue(text):
    # Seitenmenüs erkennt man an vielen sehr kurzen Zeilen hintereinander
    gut, kurz = [], []
    for zeile in text.split("\n") + [None]:
        if zeile is not None and "Untermenü" in zeile:
            continue
        if zeile is not None and len(zeile.split()) <= 4:
            kurz.append(zeile)
            continue
        if len(kurz) < 4:
            gut += kurz
        kurz = []
        if zeile is not None:
            gut.append(zeile)
    return "\n".join(gut)


GRUENDE = collections.Counter()


def volltext(url):
    try:
        r = requests.get(url, headers=UA, timeout=20)
        if r.status_code != 200:
            GRUENDE[f"Seite antwortet mit {r.status_code}"] += 1
            return None
        if PAYWALL.search(r.text):
            GRUENDE["Paywall"] += 1
            return None
        text = ""
        for genau in (True, False):
            text = ohne_menue(trafilatura.extract(
                r.text, include_comments=False, favor_precision=genau) or "")
            if len(text.split()) >= CFG["min_woerter"]:
                return text
        GRUENDE["Text zu kurz"] += 1
    except Exception as e:
        GRUENDE[f"Fehler {type(e).__name__}: {e}"[:90]] += 1
    return None


def auswaehlen(liste):
    nach_rubrik = {r: [k for k in liste if k[1] == r] for r in CFG["stichwoerter"]}
    ausgabe, woerter, je_quelle, titelworte = [], 0, {}, []
    # reihum aus jeder Rubrik, damit kein Thema alles verdrängt
    while woerter < CFG["woerter_gesamt"] and any(nach_rubrik.values()):
        for rubrik, stapel in nach_rubrik.items():
            while stapel and woerter < CFG["woerter_gesamt"]:
                _, _, quelle, titel, link = stapel.pop(0)
                neu = {w.lower() for w in re.findall(r"\w{5,}", titel)}
                if je_quelle.get(quelle, 0) >= CFG["max_pro_quelle"]:
                    continue
                if any(len(neu & alt) >= 3 for alt in titelworte):
                    continue
                text = volltext(link)
                if not text:
                    continue
                ausgabe.append((rubrik, quelle, titel, link, text))
                woerter += len(text.split())
                je_quelle[quelle] = je_quelle.get(quelle, 0) + 1
                titelworte.append(neu)
                break
    return ausgabe


def wikipedia():
    api = "https://de.wikipedia.org/w/api.php"
    thema = random.choice(CFG["wikipedia_themen"])
    suche = requests.get(api, headers=UA, timeout=20, params={
        "action": "query", "format": "json", "list": "search", "srsort": "random",
        "srsearch": f'incategory:"Wikipedia:Exzellent|Wikipedia:Lesenswert" {thema}',
        "srlimit": 1}).json()
    titel = suche["query"]["search"][0]["title"]
    seite = requests.get(api, headers=UA, timeout=20, params={
        "action": "query", "format": "json", "prop": "extracts",
        "explaintext": 1, "titles": titel}).json()
    text = next(iter(seite["query"]["pages"].values()))["extract"]
    text = re.split(r"\n== (Literatur|Weblinks|Einzelnachweise|Anmerkungen) ==", text)[0]
    link = "https://de.wikipedia.org/wiki/" + titel.replace(" ", "_")
    return ("Wikipedia", thema, titel, link, text)


def baue_epub(artikel, datei, datum):
    buch = epub.EpubBook()
    buch.set_identifier("zeitung-" + datum)
    buch.set_title(f"Toms Zeitung {datum}")
    buch.set_language("de")
    buch.add_author("Toms Zeitung")
    kapitel, inhalt = [], {}
    for i, (rubrik, quelle, titel, link, text) in enumerate(artikel):
        k = epub.EpubHtml(title=f"{titel} ({quelle})", file_name=f"a{i}.xhtml")
        absaetze = "".join(
            f"<h2>{html.escape(a.strip('= '))}</h2>" if a.startswith("==")
            else f"<p>{html.escape(a)}</p>" for a in text.split("\n") if a.strip())
        k.content = (f"<h1>{html.escape(titel)}</h1><p><i>{html.escape(rubrik)} · "
                     f"{html.escape(quelle)}</i></p>{absaetze}"
                     f'<p><a href="{html.escape(link)}">Original</a></p>')
        buch.add_item(k)
        kapitel.append(k)
        inhalt.setdefault(rubrik, []).append(k)
    buch.toc = [(epub.Section(r), ks) for r, ks in inhalt.items()]
    buch.add_item(epub.EpubNcx())
    buch.add_item(epub.EpubNav())
    buch.spine = ["nav"] + kapitel
    epub.write_epub(datei, buch)


def sende(datei):
    # Leerzeichen und Zeilenumbrüche aus den Secrets entfernen
    werte = {n: "".join(os.environ.get(n, "").split())
             for n in ("GMAIL_USER", "GMAIL_APP_PASSWORD", "KINDLE_EMAIL")}
    for name, wert in werte.items():
        if not wert:
            sys.exit(f"Secret {name} ist leer oder falsch benannt.")
    if len(werte["GMAIL_APP_PASSWORD"]) != 16:
        sys.exit("GMAIL_APP_PASSWORD muss das 16-stellige App-Passwort sein.")
    if "@" not in werte["GMAIL_USER"]:
        sys.exit("GMAIL_USER muss die vollständige Gmail-Adresse sein.")
    msg = EmailMessage()
    msg["From"] = werte["GMAIL_USER"]
    msg["To"] = werte["KINDLE_EMAIL"]
    msg["Subject"] = "Zeitung"
    msg.set_content("Ausgabe im Anhang.")
    with open(datei, "rb") as f:
        msg.add_attachment(f.read(), maintype="application",
                           subtype="pdf" if datei.endswith(".pdf") else "epub+zip", filename=datei)
    with smtplib.SMTP("smtp.gmail.com", 587, timeout=60) as s:
        s.starttls(context=ssl.create_default_context())
        s.login(werte["GMAIL_USER"], werte["GMAIL_APP_PASSWORD"])
        s.send_message(msg)
    print("Gesendet.")


def main():
    datum = datetime.now(ZoneInfo("Europe/Berlin")).strftime("%Y-%m-%d")
    gesehen = json.load(open(SEEN)) if os.path.exists(SEEN) else []
    liste = kandidaten(set(gesehen))
    print(f"Kandidaten: {len(liste)}, bereits gesendet: {len(gesehen)}")
    artikel = auswaehlen(liste)
    if not artikel:
        print("Nichts Neues, nehme auch schon gesendete Artikel.")
        artikel = auswaehlen(kandidaten(set()))
    print(f"Ausgewählt: {len(artikel)}, verworfen: {dict(GRUENDE.most_common(8))}")
    if not artikel:
        sys.exit("Keine Artikel gefunden, Log prüfen.")
    neu = [a[3] for a in artikel]
    try:
        artikel.append(wikipedia())
    except Exception as e:
        print(f"Wikipedia fehlgeschlagen: {e}")
    datei = f"Zeitung-{datum}.pdf"
    baue_pdf(artikel, datei, datum)
    for a in artikel:
        print(f"  {a[1]}: {a[2]}")
    if "--test" not in sys.argv:
        sende(datei)
        json.dump((gesehen + neu)[-2000:], open(SEEN, "w"))


if __name__ == "__main__":
    main()
