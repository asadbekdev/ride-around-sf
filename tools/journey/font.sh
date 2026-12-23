#!/bin/sh
# The typeface: Commissioner (OFL), flared cut, only the weight axis and the letters we use. Needs uv.
# sh tools/journey/font.sh <folder to work in>
set -e; W=${1:?work folder}; OUT=$(cd "$(dirname "$0")/../../public/journey" && pwd); mkdir -p "$W"; cd "$W"
[ -f C.ttf ] || curl -sSfL -A font-fetch -o C.ttf "https://raw.githubusercontent.com/google/fonts/main/ofl/commissioner/Commissioner%5BFLAR,VOLM,slnt,wght%5D.ttf"
R="uv run -q --no-project --with fonttools --with brotli"
$R fonttools varLib.instancer C.ttf FLAR=100 VOLM=70 slnt=0 wght=300:400:800 -o D.ttf
$R pyftsubset D.ttf --unicodes="U+0020-007E,U+00A0,U+00A9,U+00B0,U+00B7,U+00D7,U+00E0-00F6,U+00F8-00FC,U+2013,U+2014,U+2018,U+2019,U+201C,U+201D,U+2022,U+2026,U+2190-2193,U+2212" --layout-features=kern,liga,calt,ccmp,locl,tnum,pnum,case --flavor=woff2 --output-file="$OUT/commissioner.woff2"
ls -la "$OUT/commissioner.woff2"
