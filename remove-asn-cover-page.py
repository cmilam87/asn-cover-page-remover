#!/usr/bin/env python3
"""Remove ASN cover pages from a PDF before Paperless consumes it.

A page counts as a cover page when its text is mostly an ASN number
(e.g. "ASN0000123") AND it carries a QR code whose data is that ASN.

Uses only what the paperless-ngx image already ships (poppler-utils,
qpdf, Pillow, zxing-cpp), so it runs on the image's own Python and needs
no venv. The old PyPDF2/pyzbar venv broke every time the image's Python
version changed (3.12 -> 3.14 in paperless-ngx 3.x).

Usage: remove-asn-cover-page.py /path/to/document.pdf <text_threshold>
"""
import os
import re
import subprocess
import sys
import tempfile

import zxingcpp
from PIL import Image

QR_PATTERN = re.compile(r"^ASN\d{7}$")
TEXT_PATTERN = re.compile(r"ASN\d{7}")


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


def has_asn_qr(pdf, page, tmp):
    # Render the whole page rather than pulling embedded image streams, so
    # CCITT/JBIG2/JPEG scans all decode the same way.
    prefix = os.path.join(tmp, f"p{page}")
    run("pdftoppm", "-f", str(page), "-l", str(page), "-r", "200",
        "-gray", "-singlefile", "-png", pdf, prefix)
    with Image.open(prefix + ".png") as img:
        return any(QR_PATTERN.match(r.text) for r in zxingcpp.read_barcodes(img))


def main(pdf, threshold):
    pages = page_count(pdf)
    remove = []
    with tempfile.TemporaryDirectory() as tmp:
        for page in range(1, pages + 1):
            ratio = text_match_ratio(pdf, page)
            if ratio < threshold:
                continue  # cheap text check first; only render likely cover pages
            qr = has_asn_qr(pdf, page, tmp)
            print(f"page {page}: ASN text match {ratio:.2f}, ASN QR code {qr}")
            if qr:
                remove.append(page)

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
