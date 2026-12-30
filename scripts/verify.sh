#!/bin/sh
set -eu
export PATH
CDPATH='' cd -P "$(dirname "$0")/.."
exec python3 -I factory/gate.py "$@"
