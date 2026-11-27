# ASN (Archive Serial Number) Cover Page Remover

The purpose of this script is to remove pages from a PDF document
that contain QR Codes with data in the format of ASNXXXXXXX.

This script is meant to be used as a [pre-consuption script for paperless-ngx](https://docs.paperless-ngx.com/advanced_usage/#pre-consume-script)

## Why
There are some documents that I did not want to add a sticker to, but still keep physical copies.
In order to automatically assign an ASN in paperless, I create ASN cover pages using [asn-pdf-generator](https://github.com/cmilam87/asn-pdf-generator). However, I did not want
this cover page to be a part of the digital document in paperless-ngx.

## Setup
No virtual environment is needed. The script only uses what the official paperless-ngx image already
ships (`poppler-utils`, `qpdf`, Pillow, zxing-cpp), so it keeps working when the image's Python version changes.

1. Create a folder for the scripts and mount it into the paperless container (e.g. at `/mnt/scripts`)
2. Copy `remove-asn-cover-page.sh`, `remove-asn-cover-page.py` and `remove-blank-pages.sh` into it
3. Make the shell script executable: `chmod +x remove-asn-cover-page.sh`

## Which pages are removed
A page is removed when it has a QR code matching `^ASN\d{7}$` **and** either:

- a second QR code reading `COVER-SHEET`, which [asn-pdf-generator](https://github.com/cmilam87/asn-pdf-generator)
  prints on every cover sheet. This works whether or not your scanner adds a text layer, or
- (older cover sheets without the marker) the page's text is mostly the `ASNXXXXXXX` string, at or above
  the text threshold (`0.80`). This needs the scanner to save a text layer.

A normal document page with an ASN sticker has no marker and plenty of other text, so it is kept.

## Blank page removal
Before looking for cover pages, `remove-asn-cover-page.sh` runs `remove-blank-pages.sh`, which drops pages whose
total ink coverage (Ghostscript `inkcov`, C+M+Y+K) is at or below `0.0005`. Useful for duplex scans of
single-sided paper. If every page is blank, the file is left alone.

Measured values for reference: scanned blank backs ~0.0001, a page with only a signature ~0.0006,
a page with one short line of text ~0.0002 (so a page with *only* a tiny line will be treated as blank).
Paperless stores the trimmed file, so err on the low side: a blank page left in is harmless, a removed
content page is gone.

Configure it with environment variables on the paperless container:

| Variable | Default | |
|---|---|---|
| `REMOVE_BLANK_PAGES` | `true` | set to `false` to skip blank-page removal |
| `BLANK_PAGE_THRESHOLD` | `0.0005` | ink coverage at or below which a page counts as blank |

If either step fails, it only logs a warning; the document is still consumed.

> Upgrading from the old venv setup (PyPDF2 + pyzbar)? Replace both files and delete the `venv` folder.
> paperless-ngx 3.x ships Python 3.14, so a venv built on the older image no longer works.

## Paperless Configuration
1. Set the `PAPERLESS_PRE_CONSUME_SCRIPT` to the full path of the bash script. This must be the full path including the script name. Example: `/mnt/scripts/remove-asn-cover-page.sh`
2. Set `PAPERLESS_CONSUMER_ENABLE_BARCODES` to true
3. Set `PAPERLESS_CONSUMER_ENABLE_ASN_BARCODE` to true