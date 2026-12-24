#!/bin/bash
# Explicitly labelled bench test only; restore real-data display when finished.
set -euo pipefail
[[ $EUID == 0 ]] || { echo "Run with sudo."; exit 1; }
[[ "$(python3 /opt/vigil/vigil.py version)" == 0.1.8 ]] || { echo "Install 0.1.8 first."; exit 1; }
[[ -t 0 && -t 1 ]] || { echo "Use an interactive terminal (ssh -t)."; exit 1; }
was_active=0
if systemctl is-active --quiet vigil.service; then was_active=1; fi
finish() {
    rc=$?
    trap - EXIT
    if [[ $was_active == 1 ]]; then systemctl start vigil.service || rc=1; fi
    exit "$rc"
}
trap finish EXIT
systemctl stop vigil.service
runuser -u vigil -- python3 /opt/vigil/vigil.py bench
