#!/usr/bin/env python3
"""Crea los PDF para imprimir de «Amore d'inverno» a partir de 18.md y 19.md, con las soluciones al final.

Uso:  python3 tools/esercizi_pdf.py <carpeta-con-node_modules>
Antes: en una carpeta aparte, `npm i @fontsource/lora @fontsource/cinzel`. Necesita node con playwright.
Si se cambia un ejercicio en el .md, volver a correrlo para que el PDF diga lo mismo.
"""
import html, random, re, subprocess, sys, tempfile
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
N = ROOT / "novels/amore-d-inverno"
FONTS = Path(sys.argv[1]).resolve() / "node_modules/@fontsource"
BOOKS = [
    ("18.md", "amore-d-inverno-esercizi-1.pdf", "Capire la storia", "Esercizi 1", "Comprensione e vocabolario",
     ["01-nidia", "07-key", "11", "15-key"]),
    ("19.md", "amore-d-inverno-esercizi-2.pdf", "Grammatica e scrittura", "Esercizi 2", "Grammatica, scrittura e conversazione",
     ["02", "05-key", "13-key", "17-key"]),
]

def inline(s):
    s = html.escape(s, quote=False)
    s = re.sub(r"_{2,}", '<span class="gap"></span>', s)
    s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
    return re.sub(r"(^|[^*])\*(?!\s)(.+?)\*", r"\1<em>\2</em>", s)

TMP = tempfile.mkdtemp()
def img(path, w):
    """Copia liviana en JPEG, para que el PDF no pese 20 MB."""
    out = Path(TMP) / (path.stem + ".jpg")
    im = Image.open(path).convert("RGB"); im.thumbnail((w, 9999)); im.save(out, quality=82)
    return f"file://{out}"

def css():
    face = lambda fam, pkg, w, st="normal", sub="latin": (
        f"@font-face{{font-family:{fam};font-weight:{w};font-style:{st};"
        f"src:url('file://{FONTS}/{pkg}/files/{pkg}-{sub}-{w}-{st}.woff2')}}")
    return "\n".join([face("Lora", "lora", 400), face("Lora", "lora", 700), face("Lora", "lora", 400, "italic"), face("Lora", "lora", 700, "italic"),
                      face("Cinzel", "cinzel", 600)]) + """
@page{size:A4;margin:17mm 18mm 18mm}
@page:first{margin:0}
*{box-sizing:border-box}
body{margin:0;font:11.2pt/1.5 Lora,serif;color:#1c2740;-webkit-print-color-adjust:exact}
.cover{height:296.5mm;background:#0f2148;color:#fff;text-align:center;padding:20mm 20mm 0;break-after:page}
.cover img{height:150mm;border-radius:3mm;border:.6mm solid #d9b45f}
.cover .k{font-size:13pt;color:#e9cf92;margin-top:10mm}
.cover h1{font:600 30pt/1.15 Cinzel,serif;margin:2mm 0 4mm}
.cover p{margin:0 0 2mm;font-size:12.5pt}
.cover .nm{display:inline-block;margin-top:13mm;font-size:12pt;width:110mm;border-bottom:.3mm solid #e9cf92;text-align:left;padding-bottom:1mm}
.part{break-before:page}.part.first{break-before:auto}
.hero{width:100%;height:46mm;object-fit:cover;object-position:50% 18%;border-radius:2.5mm;display:block}
h2{font:600 17pt/1.25 Cinzel,serif;color:#173a7a;margin:5mm 0 2mm;break-after:avoid}
h3{font:700 12.4pt/1.35 Lora,serif;color:#8a6414;margin:6mm 0 2mm;break-after:avoid}
p{margin:0 0 2mm}.it{break-inside:avoid;margin:0 0 2.6mm}
.opts{display:block;padding-left:5mm}.opts span{display:inline-block;margin-right:8mm}
.opts span:before{content:"";display:inline-block;width:3mm;height:3mm;border:.3mm solid #173a7a;border-radius:50%;margin-right:1.8mm;vertical-align:-.3mm}
.vf{display:flex;justify-content:space-between;gap:6mm}.vf b{white-space:nowrap;letter-spacing:3mm;color:#173a7a}
.gap{display:inline-block;width:24mm;border-bottom:.3mm solid #1c2740}
.num{display:flex;justify-content:flex-start;gap:3mm}.num i{flex:none;width:9mm;height:6.5mm;border:.3mm solid #173a7a;border-radius:1mm}
.line{height:8.5mm;border-bottom:.25mm solid #9aa6bf}
.bank{border:.3mm solid #d9b45f;background:#fdf8ea;border-radius:2mm;padding:2mm 4mm;margin-bottom:3mm;text-align:center}
.bank span{margin:0 3mm;font-weight:700;white-space:nowrap}
.pair{display:grid;grid-template-columns:48mm 1fr;gap:1.6mm 6mm;break-inside:avoid}
table{border-collapse:collapse;width:100%;font-size:10pt;margin:2mm 0 3mm;break-inside:avoid}
td,th{border:.25mm solid #b9c4da;padding:1.1mm 2.2mm;text-align:left}th{background:#e8eef9;color:#173a7a}
ul{margin:0 0 2mm;padding-left:5mm}blockquote{margin:0;border-left:1mm solid #d9b45f;background:#fdf8ea;padding:3mm 5mm;break-inside:avoid}
.sol{break-before:page;font-size:10.4pt}.sol h3{margin:4mm 0 1mm}.sol .s{margin:0 0 1.6mm;break-inside:avoid}.sol .s b{color:#173a7a}
"""

