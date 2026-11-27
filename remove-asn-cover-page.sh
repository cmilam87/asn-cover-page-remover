#!/usr/bin/env bash
# Paperless-ngx pre-consume script: removes ASN cover pages.
# Paperless passes the working copy of the document in DOCUMENT_WORKING_PATH.
set -e -o pipefail

IN="$DOCUMENT_WORKING_PATH"

# Runs on the paperless-ngx image's own Python (no venv needed).
# A failure here only skips cover-page removal; the document is still consumed.
python3 /mnt/scripts/remove-asn-cover-page.py "$IN" 0.80 \
  || >&2 echo "WARNING: ASN cover-page removal failed; consuming document unchanged"
