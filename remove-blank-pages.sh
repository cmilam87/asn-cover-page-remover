#!/usr/bin/env bash
# Remove blank pages from a PDF in place.
#
# A page is blank when its total ink coverage (C+M+Y+K, as measured by
# Ghostscript's inkcov device) is at or below the threshold. Scanned blank
# pages (e.g. the back of single-sided sheets in a duplex scan) usually
# measure about 0.0001. A page with a signature alone measures about
# 0.0006 and one short line of text about 0.0002, so keep the threshold low:
# a blank page left in is harmless, a content page removed is lost.
#
# If every page is blank, the file is left alone.
#
# Usage: remove-blank-pages.sh /path/to/document.pdf [threshold]
set -e -o pipefail
export LC_ALL=C

IN="$1"
THRESHOLD="${2:-0.0005}"

if [ -z "$IN" ] || [ ! -f "$IN" ]; then
  >&2 echo "Usage: remove-blank-pages.sh /path/to/document.pdf [threshold]"
  exit 1
fi

# One Ghostscript pass prints one "C M Y K CMYK OK" line per page, in order.
COVERAGE=$(gs -q -o - -sDEVICE=inkcov "$IN" | grep CMYK)
PAGES=$(pdfinfo "$IN" | grep -a '^Pages:' | tr -dc '0-9')

if [ "$(echo "$COVERAGE" | wc -l)" -ne "$PAGES" ]; then
  >&2 echo "inkcov reported $(echo "$COVERAGE" | wc -l) pages but the PDF has $PAGES; leaving the file alone"
  exit 1
fi

KEEP=$(echo "$COVERAGE" | awk -v t="$THRESHOLD" -v f="$IN" '
  { sum = $1 + $2 + $3 + $4 }
  sum > t { keep = keep (keep ? "," : "") NR; next }
  { printf "Ink coverage %.5f: removing blank page %d of %s\n", sum, NR, f > "/dev/stderr" }
  END { print keep }')

if [ -z "$KEEP" ]; then
  >&2 echo "every page looks blank; leaving the file alone"
elif [ "$KEEP" != "$(seq -s, 1 "$PAGES")" ]; then
  qpdf "$IN" --replace-input --pages . "$KEEP" --
fi
