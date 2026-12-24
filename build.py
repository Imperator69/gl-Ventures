#!/usr/bin/env python3
"""Static site generator for gl-ventures.at (Python 3 stdlib only).

    python3 build.py          # writes the complete site to ./public

Content lives in src/content.py, styles, scripts and images in src/static.
Every page is written twice: as HTML and as Markdown (index.md) for AI assistants.
"""
import base64
import datetime
import hashlib
import json
import os
import re
import shutil
import subprocess
from html import escape
from pathlib import Path

from src.content import EN, LANGS, SERVICE_IDS, SITE

ROOT = Path(__file__).parent
STATIC = ROOT / "src" / "static"
OUT = ROOT / "public"


def last_changed():
    """Date of the last commit that touched the sources (today if there are uncommitted changes).

    Search engines only trust "last modified" dates that match real changes, and a stable
    date keeps the build reproducible, so an unchanged site uploads nothing.
    """
    today = datetime.datetime.now(datetime.timezone.utc).date().isoformat()
    sources = ["build.py", "src"]
    try:
        run = lambda *args: subprocess.run(["git", *args, "--", *sources], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()
        return today if run("status", "--porcelain") else run("log", "-1", "--format=%cs") or today
    except (OSError, subprocess.CalledProcessError):
        return today


CHANGED = last_changed()
PAGE_DATE = "@@page-date@@"  # stands for the date of the individual page until main() fills it in
D = SITE["domain"]
ORG_ID = f"{D}/#organization"


def e(s):
    return escape(str(s), quote=True)


def rich(s):
    """Escape a headline and turn *marked* phrases into the italic accent."""
    return re.sub(r"\*(.+?)\*", r"<em>\1</em>", e(s))


def plain(s):
    return s.replace("*", "")


# ---------------------------------------------------------------- assets

# These keep their names because other places refer to them (browsers, search engines, Apache).
FIXED_NAMES = {".htaccess", "speculation-rules.json", "favicon.ico", "favicon.svg", "apple-touch-icon.png", "assets/logo-512.png"}


def collect_assets():
    """Map each public path to its bytes. Everything except FIXED_NAMES carries a content hash
    in its file name: browsers may cache it for a year, and a half-finished upload can never
    pair a new page with an old stylesheet."""
    files, urls = {}, {}

    def add(name, data):
        stem, _, suffix = name.rpartition(".")
        fixed = name in FIXED_NAMES or name.endswith(".txt")
        target = name if fixed else f"{stem}.{hashlib.sha256(data).hexdigest()[:10]}.{suffix}"
        files[target] = data
        urls[name.removeprefix("assets/")] = f"/{target}"

    for source in sorted(STATIC.rglob("*")):
        name = source.relative_to(STATIC).as_posix()
        # The stylesheet follows below; vCard photos are embedded in the vCards.
        if source.is_file() and name != "styles.css" and not name.endswith("-vcard.jpg"):
            add(name, source.read_bytes())
    css = (STATIC / "styles.css").read_text(encoding="utf-8")
    add("styles.css", re.sub(r'url\("/([^"]+)"\)', lambda m: f'url("{urls[m.group(1)]}")', css).encode("utf-8"))
    return files, urls


FILES, ASSET = collect_assets()


def asset(name):
    return ASSET[name]


def og_image(key, L):
    """Preview image for shared links; pages without their own use the home image."""
    return ASSET.get(f"og-{key}-{L['lang']}.jpg") or ASSET[f"og-home-{L['lang']}.jpg"]


ICON = {
    "arrow": '<svg class="i" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" aria-hidden="true"><path d="M5 12h14m-6-6 6 6-6 6"/></svg>',
    "down": '<svg class="i" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" aria-hidden="true"><path d="M12 5v14m-6-6 6 6 6-6"/></svg>',
    "out": '<svg class="i" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" aria-hidden="true"><path d="M7 17 17 7M8 7h9v9"/></svg>',
    "mail": '<svg class="i" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" aria-hidden="true"><rect x="3" y="5" width="18" height="14" rx="2"/><path d="m3 7 9 6 9-6"/></svg>',
    "phone": '<svg class="i" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" aria-hidden="true"><path d="M5 4h4l2 5-2.5 1.5a11 11 0 0 0 5 5L15 13l5 2v4a2 2 0 0 1-2 2A16 16 0 0 1 3 6a2 2 0 0 1 2-2"/></svg>',
    "pin": '<svg class="i" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" aria-hidden="true"><path d="M12 21s-7-6.2-7-12a7 7 0 0 1 14 0c0 5.8-7 12-7 12Z"/><circle cx="12" cy="9" r="2.5"/></svg>',
    "check": '<svg class="i" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" aria-hidden="true"><path d="m5 12 4.5 4.5L19 7"/></svg>',
    "save": '<svg class="i" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" aria-hidden="true"><circle cx="10" cy="8" r="3.5"/><path d="M3.5 19a6.5 6.5 0 0 1 11.6-4M18 14v6m-3-3h6"/></svg>',
    "linkedin": '<svg class="i" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M20.45 20.45h-3.55v-5.57c0-1.33-.03-3.04-1.85-3.04-1.86 0-2.14 1.45-2.14 2.94v5.67H9.35V9h3.41v1.56h.05c.48-.9 1.64-1.85 3.37-1.85 3.6 0 4.27 2.37 4.27 5.46v6.28ZM5.34 7.43a2.06 2.06 0 1 1 0-4.12 2.06 2.06 0 0 1 0 4.12ZM7.12 20.45H3.56V9h3.56v11.45ZM22.23 0H1.77C.79 0 0 .77 0 1.73v20.54C0 23.23.79 24 1.77 24h20.45c.98 0 1.78-.77 1.78-1.73V1.73C24 .77 23.2 0 22.22 0h.01Z"/></svg>',
}

SECTOR_ICON = {
    "Defense": '<path d="M12 3 4 6v6c0 4.5 3.4 8.3 8 9 4.6-.7 8-4.5 8-9V6l-8-3Z"/>',
    "Energy": '<path d="M13 2 4 14h7l-1 8 9-12h-7l1-8Z"/>',
    "Innovation": '<path d="M9 18h6M10 21h4M12 3a6 6 0 0 0-3.5 10.9c.6.5 1 1.2 1 2.1h5c0-.9.4-1.6 1-2.1A6 6 0 0 0 12 3Z"/>',
    "Blockchain": '<path d="M12 2 3 7v10l9 5 9-5V7l-9-5Z"/><path d="m3 7 9 5 9-5M12 12v10"/>',
    "Digitalisierung": '<rect x="3" y="4" width="18" height="12" rx="2"/><path d="M8 20h8M12 16v4"/>',
}
SECTOR_ICON["Digitalisation"] = SECTOR_ICON["Digitalisierung"]


def sector_icon(title):
    return f'<svg class="sector-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.4" stroke-linejoin="round" aria-hidden="true">{SECTOR_ICON[title]}</svg>'


# Values from src/content.py; an environment variable of the same name in capitals overrides (used for local tests).
TRACKING = {key: os.environ.get(key.upper(), value) for key, value in SITE["tracking"].items()}
TAG_ID = TRACKING["google_tag_id"].strip()
if TAG_ID and not re.fullmatch(r"(G|GT|AW)-[A-Z0-9-]+", TAG_ID):
    raise SystemExit(f"google_tag_id {TAG_ID!r}: expected a Google tag ID such as G-AB12CD34EF (GTM containers are not supported)")


def person_path(L, pid):
    return L["paths"]["person"].format(id=pid)


def service_path(L, sid):
    return L["paths"]["service"].format(id=sid)


def other(L):
    return [x for x in LANGS if x is not L][0]


def plain_address(L):
    return f"{SITE['street']}, {SITE['postal_code']} {SITE['city'][L['lang']]}, {SITE['country'][L['lang']]}"


# ---------------------------------------------------------------- structured data

def address_ld(L):
    return {
        "@type": "PostalAddress",
        "streetAddress": SITE["street"],
        "postalCode": SITE["postal_code"],
        "addressLocality": SITE["city"][L["lang"]],
        "addressCountry": "AT",
    }


def image_ld(path, width, height):
    return {"@type": "ImageObject", "url": f"{D}{path}", "width": width, "height": height}


def org_ld(L):
    org = {
        "@type": ["Organization", "LocalBusiness"],
        "@id": ORG_ID,
        "name": SITE["name"],
        "alternateName": [f"{SITE['name']} {city}" for city in SITE["city"].values()],
        "url": f"{D}/",
        "description": L["home"]["description"],
        "disambiguatingDescription": SITE["disambiguation"][L["lang"]],
        "slogan": f"{L['home']['h1_a']} {L['home']['h1_b']}",
        "logo": image_ld("/assets/logo-512.png", 512, 512),
        "image": f"{D}{og_image('home', L)}",
        "address": address_ld(L),
        "hasMap": SITE["maps"],
        "geo": {"@type": "GeoCoordinates", "latitude": SITE["geo"]["lat"], "longitude": SITE["geo"]["lng"]},
        "telephone": SITE["people"][0]["phone"],
        "email": SITE["people"][0]["email"],
        "areaServed": [{"@type": "Country", "name": "Austria"}, {"@type": "Place", "name": "Europe"}, "International"],
        "knowsLanguage": ["de", "en"],
        "knowsAbout": [s["title"] for s in L["sectors"]] + [L["services"][sid]["kicker"] for sid in SERVICE_IDS],
        "contactPoint": [
            {
                "@type": "ContactPoint",
                "name": p["name"],
                "contactType": "business enquiries",
                "email": p["email"],
                "telephone": p["phone"],
                "availableLanguage": ["de", "en"],
            }
            for p in SITE["people"]
        ],
        "employee": [person_ref(L, p) for p in SITE["people"]],
        "hasOfferCatalog": {
            "@type": "OfferCatalog",
            "name": L["ui"]["services"],
            "itemListElement": [
                {"@type": "Offer", "itemOffered": service_ref(L, sid)} for sid in SERVICE_IDS
            ],
        },
    }
    if SITE["profiles"]:
        org["sameAs"] = SITE["profiles"]
    return org


def person_ref(L, p):
    """Short form for pages that only mention a person: each page stays readable on its own."""
    return {"@type": "Person", "@id": f"{D}/#{p['id']}", "name": p["name"], "url": f"{D}{person_path(L, p['id'])}"}


def service_ref(L, sid):
    url = f"{D}{service_path(L, sid)}"
    return {"@type": "Service", "@id": f"{url}#service", "name": L["services"][sid]["name"], "url": url}


def person_ld(L, p):
    t = L["people"][p["id"]]
    return {
        "@type": "Person",
        "@id": f"{D}/#{p['id']}",
        "name": p["name"],
        "givenName": p["given"],
        "familyName": p["family"],
        "jobTitle": t["role"].replace(" · ", ", "),
        "description": t["bio"],
        "image": image_ld(asset(f"{p['image']}-960.webp"), 960, p["image_h"]),
        "email": p["email"],
        "telephone": p["phone"],
        "worksFor": {"@id": ORG_ID},
        "workLocation": {"@type": "Place", "address": address_ld(L)},
        "knowsAbout": [x.strip() for x in t["tags"].split("·")],
        "knowsLanguage": ["de", "en"],
        "url": f"{D}{person_path(L, p['id'])}",
        "sameAs": [p["linkedin"]],
    }


def service_ld(L, sid):
    s = L["services"][sid]
    url = f"{D}{service_path(L, sid)}"
    return {
        "@type": "Service",
        "@id": f"{url}#service",
        "name": s["name"],
        "serviceType": s["kicker"],
        "description": s["summary"],
        "url": url,
        "image": f"{D}{og_image(sid, L)}",
        "provider": {"@id": ORG_ID},
        "areaServed": "International",
        "audience": [{"@type": "BusinessAudience", "name": a["title"], "audienceType": a["title"]} for a in L["home"]["audiences"]],
        "hasOfferCatalog": {
            "@type": "OfferCatalog",
            "name": s["name"],
            "itemListElement": [
                {"@type": "Offer", "itemOffered": {"@type": "Service", "name": m["title"], "description": m["text"]}}
                for m in s["modules"]
            ],
        },
    }


def faq_ld(url, items):
    return {
        "@type": "FAQPage",
        "@id": f"{url}#faq",
        "mainEntity": [
            {"@type": "Question", "name": f["q"], "acceptedAnswer": {"@type": "Answer", "text": f["a"]}} for f in items
        ],
    }


def breadcrumb_ld(url, crumbs):
    return {
        "@type": "BreadcrumbList",
        "@id": f"{url}#breadcrumb",
        "itemListElement": [
            {"@type": "ListItem", "position": i + 1, "name": name, "item": f"{D}{path}"}
            for i, (name, path) in enumerate(crumbs)
        ],
    }


def service_list_ld(L, url):
    return {
        "@type": "ItemList",
        "@id": f"{url}#services",
        "name": f"{SITE['name']}: {L['ui']['services']}",
        "itemListElement": [
            {"@type": "ListItem", "position": i + 1, "item": service_ld(L, sid)} for i, sid in enumerate(SERVICE_IDS)
        ],
    }


def webpage_ld(L, url, title, description, image, kind="WebPage", **extra):
    return {
        "@type": kind,
        "@id": f"{url}#webpage",
        "url": url,
        "name": title,
        "description": description,
        "inLanguage": L["lang"],
        "isPartOf": {"@id": f"{D}/#website"},
        "about": {"@id": ORG_ID},
        "dateModified": PAGE_DATE,
        "primaryImageOfPage": image_ld(image, 1200, 630),
        **extra,
    }


def website_ld():
    return {
        "@type": "WebSite",
        "@id": f"{D}/#website",
        "url": f"{D}/",
        "name": SITE["name"],
        # Other companies share the name: these are the fallbacks for the site name in search results.
        "alternateName": [*(f"{SITE['name']} {city}" for city in SITE["city"].values()), D.split("//www.")[1]],
        "inLanguage": ["de", "en"],
        "publisher": {"@id": ORG_ID},
    }


def jsonld(graph):
    if not graph:
        return ""
    data = json.dumps({"@context": "https://schema.org", "@graph": graph}, ensure_ascii=False, separators=(",", ":"))
    data = data.replace("</", "<\\/")
    return f'<script type="application/ld+json">{data}</script>'


# ---------------------------------------------------------------- layout

def verification_meta():
    out = ""
    if TRACKING["google_site_verification"]:
        out += f'\n<meta name="google-site-verification" content="{e(TRACKING["google_site_verification"])}">'
    if TRACKING["bing_site_verification"]:
        out += f'\n<meta name="msvalidate.01" content="{e(TRACKING["bing_site_verification"])}">'
    return out


HERO_SRCSET = ", ".join(f"{asset(f'hero-{w}.webp')} {w}w" for w in (640, 1080, 1672))


def head(L, *, path, alt_path, title, description, graph, image=None, indexed=True, og_type="website", preload_hero=False):
    url = f"{D}{path}"
    image = image or og_image("home", L)
    alternates = markdown = ""
    if alt_path:
        de_path, en_path = (path, alt_path) if L["lang"] == "de" else (alt_path, path)
        alternates = (
            f'<link rel="alternate" hreflang="de" href="{D}{de_path}">'
            f'<link rel="alternate" hreflang="en" href="{D}{en_path}">'
            f'<link rel="alternate" hreflang="x-default" href="{D}{de_path}">'
        )
        markdown = f'\n<link rel="alternate" type="text/markdown" href="{path}index.md">'
    robots = "index,follow,max-image-preview:large,max-snippet:-1,max-video-preview:-1" if indexed else "noindex,follow"
    canonical = f'<link rel="canonical" href="{url}">' if indexed else ""
    hero = f'<link rel="preload" href="{asset("hero-1672.webp")}" as="image" imagesrcset="{HERO_SRCSET}" imagesizes="100vw" fetchpriority="high">' if preload_hero else ""
    return f"""<!doctype html>
<html lang="{L['lang']}"{f' data-gtag="{e(TAG_ID)}"' if TAG_ID else ''}>
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{e(title)}</title>
<meta name="description" content="{e(description)}">
<meta name="robots" content="{robots}">
<meta name="author" content="{e(SITE['name'])}">
<meta name="format-detection" content="telephone=no">{verification_meta()}
<meta name="theme-color" content="#0a111c">
<meta name="geo.region" content="AT-9"><meta name="geo.placename" content="{e(SITE['city'][L['lang']])}"><meta name="geo.position" content="{SITE['geo']['lat']};{SITE['geo']['lng']}">
{canonical}{alternates}{markdown}
<meta property="og:type" content="{og_type}"><meta property="og:site_name" content="{e(SITE['name'])}"><meta property="og:locale" content="{L['locale']}"><meta property="og:locale:alternate" content="{other(L)['locale']}">
<meta property="og:url" content="{url}"><meta property="og:title" content="{e(title)}"><meta property="og:description" content="{e(description)}">
<meta property="og:image" content="{D}{image}"><meta property="og:image:width" content="1200"><meta property="og:image:height" content="630"><meta property="og:image:alt" content="{e(title)}">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="/favicon.ico" sizes="32x32"><link rel="icon" href="/favicon.svg" type="image/svg+xml"><link rel="apple-touch-icon" href="/apple-touch-icon.png"><link rel="manifest" href="/site.webmanifest">
<link rel="preload" href="{asset('fonts/inter-latin-wght-normal.woff2')}" as="font" type="font/woff2" crossorigin><link rel="preload" href="{asset('fonts/instrument-serif-latin-400-italic.woff2')}" as="font" type="font/woff2" crossorigin>{hero}
<link rel="stylesheet" href="{asset('styles.css')}">
<script src="{asset('main.js')}" defer></script>
{jsonld(graph)}
</head>
"""


def header(L, *, alt_path, home, path=None, plain=False):
    ui = L["ui"]
    h = L["paths"]["home"]
    base = "" if home else h
    links = [
        ("#services" if home else L["paths"]["services"], ui["services"]),
        ("#about" if home else L["paths"]["team"], ui["about"]),
        (f"{base}#sectors", ui["sectors"]),
        (f"{base}#approach", ui["approach"]),
        (f"{base}#faq", ui["faq"]),
    ]
    current = {path: ' aria-current="page"'}
    nav = "".join(f'<a class="nav-link" href="{href}"{current.get(href, "")}>{e(label)}</a>' for href, label in links)
    o = other(L)
    switch = f'<span class="lang-current" aria-current="true" title="{e(ui["lang_name"])}">{L["lang"].upper()}</span>'
    if alt_path:
        switch += f'<a class="lang-link" href="{alt_path}" lang="{o["lang"]}" hreflang="{o["lang"]}" title="{e(o["ui"]["lang_name"])}">{o["lang"].upper()}</a>'
    return f"""<body class="{'page-home' if home else ('page-plain' if plain else 'page-sub')}">
<a class="skip-link" href="#main">{e(ui['skip'])}</a>
<header class="site-header" id="header"><div class="wrap header-inner">
<a class="brand" href="{h}" title="{e(ui['home'])}"><span class="brand-mark">GL</span> <span class="brand-word">Ventures</span></a>
<nav class="nav" id="main-nav" aria-label="{e(ui['nav_label'])}">{nav}<a class="nav-link nav-cta" href="{base}#contact">{e(ui['contact'])}{ICON['arrow']}</a></nav>
<div class="header-tools"><div class="lang-switch">{switch}</div>
<button class="menu-toggle" type="button" aria-controls="main-nav" aria-expanded="false" aria-label="{e(ui['menu_open'])}" data-open-label="{e(ui['menu_open'])}" data-close-label="{e(ui['menu_close'])}"><span></span></button></div>
</div><div class="scroll-progress" aria-hidden="true"></div></header>
"""


def footer(L):
    ui = L["ui"]
    year = CHANGED[:4]
    services = "".join(
        f'<li><a href="{service_path(L, sid)}">{e(L["services"][sid]["name"])}</a></li>' for sid in SERVICE_IDS
    )
    people = "".join(
f'<li class="footer-person"><a class="footer-name" href="{person_path(L, p["id"])}">{e(p["name"])}</a><a href="tel:{p["phone"]}">{p["phone_display"]}</a><a href="mailto:{p["email"]}">{p["email"]}</a></li>'
        for p in SITE["people"]
    )
    settings = consent = ""
    if TAG_ID:
        # Google Analytics loads only after "accept"; both buttons carry equal weight.
        settings = f'<button type="button" class="footer-button" data-consent-open>{e(ui["consent_settings"])}</button>'
        consent = f"""
<div class="consent" id="consent" role="dialog" aria-label="{e(ui['consent_label'])}" hidden>
<p>{e(ui['consent_text'])} <a href="{L['paths']['privacy']}">{e(ui['consent_more'])}</a></p>
<div class="consent-actions"><button type="button" data-consent="denied">{e(ui['consent_decline'])}</button><button type="button" data-consent="granted">{e(ui['consent_accept'])}</button></div>
</div>"""
    return f"""<footer class="site-footer"><div class="wrap">
<div class="footer-grid">
<div class="footer-brand"><a class="brand" href="{L['paths']['home']}"><span class="brand-mark">GL</span> <span class="brand-word">Ventures</span></a><p>{e(ui['tagline'])}</p></div>
<div><p class="footer-title"><a href="{L['paths']['services']}">{e(ui['services'])}</a></p><ul>{services}</ul></div>
<div><p class="footer-title">{e(ui['contact'])}</p><ul>{people}</ul></div>
<div><p class="footer-title">{e(ui['location'])}</p><address>{e(SITE['name'])}<br>{e(SITE['street'])}<br>{SITE['postal_code']} {e(SITE['city'][L['lang']])}, {e(SITE['country'][L['lang']])}</address></div>
</div>
<div class="footer-bottom"><span>© {year} {e(SITE['name'])}. {e(ui['rights'])}</span>
<nav aria-label="{e(ui['legal_nav'])}"><a href="{L['paths']['imprint']}">{e(ui['imprint'])}</a><a href="{L['paths']['privacy']}">{e(ui['privacy'])}</a>{settings}<a href="/sitemap.xml">Sitemap</a></nav></div>
</div><p class="footer-wordmark" aria-hidden="true">GL <em>Ventures</em></p></footer>{consent}
</body>
</html>
"""


def section_head(eyebrow, title, lead=None, hid=None, cls="", extra=""):
    lead_html = (f'<p class="lead">{e(lead)}</p>' if lead else "") + extra
    return f'<div class="section-head {cls} reveal"><div><p class="eyebrow">{e(eyebrow)}</p><h2 id="{hid}">{rich(title)}</h2></div>{lead_html}</div>'


def disclosures(items, group, numbered=False):
    out = []
    for i, f in enumerate(items):
        num = f'<span class="num">{i + 1:02d}</span>' if numbered else ""
        out.append(
            f'<details class="disclosure" name="{group}"{" open" if i == 0 else ""}><summary>{num}<span class="q">{e(f["q"])}</span><span class="plus" aria-hidden="true"></span></summary>'
            f'<div class="disclosure-body"><p>{e(f["a"])}</p></div></details>'
        )
    return f'<div class="disclosures">{"".join(out)}</div>'


def contact_cards(L):
    ui = L["ui"]
    cards = []
    for p in SITE["people"]:
        t = L["people"][p["id"]]
        cards.append(f"""<article class="contact-card" id="contact-{p['id']}">
<div class="contact-person"><img src="{asset(p['image'] + '-avatar.webp')}" width="160" height="160" alt="" loading="lazy" decoding="async"><div><h3>{e(p['name'])}</h3><p class="meta">{e(t['role'])}</p></div></div>
<div class="contact-actions">
<a class="action action-primary" href="tel:{p['phone']}">{ICON['phone']}<span>{p['phone_display']}</span></a>
<a class="action action-primary" href="mailto:{p['email']}">{ICON['mail']}<span>{p['email']}</span></a>
<a class="action" href="/vcard/{p['id']}.vcf" download="{p['id']}.vcf">{ICON['save']}<span>{e(ui['save_contact'])}</span></a>
<a class="action" href="{p['linkedin']}" target="_blank" rel="noopener noreferrer">{ICON['linkedin']}<span>LinkedIn</span><span class="sr-only">: {e(p['name'])}</span></a>
</div></article>""")
    return "".join(cards)


def person_cards(L):
    ui, cards = L["ui"], []
    for p in SITE["people"]:
        t = L["people"][p["id"]]
        cards.append(f"""<article class="person reveal" id="{p['id']}">
<div class="portrait" data-drift><img src="{asset(p['image'] + '-960.webp')}" srcset="{asset(p['image'] + '-480.webp')} 480w, {asset(p['image'] + '-960.webp')} 960w" sizes="(max-width: 48rem) 100vw, 45vw" width="960" height="{p['image_h']}" alt="{e(t['alt'])}" loading="lazy" decoding="async"></div>
<div class="person-body"><p class="role">{e(t['role'])}</p><h3><a href="{person_path(L, p['id'])}">{e(p['name'])}</a></h3><p>{e(t['bio'])}</p><p class="tags">{e(t['tags'])}</p>
<div class="person-links"><a href="{person_path(L, p['id'])}">{ICON['arrow']}<span>{e(ui['profile'])}</span><span class="sr-only">: {e(p['name'])}</span></a><a href="#contact-{p['id']}">{ICON['phone']}<span>{e(ui['contact'])}</span></a><a href="{p['linkedin']}" target="_blank" rel="noopener noreferrer">{ICON['linkedin']}<span>LinkedIn</span><span class="sr-only">: {e(p['name'])}</span></a></div></div>
</article>""")
    return "".join(cards)


def principles(L):
    return "".join(
        f'<div class="principle reveal">{ICON["check"]}<div><h3>{e(p["title"])}</h3><p>{e(p["text"])}</p></div></div>'
        for p in L["home"]["principles"]
    )


def key_facts(L):
    """Key facts in plain sight: the short answers search and answer engines look for."""
    ui = L["ui"]
    return [
        (ui["fact_services"], ", ".join(L["services"][sid]["name"] for sid in SERVICE_IDS)),
        (ui["fact_for"], ", ".join(a["title"] for a in L["home"]["audiences"])),
        (ui["fact_sectors"], ", ".join(x["title"] for x in L["sectors"])),
        (ui["fact_partners"], ", ".join(p["name"] for p in SITE["people"])),
        (ui["location"], plain_address(L)),
        (ui["fact_languages"], ui["languages_value"]),
    ]


def address_line(L):
    return f"{e(SITE['street'])}, {SITE['postal_code']} {e(SITE['city'][L['lang']])}, {e(SITE['country'][L['lang']])}"


def contact_address(L):
    return (f'<p class="cta-address">{ICON["pin"]}<span>{address_line(L)}<br>'
            f'<a href="{e(SITE["maps"])}" target="_blank" rel="noopener noreferrer">{e(L["ui"]["route"])}</a></span></p>')


def quick_contact(L):
    """Mobile bar: business-card visitors usually know which partner they met."""
    links = "".join(
        f'<a href="#contact-{p["id"]}"><img src="{asset(p["image"] + "-avatar.webp")}" width="160" height="160" alt="" loading="lazy" decoding="async"><span>{e(p["name"])}</span></a>'
        for p in SITE["people"]
    )
    return f'<nav class="quick-contact" aria-label="{e(L["ui"]["quick_contact"])}">{links}</nav>\n'


def cta_band(L, title=None, lead=None):
    ui = L["ui"]
    return f"""<section class="cta-band" id="contact" aria-labelledby="contact-title"><div class="wrap">
<div class="cta-head reveal"><div><p class="eyebrow">{e(ui['contact'])}</p><h2 id="contact-title">{rich(title or ui['cta_title'])}</h2></div>
<div><p class="lead">{e(lead or ui['cta_text'])}</p>{contact_address(L)}</div></div>
<div class="contact-cards reveal">{contact_cards(L)}</div>
</div></section>
"""


def hero_media(priority=False):
    prio = ' fetchpriority="high"' if priority else ""
    return (f'<div class="hero-media" aria-hidden="true"><img class="hero-image" src="{asset("hero-1672.webp")}" '
            f'srcset="{HERO_SRCSET}" sizes="100vw" '
            f'width="1672" height="941" alt=""{prio} decoding="async"><div class="hero-shade"></div></div>')


# ---------------------------------------------------------------- pages

def page_home(L):
    H, ui = L["home"], L["ui"]
    path, alt = L["paths"]["home"], other(L)["paths"]["home"]
    url = f"{D}{path}"
    graph = [
        org_ld(L),
        website_ld(),
        webpage_ld(L, url, H["title"], H["description"], og_image("home", L), mainEntity={"@id": ORG_ID},
                   speakable={"@type": "SpeakableSpecification", "cssSelector": [".hero-intro", ".facts-compact"]}),
        service_list_ld(L, url),
        *[person_ld(L, p) for p in SITE["people"]],
        faq_ld(url, H["faq"]),
    ]

    audiences = "".join(
        f'<li class="audience reveal"><span class="num">{i + 1:02d}</span><h3>{e(a["title"])}</h3><p>{e(a["text"])}</p></li>'
        for i, a in enumerate(H["audiences"])
    )

    services, services_nav = [], []
    for i, sid in enumerate(SERVICE_IDS):
        s = L["services"][sid]
        points = "".join(f'<li><span class="num">{j + 1:02d}</span>{e(m["title"])}</li>' for j, m in enumerate(s["modules"]))
        services_nav.append(f'<li><a href="#{sid}"><span class="num">{i + 1:02d}</span><span>{e(s["name"])}</span></a></li>')
        services.append(f"""<article class="service reveal" id="{sid}" aria-labelledby="{sid}-title">
<span class="service-numeral" aria-hidden="true">{i + 1:02d}</span>
<p class="eyebrow">{e(s['kicker'])}</p><h3 id="{sid}-title">{e(s['name'])}</h3><p class="service-tagline">{e(s['tagline'])}</p>
<p class="service-summary">{e(s['summary'])}</p>
<ul class="service-points">{points}</ul>
<a class="button button-light" href="{service_path(L, sid)}">{e(ui['more'])}<span class="sr-only">: {e(s['name'])}</span>{ICON['arrow']}</a></article>""")

    sectors = "".join(
        f'<li class="sector reveal">{sector_icon(s["title"])}<h3>{e(s["title"])}</h3><p>{e(s["text"])}</p><p class="tags">{e(s["tags"])}</p></li>'
        for s in L["sectors"]
    )
    steps = "".join(
        f'<li class="reveal"><span class="step-num" aria-hidden="true">{i + 1:02d}</span><h3>{e(s["title"])}</h3><p>{e(s["text"])}</p></li>'
        for i, s in enumerate(H["approach_steps"])
    )
    facts = '<dl class="facts-compact">' + "".join(f"<dt>{e(k)}</dt><dd>{e(v)}</dd>" for k, v in key_facts(L)) + "</dl>"
    avatars = "".join(
        f'<img src="{asset(p["image"] + "-avatar.webp")}" width="160" height="160" alt="" decoding="async">' for p in SITE["people"]
    )
    names = " &amp; ".join(e(p["name"]) for p in SITE["people"])
    words = [s["title"] for s in L["sectors"]] + [L["services"][sid]["name"] for sid in SERVICE_IDS]
    group = '<div class="marquee-group">' + "".join(f"<span>{e(w)}</span><i></i>" for w in words * 2) + "</div>"

    body = f"""<main id="main">
<section class="hero" id="top" aria-labelledby="hero-title">
{hero_media(priority=True)}
<div class="wrap hero-content">
<h1 id="hero-title"><span class="hero-kicker"><span class="dot" aria-hidden="true"></span>{e(H['h1_kicker'])}</span><span class="h1-main"><span class="line"><span>{e(H['h1_a'])}</span></span> <span class="line"><span><em>{e(H['h1_b'])}</em></span></span></span></h1>
<div class="hero-row"><p class="hero-intro">{e(H['intro'])}</p>
<div class="hero-actions"><a class="button button-light" href="#contact">{e(H['cta_primary'])}{ICON['arrow']}</a><a class="button button-outline" href="#services">{e(H['cta_secondary'])}{ICON['down']}</a></div></div>
<div class="hero-bottom"><a class="hero-people" href="#contact"><span class="avatars">{avatars}</span><span><strong>{names}</strong><span>{e(ui['your_contacts'])}<span class="reach"> · {e(ui['reach_directly'])}</span></span></span>{ICON['arrow']}</a>
<p class="hero-location">{ICON['pin']}{e(ui['location_line'])}</p>
<a class="scroll-hint" href="#audience"><span>{e(ui['scroll'])}</span><span class="scroll-line" aria-hidden="true"></span></a></div>
</div>
</section>
<div class="marquee" aria-hidden="true"><div class="marquee-track">{group}{group}</div></div>

<section class="section audience-section" id="audience" aria-labelledby="audience-title"><div class="wrap">
{section_head(H['audience_eyebrow'], H['audience_title'], H['audience_lead'], 'audience-title')}
<ol class="audiences">{audiences}</ol>
</div></section>

<section class="services-section" id="services" aria-labelledby="services-title"><div class="services-pin"><div class="wrap services-layout">
<div class="services-aside"><p class="eyebrow">{e(H['services_eyebrow'])}</p><h2 id="services-title">{rich(H['services_title'])}</h2><p class="lead">{e(H['services_lead'])}</p>
<ol class="services-nav">{''.join(services_nav)}</ol><div class="services-progress" aria-hidden="true"><span></span></div></div>
<div class="services-stage">{''.join(services)}</div>
</div></div></section>

<section class="section about-section" id="about" aria-labelledby="about-title"><div class="wrap">
{section_head(H['about_eyebrow'], H['about_title'], H['about_lead'], 'about-title')}
<div class="people">{person_cards(L)}</div>
</div></section>

<section class="section alt sectors-section" id="sectors" aria-labelledby="sectors-title"><div class="wrap">
{section_head(H['sectors_eyebrow'], H['sectors_title'], H['sectors_lead'], 'sectors-title')}
<ul class="sectors">{sectors}</ul>
</div></section>

<section class="section approach-section" id="approach" aria-labelledby="approach-title"><div class="wrap">
{section_head(H['approach_eyebrow'], H['approach_title'], None, 'approach-title')}
<ol class="steps">{steps}</ol>
<div class="principles">{principles(L)}</div>
</div></section>

<section class="section alt faq-section" id="faq" aria-labelledby="faq-title"><div class="wrap split">
{section_head(H['faq_eyebrow'], H['faq_title'], None, 'faq-title', 'sticky', extra=facts)}
{disclosures(H['faq'], 'faq')}
</div></section>
{cta_band(L, H['contact_title'], H['contact_lead'])}</main>
{quick_contact(L)}"""
    return path, head(L, path=path, alt_path=alt, title=H["title"], description=H["description"], graph=graph, preload_hero=True) + header(L, alt_path=alt, home=True) + body + footer(L)


def breadcrumbs_html(L, crumbs):
    items = []
    for i, (name, path) in enumerate(crumbs):
        if i < len(crumbs) - 1:
            items.append(f'<li><a href="{path}">{e(name)}</a></li>')
        else:
            items.append(f'<li aria-current="page">{e(name)}</li>')
    return f'<nav class="breadcrumbs" aria-label="{e(L["ui"]["breadcrumb"])}"><ol>{"".join(items)}</ol></nav>'


def page_services(L):
    """Overview: the three services side by side."""
    I, H, ui, paths = L["services_index"], L["home"], L["ui"], L["paths"]
    path, alt = paths["services"], other(L)["paths"]["services"]
    url = f"{D}{path}"
    crumbs = [(ui["home"], paths["home"]), (ui["services"], path)]
    graph = [
        org_ld(L),
        website_ld(),
        webpage_ld(L, url, I["title"], I["description"], og_image("home", L), kind="CollectionPage",
                   mainEntity={"@id": f"{url}#services"}, breadcrumb={"@id": f"{url}#breadcrumb"}),
        service_list_ld(L, url),
        breadcrumb_ld(url, crumbs),
    ]
    cards = []
    for i, sid in enumerate(SERVICE_IDS):
        s = L["services"][sid]
        groups = "".join(
            f'<h4>{e(label)}</h4><ul>{"".join(f"<li>{e(x)}</li>" for x in items)}</ul>'
            for label, items in [
                (I["row_when"], s["starting_points"]),
                (I["row_what"], [m["title"] for m in s["modules"]]),
                (I["row_result"], [o["title"] for o in s["outcomes"]]),
            ]
        )
        cards.append(f"""<li class="reveal" id="{sid}"><span class="num" aria-hidden="true">{i + 1:02d}</span>
<div class="compare-head"><h3>{e(s['name'])}</h3><p>{e(s['tagline'])}</p></div>
{groups}
<a class="button button-ghost" href="{service_path(L, sid)}">{e(ui['more'])}<span class="sr-only">: {e(s['name'])}</span>{ICON['arrow']}</a></li>""")
    body = f"""<main id="main">
<section class="page-hero" aria-labelledby="page-title">
{hero_media(priority=True)}
<div class="wrap page-hero-content">
{breadcrumbs_html(L, crumbs)}
<p class="eyebrow">{e(SITE['name'])}</p>
<h1 id="page-title">{rich(I['h1'])}</h1>
<p class="hero-intro">{e(H['services_lead'])}</p>
<div class="hero-actions"><a class="button button-light" href="#contact">{e(ui['get_in_touch'])}{ICON['arrow']}</a></div>
</div></section>

<section class="section" id="services" aria-labelledby="compare-title"><div class="wrap">
{section_head(ui['services'], I['compare_title'], I['compare_lead'], 'compare-title')}
<ol class="module-grid compare">{''.join(cards)}</ol>
</div></section>
{cta_band(L)}</main>
{quick_contact(L)}"""
    return path, head(L, path=path, alt_path=alt, title=I["title"], description=I["description"], graph=graph) + header(L, alt_path=alt, home=False, path=path) + body + footer(L)


def page_team(L):
    """Overview: both partners."""
    I, H, ui, paths = L["team_index"], L["home"], L["ui"], L["paths"]
    path, alt = paths["team"], other(L)["paths"]["team"]
    url = f"{D}{path}"
    crumbs = [(ui["home"], paths["home"]), (ui["team"], path)]
    graph = [
        org_ld(L),
        website_ld(),
        webpage_ld(L, url, I["title"], I["description"], og_image("home", L), kind="AboutPage",
                   mainEntity={"@id": ORG_ID}, breadcrumb={"@id": f"{url}#breadcrumb"}),
        *[person_ld(L, p) for p in SITE["people"]],
        breadcrumb_ld(url, crumbs),
    ]
    body = f"""<main id="main">
<section class="page-hero" aria-labelledby="page-title">
{hero_media(priority=True)}
<div class="wrap page-hero-content">
{breadcrumbs_html(L, crumbs)}
<p class="eyebrow">{e(SITE['name'])}</p>
<h1 id="page-title">{rich(I['h1'])}</h1>
<div class="hero-actions"><a class="button button-light" href="#contact">{e(ui['get_in_touch'])}{ICON['arrow']}</a></div>
</div></section>

<section class="section about-section" id="about" aria-labelledby="about-title"><div class="wrap">
{section_head(H['about_eyebrow'], H['about_title'], H['about_lead'], 'about-title')}
<div class="people">{person_cards(L)}</div>
<div class="principles">{principles(L)}</div>
</div></section>
{cta_band(L)}</main>
{quick_contact(L)}"""
    return path, head(L, path=path, alt_path=alt, title=I["title"], description=I["description"], graph=graph) + header(L, alt_path=alt, home=False, path=path) + body + footer(L)


def page_service(L, sid):
    ui, s = L["ui"], L["services"][sid]
    path, alt = service_path(L, sid), service_path(other(L), sid)
    url = f"{D}{path}"
    crumbs = [(ui["home"], L["paths"]["home"]), (ui["services"], L["paths"]["services"]), (s["name"], path)]
    graph = [
        org_ld(L),
        website_ld(),
        webpage_ld(L, url, s["title"], s["description"], og_image(sid, L), mainEntity={"@id": f"{url}#service"}, breadcrumb={"@id": f"{url}#breadcrumb"}),
        service_ld(L, sid),
        breadcrumb_ld(url, crumbs),
        faq_ld(url, s["faq"]),
    ]
    idx = SERVICE_IDS.index(sid)
    starting = "".join(f'<li class="reveal">{ICON["check"]}<span>{e(x)}</span></li>' for x in s["starting_points"])
    mods = "".join(
        f'<li class="reveal"><span class="num">{j + 1:02d}</span><div><h3>{e(m["title"])}</h3><p>{e(m["text"])}</p></div></li>'
        for j, m in enumerate(s["modules"])
    )
    outcomes = "".join(
        f'<article class="outcome reveal"><h3>{e(o["title"])}</h3><p>{e(o["text"])}</p></article>' for o in s["outcomes"]
    )
    others = "".join(
        f'<a class="other-service reveal" href="{service_path(L, o)}"><span class="num">{SERVICE_IDS.index(o) + 1:02d}</span><span class="name">{e(L["services"][o]["name"])}</span><span class="tag">{e(L["services"][o]["tagline"])}</span>{ICON["arrow"]}</a>'
        for o in SERVICE_IDS if o != sid
    )
    body = f"""<main id="main">
<section class="page-hero" aria-labelledby="page-title">
{hero_media(priority=True)}
<div class="wrap page-hero-content">
{breadcrumbs_html(L, crumbs)}
<p class="eyebrow">{idx + 1:02d} / {e(s['kicker'])}</p>
<h1 id="page-title">{e(s['name'])}</h1>
<p class="page-tagline">{e(s['tagline'])}</p>
<p class="hero-intro">{e(s['summary'])}</p>
<div class="hero-actions"><a class="button button-light" href="#contact">{e(ui['get_in_touch'])}{ICON['arrow']}</a></div>
</div></section>

<section class="section" aria-labelledby="starting-title"><div class="wrap split">
{section_head(ui['starting_points'], ui['starting_points_title'], None, 'starting-title', 'sticky')}
<ul class="checklist">{starting}</ul>
</div></section>

<section class="section alt" aria-labelledby="modules-title"><div class="wrap">
{section_head(ui['modules'], ui['modules_title'], None, 'modules-title')}
<ol class="module-grid">{mods}</ol>
</div></section>

<section class="section" aria-labelledby="outcomes-title"><div class="wrap">
{section_head(ui['outcomes'], ui['outcomes_title'], None, 'outcomes-title')}
<div class="outcomes">{outcomes}</div>
</div></section>

<section class="section alt" aria-labelledby="sfaq-title"><div class="wrap split">
{section_head(ui['faq'], f"{ui['service_faq']} *{s['name']}*", None, 'sfaq-title', 'sticky')}
{disclosures(s['faq'], 'sfaq')}
</div></section>

<section class="section" aria-labelledby="others-title"><div class="wrap">
<div class="section-head reveal"><div><h2 id="others-title">{rich(ui['other_services'])}</h2></div></div>
<div class="other-services">{others}</div>
</div></section>
{cta_band(L)}</main>
{quick_contact(L)}"""
    return path, head(L, path=path, alt_path=alt, title=s["title"], description=s["description"], graph=graph, image=og_image(sid, L)) + header(L, alt_path=alt, home=False) + body + footer(L)


def page_person(L, p):
    ui, t = L["ui"], L["people"][p["id"]]
    path, alt = person_path(L, p["id"]), person_path(other(L), p["id"])
    url = f"{D}{path}"
    crumbs = [(ui["home"], L["paths"]["home"]), (ui["team"], L["paths"]["team"]), (p["name"], path)]
    graph = [
        org_ld(L),
        website_ld(),
        webpage_ld(L, url, t["title"], t["description"], og_image(p["id"], L), kind="ProfilePage", mainEntity={"@id": f"{D}/#{p['id']}"}, breadcrumb={"@id": f"{url}#breadcrumb"}),
        person_ld(L, p),
        breadcrumb_ld(url, crumbs),
    ]
    rows = [
        (ui["fact_role"], e(t["role"])),
        (ui["fact_company"], f'<a href="{L["paths"]["home"]}">{e(SITE["name"])}</a>, {e(SITE["city"][L["lang"]])}'),
        (ui["fact_focus"], e(t["tags"])),
        (ui["fact_languages"], e(ui["languages_value"])),
        (ui["contact"], f'<a href="mailto:{p["email"]}">{p["email"]}</a><br><a href="tel:{p["phone"]}">{p["phone_display"]}</a>'),
        ("LinkedIn", f'<a href="{p["linkedin"]}" target="_blank" rel="noopener noreferrer me">{e(p["linkedin"].split("//")[1].rstrip("/"))}</a>'),
    ]
    dl = "".join(f"<dt>{e(k)}</dt><dd>{v}</dd>" for k, v in rows)
    others = "".join(
        f'<a class="other-service reveal" href="{person_path(L, o["id"])}"><span class="num">{i + 1:02d}</span><span class="name">{e(o["name"])}</span><span class="tag">{e(L["people"][o["id"]]["role"])}</span>{ICON["arrow"]}</a>'
        for i, o in enumerate(SITE["people"]) if o is not p
    )
    body = f"""<main id="main">
<section class="page-hero" aria-labelledby="page-title">
{hero_media(priority=True)}
<div class="wrap page-hero-content">
{breadcrumbs_html(L, crumbs)}
<p class="eyebrow">{e(t['role'])}</p>
<h1 id="page-title">{e(p['name'])}</h1>
<p class="page-tagline">{e(t['tags'])}</p>
<div class="hero-actions"><a class="button button-light" href="#contact-{p['id']}">{e(ui['get_in_touch'])}{ICON['arrow']}</a><a class="button button-outline" href="/vcard/{p['id']}.vcf" download="{p['id']}.vcf">{e(ui['save_contact'])}{ICON['down']}</a></div>
</div></section>

<section class="section" aria-labelledby="profile-title"><div class="wrap profile">
<div class="portrait reveal" data-drift><img src="{asset(p['image'] + '-960.webp')}" srcset="{asset(p['image'] + '-480.webp')} 480w, {asset(p['image'] + '-960.webp')} 960w" sizes="(max-width: 56rem) 100vw, 40vw" width="960" height="{p['image_h']}" alt="{e(t['alt'])}" decoding="async"></div>
<div class="reveal"><p class="eyebrow">{e(ui['profile_title'])}</p><h2 id="profile-title" class="sr-only">{e(ui['profile_title'])}: {e(p['name'])}</h2>
<p class="profile-bio">{e(t['bio'])}</p>
<dl class="facts">{dl}</dl></div>
</div></section>

<section class="section alt" aria-labelledby="others-title"><div class="wrap">
<div class="section-head reveal"><div><h2 id="others-title">{rich(ui['other_partner'])}</h2></div></div>
<div class="other-services">{others}</div>
</div></section>
{cta_band(L)}</main>
{quick_contact(L)}"""
    return path, head(L, path=path, alt_path=alt, title=t["title"], description=t["description"], graph=graph, image=og_image(p["id"], L), og_type="profile") + header(L, alt_path=alt, home=False) + body + footer(L)


def legal_shell(L, *, key, path, alt, title, description, h1, inner):
    ui = L["ui"]
    url = f"{D}{path}"
    crumbs = [(ui["home"], L["paths"]["home"]), (ui[key], path)]
    graph = [org_ld(L), website_ld(), webpage_ld(L, url, title, description, og_image("home", L), breadcrumb={"@id": f"{url}#breadcrumb"}), breadcrumb_ld(url, crumbs)]
    body = f"""<main id="main" class="legal">
<div class="wrap legal-wrap">
{breadcrumbs_html(L, crumbs)}
<h1>{e(h1)}</h1>
{inner}
</div></main>
"""
    return path, head(L, path=path, alt_path=alt, title=title, description=description, graph=graph) + header(L, alt_path=alt, home=False, plain=True) + body + footer(L)


def imprint_rows(L):
    lb = L["imprint"]["labels"]
    return [
        (lb["operator"], SITE["operator"]),
        (lb["address"], plain_address(L)),
        (lb["contact"], [(p["name"], p["email"], p["phone"], p["phone_display"]) for p in SITE["people"]]),
    ]


def page_imprint(L):
    I, op = L["imprint"], SITE["operator"]
    rows = [
        (label, e(value) if isinstance(value, str) else "<br>".join(f'{e(n)}: <a href="mailto:{m}">{m}</a>, <a href="tel:{t}">{d}</a>' for n, m, t, d in value))
        for label, value in imprint_rows(L)
    ]
    dl = "".join(f"<dt>{e(k)}</dt><dd>{v}</dd>" for k, v in rows)
    inner = f"""<p class="lead">{e(I['intro'])}</p>
<dl class="facts">{dl}</dl>
<h2>{e(I['media_title'])}</h2><p>{e(I['media_text'].format(operator=op))}</p>
<h2>{e(I['liability_title'])}</h2><p>{e(I['liability_text'])}</p>
<h2>{e(I['copyright_title'])}</h2><p>{e(I['copyright_text'])}</p>"""
    return legal_shell(L, key="imprint", path=L["paths"]["imprint"], alt=other(L)["paths"]["imprint"], title=I["title"], description=I["description"].format(operator=op), h1=I["h1"], inner=inner)


def privacy_sections(L):
    """(heading, paragraphs); the analytics sections appear only when a Google tag is configured."""
    active = (None, "tracking" if TAG_ID else "no_tracking")
    return [(s["h"], [p.format(operator=SITE["operator"]) for p in s["p"]]) for s in L["privacy"]["sections"] if s.get("when") in active]


def page_privacy(L):
    P = L["privacy"]
    secs = "".join(f"<h2>{e(h)}</h2>" + "".join(f"<p>{e(p)}</p>" for p in ps) for h, ps in privacy_sections(L))
    inner = secs + f'<p class="meta">{e(P["updated"])}: {P["updated_on"]}</p>'
    return legal_shell(L, key="privacy", path=L["paths"]["privacy"], alt=other(L)["paths"]["privacy"], title=P["title"], description=P["description"], h1=P["h1"], inner=inner)


def page_404():
    de, en = LANGS
    body = f"""<main id="main" class="notfound"><div class="wrap">
<p class="eyebrow">404</p>
<h1>{e(de['ui']['not_found_title'])}</h1><p class="lead">{e(de['ui']['not_found_text'])}</p>
<p lang="en" class="lead">{e(en['ui']['not_found_text'])}</p>
<div class="hero-actions"><a class="button button-dark" href="/">{e(de['ui']['to_home'])}{ICON['arrow']}</a><a class="button button-ghost" href="/en/" lang="en">{e(en['ui']['to_home'])}{ICON['arrow']}</a></div>
</div></main>
"""
    return "/404.html", head(de, path="/404.html", alt_path=None, title=f"404 | {SITE['name']}", description=de["ui"]["not_found_text"], graph=[], indexed=False) + header(de, alt_path=None, home=False, plain=True) + body + footer(de)


# ---------------------------------------------------------------- Markdown twins (index.md next to every index.html)

def md_doc(L, path, title, lines):
    return "\n".join([f"# {title}", "", f"URL: {D}{path}  ", f"{'Stand' if L['lang'] == 'de' else 'Updated'}: {PAGE_DATE}", "", *lines, ""])


def md_faq(items):
    return [x for f in items for x in (f"### {f['q']}", "", f["a"], "")]


def md_contact(L):
    ui = L["ui"]
    return [f"## {ui['contact']}", "", f"{SITE['name']}, {plain_address(L)}", ""] + [
        f"- {p['name']}, {L['people'][p['id']]['role']}: {p['email']}, {p['phone_display']}, [vCard]({D}/vcard/{p['id']}.vcf), [LinkedIn]({p['linkedin']})"
        for p in SITE["people"]
    ]


def md_table(header, rows):
    return ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)] + ["| " + " | ".join(r) + " |" for r in rows]


