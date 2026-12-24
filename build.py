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
D = SITE["domain"]
ORG_ID = f"{D}/#organization"

# Values from src/content.py; an environment variable of the same name in capitals overrides (used for local tests).
TRACKING = {key: os.environ.get(key.upper(), value) for key, value in SITE["tracking"].items()}
TAG_ID = TRACKING["google_tag_id"].strip()
if TAG_ID and not re.fullmatch(r"(G|GT|AW)-[A-Z0-9-]+", TAG_ID):
    raise SystemExit(f"google_tag_id {TAG_ID!r}: expected a Google tag ID such as G-AB12CD34EF (GTM containers are not supported)")

# The line drawing that belongs to each service (see src/static/lines.js).
FORMATION = {"complex-services": "converge", "strategic-advisory": "branch", "venture-building": "build"}


# ---------------------------------------------------------------- text helpers

def e(s):
    return escape(str(s), quote=True)


def dotted(s):
    """A separator dot stays at the end of its line and never starts the next one."""
    return e(s).replace(" · ", "&nbsp;· ")


def rich(s):
    """Escape a headline and turn *marked* phrases into the wide setting."""
    return re.sub(r"\*(.+?)\*", r"<em>\1</em>", e(s))


def plain(s):
    return s.replace("*", "")


def lockup(name):
    """Names follow the brand: first word narrow, the rest wide."""
    first, _, rest = name.partition(" ")
    return f"{e(first)} <em>{e(rest)}</em>" if rest else e(first)


def other(L):
    return [x for x in LANGS if x is not L][0]


def person_path(L, pid):
    return L["paths"]["person"].format(id=pid)


def service_path(L, sid):
    return L["paths"]["service"].format(id=sid)


def plain_address(L):
    return f"{SITE['street']}, {SITE['postal_code']} {SITE['city'][L['lang']]}, {SITE['country'][L['lang']]}"


# ---------------------------------------------------------------- assets

# These keep their names because other places refer to them (browsers, search engines, Apache).
FIXED_NAMES = {".htaccess", "speculation-rules.json", "favicon.ico", "favicon.svg", "apple-touch-icon.png", "assets/logo-512.png"}
SOURCES = {"styles.css", "lines.js", "main.js"}  # published as one stylesheet and one script


def hashed(name, data):
    stem, _, suffix = name.rpartition(".")
    return f"{stem}.{hashlib.sha256(data).hexdigest()[:10]}.{suffix}"


def collect_assets():
    """Map each public path to its bytes. Everything except FIXED_NAMES carries a content hash
    in its file name: browsers may cache it for a year, and a half-finished upload can never
    pair a new page with an old stylesheet."""
    files, urls = {}, {}
    for source in sorted(STATIC.rglob("*")):
        name = source.relative_to(STATIC).as_posix()
        if source.is_dir() or name in SOURCES:
            continue
        data = source.read_bytes()
        target = name if name in FIXED_NAMES or name.endswith(".txt") else hashed(name, data)
        files[target] = data
        urls[name.removeprefix("assets/")] = f"/{target}"

    css = (STATIC / "styles.css").read_text(encoding="utf-8")
    css = re.sub(r'url\("/assets/([^"]+)"\)', lambda m: f'url("{urls[m.group(1)]}")', css)
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    css = re.sub(r"\s+", " ", css)
    css = re.sub(r"\s*([{};,])\s*", r"\1", css).replace(";}", "}").strip()

    # One block scope for both files; indentation and full-line comments are dropped.
    js = "\n".join((STATIC / name).read_text(encoding="utf-8") for name in ("lines.js", "main.js"))
    js = re.sub(r"^\s*/\*.*?\*/\s*$", "", js, flags=re.S | re.M)
    js = "{\n" + "\n".join(line.strip() for line in js.splitlines() if line.strip()) + "\n}\n"

    for name, text in (("site.css", css), ("site.js", js)):
        data = text.encode("utf-8")
        target = "assets/" + hashed(name, data)
        files[target] = data
        urls[name] = f"/{target}"
    return files, urls


FILES, ASSET = collect_assets()


def asset(name):
    return ASSET[name]


def og_image(key, L):
    """Preview image for shared links; pages without their own use the home image."""
    return ASSET.get(f"og-{key}-{L['lang']}.jpg") or ASSET[f"og-home-{L['lang']}.jpg"]


# ---------------------------------------------------------------- drawings

def svg(body, cls="i", box="0 0 24 24", extra=""):
    return f'<svg class="{cls}" viewBox="{box}" fill="none" stroke="currentColor" aria-hidden="true"{extra}>{body}</svg>'


