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
2. Copy `remove-asn-cover-page.sh` and `remove-asn-cover-page.py` into it
3. Make the shell script executable: `chmod +x remove-asn-cover-page.sh`

A page is removed when its text is mostly an `ASNXXXXXXX` string (text threshold `0.80`) **and** it
carries a QR code whose data matches `^ASN\d{7}$`.

> Upgrading from the old venv setup (PyPDF2 + pyzbar)? Replace both files and delete the `venv` folder.
> paperless-ngx 3.x ships Python 3.14, so a venv built on the older image no longer works.

## Paperless Configuration
1. Set the `PAPERLESS_PRE_CONSUME_SCRIPT` to the full path of the bash script. This must be the full path including the script name. Example: `/mnt/scripts/remove-asn-cover-page.sh`
2. Set `PAPERLESS_CONSUMER_ENABLE_BARCODES` to true
3. Set `PAPERLESS_CONSUMER_ENABLE_ASN_BARCODE` to true