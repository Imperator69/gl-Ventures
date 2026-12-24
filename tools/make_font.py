#!/usr/bin/env python3
"""Build the website font from Mona Sans (needs: pip install fonttools brotli).

    python3 tools/make_font.py path/to/mona-sans-latin-standard-normal.woff2

Source: npm package @fontsource-variable/mona-sans (SIL Open Font License 1.1).
The result keeps two axes, width (75-125) and weight (400-700), and only the
characters German and English copy needs. "Mona" is a reserved font name, so the
modified version is renamed to "GL Sans"; the licence travels with it.
"""
import sys
from pathlib import Path

from fontTools import subset
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer

OUT = Path(__file__).resolve().parent.parent / "src" / "static" / "assets" / "gl-sans.woff2"
CHARS = "".join(map(chr, range(0x20, 0x7F))) + "\u00a0ÄÖÜäöüßÀÁÂÇÈÉÊÍÓÔÚàáâãçèéêëíîïñóôõúûøåæ§©®°·×«»–—‘’‚“”„•…‹›€™−"


def main(source):
    font = instancer.instantiateVariableFont(TTFont(source), {"wght": (400, 400, 700), "wdth": (75, 100, 125)})
    options = subset.Options(layout_features=["kern", "liga", "tnum"], flavor="woff2", hinting=False, notdef_outline=True)
    subsetter = subset.Subsetter(options)
    subsetter.populate(text=CHARS)
    subsetter.subset(font)
    for record in font["name"].names:
        if record.nameID in (1, 3, 4, 6, 16, 25):
            record.string = {6: "GLSans-Regular", 25: "GLSans", 3: "GLSans-1.0"}.get(record.nameID, "GL Sans")
    font.flavor = "woff2"
    font.save(OUT)
    missing = sorted(set(CHARS) - set(map(chr, TTFont(OUT).getBestCmap())))
    print(f"{OUT.name}: {OUT.stat().st_size / 1024:.0f} KB, missing: {missing or 'none'}")


if __name__ == "__main__":
    main(sys.argv[1])
