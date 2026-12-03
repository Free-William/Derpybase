#!/bin/sh
# Double-click me on a Mac. (First time: right-click > Open, because I was downloaded.)
cd "$(dirname "$0")" || exit 1
sh "./DERPYBase/installer/install.sh" --source "$(pwd)/DERPYBase" "$@"
status=$?
[ $status -ne 0 ] && { printf '\nSomething stopped the install (see above). Press Return to close.'; read -r _; }
exit $status
