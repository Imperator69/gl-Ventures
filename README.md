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
| `src/content.py` | Alle Texte DE/EN, Firmendaten, Kontakte, Betreiber lt. Impressum (`SITE["operator"]`), Firmenprofile (`SITE["profiles"]`). In Überschriften markieren `*Sternchen*` die breit gesetzten Wörter |
| `src/static/styles.css` | Gestaltung |
| `src/static/lines.js` | Zeichnet die Linienbilder (eine Funktion je Formation) |
| `src/static/main.js` | Menü, Scroll-Effekte, Einwilligung |
| `src/static/.htaccess` | Sicherheits- und Cache-Regeln für Apache |
| `src/static/assets/` | Schrift, Porträts, Vorschaubilder, Logo |
| `src/originals/` | Originalfotos und vCard-Fotos, nicht Teil der Website |
| `build.py` | Seitenvorlagen, strukturierte Daten, Markdown-Fassungen, `sitemap.xml`, `robots.txt`, `llms.txt`, Manifest, vCards |
| `tools/make_images.cjs` | Erzeugt Porträts, Avatare, vCard-Fotos, Icons und alle Vorschaubilder neu (Node, Playwright). Nach geänderten Überschriften, Namen oder Fotos ausführen |
| `tools/make_font.py` | Erzeugt die Schriftdatei aus Mona Sans (nur die benötigten Zeichen) |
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

## Design: der rote Faden

- **Eine Schrift, zwei Breiten.** Überschriften beginnen schmal und enden breit. Die Schrift heißt hier „GL Sans“: Mona Sans, reduziert auf die benötigten Zeichen, selbst gehostet, Lizenz OFL (`gl-sans-OFL.txt`).
- **Drei Spalten zwischen vier feinen Linien.** Daran richtet sich alles aus.
- **Immer nur ein roter Strich.** Er kommt aus dem Gewirr im Einstieg, unterstreicht „roten Faden“, läuft durch die Zeichnungen der Leistungen und markiert den aktiven Menüpunkt. Die einzige rote Fläche ist der Kontaktbereich.
- **Zeichnungen statt Bilder.** Jede Leistung hat ihre Formation: viele Beteiligte werden eine Richtung (Complex Services), Optionen verzweigen sich (Strategic Advisory), Schichten wachsen um eine Idee (Venture Building).
- **Scrollen.** Das Gewirr ordnet sich zu den Spaltenlinien. Auf großen Bildschirmen bleibt der Leistungsbereich stehen und dieselben Linien bilden nacheinander die drei Formationen. Am Handy, ohne JavaScript und bei „Bewegung reduzieren“ stehen die Leistungen untereinander.
- **Kopfzeile.** Eine feste, deckende Leiste, die sich beim Scrollen nie verändert.
- **Dunkelmodus** folgt der Einstellung des Geräts.
- Keine Inline-Styles im HTML, die Sicherheitsregeln erlauben nur eigene Dateien.

## Für Besucher über die Visitenkarte

- Einstieg zeigt beide Partner mit Foto, ein Tipp führt direkt zu den Kontaktdaten
- Kontakt: Anrufen, E-Mail, Kontakt speichern (vCard), LinkedIn, große Tippflächen
- Mobil erscheint nach dem Einstieg eine Leiste mit beiden Partnern (springt zu den Kontaktdaten)

## SEO und KI-Suche

- Pro Seite: Title, Description, Canonical, hreflang DE/EN/x-default, Open Graph mit eigenem Vorschaubild je Leistung und Partner
- Strukturierte Daten (JSON-LD): Organization + ProfessionalService, WebSite, WebPage/CollectionPage/AboutPage/ProfilePage, Service, Person, FAQPage, BreadcrumbList. Jede Seite nennt alle Personen und Leistungen, auf die sie verweist
- Verwechslungsgefahr: Es gibt mehrere Firmen namens „GL Ventures“. Die Abgrenzung (`SITE["disambiguation"]`) steht in den strukturierten Daten, in `llms.txt` und als eigene FAQ
- Kurze, sichtbare Antworten: Kurzprofil „auf einen Blick“ neben der FAQ, erste Antwort jeweils aufgeklappt
- Markdown-Fassung jeder Seite unter `index.md`. KI-Agenten, die mit `Accept: text/markdown` anfragen, bekommen sie unter der normalen Adresse
- `llms.txt` (Kurzfassung mit Verweisen) und `llms-full.txt` (Volltext), automatisch aus `content.py`
- `sitemap.xml` mit hreflang und Porträts, `robots.txt` lässt Such- und KI-Crawler ausdrücklich zu
- IndexNow: Nach jedem Deploy meldet `tools/indexnow.py` alle URLs an Bing (Grundlage auch für ChatGPT-Suche und Copilot). Der Schlüssel `SITE["indexnow_key"]` ist öffentlich und liegt als `<key>.txt` im Webroot

## Tempo

- Eine CSS-, eine JavaScript- und eine Schriftdatei; alle Dateien tragen eine Prüfsumme im Namen und bleiben ein Jahr im Zwischenspeicher
- Zeichnungen entstehen erst kurz vor dem Sichtbarwerden. Am Handy bewegt sich beim Einstieg nur der rote Faden, langsame Geräte zeichnen gröber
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
- Zum lokalen Testen: `GOOGLE_TAG_ID=G-TEST123 python3 build.py`, danach ohne Variable neu bauen.
- In Google Analytics einstellen: Datenaufbewahrung höchstens 14 Monate, Google-Signale aus, Zusatz zur Datenverarbeitung akzeptieren. Darauf verlässt sich der Text der Datenschutzerklärung.

## Sicherheit

- `src/static/.htaccess`: HTTPS, HSTS, Content-Security-Policy ab `default-src 'none'` (nur eigene Dateien, keine Einbettung, keine Formulare), Trusted Types, gesperrte Browser-Funktionen, keine öffentlichen Punkt-Dateien. Website-spezifische Regeln gelten nur für `gl-ventures.at`/`www`, weil Subdomains wie `mycz.gl-ventures.at` im selben Ordner liegen und die Datei erben
- `build.py` passt die Content-Security-Policy an: mit Google-Mess-ID kommen nur die Google-Adressen dazu, ohne bleibt fremder Code vollständig gesperrt
- Neue Dateien in `src/static/` erhalten automatisch eine Prüfsumme im Namen. Ausnahmen mit fester Adresse stehen in `FIXED_NAMES` in `build.py`
- Workflow: Aktionen auf feste Commits gesetzt, Leserechte, geprüftes FTP-Zertifikat; Dependabot meldet monatlich neue Versionen
- `/.well-known/security.txt`: Kontakt für Sicherheitsmeldungen, läuft ein Jahr nach der letzten Änderung ab
- Änderungsdaten (Sitemap, strukturierte Daten) kommen aus dem Git-Verlauf. Das Datum der Datenschutzerklärung (`updated_on` in `content.py`) wird nur bei inhaltlichen Änderungen angepasst

## Offen

- Impressum: derzeit GG Beratung mit Anschrift und Kontakt. Firmenbuchnummer, UID, Rechtsform und Gewerbe ergänzen, sobald feststeht, wer die Seite dauerhaft betreibt.
- Datenschutz: Auftragsverarbeitungsvertrag mit World4You abschließen bzw. bestätigen (Kundenbereich).
- Mess-ID und Bestätigungscodes eintragen (siehe oben), danach in Search Console und Bing Webmaster Tools die Sitemap einreichen.
- Google-Unternehmensprofil und LinkedIn-Firmenseite anlegen und in `SITE["profiles"]` (`src/content.py`) eintragen.
