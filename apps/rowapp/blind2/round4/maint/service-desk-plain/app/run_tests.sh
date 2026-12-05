#!/bin/sh
# Runs the original smoke test and every per-ticket test. Exits non-zero on the first failure.
set -e
cd "$(dirname "$0")"
node test.js
for f in tests/t*.js; do node "$f"; done