def md_home(L):
    H, ui = L["home"], L["ui"]
    lines = [f"> {H['h1_a']} {H['h1_b']}", "", H["intro"], ""]
    lines += [f"## {plain(H['faq_title'])}", ""] + [f"- {k}: {v}" for k, v in key_facts(L)] + [""]
    lines += [f"## {plain(H['audience_title'])}", "", H["audience_lead"], ""] + [f"- **{a['title']}:** {a['text']}" for a in H["audiences"]] + [""]
    lines += [f"## {ui['services']}", "", H["services_lead"], ""]
    for sid in SERVICE_IDS:
        s = L["services"][sid]
        lines += [f"### [{s['name']}]({D}{service_path(L, sid)})", "", s["summary"], ""] + [f"- {m['title']}" for m in s["modules"]] + [""]
    lines += [f"## {ui['team']}", "", H["about_lead"], ""] + [f"- **[{p['name']}]({D}{person_path(L, p['id'])})**, {L['people'][p['id']]['role']}. {L['people'][p['id']]['bio']}" for p in SITE["people"]] + [""]
    lines += [f"## {ui['sectors']}", "", H["sectors_lead"], ""] + [f"- **{s['title']}:** {s['text']} ({s['tags']})" for s in L["sectors"]] + [""]
    lines += [f"## {ui['approach']}", ""] + [f"{i + 1}. **{s['title']}:** {s['text']}" for i, s in enumerate(H["approach_steps"])] + [""] + [f"- **{p['title']}:** {p['text']}" for p in H["principles"]] + [""]
    lines += ["## FAQ", ""] + md_faq(H["faq"]) + md_contact(L)
    return md_doc(L, L["paths"]["home"], H["h1_kicker"], lines)