def build(md_name, pdf, title, kicker, sub, heroes):
    rnd = random.Random(7)   # mismo desorden cada vez
    out, sol, lead, part, head = [], [], "", -1, ""
    key = []                 # soluciones del ejercicio actual
    def flush():
        nonlocal key
        if key:
            sol.append(f'<p class="s"><b>{html.escape(head.split(".")[0])}.</b> ' + " · ".join(key) + "</p>")
        key = []
    for b in re.split(r"\n\s*\n", (N / md_name).read_text()):
        b = b.strip()
        if not b or b.startswith("<!--") or "Scarica questi" in b: continue
        if b.startswith("## "):
            flush(); part += 1
            out.append(f'{"</section>" if part else ""}<section class="part{" first" if not part else ""}">'
                       f'<img class="hero" src="{img(N / "img" / (heroes[part] + ".webp"), 1200)}"><h2>{inline(b[3:])}</h2>')
            sol.append(f"<h3>{inline(b[3:])}</h3>"); continue
        if b.startswith("### "):
            flush(); head = b[4:]; out.append(f"<h3>{inline(head)}</h3>"); continue
        if part < 0: continue            # la introducción de la página web no va en el PDF
        n = (re.match(r"(\w+[.)])\s", b) or [None, ""])[1]
        m = re.match(r"([\s\S]*?)\s*\(\s*V\s*/\s*F\s*\)\s*\{([VF])\}$", b)
        if m:
            out.append(f'<div class="it vf"><span>{inline(m[1])}</span><b>V F</b></div>'); key.append(f"{n} {m[2]}"); continue
        m = re.match(r":::(unir|arrastrar)\n([\s\S]*?)\n:::$", b)
        if m:
            rows = m[2].split("\n")
            if m[1] == "unir":
                prs = [r.split(" = ", 1) for r in rows]; order = list(range(len(prs)))
                while any(i == j for i, j in enumerate(order)): rnd.shuffle(order)
                out.append('<div class="pair">' + "".join(
                    f"<span>___ {i+1}. <strong>{inline(prs[i][0])}</strong></span><span>{'abcdefghij'[i]}) {inline(prs[order[i]][1])}</span>".replace("___", '<span class="gap" style="width:8mm"></span>')
                    for i in range(len(prs))) + "</div>")
                key += [f"{i+1}-{'abcdefghij'[order.index(i)]}" for i in range(len(prs))]
            else:
                words, lines = [], []
                for r in rows:
                    if r.startswith("+"): words += [w.strip() for w in r[1:].split(",")]; continue
                    w = re.findall(r"\[\[(.+?)\]\]", r); words += w; key += w
                    lines.append(f'<div class="it">{inline(re.sub(r"\[\[.+?\]\]", "___", r))}</div>')
                rnd.shuffle(words)
                out.append('<div class="bank">' + " ".join(f"<span>{html.escape(w)}</span>" for w in words) + "</div>" + "".join(lines))
            continue
        m = re.match(r"([\s\S]*?)\s*\[\[=\s*(.+?)\s*=>\s*(.+?)\s*\]\]$", b)
        if m:
            tiles = [t.strip() for t in m[2].split("/")]; good = tiles[:]
            while tiles == good or " ".join(tiles).lower() in [a.strip().lower() for a in m[3].split("|")]: rnd.shuffle(tiles)
            out.append(f'<div class="it">{inline(m[1])} {" / ".join(map(html.escape, tiles))}<div class="line"></div></div>')
            key.append(f"{n} {html.escape(m[3].split('|')[0])}"); continue
        m = re.match(r"([\s\S]*?)\s*\[\[~\s*(.+?)\s*\]\]$", b)
        if m:
            long = "___" not in m[1]
            out.append(f'<div class="it">{inline(m[1])}{"<div class=line></div>" if long else ""}</div>')
            key.append(f"{n} {html.escape(m[2].split("|")[0])}"); continue
        m = re.match(r"([\s\S]*?)\s*\[\[(.+?\|.+?)\]\]$", b)
        if m:
            ops = m[2].split("|"); right = next(o for o in ops if o.startswith("*"))[1:]
            if all(o.strip("*").isdigit() for o in ops):
                out.append(f'<div class="it num"><i></i><span>{inline(m[1])}</span></div>')
            else:
                out.append(f'<div class="it">{inline(m[1])}<span class="opts">' + "".join(f"<span>{html.escape(o.lstrip('*'))}</span>" for o in ops) + "</span></div>")
            key.append(f"{n} {html.escape(right)}"); continue
        assert "[[" not in b and ":::" not in b, b
        if b.startswith("|"):
            rows = [[inline(c.strip()) for c in r.strip("|").split("|")] if not r.startswith("| |") else [""] + [inline(c.strip()) for c in r.strip("|").split("|")[1:]]
                    for r in b.split("\n") if not re.match(r"^\|[\s|:-]+\|?$", r)]
            out.append("<table>" + "".join("<tr>" + "".join(f"<{'td' if i else 'th'}>{c}</{'td' if i else 'th'}>" for c in r) + "</tr>" for i, r in enumerate(rows)) + "</table>"); continue
        if b.startswith("- "): out.append("<ul>" + "".join(f"<li>{inline(r[2:])}</li>" for r in b.split("\n")) + "</ul>"); continue
        if b.startswith(">"): out.append("<blockquote>" + inline(re.sub(r"(?m)^> ?", "", b)).replace("\n", "<br>") + "</blockquote>"); continue
        if n and re.search(r"[Ss]crivi", head):
            out.append(f'<div class="it">{inline(b)}' + '<div class="line"></div>' * (8 if "parole)" in b else 5 if md_name == "19.md" else 4) + "</div>"); continue
        if n: out.append(f'<div class="it">{inline(b)}</div>'); continue
        if "prossima appendice" in b: continue
        out.append(f"<p>{inline(b)}</p>")
    flush()
    doc = f"""<!doctype html><html lang="it"><meta charset="utf-8"><title>Amore d'inverno · {kicker}: {title}</title><style>{css()}</style><body>
<div class="cover"><img src="{img(N / "cover.webp", 900)}"><div class="k">{kicker} · Livello A2</div><h1>{title}</h1>
<p>{sub}, con le soluzioni alla fine</p><div class="nm">Nome:</div></div>
{"".join(out)}</section><section class="sol"><h2>Soluzioni</h2>{"".join(sol)}
<p style="margin-top:5mm"><em>Gli esercizi di scrittura e di conversazione non hanno una sola risposta giusta: mostrali al tuo insegnante o a un amico italiano.</em></p></section></body></html>"""
    (N / "esercizi").mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as t:
        src = Path(t) / "x.html"; src.write_text(doc)
        js = f"""const {{chromium}}=require('playwright');(async()=>{{const b=await chromium.launch();const p=await b.newPage();
await p.goto('file://{src}');await p.evaluate(()=>document.fonts.ready);
await p.pdf({{path:{str(N / 'esercizi' / pdf)!r},preferCSSPageSize:true,printBackground:true,displayHeaderFooter:true,headerTemplate:'<span></span>',
footerTemplate:'<div style="width:100%;text-align:center;font:8px serif;color:#5a6785">Amore d’inverno · Roberto Fader · LitFader · <span class="pageNumber"></span></div>'}});await b.close()}})()"""
        subprocess.run(["node", "-e", js], check=True)

for b in BOOKS: build(*b)