ICON = {
    "arrow": svg('<path d="M4 12h16m-6-6 6 6-6 6"/>'),
    "mail": svg('<path d="M3 5.5h18v13H3z"/><path d="m3 7 9 6 9-6"/>'),
    "phone": svg('<path d="M5 4h4l2 5-2.5 1.5a11 11 0 0 0 5 5L15 13l5 2v4a2 2 0 0 1-2 2A16 16 0 0 1 3 6a2 2 0 0 1 2-2"/>'),
    "save": svg('<circle cx="10" cy="8" r="3.5"/><path d="M3.5 19a6.5 6.5 0 0 1 11.6-4M18 14v6m-3-3h6"/>'),
    "linkedin": '<svg class="i" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M20.45 20.45h-3.55v-5.57c0-1.33-.03-3.04-1.85-3.04-1.86 0-2.14 1.45-2.14 2.94v5.67H9.35V9h3.41v1.56h.05c.48-.9 1.64-1.85 3.37-1.85 3.6 0 4.27 2.37 4.27 5.46v6.28ZM5.34 7.43a2.06 2.06 0 1 1 0-4.12 2.06 2.06 0 0 1 0 4.12ZM7.12 20.45H3.56V9h3.56v11.45Z"/></svg>',
}

# The mark: one thread, one loop, then straight on.
MARK = svg('<path d="M2 23H14C29 23 31 4 20.5 4S12 23 27 23H39"/>', "mark", "0 0 41 27")


def sector_glyph(index):
    """Small line drawings in the language of the big ones: many lines, one of them red."""
    lines, thread = [], ""
    if index == 0:  # defense: range rings around a protected point
        lines = [f'<circle cx="60" cy="48" r="{r}"/>' for r in range(12, 350, 14)]
        thread = "M60 48H400"
    elif index == 1:  # energy: waves of growing amplitude
        for i in range(9):
            swing = (5 - abs(i - 4)) * 8
            d = f"M0 {8 + i * 10}q20-{swing} 40 0" + "t40 0" * 9
            if i == 4:
                thread = d
            else:
                lines.append(f'<path d="{d}"/>')
    elif index == 2:  # innovation: rays from one spark
        ends = [(22, 0), (52, 0), (86, 0), (126, 0), (176, 0), (244, 0), (342, 0), (400, 41), (400, 57), (400, 70), (400, 81), (400, 90)]
        lines = [f'<path d="M1 95L{x} {y}"/>' for x, y in ends]
        thread = "M1 95L400 21"
    elif index == 3:  # blockchain: links of a chain
        for i in range(5):
            x = 40 + i * 80
            lines += [f'<rect x="{x - w / 2:g}" y="{48 - h / 2:g}" width="{w}" height="{h}" rx="{h / 2:g}"/>' for w, h in ((106, 78), (92, 64), (78, 50))]
        thread = "M0 48H400"
    else:  # digitalisation: analogue waves become steps
        for i in range(9):
            y = 13 + i * 9
            d = f"M0 {y}q12.5-18 25 0" + "t25 0" * 7 + "".join("v-8h20v8h20" for _ in range(5))
            if i == 4:
                thread = d
            else:
                lines.append(f'<path d="{d}"/>')
    return svg("".join(lines) + f'<path class="thread" d="{thread}" pathLength="1"/>', "glyph", "0 0 400 96", ' preserveAspectRatio="xMinYMid slice"')


def field(kind, cls=""):
    """Canvas for a line drawing; purely decorative, drawn by lines.js."""
    return f'<canvas class="field {cls}" data-field="{kind}" aria-hidden="true"></canvas>'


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
        "@type": ["Organization", "ProfessionalService"],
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
        "image": image_ld(asset(f"{p['image']}-portrait.webp"), 800, 1000),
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
        "dateModified": CHANGED,
        "primaryImageOfPage": image_ld(image, 1200, 630),
        **extra,
    }