def md_services(L):
    I, S = L["services_index"], L["services"]
    names = [f"[{S[sid]['name']}]({D}{service_path(L, sid)})" for sid in SERVICE_IDS]
    join = lambda pick: ["<br>".join(pick(S[sid])) for sid in SERVICE_IDS]
    rows = [
        [L["ui"]["services"], *[S[sid]["tagline"] for sid in SERVICE_IDS]],
        [I["row_when"], *join(lambda s: s["starting_points"])],
        [I["row_what"], *join(lambda s: [m["title"] for m in s["modules"]])],
        [I["row_result"], *join(lambda s: [o["title"] for o in s["outcomes"]])],
    ]
    lines = [L["home"]["services_lead"], "", f"## {plain(I['compare_title'])}", "", I["compare_lead"], "", *md_table(["", *names], rows), "", *md_contact(L)]
    return md_doc(L, L["paths"]["services"], f"{SITE['name']}: {plain(I['h1']).rstrip('.')}", lines)


def md_service(L, sid):
    s, ui = L["services"][sid], L["ui"]
    lines = [f"> {s['tagline']}", "", s["summary"], ""]
    lines += [f"## {plain(ui['starting_points_title'])}", ""] + [f"- {x}" for x in s["starting_points"]] + [""]
    lines += [f"## {plain(ui['modules_title'])}", ""] + [f"- **{m['title']}:** {m['text']}" for m in s["modules"]] + [""]
    lines += [f"## {plain(ui['outcomes_title'])}", ""] + [f"- **{o['title']}:** {o['text']}" for o in s["outcomes"]] + [""]
    lines += [f"## {ui['service_faq']} {s['name']}", ""] + md_faq(s["faq"]) + md_contact(L)
    return md_doc(L, service_path(L, sid), f"{s['name']} ({s['kicker']}): {SITE['name']}", lines)


