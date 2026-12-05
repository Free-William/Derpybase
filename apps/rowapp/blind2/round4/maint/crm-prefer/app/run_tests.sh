#!/bin/sh
# runs the original suite and every per-ticket suite; stops at the first failure
cd "$(dirname "$0")" || exit 1
node test.js >/tmp/crm_t_main.log 2>&1 || { tail -15 /tmp/crm_t_main.log; exit 1; }
tail -1 /tmp/crm_t_main.log
for f in tests/t*.js; do node "$f" >/tmp/crm_t_one.log 2>&1 || { cat /tmp/crm_t_one.log | grep -v '^  ok' ; exit 1; }; echo "$f: $(tail -1 /tmp/crm_t_one.log)"; done
