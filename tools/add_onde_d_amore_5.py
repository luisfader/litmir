#!/usr/bin/env python3
"""Aggiunge (o aggiorna) la voce "onde-d-amore-5" in novels/catalog.json
e la iscrive alla saga "volny-lyubvi" (Onde d'amore), insieme a "onde-d-amore-4"
se ancora manca. Idempotente: se la voce esiste già identica, non modifica nulla.
Uso:  python3 tools/add_onde_d_amore_5.py   (dalla radice del repository)
"""
import json
import os

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
CATALOG = os.path.join(ROOT, "novels", "catalog.json")
NOVEL = os.path.join(ROOT, "novels", "onde-d-amore-5", "novel.json")


def main():
    with open(NOVEL, encoding="utf-8") as f:
        entry = json.load(f)

    with open(CATALOG, encoding="utf-8") as f:
        catalog = json.load(f)

    changed = False

    novels = catalog["novels"]
    if any(n.get("slug") == entry["slug"] and n == entry for n in novels):
        print("Voce già presente e identica: nessuna modifica al catalogo delle novel.")
    else:
        novels = [n for n in novels if n.get("slug") != entry["slug"]]
        idx = next(
            (i for i, n in enumerate(novels) if n.get("slug") == "onde-d-amore-4"),
            len(novels),
        )
        novels.insert(idx + 1, entry)
        catalog["novels"] = novels
        changed = True
        print("Catalogo aggiornato: aggiunta la voce", entry["slug"])

    for s in catalog.get("series", []):
        if s.get("id") == "volny-lyubvi":
            lst = [x for x in s.get("novels", []) if x not in ("onde-d-amore-4", "onde-d-amore-5")]
            base = lst.index("onde-d-amore-3") + 1 if "onde-d-amore-3" in lst else len(lst)
            lst[base:base] = ["onde-d-amore-4", "onde-d-amore-5"]
            for slug in ("onde-d-amore-4", "onde-d-amore-5"):
                print("Saga volny-lyubvi: inserito", slug)
            s["novels"] = lst
            changed = True
            break

    if changed:
        with open(CATALOG, "w", encoding="utf-8") as f:
            json.dump(catalog, f, ensure_ascii=False, separators=(",", ":"))
        print("Scritto novels/catalog.json")


if __name__ == "__main__":
    main()