def md_team(L):
    lines = [L["home"]["about_lead"], ""]
    for p in SITE["people"]:
        t = L["people"][p["id"]]
        lines += [f"## [{p['name']}]({D}{person_path(L, p['id'])})", "", f"{t['role']}. {t['bio']}", ""]
    return md_doc(L, L["paths"]["team"], f"{SITE['name']}: {L['ui']['team']}", lines + md_contact(L))


def md_person(L, p):
    ui, t = L["ui"], L["people"][p["id"]]
    lines = [t["bio"], "", f"- {ui['fact_role']}: {t['role']}", f"- {ui['fact_company']}: {SITE['name']}, {SITE['city'][L['lang']]}", f"- {ui['fact_focus']}: {t['tags']}",
             f"- {ui['fact_languages']}: {ui['languages_value']}", f"- E-Mail: {p['email']}", f"- Tel.: {p['phone_display']}", f"- LinkedIn: {p['linkedin']}", f"- vCard: {D}/vcard/{p['id']}.vcf"]
    return md_doc(L, person_path(L, p["id"]), f"{p['name']}, {SITE['name']}", lines)


def md_imprint(L):
    I, op = L["imprint"], SITE["operator"]
    lines = [I["intro"], ""] + [f"- {label}: " + (value if isinstance(value, str) else "; ".join(f"{n}, {m}, {d}" for n, m, _, d in value)) for label, value in imprint_rows(L)] + [""]
    for key in ("media", "liability", "copyright"):
        lines += [f"## {I[key + '_title']}", "", I[key + "_text"].format(operator=op), ""]
    return md_doc(L, L["paths"]["imprint"], f"{I['h1']}: {SITE['name']}", lines)


