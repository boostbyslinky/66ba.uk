#!/bin/bash
# Only upgrade the already commissioned Vigil app; no reinstall or configuration changes.
set -euo pipefail
cd "$(dirname "$0")"
[[ $EUID == 0 ]] || { echo "Run with sudo."; exit 1; }
[[ -f /opt/vigil/vigil.py && -d /opt/vigil/faces && -f /etc/vigil/config.json ]] || { echo "Existing installation/config required."; exit 1; }
current=$(python3 /opt/vigil/vigil.py version)
[[ "$current" == 0.1.7 || "$current" == 0.1.8 || "$current" == 0.1.9 ]] || { echo "Unexpected installed version: $current. No changes."; exit 1; }
[[ -f vigil.py && "$(python3 vigil.py version)" == 0.1.9 ]] || exit 1
for name in solar home battery grid fault bench-0 bench-50 bench-100; do
    [[ -s faces/$name.png ]] || { echo "Missing face: $name"; exit 1; }
done
systemctl is-active --quiet vudials.service || { echo "VU server not active; no changes."; exit 1; }
was_active=0
if systemctl is-active --quiet vigil.service; then was_active=1; fi
backup=$(mktemp -d /opt/vigil/.backup-0.1.9.XXXXXX)
cp -a /opt/vigil/vigil.py /opt/vigil/faces "$backup/"
committed=0
finish() {
    rc=$?
    trap - EXIT
    if [[ $committed == 0 ]]; then
        echo "Upgrade incomplete; restoring previous application and faces from $backup."
        systemctl stop vigil.service || true
        cp -a "$backup/vigil.py" /opt/vigil/vigil.py
        for name in bench-0 bench-50 bench-100; do
            if [[ ! -f "$backup/faces/$name.png" ]]; then rm -f "/opt/vigil/faces/$name.png"; fi
        done
        cp -a "$backup/faces/." /opt/vigil/faces/
        if [[ $was_active == 1 ]]; then
            systemctl start vigil.service || true
        else
            runuser -u vigil -- python3 /opt/vigil/vigil.py once || true
        fi
    fi
    exit "$rc"
}
trap finish EXIT
systemctl stop vigil.service
install -m 644 vigil.py /opt/vigil/vigil.py
install -m 644 faces/*.png /opt/vigil/faces/
runuser -u vigil -- python3 /opt/vigil/vigil.py check
runuser -u vigil -- python3 /opt/vigil/vigil.py once
if [[ $was_active == 1 ]]; then systemctl start vigil.service; fi
committed=1
printf 'Vigil 0.1.9 installed. Previous files saved at %s\n' "$backup"
if [[ $was_active == 0 ]]; then echo "Continuous service remains stopped; one real-data update completed."; fi
