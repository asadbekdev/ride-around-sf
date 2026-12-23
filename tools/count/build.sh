#!/bin/sh
# Builds public/oa-0.8.0.js, the visitor counter, from the pinned release of Open Analytics (MIT) and our patch. Only needed for a new release or a changed patch.
set -eu
cd "$(dirname "$0")"
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
git clone -q -c advice.detachedHead=false --depth=1 --branch v0.8.0 https://github.com/OpenLabs-so/openanalytics.git "$work"
test "$(git -C "$work" rev-parse HEAD)" = a07da7020810d3a975524daad2a544c9205ea65e
git -C "$work" apply "$PWD/site.patch"
../../node_modules/.bin/rolldown "$work/apps/tracker/src/browser.ts" --format iife --minify --platform browser --file "$work/out.js" >/dev/null
{ printf '/*! Open Analytics v0.8.0, changed for Ride Around SF: tools/count/site.patch\n'; cat "$work/apps/tracker/LICENSE"; printf '*/\n'; cat "$work/out.js"; } > ../../public/oa-0.8.0.js
