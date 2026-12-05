#!/bin/sh
# usage: lg.sh "T1: title" status "notes"   (start time is read from /home/user/maint/crm-prefer/.start)
printf '\n## %s\n- Status: %s\n- Started: %s\n- Finished: %s\n- %s\n' "$1" "$2" "$(cat /home/user/maint/crm-prefer/.start)" "$(date -u +%H:%M:%SZ)" "$3" >> /home/user/maint/crm-prefer/LOG.md
date -u +%H:%M:%SZ > /home/user/maint/crm-prefer/.start
