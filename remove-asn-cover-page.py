#!/usr/bin/env python3
"""Remove ASN cover pages from a PDF before Paperless consumes it.

A page is an ASN cover page when it carries a QR code with an ASN
(e.g. "ASN0000123") AND either:

  * a second QR code reading COVER_MARKER ("COVER-SHEET"), which
    asn-pdf-generator prints on every cover sheet, or
  * (older sheets without the marker) text that is mostly the ASN string,
    at or above the text threshold. This needs the scanner to have added
    a text layer.

Pages with an ASN sticker but no marker (real document pages) are kept.

Uses only what the paperless-ngx image already ships (poppler-utils,
qpdf, Pillow, zxing-cpp), so it runs on the image's own Python with no venv.

Usage: remove-asn-cover-page.py /path/to/document.pdf <text_threshold>
"""
import os
import re
import subprocess
import sys
import tempfile

import zxingcpp
from PIL import Image

ASN_PATTERN = re.compile(r"^ASN\d{7}$")
TEXT_PATTERN = re.compile(r"ASN\d{7}")
# Must not start with the ASN prefix, or Paperless would try to read it as an ASN.
COVER_MARKER = "COVER-SHEET"
RENDER_DPI = "150"


def run(*cmd):
    return subprocess.run(cmd, capture_output=True, text=True, check=True).stdout


def page_count(pdf):
    m = re.search(r"^Pages:\s+(\d+)", run("pdfinfo", pdf), re.M)
    return int(m.group(1))


def text_match_ratio(pdf, page):
    # Share of the page's (whitespace-stripped) text that is the ASN string.
    text = re.sub(r"\s", "", run("pdftotext", "-f", str(page), "-l", str(page), pdf, "-"))
    m = TEXT_PATTERN.search(text)
    return len(m.group(0)) / len(text) if m else 0.0


def page_barcodes(pdf, page, tmp):
    # Render the whole page rather than pulling embedded image streams, so
    # CCITT/JBIG2/JPEG scans and vector-drawn codes all decode the same way.
    prefix = os.path.join(tmp, f"p{page}")
    run("pdftoppm", "-f", str(page), "-l", str(page), "-r", RENDER_DPI,
        "-gray", "-singlefile", "-png", pdf, prefix)
    with Image.open(prefix + ".png") as img:
        return {r.text for r in zxingcpp.read_barcodes(img)}


def is_cover_page(pdf, page, threshold, tmp):
    codes = page_barcodes(pdf, page, tmp)
    asns = sorted(c for c in codes if ASN_PATTERN.match(c))
    if not asns:
        return False
    if COVER_MARKER in codes:
        print(f"page {page}: {asns[0]} with cover marker")
        return True
    ratio = text_match_ratio(pdf, page)
    if ratio >= threshold:
        print(f"page {page}: {asns[0]}, no marker, text match {ratio:.2f} (older cover sheet)")
        return True
    print(f"page {page}: {asns[0]} but no marker and text match {ratio:.2f}; keeping (ASN sticker?)")
    return False


def main(pdf, threshold):
    pages = page_count(pdf)
    with tempfile.TemporaryDirectory() as tmp:
        remove = [p for p in range(1, pages + 1) if is_cover_page(pdf, p, threshold, tmp)]

    if not remove:
        print("no ASN cover page found")
        return

    keep = [p for p in range(1, pages + 1) if p not in remove]
    if not keep:
        print("every page looks like an ASN cover page; leaving the file alone")
        return

    run("qpdf", pdf, "--replace-input", "--pages", ".", ",".join(map(str, keep)), "--")
    print(f"removed ASN cover page(s): {remove}")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        print("Usage: remove-asn-cover-page.py /path/to/document.pdf <text_threshold>")
        sys.exit(1)
    main(sys.argv[1], float(sys.argv[2]))
