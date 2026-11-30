"""
build_meta_colours.py - builds the Meta (Facebook/Instagram shop) colour file.

Writes site/meta-variant-attributes.csv (id,color,size,material) for every product option on
lcm4x4.co.uk that has more than one option. Meta's catalog reads it daily as a "supplementary
data source", so the shop shows proper Colour / Size / Material choices.
Owned by the Marketing thread (manual 03). Added 30 Nov 2026.

Rules:
- id is the Squarespace variant id (the same id Meta's catalog uses).
- color = Colour / Color / Finish / Frame joined with " / ".
- Hub caps: "<Text Colour> text on <Text Background Colour>".
- size = Size / Length / Width / Height / Depth / Thickness / Wheel size.
- material = Material.
- Price notes like "(+£10)" or "(standard)" are stripped from the end of each value.

Safety: it only reads the public store list (no keys). If the store can't be read, it keeps the
last published file so Meta never gets an empty or missing file. It never stops the shop index
from publishing.
"""
import csv
import io
import os
import re
import sys
import urllib.request

from build_index import SITE, OUT_DIR, get

OUT = "meta-variant-attributes.csv"
PAGES_URL = "https://madmonky13.github.io/lcm-shop-index/" + OUT
MIN_ROWS = 500

COLOUR = ["Colour", "Color", "Finish", "Frame"]
SIZE = ["Size", "Length", "Width", "Height", "Depth", "Thickness", "Wheel size"]
MATERIAL = ["Material"]
PRICE_NOTE = re.compile(r"\s*\((?:standard|\+£[\d.,]+|[^)]*£[^)]*)\)\s*$", re.I)


def strip(s):
    return PRICE_NOTE.sub("", str(s)).strip()


def pick(attrs, keys):
    return " / ".join(strip(attrs[k]) for k in keys if attrs.get(k))


def build():
    items, url, pages = [], f"{SITE}/store?format=json", 0
    while url and pages < 40:
        d = get(url)
        items.extend(d.get("items") or [])
        pages += 1
        pg = d.get("pagination") or {}
        url = f"{SITE}/store?format=json&offset={pg['nextPageOffset']}" if pg.get("nextPage") else None
    rows, seen = [], set()
    for it in items:
        vs = it.get("variants") or (it.get("structuredContent") or {}).get("variants") or []
        if len(vs) < 2:
            continue
        for v in vs:
            vid = v.get("id")
            if not vid or vid in seen:
                continue
            a = v.get("attributes") or {}
            c = pick(a, COLOUR)
            if a.get("Text Colour") and a.get("Text Background Colour"):
                c = f"{strip(a['Text Colour'])} text on {strip(a['Text Background Colour'])}"
            s, m = pick(a, SIZE), pick(a, MATERIAL)
            if c or s or m:
                seen.add(vid)
                rows.append([vid, c, s, m])
    if len(rows) < MIN_ROWS:
        raise RuntimeError(f"only {len(rows)} rows from {len(items)} products")
    buf = io.StringIO()
    w = csv.writer(buf, quoting=csv.QUOTE_ALL, lineterminator="\n")
    buf.write("id,color,size,material\n")
    w.writerows(rows)
    return buf.getvalue(), len(rows)


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    path = os.path.join(OUT_DIR, OUT)
    try:
        text, n = build()
        print(f"colour file: {n} rows")
    except Exception as e:  # noqa: BLE001
        print(f"colour file not rebuilt ({e}); keeping the last published one")
        try:
            req = urllib.request.Request(PAGES_URL, headers={"User-Agent": "lcm-shop-index/1.0"})
            with urllib.request.urlopen(req, timeout=60) as r:
                text = r.read().decode("utf-8")
        except Exception as e2:  # noqa: BLE001
            print(f"no previous colour file either ({e2})")
            return 0
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
