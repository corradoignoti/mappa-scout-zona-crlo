"""Genera la pagina HTML della documentazione a partire dal Markdown in docs/.

Uso:  uv run --no-project --with markdown python scripts/build_docs.py
Esce in web_map/documentazione/index.html, pubblicata con la mappa su GitHub Pages.
"""
from __future__ import annotations

import html
import re
import sys
from pathlib import Path

import markdown

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "docs" / "Mappa educativa – Zona AGESCI Cremona-Lodi.md"
OUT = ROOT / "web_map" / "documentazione" / "index.html"

MESI = ["gennaio", "febbraio", "marzo", "aprile", "maggio", "giugno", "luglio",
        "agosto", "settembre", "ottobre", "novembre", "dicembre"]
MONTHS_EN = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]

TEMPLATE = """<!doctype html>
<html lang="it">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{title} – Documentazione</title>
  <link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/katex.min.css">
  <style>
    :root {{ --ink:#1f2430; --muted:#5d6475; --line:#dfe2e8; --accent:#5b2a86; --tint:#f6f3fa; }}
    * {{ box-sizing:border-box; }}
    body {{ margin:0; font-family:system-ui,-apple-system,"Segoe UI",Roboto,sans-serif; color:var(--ink);
           line-height:1.6; font-size:16px; background:#fff; }}
    .top {{ border-bottom:1px solid var(--line); padding:12px 24px; display:flex; gap:16px; align-items:center;
           font-size:14px; position:sticky; top:0; background:#fff; z-index:2; }}
    .top a {{ color:var(--accent); text-decoration:none; font-weight:600; }}
    main {{ max-width:860px; margin:0 auto; padding:24px 24px 64px; }}
    h1 {{ font-size:30px; line-height:1.25; margin:16px 0 4px; }}
    .byline {{ color:var(--muted); font-size:14px; margin:0 0 24px; }}
    h2 {{ font-size:22px; margin:40px 0 8px; padding-top:8px; border-top:1px solid var(--line); }}
    h3 {{ font-size:18px; margin:28px 0 6px; }}
    a {{ color:var(--accent); }}
    .table-wrap {{ overflow-x:auto; margin:12px 0 20px; }}
    table {{ border-collapse:collapse; width:100%; font-size:14px; }}
    th, td {{ border:1px solid var(--line); padding:6px 10px; text-align:left; vertical-align:top; }}
    th {{ background:var(--tint); }}
    code {{ font-family:ui-monospace,SFMono-Regular,Menlo,monospace; font-size:.88em; background:#f3f4f6;
           padding:1px 4px; border-radius:4px; }}
    pre {{ background:#f3f4f6; padding:12px 14px; border-radius:8px; overflow-x:auto; }}
    pre code {{ background:none; padding:0; }}
    .formula {{ overflow-x:auto; margin:16px 0; padding:8px 0; }}
    nav.toc {{ background:var(--tint); border-radius:8px; padding:12px 16px; font-size:14px; }}
    nav.toc ul {{ margin:4px 0 0; padding-left:20px; }}
    footer {{ color:var(--muted); font-size:13px; border-top:1px solid var(--line); margin-top:48px; padding-top:12px; }}
  </style>
</head>
<body>
  <div class="top"><a href="../">← Torna alla mappa</a><span>Documentazione del progetto</span></div>
  <main>
{body}
    <footer>Pagina generata da <code>docs/</code> con <code>scripts/build_docs.py</code>.
      Dati: elaborazione su dati ISTAT (CC BY 4.0) e © contributori OpenStreetMap (ODbL).</footer>
  </main>
  <script defer src="https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/katex.min.js"></script>
  <script>
    // Rende le formule LaTeX con KaTeX; se il CDN non risponde resta visibile il testo sorgente
    window.addEventListener("load", () => {{
      if (!window.katex) return;
      document.querySelectorAll(".formula").forEach(el => {{
        try {{ katex.render(el.textContent, el, {{ displayMode: true, throwOnError: false }}); }} catch (e) {{ console.error(e); }}
      }});
    }});
  </script>
</body>
</html>
"""


def italian_byline(line: str) -> str:
    """'Dec 5, 2026 · @Nome Cognome' -> '5 dicembre 2026 · Nome Cognome'."""
    m = re.match(r"^([A-Z][a-z]{2}) (\d{1,2}), (\d{4})(.*)$", line)
    if m and m.group(1) in MONTHS_EN:
        line = f"{int(m.group(2))} {MESI[MONTHS_EN.index(m.group(1))]} {m.group(3)}{m.group(4)}"
    return line.replace("@", "")


def convert(md_text: str) -> tuple[str, str]:
    lines = md_text.splitlines()
    title = lines[0].lstrip("# ").strip()
    rest = lines[1:]

    # Riga sotto il titolo (data · autore) -> paragrafo di firma
    byline = ""
    for i, line in enumerate(rest):
        if line.strip():
            if not line.startswith("#"):
                byline = italian_byline(line.strip())
                rest = rest[i + 1:]
            break
    text = "\n".join(rest)

    # Formule: i blocchi ```latex vengono tolti prima del Markdown e reinseriti come <div class="formula">
    formulas: list[str] = []

    def keep_formula(m: re.Match) -> str:
        formulas.append(m.group(1).strip())
        return f"\n\nFORMULA{len(formulas) - 1}FORMULA\n\n"

    text = re.sub(r"```latex\n(.*?)\n```", keep_formula, text, flags=re.S)
    # Elenchi di cose da fare "- [ ]" -> punti elenco normali
    text = re.sub(r"^(\s*)[-*] \[[ xX]\] ", r"\1- ", text, flags=re.M)
    # Un elenco "*" subito dopo un elenco "-" deve iniziare un nuovo elenco
    text = re.sub(r"^\* ", "- ", text, flags=re.M)

    md = markdown.Markdown(extensions=["tables", "fenced_code", "sane_lists", "toc"],
                           extension_configs={"toc": {"toc_depth": "2"}})
    body = md.convert(text)
    for i, f in enumerate(formulas):
        body = body.replace(f"<p>FORMULA{i}FORMULA</p>", f'<div class="formula">{html.escape(f)}</div>')

    # Tabelle in un contenitore scorrevole (schermi stretti)
    body = body.replace("<table>", '<div class="table-wrap"><table>').replace("</table>", "</table></div>")
    # Link esterni in una nuova scheda
    body = re.sub(r'<a href="(https?://[^"]+)"', r'<a href="\1" target="_blank" rel="noopener noreferrer"', body)

    head = f"    <h1>{html.escape(title)}</h1>\n"
    if byline:
        head += f'    <p class="byline">{html.escape(byline)}</p>\n'
    head += f'    <nav class="toc"><strong>Indice</strong>{md.toc}</nav>\n'
    return title, head + body


def main() -> int:
    if not SOURCE.exists():
        print(f"ERRORE: file sorgente mancante: {SOURCE}", file=sys.stderr)
        return 1
    title, body = convert(SOURCE.read_text(encoding="utf-8"))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(TEMPLATE.format(title=html.escape(title), body=body), encoding="utf-8")
    print(f"scritto {OUT.relative_to(ROOT)} ({OUT.stat().st_size / 1000:.0f} kB)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
