#!/usr/bin/env python3
"""Regenerate raster icons and the preview images for shared links in src/static (needs Pillow and the Inter fonts).

    python3 tools/make_images.py

Names, headlines and taglines come from src/content.py: run it again after changing them.
"""
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.content import LANGS, SERVICE_IDS, SITE  # noqa: E402

STATIC = ROOT / "src" / "static"
NAVY = (9, 17, 29)
BRASS = (216, 180, 124)
FONT_DIRS = ["/usr/share/fonts/opentype/inter", "/usr/share/fonts/truetype/inter"]


def font(name, size):
    for d in FONT_DIRS:
        p = Path(d) / name
        if p.exists():
            return ImageFont.truetype(str(p), size)
    return ImageFont.truetype("DejaVuSans-Bold.ttf", size)


def icon(size):
    scale = 4
    s = size * scale
    img = Image.new("RGB", (s, s), NAVY)
    d = ImageDraw.Draw(img)
    pad, w = round(s * 0.14), max(2, round(s * 0.04))
    d.rounded_rectangle([pad, pad, s - pad, s - pad], radius=round(s * 0.14), outline=BRASS, width=w)
    f = font("InterDisplay-Bold.otf", round(s * 0.36))
    d.text((s / 2, s / 2 + s * 0.01), "GL", font=f, fill="white", anchor="mm")
    return img.resize((size, size), Image.LANCZOS)


GREY = (166, 179, 198)
W, H, MARGIN = 1200, 630, 80


def background():
    """The building from the hero, darkened towards the text."""
    hero = Image.open(STATIC / "assets" / "hero-1672.webp").convert("RGB")
    ratio = max(W / hero.width, H / hero.height)
    hero = hero.resize((round(hero.width * ratio), round(hero.height * ratio)), Image.LANCZOS)
    x = hero.width - W
    shade = Image.new("L", (W, 1))
    for i in range(W):
        shade.putpixel((i, 0), int(245 - 170 * (i / W)))
    return Image.composite(Image.new("RGB", (W, H), NAVY), hero.crop((x, 0, x + W, H)), shade.resize((W, H)))


def portrait(img, person):
    """The partner on the right, fading into the background on the left."""
    src = Image.open(STATIC / "assets" / f"{person}-960.webp").convert("RGB")
    width = 520
    src = src.resize((width, round(src.height * width / src.width)), Image.LANCZOS)
    top = max(0, min(src.height - H, round(FACES[person][1] * src.height - H * 0.4)))
    mask = Image.new("L", (width, 1), 255)
    for i in range(150):
        mask.putpixel((i, 0), int(255 * i / 150))
    img.paste(src.crop((0, top, width, top + H)), (W - width, 0), mask.resize((width, H)))


def og_image(name, line_a, line_b, note, place, person=None):
    """line_b may be empty: the headline then stands alone."""
    img = background()
    if person:
        portrait(img, person)
    d = ImageDraw.Draw(img)
    m = MARGIN
    d.rounded_rectangle([m, 78, m + 62, 140], radius=12, outline="white", width=3)
    d.text((m + 31, 110), "GL", font=font("InterDisplay-Bold.otf", 28), fill="white", anchor="mm")
    d.text((m + 84, 110), "V E N T U R E S", font=font("InterDisplay-SemiBold.otf", 26), fill="white", anchor="lm")
    d.text((m, 270 if line_b else 360), line_a, font=font("InterDisplay-SemiBold.otf", 76), fill="white", anchor="ls")
    d.text((m, 360), line_b, font=font("InterDisplay-SemiBold.otf", 76), fill=GREY, anchor="ls")
    d.text((m, 470), note, font=font("InterDisplay-Medium.otf", 28), fill=BRASS, anchor="ls")
    d.text((m, 540), place, font=font("InterDisplay-Regular.otf", 24), fill=(200, 208, 220), anchor="ls")
    img.save(STATIC / "assets" / name, quality=86, optimize=True, progressive=True)


# Face centre in each portrait, as a fraction of width and height.
FACES = {"dominik": (0.484, 0.245), "gianluca": (0.487, 0.342)}


def avatars(person):
    """Square crops around the face: round avatar on the site, photo embedded in the vCard."""
    src = Image.open(STATIC / "assets" / f"{person}-960.webp").convert("RGB")
    x, y = FACES[person][0] * src.width, FACES[person][1] * src.height

    def crop(share, size):
        half = src.width * share / 2
        return src.crop((round(x - half), round(y - half), round(x + half), round(y + half))).resize((size, size), Image.LANCZOS)

    crop(0.52, 160).save(STATIC / "assets" / f"{person}-avatar.webp", quality=84)
    crop(0.62, 240).save(STATIC / "assets" / f"{person}-vcard.jpg", quality=80, optimize=True)


def main():
    icon(180).save(STATIC / "apple-touch-icon.png", optimize=True)
    icon(512).save(STATIC / "assets" / "logo-512.png", optimize=True)
    icon(48).save(STATIC / "favicon.ico", sizes=[(16, 16), (32, 32), (48, 48)])
    for L in LANGS:
        lang, home = L["lang"], L["home"]
        place = f"{SITE['city'][lang]}, {SITE['country'][lang]} · gl-ventures.at"
        og_image(f"og-home-{lang}.jpg", home["h1_a"], home["h1_b"], L["ui"]["tagline"], place)
        for sid in SERVICE_IDS:
            s = L["services"][sid]
            og_image(f"og-{sid}-{lang}.jpg", s["name"], "", s["tagline"], place)
        for p in SITE["people"]:
            og_image(f"og-{p['id']}-{lang}.jpg", p["given"], p["family"], L["people"][p["id"]]["role"], place, p["image"])
    for person in ("dominik", "gianluca"):
        avatars(person)
    print("Images written to src/static")


if __name__ == "__main__":
    main()
