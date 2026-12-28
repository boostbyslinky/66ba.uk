# Installation and commissioning

## Existing commissioned installation (recommended)
Do not reinstall VU Server, recreate keys, change the network, or overwrite the live configuration to upgrade Vigil.

For an upgrade from 0.1.7 or 0.1.8 to 0.1.9 (or reinstall of 0.1.9), copy the project directory to Argus, change into the directory containing `upgrade.sh` and run:

```sh
sudo bash upgrade.sh
sudo -u vigil python3 /opt/vigil/vigil.py check
```

The script validates the installed version and VU server, backs up the previous application and faces, temporarily stops the service, checks real telemetry, applies one real-data update and restores the previous active/stopped state. It attempts rollback on failure; inspect output if rollback fails. It preserves the credentials and systemd units. It accepts 0.1.7, 0.1.8 or 0.1.9, not earlier versions. The repository-sync revision of the script was syntax-checked but not run against Argus; check the backup and grid face before deployment. See the [Observatory deployment notes](../../argus-observatory/INSTALL.md) if installing the web companion.

## New installation (manual recovery / reconstruction)

The original platform was Raspberry Pi Zero 2 W, 64-bit Debian 13 (trixie), systemd, and a USB FTDI serial bridge at /dev/ttyUSB0. The following documents the installation structure, not a tested clean-install script for a different platform. The exact upstream VU-Server commit on the deployed host has not yet been recorded in this repository; retrieve it before performing a reproducible rebuild.

1. On the existing host, record the VU-Server revision and verify serial access:
   ```sh
   sudo -u vudials git -C /var/lib/vudials/VU-Server rev-parse HEAD
   ls -l /dev/ttyUSB*
   ```
2. Install Git, Python 3, python3-venv and CA certificates. Create the system users and groups `vudials` (home /var/lib/vudials) and `vigil` (non-login). Grant only the VU user access to the actual serial-device group (plugdev or dialout on the observed platform); do not make the device world-writable.
3. Clone upstream [VU-Server](https://github.com/SasaKaranovic/VU-Server) into /var/lib/vudials/VU-Server as the VU user and check out the recorded tested commit. Create a Python virtual environment at .venv and install requirements.txt as that user. The original setup needed ruamel.yaml, not PyYAML; use the upstream config format for the checked-out revision. Set the server hostname to 127.0.0.1 and port to 5340 in config.yaml. Do not commit this configuration.
4. Copy `systemd/vudials.service` and `systemd/vigil.service` to /etc/systemd/system. The included units reflect the original deployment layout (verify against the host before replacing existing units).
5. Install the application and its faces from the checked-out project:
   ```sh
   sudo install -d -m 755 /opt/vigil /opt/vigil/faces
   sudo install -m 644 vigil.py /opt/vigil/vigil.py
   sudo install -m 644 faces/*.png /opt/vigil/faces/
   sudo install -d -m 750 -o root -g vigil /etc/vigil
   sudo systemctl daemon-reload
   sudo systemctl enable --now vudials.service
   ```
6. From the administration machine open a terminal for the SSH forward:
   ```sh
   ssh -N -L 5340:127.0.0.1:5340 argus
   ```
   Open http://127.0.0.1:5340/ in a browser. Discover all four dials, name each and create a dedicated application key. Record each physical UID locally. Connect the dials using the vendor's documented cabling instructions.
7. In Home Assistant configure actual working power, SOC and grid entities. Create a dedicated HA user and long-lived access token. Prefer verified HTTPS.
8. Use the included configuration example as a schema reference; edit the live values only on Argus, and save /etc/vigil/config.json with owner root, group vigil, mode 0640. Alternatively, `sudo bash configure.sh` provides the interactive original commissioning flow; it rejects stale readings, so it can fail for steady night-time solar. Do not use it to overwrite existing config. Verify the actual grid polarity against an unambiguous importing/exporting condition. NetZero source switching is enabled only for the four exact verified local entity mappings in the application, not arbitrary placeholders.
9. Run `sudo -u vigil python3 /opt/vigil/vigil.py check`. Only enable continuous telemetry after mappings, units, freshness and physical dial identity are confirmed:
   ```sh
   sudo systemctl enable --now vigil.service
   ```

Do not share tokens, key material, live config, backups or serial identifiers in Git or support logs.
