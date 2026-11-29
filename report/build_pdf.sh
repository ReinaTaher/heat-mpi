#!/usr/bin/env bash
# Render report/report.html, report/summary.html and tasks/solutions.html to PDF with headless Chrome (macOS path).
cd "$(dirname "$0")/.."
CHROME=${CHROME:-"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"}
for f in report/report report/summary tasks/solutions; do
  rm -f $f.pdf
  "$CHROME" --headless=new --disable-gpu --no-pdf-header-footer --virtual-time-budget=15000 \
    --allow-file-access-from-files --print-to-pdf="$PWD/$f.pdf" "file://$PWD/$f.html" 2>/dev/null
  echo "$f.pdf: $(pdfinfo $f.pdf 2>/dev/null | grep Pages)"
done
