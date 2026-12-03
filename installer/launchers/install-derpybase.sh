#!/bin/sh
# Run me on Linux: double-click and choose "Run in terminal", or type: sh install-derpybase.sh
cd "$(dirname "$0")" || exit 1
exec sh "./DERPYBase/installer/install.sh" --source "$(pwd)/DERPYBase" "$@"
