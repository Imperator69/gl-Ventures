# gl-ventures.at

Statische Website von GL Ventures, Wien (DE/EN). Kein Framework, kein npm: ein Python-Skript erzeugt alle Seiten, jede als HTML und als Markdown.

## Bauen und ansehen

```sh
python3 build.py                       # erzeugt ./public
python3 -m http.server -d public 8000  # http://localhost:8000
```

## Deployment (GitHub Actions → World4You)

`.github/workflows/deploy.yml` baut die Seite und lädt `public/` per FTPS hoch, bei jedem Push auf `main`/`Main` oder manuell über *Actions → Deploy to World4You → Run workflow*. Hochgeladen werden nur geänderte Dateien.

Einmalig einrichten unter *Settings → Secrets and variables → Actions*:

| Typ | Name | Wert |
|---|---|---|
| Secret | `FTP_SERVER` | FTP-Server aus dem World4You-Kundenbereich |
| Secret | `FTP_USERNAME` | FTP-Benutzer |
| Secret | `FTP_PASSWORD` | FTP-Passwort |
| Variable (optional) | `FTP_SERVER_DIR` | Zielordner, Standard `./`, muss mit `/` enden |
| Variable (optional) | `FTP_PROTOCOL` | Standard `ftps`; `ftp` nur, wenn der Server kein TLS anbietet |
| Variable (optional) | `FTP_SECURITY` | Standard `strict`: Das Zertifikat des FTP-Servers muss zum Namen in `FTP_SERVER` passen. `loose` schaltet die Prüfung ab |

Zugangsdaten nie in Dateien im Repository speichern: Das Repository ist öffentlich.

**Mehrere Projekte auf demselben Webspace:** Jedes Projekt braucht einen eigenen Zielordner, am besten einen eigenen FTP-Benutzer, der nur diesen Ordner sieht. Die Upload-Aktion löscht alles, was in ihrer Statusdatei steht und im neuen Build fehlt. Am 24.11.2026 lud das Projektportal (`we.projektportal`) wegen einer falsch eingetragenen `FTP_SERVER_DIR` rund 16 Minuten lang in den Hauptordner und ersetzte die Website; der erneute Deploy hat sie wiederhergestellt. Seitdem liegt es in `/we/`, prüft vor jedem Upload das Ziel und führt eine eigene Statusdatei.

Manuell geht es weiterhin: Inhalt von `public/` (inkl. `.htaccess`) per FTP ins Webroot laden.

## Wo was liegt

| Pfad | Inhalt |
|---|---|
| `src/content.py` | Alle Texte DE/EN, Firmendaten, Kontakte, Betreiber lt. Impressum (`SITE["operator"]`). In Überschriften markieren `*Sternchen*` den kursiven Akzent |
| `src/static/` | `styles.css`, `main.js`, Schriften (Inter, Instrument Serif; selbst gehostet), Bilder, `.htaccess`, Icons |
| `build.py` | Templates, Markdown-Fassungen, Schema.org-Daten, `sitemap.xml`, `robots.txt`, `llms.txt`, `llms-full.txt`, Manifest |
| `tools/make_images.py` | Erzeugt die Vorschaubilder für geteilte Links (Startseite, Leistungen, Partner; DE/EN), Icons, Avatare und vCard-Fotos neu (Pillow, Schrift Inter). Nach Änderungen an Namen, Überschriften oder Slogans ausführen |
| `tools/make_qr.py` | Erzeugt die QR-Codes für Visitenkarten in `print/` (segno) |
| `print/` | Druckdateien (SVG), nicht Teil der Website |
| `public/` | Generierte Website (wird mitcommittet) |

## Seiten

| Deutsch | Englisch | |
|---|---|---|
| `/` | `/en/` | Startseite |
| `/leistungen/` | `/en/services/` | Die drei Leistungen im Vergleich |
| `/leistungen/{complex-services,strategic-advisory,venture-building}/` | `/en/services/...` | Leistungsseiten |
| `/team/` | `/en/team/` | Beide Partner |
| `/team/{dominik-lerch,gianluca-graf}/` | `/en/team/...` | Partnerprofile |
| `/impressum/`, `/datenschutz/` | `/en/legal-notice/`, `/en/privacy/` | Rechtliches |

