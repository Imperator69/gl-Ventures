#!/usr/bin/env python3
"""QR codes for business cards, as print-ready SVG in print/ (needs: pip install segno).

    python3 tools/make_qr.py

Each code opens the partner's profile page with call, email and "save contact".
Not part of the website: print/ is not uploaded.
"""
import sys
from pathlib import Path

import segno

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.content import DE, SITE  # noqa: E402


def main():
    out = ROOT / "print"
    out.mkdir(exist_ok=True)
    targets = {p["id"]: DE["paths"]["person"].format(id=p["id"]) for p in SITE["people"]}
    targets["gl-ventures"] = "/"
    for name, path in targets.items():
        # Error correction M; the quiet zone of 4 modules is part of the file and must stay white.
        segno.make(SITE["domain"] + path, error="m", micro=False).save(out / f"qr-{name}.svg", scale=10, border=4, dark="#0a111c", light="#ffffff")
        print(f"print/qr-{name}.svg -> {SITE['domain']}{path}")


if __name__ == "__main__":
    main()