def md_privacy(L):
    P = L["privacy"]
    lines = [x for h, ps in privacy_sections(L) for x in (f"## {h}", "", *[y for p in ps for y in (p, "")])]
    return md_doc(L, L["paths"]["privacy"], f"{P['h1']}: {SITE['name']}", lines + [f"{P['updated']}: {P['updated_on']}"])


# ---------------------------------------------------------------- machine-readable files

def sitemap(pages):
    rows = []
    for path, alt, priority, changed in pages:
        de_p, en_p = (alt, path) if path.startswith("/en/") else (path, alt)
        images = "".join(
            f"<image:image><image:loc>{D}{asset(p['image'] + '-960.webp')}</image:loc></image:image>"
            for p in SITE["people"] if path.endswith((f"/{p['id']}/", "/team/"))
        )
        rows.append(
            f"<url><loc>{D}{path}</loc><lastmod>{changed}</lastmod><priority>{priority}</priority>"
            f'<xhtml:link rel="alternate" hreflang="de" href="{D}{de_p}"/>'
            f'<xhtml:link rel="alternate" hreflang="en" href="{D}{en_p}"/>'
            f'<xhtml:link rel="alternate" hreflang="x-default" href="{D}{de_p}"/>{images}</url>'
        )
    return '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml" xmlns:image="http://www.google.com/schemas/sitemap-image/1.1">\n' + "\n".join(rows) + "\n</urlset>\n"