Dazu `/404.html`, `/vcard/*.vcf` (Kontakt speichern, mit Foto) und neben jeder Seite eine `index.md`.

## Design und Scroll-Effekte

- Dunkler Einstieg, helle Inhaltsbereiche; Inter für Text, Instrument Serif kursiv als Akzent in Überschriften
- Leistungen: Auf großen Bildschirmen bleibt der Bereich stehen und die drei Leistungen wechseln beim Scrollen. Am Handy, ohne JavaScript und bei „Bewegung reduzieren“ sind es normale Karten untereinander
- Einstiegsbild mit Tiefenwirkung, Überschrift fährt zeilenweise ein, Laufband, Fortschrittslinie im Kopf, gestaffeltes Einblenden
- Keine Inline-Styles im HTML (die Content-Security-Policy in `.htaccess` erlaubt nur eigene Dateien)

## Für Besucher über die Visitenkarte

- Einstieg zeigt beide Partner mit Foto, ein Tipp führt direkt zu den Kontaktkarten
- Kontaktkarten: Anrufen, E-Mail, Kontakt speichern (vCard), LinkedIn, große Tippflächen
- Mobil erscheint nach dem Hero eine Leiste mit beiden Partnern (springt zur jeweiligen Kontaktkarte)

## SEO und KI-Suche

- Pro Seite: Title, Description, Canonical, hreflang DE/EN/x-default, Open Graph mit eigenem Vorschaubild je Leistung und Partner
- Strukturierte Daten (JSON-LD): Organization + LocalBusiness, WebSite, WebPage/CollectionPage/AboutPage/ProfilePage, Service, Person, FAQPage, BreadcrumbList. Jede Seite nennt alle Personen und Leistungen, auf die sie verweist
- Verwechslungsgefahr: Es gibt mehrere Firmen namens „GL Ventures“. Die Abgrenzung (`SITE["disambiguation"]`) steht in den strukturierten Daten, in `llms.txt` und als eigene FAQ
- Kurze, sichtbare Antworten: Kurzprofil „auf einen Blick“ neben der FAQ, erste Antwort jeweils aufgeklappt
- Markdown-Fassung jeder Seite unter `index.md`. KI-Agenten, die mit `Accept: text/markdown` anfragen, bekommen sie unter der normalen Adresse
- `llms.txt` (Kurzfassung mit Verweisen) und `llms-full.txt` (Volltext), automatisch aus `content.py`
- `sitemap.xml` mit hreflang, Porträts und dem echten Änderungsdatum jeder Seite: `lastmod.json` merkt sich einen Fingerabdruck der Inhalte, nur geänderte Seiten bekommen ein neues Datum (Datei nach dem Bauen mitcommitten).
- `robots.txt` lässt Such- und KI-Crawler ausdrücklich zu. World4You weist `meta-externalagent` (Meta AI) serverweit mit 403 ab, das lässt sich hier nicht ändern (Stand 24.12.2026)
- Kurzprofile und Kurzantworten nennen immer den vollen Namen, damit KI-Dienste sie auch ohne den Rest der Seite richtig zuordnen
- Was nachweislich zählt: Die Seite muss indexiert sein (Search Console, Bing Webmaster Tools), eigene Erfahrung zeigen (Referenzen) und anderswo erwähnt werden. Google wertet `llms.txt` und Markdown-Fassungen nicht aus und zeigt seit Mai 2026 keine FAQ-Ergebnisse mehr an; beides schadet nicht
- IndexNow: Nach jedem Deploy meldet `tools/indexnow.py` alle URLs an Bing (Grundlage auch für ChatGPT-Suche und Copilot). Der Schlüssel `SITE["indexnow_key"]` ist öffentlich und liegt als `<key>.txt` im Webroot

## Tempo

- Alle Dateien tragen eine Prüfsumme im Namen und bleiben ein Jahr im Zwischenspeicher
- `speculation-rules.json`: Chromium-Browser laden eine Seite, sobald der Zeiger auf ihrem Link ruht

## Google Tag, Analytics und Search Console

Alles wird in `src/content.py` unter `SITE["tracking"]` eingetragen. Leere Werte bedeuten: ausgeschaltet.

