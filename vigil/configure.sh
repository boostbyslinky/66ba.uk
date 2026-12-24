#!/bin/bash
set -euo pipefail
[[ $EUID == 0 ]] || { echo "Run: sudo bash configure.sh"; exit 1; }
python3 /opt/vigil/vigil.py configure
chown root:vigil /etc/vigil/config.json
chmod 640 /etc/vigil/config.json
runuser -u vigil -- python3 /opt/vigil/vigil.py check
echo 'Read-only check passed. Confirm actual readings and polarity against Home Assistant.'
echo 'Then: sudo systemctl enable --now vigil.service'