def llms_txt():
    """https://llmstxt.org: title, summary, facts, then link lists. Links point to the Markdown twins."""
    de, en = LANGS

    def links(L):
        S, P = L["services"], L["people"]
        md = lambda path: f"{D}{path}index.md"
        return [
            f"- [{L['ui']['home']}]({md(L['paths']['home'])}): {L['home']['description']}",
            f"- [{L['ui']['services']}]({md(L['paths']['services'])}): {L['services_index']['description']}",
            *[f"- [{S[sid]['name']}]({md(service_path(L, sid))}): {S[sid]['tagline']}" for sid in SERVICE_IDS],
            f"- [{L['ui']['team']}]({md(L['paths']['team'])}): {L['team_index']['description']}",
            *[f"- [{p['name']}]({md(person_path(L, p['id']))}): {P[p['id']]['role']}" for p in SITE["people"]],
        ]

    lines = [
        f"# {SITE['name']}",
        "",
        f"> {en['home']['description']} {SITE['disambiguation']['en']}",
        "",
        "Key facts:",
        "",
        *[f"- {k}: {v}" for k, v in key_facts(en)],
        *[f"- {p['name']}: {en['people'][p['id']]['role']}, {p['email']}, {p['phone_display']}" for p in SITE["people"]],
        f"- Website operator (legal notice): {SITE['operator']}",
        f"- Website: {D}/ (German), {D}/en/ (English)",
        f"- Last updated: {CHANGED}",
        "",
        "Short answers:",
        "",
        *[f"- {f['q']} {f['a']}" for f in en["home"]["faq"]],
        "",
        "## Pages in English",
        "",
        *links(en),
        "",
        "## Seiten auf Deutsch",
        "",
        *links(de),
        "",
        "## Optional",
        "",
        f"- [Full text]({D}/llms-full.txt): all pages in one file",
        f"- [{en['ui']['imprint']}]({D}{en['paths']['imprint']}index.md)",
        f"- [{en['ui']['privacy']}]({D}{en['paths']['privacy']}index.md)",
        "",
    ]
    return "\n".join(lines)


