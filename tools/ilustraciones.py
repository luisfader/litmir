#!/usr/bin/env python3
"""Marca en novels/catalog.json los capítulos que tienen al menos una ilustración.

Pone "img": true en cada capítulo cuyo archivo contiene una imagen
(![...](...), [![...](...)](...), una galería o <img>) y lo quita en los demás.
El índice de capítulos muestra entonces el ícono 🖼.

Uso (desde la raíz del repositorio):  python3 tools/ilustraciones.py
Volver a correrlo cada vez que se agregan o quitan ilustraciones.
"""
import json, os, re

CAT = "novels/catalog.json"
IMG = re.compile(r"!\[[^\]]*\]\([^)\s]+\)|<img\s", re.I)

with open(CAT, encoding="utf-8") as f:
    raw = f.read()
cat = json.loads(raw)

marked = changed = 0
for n in cat["novels"]:
    for c in n.get("chapters", []):
        path = os.path.join("novels", n["slug"], c.get("file", ""))
        has = False
        if c.get("file") and os.path.isfile(path):
            with open(path, encoding="utf-8", errors="ignore") as f:
                has = bool(IMG.search(f.read()))
        if has:
            marked += 1
            if not c.get("img"):
                c["img"] = True; changed += 1
        elif "img" in c:
            del c["img"]; changed += 1

out = json.dumps(cat, ensure_ascii=False, separators=(",", ":"))
if raw.endswith("\n"):
    out += "\n"
with open(CAT, "w", encoding="utf-8") as f:
    f.write(out)
print(f"{marked} capítulos con ilustraciones ({changed} cambios)")
