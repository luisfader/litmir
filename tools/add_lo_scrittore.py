#!/usr/bin/env python3
"""Aggiunge (o aggiorna) la voce "lo-scrittore" in novels/catalog.json.
Idempotente: se la voce esiste già identica, non modifica nulla.
Uso:  python tools/add_lo_scrittore.py   (dalla radice del repository)
"""
import json
import os

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
CATALOG = os.path.join(ROOT, "novels", "catalog.json")
NOVEL = os.path.join(ROOT, "novels", "lo-scrittore", "novel.json")


def main():
    with open(Novel_json(), encoding="utf-8") as f:
        entry = json.load(f)

    with open(CATALOG, encoding="utf-8") as f:
        catalog = json.load(f)

    novels = catalog["novels"]
    if any(n.get("slug") == entry["slug"] and n == entry for n in novels):
        print("Voce già presente e identica: nessuna modifica.")
        return

    novels = [n for n in novels if n.get("slug") != entry["slug"]]
    idx = next(
        (i for i, n in enumerate(novels) if n.get("slug") == "l-incubo-di-marcella"),
        len(novels),
    )
    novels.insert(idx, entry)
    catalog["novels"] = novels

    with open(CATALOG, "w", encoding="utf-8") as f:
        json.dump(catalog, f, ensure_ascii=False, separators=(",", ":"))

    print("Catalogo aggiornato: aggiunta la voce", entry["slug"])


def Novel_json():
    return NOVEL


if __name__ == "__main__":
    main()