ROBOTS = f"""# {SITE['name']}: {D}/
# Search engines and AI assistants are welcome to crawl and cite this site.
User-agent: *
Allow: /

User-agent: Googlebot
User-agent: Bingbot
User-agent: Applebot
User-agent: DuckDuckBot
User-agent: OAI-SearchBot
User-agent: ChatGPT-User
User-agent: GPTBot
User-agent: Claude-SearchBot
User-agent: Claude-User
User-agent: ClaudeBot
User-agent: PerplexityBot
User-agent: Perplexity-User
User-agent: Google-Extended
User-agent: Applebot-Extended
User-agent: Meta-ExternalAgent
User-agent: MistralAI-User
User-agent: CCBot
Allow: /

Sitemap: {D}/sitemap.xml
"""


def security_txt():
    """RFC 9116: where to report a vulnerability. Must expire within a year of the last change."""
    expires = datetime.date.fromisoformat(CHANGED) + datetime.timedelta(days=364)
    contacts = "".join(f"Contact: mailto:{p['email']}\n" for p in SITE["people"])
    return f"{contacts}Expires: {expires}T00:00:00Z\nPreferred-Languages: de, en\nCanonical: {D}/.well-known/security.txt\n"


def manifest():
    return json.dumps({
        "name": SITE["name"],
        "short_name": SITE["name"],
        "description": EN["home"]["description"],
        "lang": "de",
        "start_url": "/",
        "display": "browser",
        "background_color": "#09111d",
        "theme_color": "#09111d",
        "icons": [
            {"src": "/favicon.svg", "sizes": "any", "type": "image/svg+xml"},
            {"src": "/assets/logo-512.png", "sizes": "512x512", "type": "image/png"},
            {"src": "/apple-touch-icon.png", "sizes": "180x180", "type": "image/png"},
        ],
    }, indent=2) + "\n"


