"""Updates the page numbers of the thesis indices from the PDF exported by Typora.

Headings are located where their title is printed; tables and figures where
their caption is printed (below the table or figure).

The indices (memoria/es/00_Indices.md, memoria/en/00_Table_of_Contents.md) carry
the page numbers by hand, so they go stale whenever the text grows. This script
reads the exported PDF, finds the page where each heading, table and figure
caption appears, and writes that page into the index. Typora prints the physical
page in the footer ("46 / 160"), so the physical page is the number used.

    python scripts/actualizar_paginas_indice.py --lang es            # updates 00_Indices.md
    python scripts/actualizar_paginas_indice.py --lang en            # updates 00_Table_of_Contents.md
    python scripts/actualizar_paginas_indice.py --lang es --check    # only reports; exit 1 if any differs

Workflow: export the PDF in Typora, run the script (it also regenerates
TFM_Completo[_EN].md), export again (only digits change, so the pagination
stays) and confirm with --check.
Needs pdftotext (poppler-utils).
"""

from __future__ import annotations

import argparse
import html
import re
import shutil
import subprocess
import sys
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONFIG = {
    "es": (ROOT / "memoria" / "es" / "00_Indices.md", ROOT / "TFM_Completo.pdf"),
    "en": (ROOT / "memoria" / "en" / "00_Table_of_Contents.md", ROOT / "TFM_Completo_EN.pdf"),
}
ROW = re.compile(
    r'(<div class="toc-row[^"]*"[^>]*><span class="toc-title"[^>]*>)(.*?)(</span>.*?<span class="toc-page"[^>]*>)(\d*)(</span>)'
)
KEY_CHARS = 40  # characters of the title used to find it in the PDF
QUOTES = str.maketrans("\u201c\u201d\u2018\u2019", "\"\"''")
# Index entries whose page starts with a different heading.
ALIASES = {"Resumen y Abstract": "Resumen", "Abstract and Resumen": "Abstract"}
# Front-matter lists (indices, acronyms): found as the heading that opens the page.
INDEX_ENTRY = re.compile(r"(Índice de |Lista de Acrónimos|List of )")


def normalize(text: str) -> str:
    """Plain comparable text: no tags, no ligatures, single spaces, no hyphenation breaks."""
    text = html.unescape(re.sub(r"<[^>]+>", "", text))
    text = unicodedata.normalize("NFKC", text).replace("­", "")
    text = re.sub(r"[*_`]", "", text)
    text = text.translate(QUOTES)
    return re.sub(r"\s+", " ", text).strip()


def pdf_pages(pdf: Path) -> list[str]:
    result = subprocess.run(["pdftotext", "-enc", "UTF-8", str(pdf), "-"],
                            capture_output=True, text=True, check=True)
    pages = result.stdout.split("\f")
    if pages and not pages[-1].strip():
        pages.pop()
    return [normalize(page) for page in pages]


def search_key(title: str) -> str:
    """Start of the entry as it is printed in the body (the "(Capítulo 4)" suffix of captions is index-only)."""
    title = re.sub(r"\s*\((?:Capítulo|Chapter|Anexo|Annex|Preliminares|Preliminaries)[^)]*\)\s*$", "", title)
    return title[:KEY_CHARS].strip()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--lang", choices=sorted(CONFIG), required=True)
    parser.add_argument("--pdf", type=Path, help="PDF exported by Typora (default: TFM_Completo[_EN].pdf)")
    parser.add_argument("--check", action="store_true", help="only report; exit 1 if any page differs")
    args = parser.parse_args(argv)

    if shutil.which("pdftotext") is None:
        print("pdftotext not found: install poppler-utils", file=sys.stderr)
        return 2
    index_path, default_pdf = CONFIG[args.lang]
    pdf = args.pdf or default_pdf
    pages = pdf_pages(pdf)
    source = index_path.read_text(encoding="utf-8")
    rows = list(ROW.finditer(source))
    keys = [search_key(normalize(m.group(2))) for m in rows]

    # The index is the block of consecutive pages that list many entries at once
    # (the last one may list only a few): those pages are excluded from the search.
    counts = [sum(key in page for key in keys) for page in pages]
    first = next((i for i, count in enumerate(counts) if count >= 8), None)
    index_pages: set[int] = set()
    if first is not None:
        i = first
        while i < len(pages) and counts[i] >= 3:
            index_pages.add(i)
            i += 1

    # Each list (contents, tables, figures...) is in document order: the search is
    # monotonic within a list and starts again at the top of the next one.
    found: dict[int, int] = {}
    missing = []
    start = 0
    previous_kind = None
    for n, (row, key) in enumerate(zip(rows, keys, strict=True)):
        kind = "visual" if "visual-row" in row.group(1) else "toc"
        if kind != previous_kind or (kind == "visual" and re.match(r"(Tabla|Table) 1:|(Figura|Figure) 1:|(Algoritmo|Algorithm) 1:|(Listado|Listing) 1:", key)):
            start = 0
        previous_kind = kind
        key = ALIASES.get(key, key)
        if INDEX_ENTRY.match(key):
            page = next((i for i in range(len(pages)) if pages[i].startswith(key)), None)
            if page is not None:
                found[n] = page + 1
            else:
                missing.append(key)
            continue
        page = next((i for i in range(start, len(pages)) if i not in index_pages and key in pages[i]), None)
        if page is None:
            missing.append(key)
            continue
        found[n] = page + 1
        start = page

    changes = []

    def replace(match: re.Match[str]) -> str:
        n = replace.counter  # type: ignore[attr-defined]
        replace.counter += 1  # type: ignore[attr-defined]
        new = found.get(n)
        if new is None or str(new) == match.group(4):
            return match.group(0)
        changes.append((keys[n], match.group(4), new))
        return f"{match.group(1)}{match.group(2)}{match.group(3)}{new}{match.group(5)}"

    replace.counter = 0  # type: ignore[attr-defined]
    updated = ROW.sub(replace, source)

    print(f"{pdf.name}: {len(pages)} pages; {len(rows)} index entries, {len(found)} located, "
          f"{len(changes)} with a different page")
    for key, old, new in changes:
        print(f"  {old or '-':>4} → {new:<4} {key}")
    for key in missing:
        print(f"  not found in the PDF (left unchanged): {key}")

    if args.check:
        return 1 if changes or missing else 0
    if changes:
        index_path.write_text(updated, encoding="utf-8")
        print(f"updated {index_path.relative_to(ROOT)}")
        # The combined Markdown embeds the index: regenerate it so the next export carries the new pages.
        subprocess.run([sys.executable, str(ROOT / "scripts" / "combinar_tfm_y_toc.py"), "--lang", args.lang],
                       check=True)
        print("export the PDF again in Typora and confirm with --check")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
