#!/usr/bin/env python3
"""Build glossary/komputeko-en-eo.txt from the Komputeko EN-EO scan on archive.org.

Source: https://archive.org/details/KomputekoENEO (Komputeko, https://komputeko.net, CC BY-SA 4.0).
The OCR plain text loses the column of each word, so this reads the DjVu XML word coordinates
and splits each line into EN, EO and EO alternativo by x position. Alternatives become entries
of their own. Rows without an EO term are skipped; obvious OCR slips (1/0, lpv4, ZlP) are fixed.

    python3 tools/make_komputeko_glossary.py [Komputeko-ENEO_djvu.xml]

Without an argument the XML is downloaded from archive.org.
"""
import html
import pathlib
import re
import sys
import urllib.request

URL = "https://archive.org/download/KomputekoENEO/Komputeko-ENEO_djvu.xml"
OUT = pathlib.Path(__file__).resolve().parent.parent / "glossary" / "komputeko-en-eo.txt"
EO_X, ALT_X, SAME_LINE = 780, 1540, 15
HEADER = ["# Komputeko EN→EO (komputika vortaro), https://komputeko.net – CC BY-SA 4.0",
          "# Fonto: https://archive.org/details/KomputekoENEO (OCR-teksto, aŭtomate konvertita"
          " per tools/make_komputeko_glossary.py)",
          "# Kolumnoj: angla · esperanta; alternativaj tradukoj kiel apartaj linioj"]


def rows(xml):
    for page in xml.split("<OBJECT")[1:]:
        words = sorted(((int(c.split(",")[3]), int(c.split(",")[0]), html.unescape(w))
                        for c, w in re.findall(r'<WORD coords="([^"]*)">([^<]*)', page)))
        lines = []
        for top, x, w in words:
            if lines and abs(top - lines[-1][0]) <= SAME_LINE:
                lines[-1][1].append((x, w))
            else:
                lines.append([top, [(x, w)]])
        for _, ws in lines:
            cols = ["", "", ""]
            for x, w in sorted(ws):
                c = 0 if x < EO_X else 1 if x < ALT_X else 2
                cols[c] = (cols[c] + " " + w).strip()
            yield cols


def ocr(s):
    s = re.sub(r"(?<![\w/])1/0(?![\w/])", "I/O", s)
    s = re.sub(r"\blp(v[46])", r"IP\1", s)
    return re.sub(r"(?<=[A-Z])l(?=[A-Z])|\bl(?=[A-Z])", "I", s)


def main():
    if len(sys.argv) > 1:
        xml = pathlib.Path(sys.argv[1]).read_text(encoding="utf-8")
    else:
        with urllib.request.urlopen(URL) as r:
            xml = r.read().decode("utf-8")
    seen, out, skipped = set(), [], 0
    for en, eo, alt in rows(xml):
        if not en or en == "EN" or "komputeko" in (en + eo).lower() or en.startswith("Pagina"):
            continue
        if not eo:
            skipped += 1
            continue
        en = ocr(en)
        for tgt in (ocr(eo), ocr(alt)):
            if tgt and (en, tgt) not in seen:
                seen.add((en, tgt))
                out.append(f"{en}\t{tgt}")
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text("\n".join(HEADER + out) + "\n", encoding="utf-8")
    print(f"{OUT}: {len(out)} entries, {skipped} rows without EO skipped")


if __name__ == "__main__":
    main()