def vcard(p):
    """vCard 3.0 (best iOS/Android support), CRLF line endings, folded at 75 octets."""
    def esc(v):
        return str(v).replace("\\", "\\\\").replace(",", "\\,").replace(";", "\\;")

    t = EN["people"][p["id"]]
    lines = [
        "BEGIN:VCARD",
        "VERSION:3.0",
        f"N:{esc(p['family'])};{esc(p['given'])};;;",
        f"FN:{esc(p['name'])}",
        f"ORG:{esc(SITE['name'])}",
        f"TITLE:{esc(t['role'])}",
        f"TEL;TYPE=CELL,VOICE:{p['phone']}",
        f"EMAIL;TYPE=INTERNET,WORK:{p['email']}",
        f"ADR;TYPE=WORK:;;{esc(SITE['street'])};{esc(SITE['city']['de'])};;{SITE['postal_code']};{esc(SITE['country']['de'])}",
        f"URL:{D}/",
        f"X-SOCIALPROFILE;TYPE=linkedin:{p['linkedin']}",
    ]
    photo = STATIC / "assets" / f"{p['image']}-vcard.jpg"
    if photo.exists():
        lines.append("PHOTO;ENCODING=b;TYPE=JPEG:" + base64.b64encode(photo.read_bytes()).decode())
    lines += [f"REV:{CHANGED}", "END:VCARD"]

    def fold(line):
        parts, chunk = [], ""
        for ch in line:
            if len((chunk + ch).encode("utf-8")) > (74 if parts else 75):
                parts.append(chunk)
                chunk = ""
            chunk += ch
        return "\r\n ".join(parts + [chunk])

    return "\r\n".join(fold(x) for x in lines) + "\r\n"


# ---------------------------------------------------------------- build

def write(path, content):
    target = OUT / (path.lstrip("/") + ("index.html" if path.endswith("/") else ""))
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(content if isinstance(content, bytes) else content.encode("utf-8"))


def htaccess(text):
    """The Content-Security-Policy is as strict as the configuration allows."""
    if not TAG_ID:
        # No third-party code at all: also forbid turning strings into script (Trusted Types).
        return text.replace("; upgrade-insecure-requests", "; trusted-types 'none'; require-trusted-types-for 'script'; upgrade-insecure-requests")
    for old, new in [
        ("img-src 'self';", "img-src 'self' https://*.google-analytics.com https://*.googletagmanager.com;"),
        ("script-src 'self';", "script-src 'self' https://www.googletagmanager.com;"),
        ("connect-src 'self';", "connect-src 'self' https://*.google-analytics.com https://*.analytics.google.com https://*.googletagmanager.com;"),
    ]:
        if old not in text:
            raise SystemExit(f"src/static/.htaccess: CSP directive {old!r} not found")
        text = text.replace(old, new)
    return text


class PageDates:
    """When did each page last change? lastmod.json remembers a fingerprint of its texts, title,
    description and structured data. Only a change there gives a page a new date, so the dates in
    the sitemap stay true and search engines can rely on them."""

    FILE = ROOT / "lastmod.json"

    def __init__(self):
        self.old = json.loads(self.FILE.read_text(encoding="utf-8")) if self.FILE.exists() else {}
        self.new = {}
        self.now = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    def of(self, path, html, markdown):
        facts = re.findall(r'<title>.*?</title>|<meta name="description"[^>]*>|<script type="application/ld\+json">.*?</script>', html, re.S)
        text = re.sub(r"\.[0-9a-f]{10}(?=\.\w+)", "", "\n".join([markdown, *facts]))
        fingerprint = hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]
        known = self.old.get(path, {})
        self.new[path] = known if known.get("fingerprint") == fingerprint else {"changed": self.now, "fingerprint": fingerprint}
        return self.new[path]["changed"]

    def save(self):
        if "GOOGLE_TAG_ID" not in os.environ:  # local tests leave no trace
            self.FILE.write_text(json.dumps(self.new, indent=1) + "\n", encoding="utf-8")


def main():
    if OUT.exists():
        shutil.rmtree(OUT)
    for name, data in FILES.items():
        write("/" + name, htaccess(data.decode("utf-8")) if name == ".htaccess" else data)

    pages, full_text, dates = [], [], PageDates()
    for L in LANGS:
        o = other(L)
        paths, alts = L["paths"], o["paths"]
        for (path, html), markdown, alt, priority in [
            (page_home(L), md_home(L), alts["home"], "1.0"),
            (page_services(L), md_services(L), alts["services"], "0.8"),
            *[(page_service(L, sid), md_service(L, sid), service_path(o, sid), "0.9") for sid in SERVICE_IDS],
            (page_team(L), md_team(L), alts["team"], "0.7"),
            *[(page_person(L, p), md_person(L, p), person_path(o, p["id"]), "0.7") for p in SITE["people"]],
            (page_imprint(L), md_imprint(L), alts["imprint"], "0.2"),
            (page_privacy(L), md_privacy(L), alts["privacy"], "0.2"),
        ]:
            changed = dates.of(path, html, markdown)
            markdown = markdown.replace(PAGE_DATE, changed[:10])
            write(path, html.replace(PAGE_DATE, changed))
            write(f"{path}index.md", markdown)
            pages.append((path, alt, priority, changed))
            full_text.append(markdown)
    dates.save()
    write(*page_404())
    for p in SITE["people"]:
        write(f"/vcard/{p['id']}.vcf", vcard(p))

    if SITE["indexnow_key"]:
        write(f"/{SITE['indexnow_key']}.txt", SITE["indexnow_key"])
    write("/.well-known/security.txt", security_txt())
    write("/sitemap.xml", sitemap(pages))
    write("/robots.txt", ROBOTS)
    write("/llms.txt", llms_txt())
    write("/llms-full.txt", "\n---\n\n".join(full_text))
    write("/site.webmanifest", manifest())

    print(f"Built {len(pages) + 1} pages into {OUT.relative_to(ROOT)}/")


if __name__ == "__main__":
    main()
