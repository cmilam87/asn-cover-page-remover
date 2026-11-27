#!/usr/bin/env bash
# Paperless-ngx pre-consume script (PAPERLESS_PRE_CONSUME_SCRIPT).
# Paperless passes the working copy of the document in DOCUMENT_WORKING_PATH.
#
#   1. Removes blank pages (set REMOVE_BLANK_PAGES=false to skip,
#      BLANK_PAGE_THRESHOLD to tune; default 0.0005 ink coverage).
#   2. Removes ASN cover pages.
#
# Either step failing only skips that step; the document is still consumed.
set -o pipefail

IN="$DOCUMENT_WORKING_PATH"
SCRIPTS="$(dirname "$(readlink -f "$0")")"

if [ "${REMOVE_BLANK_PAGES:-true}" = "true" ]; then
  bash "$SCRIPTS/remove-blank-pages.sh" "$IN" "${BLANK_PAGE_THRESHOLD:-0.0005}" \
    || >&2 echo "WARNING: blank-page removal failed; continuing with all pages"
fi

# Runs on the paperless-ngx image's own Python (no venv needed).
python3 "$SCRIPTS/remove-asn-cover-page.py" "$IN" 0.80 \
  || >&2 echo "WARNING: ASN cover-page removal failed; consuming document unchanged"