| Feld | Woher | Wirkung |
|---|---|---|
| `google_tag_id` | Google Analytics → Verwaltung → Datenstreams → Web → Mess-ID (`G-...`) | Einwilligungs-Banner, Analytics nach Zustimmung, Abschnitt in der Datenschutzerklärung, Google-Freigaben in der CSP, „Cookie-Einstellungen“ im Footer |
| `google_site_verification` | Search Console → Property `https://www.gl-ventures.at` (URL-Präfix) → Bestätigung per HTML-Tag → Wert hinter `content=` | Meta-Tag zur Bestätigung |
| `bing_site_verification` | Bing Webmaster Tools → HTML-Meta-Tag | Meta-Tag zur Bestätigung |

- Ohne Zustimmung wird nichts von Google geladen und kein Cookie gesetzt. Die Entscheidung liegt im `localStorage` (`glv-consent`).
- Gemessen wird zusätzlich das Ereignis `contact_click` (Telefon, E-Mail, Kontakt speichern, LinkedIn).
- GTM-Container (`GTM-...`) werden nicht unterstützt, weil sie Inline-Skripte brauchen, die die CSP sperrt.
- Zum lokalen Testen: `GOOGLE_TAG_ID=G-TEST123 python3 build.py`.
- In Google Analytics einstellen: Datenaufbewahrung höchstens 14 Monate, Google-Signale aus, Zusatz zur Datenverarbeitung akzeptieren. Darauf verlässt sich der Text der Datenschutzerklärung.

## Sicherheit

- `src/static/.htaccess`: HTTPS, HSTS, Content-Security-Policy ab `default-src 'none'` (nur eigene Dateien, keine Einbettung, keine Formulare), Trusted Types, gesperrte Browser-Funktionen, keine öffentlichen Punkt-Dateien. Website-spezifische Regeln gelten nur für `gl-ventures.at`/`www`, weil Subdomains wie `mycz.gl-ventures.at` im selben Ordner liegen und die Datei erben
- `build.py` passt die Content-Security-Policy an: mit Google-Mess-ID kommen nur die Google-Adressen dazu, ohne bleibt fremder Code vollständig gesperrt
- Neue Dateien in `src/static/` erhalten automatisch eine Prüfsumme im Namen. Ausnahmen mit fester Adresse stehen in `FIXED_NAMES` in `build.py`
- Workflow: Aktionen auf feste Commits gesetzt, Leserechte, geprüftes FTP-Zertifikat; Dependabot meldet monatlich neue Versionen
- `/.well-known/security.txt`: Kontakt für Sicherheitsmeldungen, läuft ein Jahr nach der letzten Änderung ab
- Das Datum der Datenschutzerklärung (`updated_on` in `content.py`) wird nur bei inhaltlichen Änderungen angepasst

## Offen

Nach Wirkung geordnet.

1. **Google Search Console:** Property `https://www.gl-ventures.at` anlegen (URL-Präfix, Bestätigung per HTML-Tag), Code in `SITE["tracking"]["google_site_verification"]` eintragen, veröffentlichen, bestätigen, `sitemap.xml` einreichen. Danach Bing Webmaster Tools: dort lässt sich die Property aus der Search Console importieren.
2. **Referenzen:** zwei bis drei Projekte, auch anonym (Branche, Ausgangslage, eigener Beitrag, Ergebnis). Bisher zeigt die Website kein konkretes Projekt.
3. **Impressum:** derzeit GG Beratung mit Anschrift und Kontakt. Klären, wer die Seite dauerhaft betreibt, dann Rechtsform, Firmenbuchnummer, Firmenbuchgericht, UID und Gewerbe ergänzen, soweit vorhanden.
4. **Datenschutz:** Auftragsverarbeitungsvertrag mit World4You abschließen bzw. bestätigen (Kundenbereich).
5. **Erwähnungen:** LinkedIn-Firmenseite, Google-Unternehmensprofil und Branchenverzeichnisse anlegen, Links in `SITE["profiles"]` (`src/content.py`) eintragen. Auf den LinkedIn-Profilen der Partner die Website verlinken.
6. **Google Analytics (optional):** Mess-ID in `SITE["tracking"]["google_tag_id"]` eintragen, Einstellungen siehe oben.
7. **Meta AI (optional):** World4You-Support bitten, den Crawler `meta-externalagent` nicht mehr mit 403 abzuweisen.
