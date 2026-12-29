#!/bin/sh
set -e
cd "$1"
mkdir -p tmp-pdf
for f in D*.svg; do
 inkscape "$f" --export-area-page --export-text-to-path --export-filename="tmp-pdf/${f%.svg}.pdf" >/dev/null 2>&1
done
pdfunite tmp-pdf/D*.pdf drawings-A3.pdf
rm -r tmp-pdf
