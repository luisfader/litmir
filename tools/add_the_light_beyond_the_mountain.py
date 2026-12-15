#!/usr/bin/env python3
"""Register «The Light Beyond the Mountain» in novels/catalog.json.

Idempotent: running it twice changes nothing. Inserts the novel right after
«la-ciudad-secreta» (its companion, running parallel in the same town/mountains),
preserves the compact format of catalog.json, and validates the result.

This script follows the same convention used for «La città triste: Il gioco del
tempo» (issue #95): novels/catalog.json is ~385 KB and too large to rewrite
safely in a single Contents-API call, so registration is done locally and then
committed with git.

Usage (from the root of a fresh clone):
    git pull
    python3 tools/add_the_light_beyond_the_mountain.py
    git add novels/catalog.json
    git commit -m "Catalogue: register «The Light Beyond the Mountain» (EN, A2–B1)"
    git push
"""
import json, os, sys, urllib.request

ROOT = sys.argv[1] if len(sys.argv) > 1 else "."
NOVEL_SLUG = "the-light-beyond-the-mountain"
COMPANION_SLUG = "la-ciudad-secreta"

NOVEL_ENTRY = {
    "slug": NOVEL_SLUG,
    "lang": "en",
    "title": "The Light Beyond the Mountain",
    "author": "Luis Fader",
    "genre": "Romance · Drama",
    "description": "Daniel, a young translator, meets Clara in a small bookshop on the first day of spring. She is the daughter of the Aldana family — the oldest and richest house in the town — and her father has already chosen a husband for her. Their love grows in secret while strangers come down from the mountain looking for gold and a strange golden light shines on the rocks at night.\nA romantic English novel for learners (A2–B1), parallel to «La ciudad secreta»: the same town, the same mountains, the same Saturday when everything begins. Each chapter has a vocabulary list (English–Russian), true/false questions, multiple choice, grammar and writing. At the end: a glossary and a full answer key.",
    "year": 2026,
    "chapters": [
        {"file": "00.md", "title": "Characters and how to use this book", "label": "Before you read"},
        {"file": "01.md", "title": "The Stranger in the Bookshop"},
        {"file": "02.md", "title": "The Aldana Name"},
        {"file": "03.md", "title": "The Father's House"},
        {"file": "04.md", "title": "The Day the Strangers Came"},
        {"file": "05.md", "title": "The Announcement"},
        {"file": "06.md", "title": "The Letter"},
        {"file": "07.md", "title": "The Night by the River"},
        {"file": "08.md", "title": "The Ultimatum"},
        {"file": "09.md", "title": "The Mountain Path"},
        {"file": "10.md", "title": "The Light Beyond"},
        {"file": "11.md", "title": "Glossary and answer key", "label": "Appendix"},
    ],
    "study": True,
    "stars": 4,
    "rating": "12+",
    "companion_of": COMPANION_SLUG,
}


def main():
    npath = os.path.join(ROOT, "novels", "catalog.json")
    if os.path.isfile(npath):
        cat = json.load(open(npath, encoding="utf-8"))
        src = "local novels/catalog.json"
    else:
        src = "remote raw.githubusercontent.com"
        cat = json.load(urllib.request.urlopen(
            "https://raw.githubusercontent.com/luisfader/litmir/main/novels/catalog.json"))
    print(f"loaded catalog from {src} ({len(cat.get('novels', []))} novels)")

    slugs = [n.get("slug") for n in cat["novels"]]
    if NOVEL_SLUG in slugs:
        # update in place (keep position) so re-runs refresh the entry
        i = slugs.index(NOVEL_SLUG)
        cat["novels"][i] = NOVEL_ENTRY
        print("novel already present -> entry refreshed in place")
    elif COMPANION_SLUG in slugs:
        pos = slugs.index(COMPANION_SLUG)
        cat["novels"].insert(pos + 1, NOVEL_ENTRY)
        print(f"novel inserted right after <<{COMPANION_SLUG}>>")
    else:
        cat["novels"].append(NOVEL_ENTRY)
        print(f"WARN: companion <<{COMPANION_SLUG}>> not found -> appended at the end")

    # write back preserving compact format
    open(npath, "w", encoding="utf-8").write(
        json.dumps(cat, ensure_ascii=False, separators=(",", ":")))
    print("novels/catalog.json written (compact format preserved)")

    # ---- validation ----
    cat2 = json.load(open(npath, encoding="utf-8"))
    slugs2 = [n.get("slug") for n in cat2["novels"]]
    assert slugs2.count(NOVEL_SLUG) == 1, "entry duplicated or missing"
    e = [n for n in cat2["novels"] if n.get("slug") == NOVEL_SLUG][0]
    assert e.get("companion_of") == COMPANION_SLUG
    assert len(e["chapters"]) == 12, f"expected 12 chapters, got {len(e['chapters'])}"
    assert e["lang"] == "en"
    assert e["study"] is True
    # chapter files exist on disk
    ndir = os.path.join(ROOT, "novels", NOVEL_SLUG)
    for c in e["chapters"]:
        assert os.path.isfile(os.path.join(ndir, c["file"])), f"missing chapter file {c['file']}"
    # companion still present and right before us (if companion exists)
    if COMPANION_SLUG in slugs2:
        i = slugs2.index(COMPANION_SLUG)
        assert slugs2[i + 1] == NOVEL_SLUG, "novel is not right after its companion"

    print(f"\nVALIDATION OK - {len(slugs2)} novels in catalog")
    print(f"position: #{slugs2.index(NOVEL_SLUG) + 1} (right after <<{COMPANION_SLUG}>>)")
    print("chapters:", ", ".join(c["file"] for c in e["chapters"]))


if __name__ == "__main__":
    main()