def website_ld():
    return {
        "@type": "WebSite",
        "@id": f"{D}/#website",
        "url": f"{D}/",
        "name": SITE["name"],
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


def head(L, *, path, alt_path, title, description, graph, image=None, indexed=True, og_type="website"):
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
<meta name="theme-color" content="#0a1236" media="(prefers-color-scheme: light)"><meta name="theme-color" content="#0d1640" media="(prefers-color-scheme: dark)">
<meta name="geo.region" content="AT-9"><meta name="geo.placename" content="{e(SITE['city'][L['lang']])}"><meta name="geo.position" content="{SITE['geo']['lat']};{SITE['geo']['lng']}">
{canonical}{alternates}{markdown}
<meta property="og:type" content="{og_type}"><meta property="og:site_name" content="{e(SITE['name'])}"><meta property="og:locale" content="{L['locale']}"><meta property="og:locale:alternate" content="{other(L)['locale']}">
<meta property="og:url" content="{url}"><meta property="og:title" content="{e(title)}"><meta property="og:description" content="{e(description)}">
<meta property="og:image" content="{D}{image}"><meta property="og:image:width" content="1200"><meta property="og:image:height" content="630"><meta property="og:image:alt" content="{e(title)}">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="/favicon.ico" sizes="32x32"><link rel="icon" href="/favicon.svg" type="image/svg+xml"><link rel="apple-touch-icon" href="/apple-touch-icon.png"><link rel="manifest" href="/site.webmanifest">
<link rel="preload" href="{asset('gl-sans.woff2')}" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="{asset('site.css')}">
{jsonld(graph)}
</head>
"""


def header(L, *, path, alt_path, kind):
    """kind: "home" (section links), "sub" (pages with their own contact section) or "plain"."""
    ui, paths, o = L["ui"], L["paths"], other(L)
    base = "" if kind == "home" else paths["home"]
    links = [
        ("#services" if kind == "home" else paths["services"], ui["services"]),
        ("#about" if kind == "home" else paths["team"], ui["team"]),
        (f"{base}#sectors", ui["sectors"]),
        (f"{base}#approach", ui["approach"]),
    ]
    def link(href, label):
        current = ' aria-current="page"' if href == path else ""
        active = " active" if href.startswith("/") and "#" not in href and path.startswith(href) else ""
        return f'<a class="nav-link{active}" href="{href}"{current}>{e(label)}</a>'

    nav = "".join(link(*item) for item in links)
    contact = "#contact" if kind != "plain" else f"{paths['home']}#contact"
    switch = "".join(
        f'<span aria-current="true"><span class="sr-only">{e(ui["lang_name"])}</span><span aria-hidden="true">{L["lang"].upper()}</span></span>' if x is L else
        f'<a class="lang-link" href="{alt_path or o["paths"]["home"]}" lang="{x["lang"]}" hreflang="{x["lang"]}"><span class="sr-only">{e(x["ui"]["lang_name"])}</span><span aria-hidden="true">{x["lang"].upper()}</span></a>'
        for x in LANGS
    )
    return f"""<body class="page-{kind}">
<a class="skip-link" href="#main">{e(ui['skip'])}</a>
<header class="site-header" id="header"><div class="wrap header-inner">
<a class="brand" href="{paths['home']}">{MARK}<span class="lockup">{lockup(SITE['name'])}</span></a>
<nav class="nav" id="main-nav" aria-label="{e(ui['nav_label'])}">{nav}<a class="nav-link nav-cta" href="{contact}">{e(ui['contact'])}</a></nav>
<div class="header-tools"><div class="lang-switch">{switch}</div>
<button class="menu-toggle" type="button" aria-controls="main-nav" aria-expanded="false" aria-label="{e(ui['menu_open'])}" data-open-label="{e(ui['menu_open'])}" data-close-label="{e(ui['menu_close'])}"><span></span></button></div>
</div></header>
"""


def footer(L):
    ui, paths = L["ui"], L["paths"]
    services = "".join(f'<li><a href="{service_path(L, sid)}">{e(L["services"][sid]["name"])}</a></li>' for sid in SERVICE_IDS)
    people = "".join(f'<li><a href="{person_path(L, p["id"])}">{e(p["name"])}</a></li>' for p in SITE["people"])
    settings = consent = ""
    if TAG_ID:
        # Google Analytics loads only after "accept"; both buttons carry equal weight.
        settings = f'<button type="button" class="link-button" data-consent-open>{e(ui["consent_settings"])}</button>'
        consent = f"""
<div class="consent" id="consent" role="dialog" aria-label="{e(ui['consent_label'])}" hidden>
<p>{e(ui['consent_text'])} <a href="{paths['privacy']}">{e(ui['consent_more'])}</a></p>
<div class="consent-actions"><button type="button" data-consent="denied">{e(ui['consent_decline'])}</button><button type="button" data-consent="granted">{e(ui['consent_accept'])}</button></div>
</div>"""
    # The script comes last and is not deferred: Safari runs deferred scripts before the stylesheet has arrived.
    return f"""<footer class="site-footer ink"><div class="wrap">
<div class="footer-grid">
<p class="footer-brand lockup">{lockup(SITE['name'])}</p>
<div><p class="footer-title"><a href="{paths['services']}">{e(ui['services'])}</a></p><ul>{services}</ul></div>
<div><p class="footer-title"><a href="{paths['team']}">{e(ui['team'])}</a></p><ul>{people}</ul></div>
<address><p class="footer-title">{e(ui['location'])}</p>{e(SITE['street'])}<br>{SITE['postal_code']} {e(SITE['city'][L['lang']])}, {e(SITE['country'][L['lang']])}<br><a href="{e(SITE['maps'])}" target="_blank" rel="noopener noreferrer">{e(ui['route'])}</a></address>
</div>
<div class="footer-bottom"><span>© {CHANGED[:4]} {e(SITE['name'])}. {e(ui['rights'])}</span>
<nav aria-label="{e(ui['legal_nav'])}"><a href="{paths['home']}#faq">{e(ui['faq'])}</a><a href="{paths['imprint']}">{e(ui['imprint'])}</a><a href="{paths['privacy']}">{e(ui['privacy'])}</a>{settings}</nav></div>
</div></footer>{consent}
<script src="{asset('site.js')}"></script>
</body>
</html>
"""


# ---------------------------------------------------------------- components

def disclosures(items, group):
    rows = "".join(
        f'<details name="{group}"{" open" if i == 0 else ""}><summary><span>{e(f["q"])}</span><i aria-hidden="true"></i></summary><p>{e(f["a"])}</p></details>'
        for i, f in enumerate(items)
    )
    return f'<div class="faq">{rows}</div>'


def facts(rows, cls="facts"):
    """rows: (label, html)"""
    return f'<dl class="{cls}">' + "".join(f"<div><dt>{e(k)}</dt><dd>{v}</dd></div>" for k, v in rows) + "</dl>"


def key_facts(L):
    """The short answers search and answer engines look for, in plain sight."""
    ui = L["ui"]
    return [
        (ui["fact_services"], ", ".join(L["services"][sid]["name"] for sid in SERVICE_IDS)),
        (ui["fact_for"], ui["fact_for_value"]),
        (ui["fact_sectors"], ", ".join(x["title"] for x in L["sectors"])),
        (ui["fact_partners"], ", ".join(p["name"] for p in SITE["people"])),
        (ui["location"], plain_address(L)),
        (ui["fact_languages"], ui["languages_value"]),
    ]


def button(href, label, cls=""):
    return f'<a class="button {cls}" href="{href}"><span>{e(label)}</span>{ICON["arrow"]}</a>'


def portrait(L, p, sizes, eager=False):
    small, large = asset(f"{p['image']}-portrait-480.webp"), asset(f"{p['image']}-portrait.webp")
    load = ' fetchpriority="high"' if eager else ' loading="lazy"'
    return (f'<img class="portrait" src="{large}" srcset="{small} 480w, {large} 800w" sizes="{sizes}" width="800" height="1000" '
            f'alt="{e(L["people"][p["id"]]["alt"])}"{load} decoding="async">')


def avatar(p, lazy=True):
    return f'<img src="{asset(p["image"] + "-avatar.webp")}" width="160" height="160" alt=""{" loading=" + chr(34) + "lazy" + chr(34) if lazy else ""} decoding="async">'


def person_cards(L, level="h3"):
    ui, cards = L["ui"], []
    for p in SITE["people"]:
        t, href = L["people"][p["id"]], person_path(L, p["id"])
        cards.append(f"""<article class="person" id="{p['id']}">
<a class="person-photo" href="{href}" tabindex="-1" aria-hidden="true">{portrait(L, p, "(max-width: 48rem) 100vw, 30vw")}</a>
<{level} class="lockup"><a href="{href}">{lockup(p['name'])}</a></{level}>
<p class="role">{dotted(t['role'])}</p>
<p>{e(t['bio'])}</p>
<p class="person-links"><a href="{href}">{e(ui['profile'])}<span class="sr-only">: {e(p['name'])}</span></a><a href="#contact-{p['id']}">{e(ui['contact'])}<span class="sr-only">: {e(p['name'])}</span></a><a href="{p['linkedin']}" target="_blank" rel="noopener noreferrer">LinkedIn<span class="sr-only">: {e(p['name'])}</span></a></p>
</article>""")
    return "".join(cards)


def contact_section(L, title=None, lead=None):
    ui, people = L["ui"], []
    for p in SITE["people"]:
        people.append(f"""<article class="contact-person" id="contact-{p['id']}">
<div class="contact-name">{avatar(p)}<div><h3 class="lockup">{lockup(p['name'])}</h3><p>{'<br>'.join(e(x) for x in L['people'][p['id']]['role'].split(' · '))}</p></div></div>
<ul>
<li><a href="tel:{p['phone']}">{ICON['phone']}<span>{p['phone_display']}</span></a></li>
<li><a href="mailto:{p['email']}">{ICON['mail']}<span>{p['email']}</span></a></li>
<li><a href="/vcard/{p['id']}.vcf" download="{p['id']}.vcf">{ICON['save']}<span>{e(ui['save_contact'])}</span></a></li>
<li><a href="{p['linkedin']}" target="_blank" rel="noopener noreferrer">{ICON['linkedin']}<span>LinkedIn<span class="sr-only">: {e(p['name'])}</span></span></a></li>
</ul></article>""")
    return f"""<section class="contact" id="contact" aria-labelledby="contact-title"><div class="wrap">
<h2 class="display" id="contact-title">{rich(title or ui['cta_title'])}</h2>
<div class="grid"><div class="contact-intro"><p class="lead">{e(lead or ui['cta_text'])}</p>
<address>{e(SITE['street'])}<br>{SITE['postal_code']} {e(SITE['city'][L['lang']])}, {e(SITE['country'][L['lang']])}<br><a href="{e(SITE['maps'])}" target="_blank" rel="noopener noreferrer">{e(ui['route'])}</a></address></div>
{''.join(people)}</div>
</div></section>
"""


def quick_contact(L):
    """Mobile bar: business-card visitors usually know which partner they met."""
    links = "".join(f'<a href="#contact-{p["id"]}">{avatar(p)}<span>{e(p["name"])}</span></a>' for p in SITE["people"])
    return f'<nav class="quick-contact" aria-label="{e(L["ui"]["quick_contact"])}">{links}</nav>\n'


def breadcrumbs_html(L, crumbs):
    items = "".join(
        f'<li><a href="{path}">{e(name)}</a></li>' if i < len(crumbs) - 1 else f'<li aria-current="page">{e(name)}</li>'
        for i, (name, path) in enumerate(crumbs)
    )
    return f'<nav class="breadcrumbs" aria-label="{e(L["ui"]["breadcrumb"])}"><ol>{items}</ol></nav>'


def big_links(items):
    """items: (href, name, note)"""
    return '<ul class="big-links">' + "".join(
        f'<li><a href="{href}"><span class="lockup">{lockup(name)}</span><span class="note">{dotted(note)}</span>{ICON["arrow"]}</a></li>'
        for href, name, note in items
    ) + "</ul>"


def page(L, *, path, alt, kind, body, title, description, graph, **options):
    """Assemble one HTML page."""
    html = head(L, path=path, alt_path=alt, title=title, description=description, graph=graph, **options)
    return path, html + header(L, path=path, alt_path=alt, kind=kind) + body + footer(L)


# ---------------------------------------------------------------- pages

def page_home(L):
    H, ui, paths = L["home"], L["ui"], L["paths"]
    path, alt = paths["home"], other(L)["paths"]["home"]
    url = f"{D}{path}"
    graph = [
        org_ld(L),
        website_ld(),
        webpage_ld(L, url, H["title"], H["description"], og_image("home", L), mainEntity={"@id": f"{url}#services"},
                   speakable={"@type": "SpeakableSpecification", "cssSelector": [".hero-intro", ".key-facts"]}),
        service_list_ld(L, url),
        *[person_ld(L, p) for p in SITE["people"]],
        faq_ld(url, H["faq"]),
    ]
    audiences = "".join(f'<li><h3>{e(a["title"])}</h3><p>{e(a["text"])}</p></li>' for a in H["audiences"])
    tabs, services = [], []
    for sid in SERVICE_IDS:
        s = L["services"][sid]
        points = "".join(f"<li>{e(m['title'])}</li>" for m in s["modules"])
        tabs.append(f'<li><a class="lockup" href="#{sid}">{lockup(s["name"])}</a></li>')
        services.append(f"""<article class="service" id="{sid}" aria-labelledby="{sid}-title">
{field(FORMATION[sid], 'service-field')}
<h3 class="lockup" id="{sid}-title">{lockup(s['name'])}</h3>
<p class="tagline">{e(s['tagline'])}</p>
<div class="service-columns"><p>{e(s['summary'])}</p><div><ul class="points">{points}</ul>{button(service_path(L, sid), f"{ui['more']} {s['name']}")}</div></div>
</article>""")
    sectors = "".join(
        f'<li class="sector"><h3>{e(s["title"])}</h3><p>{e(s["text"])}</p><div>{sector_glyph(i)}<p class="note">{dotted(s["tags"])}</p></div></li>'
        for i, s in enumerate(L["sectors"])
    )
    steps = "".join(f'<li><h3>{e(s["title"])}</h3><p>{e(s["text"])}</p></li>' for s in H["approach_steps"])
    principles = "".join(f'<li><h3>{e(p["title"])}</h3><p>{e(p["text"])}</p></li>' for p in H["principles"])
    names = " &amp; ".join(e(p["name"]) for p in SITE["people"])
    summary = [(k, ", ".join(e(x).replace(" ", "&nbsp;") for x in v.split(", ")) if k == ui["fact_services"] else e(v)) for k, v in key_facts(L)]

    body = f"""<main id="main">
<section class="hero ink" id="top" aria-labelledby="hero-title">
{field('hero', 'hero-field')}
<div class="wrap hero-content">
<h1 id="hero-title"><span class="hero-kicker">{dotted(H['h1_kicker'])}</span> <span class="hero-a">{e(H['h1_a'])}</span> <span class="hero-b">{e(H['h1_b'])}</span></h1>
<div class="grid hero-row"><p class="hero-intro">{e(H['intro'])}</p>
<div class="hero-actions">{button('#contact', H['cta_primary'], 'button-thread')}<a class="text-link" href="#services">{e(H['cta_secondary'])}</a></div>
<a class="hero-people" href="#contact"><span class="avatars">{''.join(avatar(p, lazy=False) for p in SITE['people'])}</span><span><strong>{names}</strong> <span>{e(ui['your_contacts'])}</span></span></a></div>
</div>
</section>

<section class="statement" aria-labelledby="statement-title"><div class="wrap ruled grid">
<h2 class="display" id="statement-title">{e(H['statement_a'])} <span class="threaded">{e(H['statement_b'])}</span></h2>
<p class="lead">{e(H['statement_text'])}</p>
</div></section>

<section class="audiences" id="audience" aria-labelledby="audience-title"><div class="wrap ruled">
<div class="grid section-head"><h2 id="audience-title">{rich(H['audience_title'])}</h2><p class="lead">{e(H['audience_lead'])}</p></div>
<ul class="grid triple">{audiences}</ul>
</div></section>

<section class="services ink" id="services" aria-labelledby="services-title"><div class="services-pin">
{field('converge branch build', 'services-field')}
<div class="wrap grid services-layout">
<div class="services-head"><h2 id="services-title">{rich(H['services_title'])}</h2><p class="lead">{e(H['services_lead'])}</p>
<ol class="services-tabs">{''.join(tabs)}</ol><a class="text-link" href="{paths['services']}">{e(ui['all_services'])}</a></div>
<div class="services-stage">{''.join(services)}</div>
</div></div></section>

<section class="people" id="about" aria-labelledby="about-title"><div class="wrap ruled grid">
<div class="column-head"><h2 id="about-title">{rich(H['about_title'])}</h2><p class="lead">{e(H['about_lead'])}</p></div>
{person_cards(L)}
</div></section>

<section class="sectors" id="sectors" aria-labelledby="sectors-title"><div class="wrap ruled">
<div class="grid section-head"><h2 id="sectors-title">{rich(H['sectors_title'])}</h2><p class="lead">{e(H['sectors_lead'])}</p></div>
<ul>{sectors}</ul>
</div></section>

<section class="approach" id="approach" aria-labelledby="approach-title">
<div class="wrap"><h2 id="approach-title">{rich(H['approach_title'])}</h2></div>
{field('approach', 'approach-field')}
<div class="wrap ruled"><ol class="grid triple steps">{steps}</ol>
<ul class="grid triple principles">{principles}</ul></div>
</section>

<section class="questions" id="faq" aria-labelledby="faq-title"><div class="wrap ruled grid">
<div class="column-head"><h2 id="faq-title">{rich(H['faq_title'])}</h2>{facts(summary, 'facts key-facts')}</div>
{disclosures(H['faq'], 'faq')}
</div></section>
{contact_section(L, H['contact_title'], H['contact_lead'])}</main>
{quick_contact(L)}"""
    return page(L, path=path, alt=alt, kind="home", body=body, title=H["title"], description=H["description"], graph=graph)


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
    columns = []
    for sid in SERVICE_IDS:
        s = L["services"][sid]
        when = "".join(f"<li>{e(x)}</li>" for x in s["starting_points"])
        what = "".join(f"<li>{e(m['title'])}</li>" for m in s["modules"])
        result = "".join(f"<li>{e(o['title'])}</li>" for o in s["outcomes"])
        columns.append(f"""<article class="compare-column" id="{sid}">
<div class="compare-top">{field(FORMATION[sid])}<h3 class="lockup"><a href="{service_path(L, sid)}">{lockup(s['name'])}</a></h3><p>{e(s['tagline'])}</p></div>
<div><h4>{e(I['row_when'])}</h4><ul>{when}</ul></div>
<div><h4>{e(I['row_what'])}</h4><ul>{what}</ul></div>
<div><h4>{e(I['row_result'])}</h4><ul>{result}</ul></div>
<div>{button(service_path(L, sid), f"{ui['more']} {s['name']}")}</div>
</article>""")
    body = f"""<main id="main">
<section class="page-hero ink" aria-labelledby="page-title">
<div class="wrap">{breadcrumbs_html(L, crumbs)}</div>
{field('converge', 'page-field')}
<div class="wrap"><h1 class="display" id="page-title">{rich(I['h1'])}</h1>
<p class="tagline">{e(H['services_lead'])}</p></div>
</section>
<section class="compare" aria-labelledby="compare-title"><div class="wrap ruled">
<div class="grid section-head"><h2 id="compare-title">{rich(I['compare_title'])}</h2><p class="lead">{e(I['compare_lead'])}</p></div>
<div class="grid compare-grid">{''.join(columns)}</div>
</div></section>
{contact_section(L)}</main>
{quick_contact(L)}"""
    return page(L, path=path, alt=alt, kind="sub", body=body, title=I["title"], description=I["description"], graph=graph)


def page_service(L, sid):
    ui, paths, s = L["ui"], L["paths"], L["services"][sid]
    path, alt = service_path(L, sid), service_path(other(L), sid)
    url = f"{D}{path}"
    crumbs = [(ui["home"], paths["home"]), (ui["services"], paths["services"]), (s["name"], path)]
    image = og_image(sid, L)
    graph = [
        org_ld(L),
        website_ld(),
        webpage_ld(L, url, s["title"], s["description"], image, mainEntity={"@id": f"{url}#service"}, breadcrumb={"@id": f"{url}#breadcrumb"}),
        service_ld(L, sid),
        breadcrumb_ld(url, crumbs),
        faq_ld(url, s["faq"]),
    ]
    starting = "".join(f"<li>{e(x)}</li>" for x in s["starting_points"])
    modules = "".join(f'<li><h3>{e(m["title"])}</h3><p>{e(m["text"])}</p></li>' for m in s["modules"])
    outcomes = "".join(f"<div><dt>{e(o['title'])}</dt><dd>{e(o['text'])}</dd></div>" for o in s["outcomes"])
    others = [(service_path(L, x), L["services"][x]["name"], L["services"][x]["tagline"]) for x in SERVICE_IDS if x != sid]
    body = f"""<main id="main">
<section class="page-hero ink" aria-labelledby="page-title">
<div class="wrap">{breadcrumbs_html(L, crumbs)}</div>
{field(FORMATION[sid], 'page-field')}
<div class="wrap"><h1 class="display lockup" id="page-title">{lockup(s['name'])}</h1>
<p class="tagline">{e(s['tagline'])}</p>
<div class="grid"><p class="summary">{e(s['summary'])}</p><div class="hero-actions">{button('#contact', ui['get_in_touch'], 'button-thread')}<a class="text-link" href="{paths['services']}">{e(ui['all_services'])}</a></div></div>
</div></section>

<section aria-labelledby="starting-title"><div class="wrap ruled grid">
<div class="column-head"><h2 id="starting-title">{rich(ui['starting_points_title'])}</h2></div>
<ul class="situations">{starting}</ul>
</div></section>

<section class="alt" aria-labelledby="modules-title"><div class="wrap ruled grid">
<div class="column-head"><h2 id="modules-title">{rich(ui['modules_title'])}</h2></div>
<ul class="modules">{modules}</ul>
</div></section>

<section aria-labelledby="outcomes-title"><div class="wrap ruled grid">
<div class="column-head"><h2 id="outcomes-title">{rich(ui['outcomes_title'])}</h2></div>
<dl class="outcomes">{outcomes}</dl>
</div></section>

<section class="alt questions" id="faq" aria-labelledby="faq-title"><div class="wrap ruled grid">
<div class="column-head"><h2 id="faq-title">{rich(f"{ui['service_faq']} *{s['name']}*")}</h2></div>
{disclosures(s['faq'], 'faq')}
</div></section>

<section aria-labelledby="others-title"><div class="wrap ruled grid">
<div class="column-head"><h2 id="others-title">{rich(ui['other_services'])}</h2></div>
{big_links(others)}
</div></section>
{contact_section(L)}</main>
{quick_contact(L)}"""
    return page(L, path=path, alt=alt, kind="sub", body=body, title=s["title"], description=s["description"], graph=graph, image=image)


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
    principles = "".join(f'<li><h3>{e(p["title"])}</h3><p>{e(p["text"])}</p></li>' for p in H["principles"])
    body = f"""<main id="main">
<section class="page-hero page-hero-slim ink" aria-labelledby="page-title">
<div class="wrap">{breadcrumbs_html(L, crumbs)}</div>
<div class="wrap"><h1 class="display" id="page-title">{rich(I['h1'])}</h1></div>
</section>
<section class="people" aria-labelledby="team-title"><div class="wrap ruled grid">
<div class="column-head"><h2 id="team-title">{rich(H['about_title'])}</h2><p class="lead">{e(H['about_lead'])}</p></div>
{person_cards(L)}
</div></section>
<section class="alt" aria-labelledby="principles-title"><div class="wrap ruled"><h2 id="principles-title">{rich(H['approach_title'])}</h2>
<ul class="grid triple principles">{principles}</ul>
</div></section>
{contact_section(L)}</main>
{quick_contact(L)}"""
    return page(L, path=path, alt=alt, kind="sub", body=body, title=I["title"], description=I["description"], graph=graph)


def page_person(L, p):
    ui, paths, t = L["ui"], L["paths"], L["people"][p["id"]]
    path, alt = person_path(L, p["id"]), person_path(other(L), p["id"])
    url = f"{D}{path}"
    crumbs = [(ui["home"], paths["home"]), (ui["team"], paths["team"]), (p["name"], path)]
    image = og_image(p["id"], L)
    graph = [
        org_ld(L),
        website_ld(),
        webpage_ld(L, url, t["title"], t["description"], image, kind="ProfilePage", mainEntity={"@id": f"{D}/#{p['id']}"}, breadcrumb={"@id": f"{url}#breadcrumb"}),
        person_ld(L, p),
        breadcrumb_ld(url, crumbs),
    ]
    rows = [
        (ui["fact_role"], dotted(t["role"])),
        (ui["fact_company"], f'<a href="{paths["home"]}">{e(SITE["name"])}</a>, {e(SITE["city"][L["lang"]])}'),
        (ui["fact_focus"], dotted(t["tags"])),
        (ui["fact_languages"], e(ui["languages_value"])),
        (ui["contact"], f'<a href="mailto:{p["email"]}">{p["email"]}</a><br><a href="tel:{p["phone"]}">{p["phone_display"]}</a>'),
        ("LinkedIn", f'<a href="{p["linkedin"]}" target="_blank" rel="noopener noreferrer me">{e(p["linkedin"].split("//www.")[1].rstrip("/"))}</a>'),
    ]
    o = next(x for x in SITE["people"] if x is not p)
    body = f"""<main id="main">
<section class="profile ink" aria-labelledby="page-title"><div class="wrap grid">
<div class="profile-text">{breadcrumbs_html(L, crumbs)}
<h1 class="display lockup" id="page-title">{lockup(p['name'])}</h1>
<p class="tagline">{dotted(t['role'])}</p>
<div class="hero-actions">{button(f"#contact-{p['id']}", ui['get_in_touch'], 'button-thread')}<a class="text-link" href="/vcard/{p['id']}.vcf" download="{p['id']}.vcf">{e(ui['save_contact'])}</a></div></div>
<div class="profile-photo">{portrait(L, p, "(max-width: 48rem) 100vw, 34vw", eager=True)}</div>
</div></section>
<section aria-labelledby="facts-title"><div class="wrap ruled grid">
<div class="column-head"><h2 class="sr-only" id="facts-title">{e(ui['profile'])}: {e(p['name'])}</h2>{facts(rows)}</div>
<p class="bio">{e(t['bio'])}</p>
</div></section>
<section class="alt" aria-labelledby="others-title"><div class="wrap ruled grid">
<div class="column-head"><h2 id="others-title">{rich(ui['other_partner'])}</h2></div>
{big_links([(person_path(L, o["id"]), o["name"], L["people"][o["id"]]["role"])])}
</div></section>
{contact_section(L)}</main>
{quick_contact(L)}"""
    return page(L, path=path, alt=alt, kind="sub", body=body, title=t["title"], description=t["description"], graph=graph, image=image, og_type="profile")


def legal_page(L, *, key, title, description, h1, inner):
    ui, paths = L["ui"], L["paths"]
    path, alt = paths[key], other(L)["paths"][key]
    url = f"{D}{path}"
    inner = re.sub(r"(§|Art\.|Abs\.|lit\.) (?=\w)", r"\1&nbsp;", inner)  # references stay on one line
    inner = re.sub(r'(?<![\w.:>"])([\w.]+@[\w.-]+\w)', r'<a href="mailto:\1">\1</a>', inner)
    crumbs = [(ui["home"], paths["home"]), (ui[key], path)]
    graph = [org_ld(L), website_ld(), webpage_ld(L, url, title, description, og_image("home", L), breadcrumb={"@id": f"{url}#breadcrumb"}), breadcrumb_ld(url, crumbs)]
    body = f"""<main id="main" class="legal"><div class="wrap ruled grid">
<div class="column-head">{breadcrumbs_html(L, crumbs)}<h1>{e(h1)}</h1></div>
<div class="legal-text">{inner}</div>
</div></main>
"""
    return page(L, path=path, alt=alt, kind="plain", body=body, title=title, description=description, graph=graph)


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
    inner = f"""<p class="lead">{e(I['intro'])}</p>
{facts(rows)}
<h2>{e(I['media_title'])}</h2><p>{e(I['media_text'].format(operator=op))}</p>
<h2>{e(I['liability_title'])}</h2><p>{e(I['liability_text'])}</p>
<h2>{e(I['copyright_title'])}</h2><p>{e(I['copyright_text'])}</p>"""
    return legal_page(L, key="imprint", title=I["title"], description=I["description"].format(operator=op), h1=I["h1"], inner=inner)


def privacy_sections(L):
    """(heading, paragraphs); the analytics sections appear only when a Google tag is configured."""
    active = (None, "tracking" if TAG_ID else "no_tracking")
    return [(s["h"], [p.format(operator=SITE["operator"]) for p in s["p"]]) for s in L["privacy"]["sections"] if s.get("when") in active]


def page_privacy(L):
    P = L["privacy"]
    inner = "".join(f"<h2>{e(h)}</h2>" + "".join(f"<p>{e(p)}</p>" for p in ps) for h, ps in privacy_sections(L))
    day = datetime.date.fromisoformat(P["updated_on"])
    shown = f"{day.day}.{day.month}.{day.year}" if L["lang"] == "de" else f"{day.day} {day:%B} {day.year}"
    inner += f'<p class="note">{e(P["updated"])}: <time datetime="{day}">{shown}</time></p>'
    return legal_page(L, key="privacy", title=P["title"], description=P["description"], h1=P["h1"], inner=inner)


def page_404():
    de, en = LANGS
    body = f"""<main id="main" class="notfound ink">{field('hero', 'hero-field')}<div class="wrap">
<h1 class="display">{rich(de['ui']['not_found_title'])}</h1>
<div class="grid"><div><p>{e(de['ui']['not_found_text'])}</p>{button('/', de['ui']['to_home'], 'button-thread')}</div>
<div lang="en"><p>{e(en['ui']['not_found_text'])}</p><a class="text-link" href="/en/">{e(en['ui']['to_home'])}</a></div></div>
</div></main>
"""
    return page(de, path="/404.html", alt=None, kind="plain", body=body, title=f"404 | {SITE['name']}", description=de["ui"]["not_found_text"], graph=[], indexed=False)


# ---------------------------------------------------------------- Markdown twins (index.md next to every index.html)

def md_doc(L, path, title, lines):
    return "\n".join([f"# {title}", "", f"URL: {D}{path}  ", f"{'Stand' if L['lang'] == 'de' else 'Updated'}: {CHANGED}", "", *lines, ""])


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
    lines = [f"> {H['h1_a']} {H['h1_b']}", "", H["intro"], "", f"{H['statement_a']} {H['statement_b']} {H['statement_text']}", ""]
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
    for path, alt, priority in pages:
        de_p, en_p = (alt, path) if path.startswith("/en/") else (path, alt)
        images = "".join(
            f"<image:image><image:loc>{D}{asset(p['image'] + '-portrait.webp')}</image:loc></image:image>"
            for p in SITE["people"] if path.endswith((f"/{p['id']}/", "/team/"))
        )
        rows.append(
            f"<url><loc>{D}{path}</loc><lastmod>{CHANGED}</lastmod><priority>{priority}</priority>"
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
        "background_color": "#0a1236",
        "theme_color": "#0a1236",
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
    photo = ROOT / "src" / "originals" / f"{p['image']}-vcard.jpg"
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


def main():
    if OUT.exists():
        shutil.rmtree(OUT)
    for name, data in FILES.items():
        write("/" + name, htaccess(data.decode("utf-8")) if name == ".htaccess" else data)

    pages, full_text = [], []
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
            write(path, html)
            write(f"{path}index.md", markdown)
            pages.append((path, alt, priority))
            full_text.append(markdown)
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
