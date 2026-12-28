# Installation, operation and recovery

## Existing Argus

The web companion is a separate Python 3 standard-library process running as the existing Vigil service user. It uses the existing protected /etc/vigil/config.json, shares Vigil's entity and source-selection logic, and never writes energy settings. Use the existing SSH connection to Argus. No new packages, cloud credentials, reverse proxy, firewall rules, source-IP allowlist or authentication are required by this deployment.

Repository sync is not a deployment. The already working installation need not be changed. If recovering or upgrading it, inspect installed files, services, backup and configuration first.

### Local configuration

The repo version externalises the Octopus entity prefix to avoid committing meter-specific identifiers. In HA, find the actual Octopus electricity current-rate entity and remove its final `current_rate` to derive the prefix, including its trailing underscore. The related rate, standing charge and off-peak sensors must belong to the same meter. Keep the real prefix on Argus only:

```ini
# sudo systemctl edit argus-observatory
[Service]
Environment="OBS_OCTOPUS_RATE_PREFIX=sensor.octopus_energy_electricity_REPLACE_ME_"
```

Replace the placeholder before using. Without the correct value the Octopus tariff metrics will be unavailable; do not substitute invented rates. The commissioned installation originally has the prefix directly in its code. Remaining HA source names reflect the original installation, not generic discovery; consult Vigil configuration and verify each source on a different installation. Battery nominal capacity is 27 kWh; timezone Europe/London.

### Manual recovery / first installation of the companion

1. Ensure [Vigil](../vigil/docs/installation.md) is functioning and version 0.1.9 is installed (grid mapping matches web). Verify SSH, local HA telemetry and VU1 availability.
2. Before updating, take a root-only backup of the current /opt/argus-observatory directory, current service unit and /var/lib/argus-observatory/days.json if present. Do not copy the backups to Git.
3. From the repository's argus-observatory directory on Argus:

```sh
sudo install -d -m 755 /opt/argus-observatory
sudo install -m 644 observatory.py app.js index.html style.css wallboard.html wallboard.css wallboard.js analytics.html phase2.js phase2.css /opt/argus-observatory/
sudo install -m 644 argus-observatory.service /etc/systemd/system/argus-observatory.service
```

4. Configure the meter-prefix drop-in above. Retain the existing service account and state-directory ownership. Do not overwrite Vigil's live configuration or change any network settings.
5. Reload and start only the companion:

```sh
sudo systemctl daemon-reload
sudo systemctl enable argus-observatory
sudo systemctl restart argus-observatory
systemctl is-active argus-observatory vigil vudials
curl --fail http://127.0.0.1:8080/api/observatory
```

Check real telemetry, timestamps, tariff and coverage, all physical gauges, existing retained days and logs locally. The above procedure is documentation for recovery, not a newly executed clean-install test.

## Browser routes

Use the existing Argus LAN hostname with port 8080.

- / — dashboard and clickable instruments
- /wallboard — static full-screen TV wallboard
- /cycle — optional rotating presentations and display preferences
- /analytics?view=solar — focused analytics; also home, battery, grid, economics, almanac, overview
- /api/observatory — read-only current/summary data
- /api/observatory?profiles=1 — detailed recorder-backed profiles

The TV client is independent of the server. Test the Pi 2 browser on HDMI/Wi-Fi before committing to permanent kiosk mounting. Rotation, pixel shift, optional dimming and optional black resting mitigate persistent static imagery but do not guarantee panel protection.

## Tests

From the repo root:

```sh
(cd vigil && python3 -m unittest -v)
(cd argus-observatory && python3 test_phase2.py && node test_display.cjs)
```

Node is for development tests only. The tests use isolated, synthetic fixtures and never write to live devices. On Argus, verify_physical.py reads current telemetry and VU delivery status; it is not proof of physical needle movement. Keep its output private. For historical accuracy, observed gaps are excluded; preserve the archive.

## Rollback

Restore backed-up application files and service configuration if necessary. Restart only argus-observatory unless the Vigil version/face also changed. Preserve the current days.json by default. The original Phase 2 rollback is documented in [the commissioning record](README.md#rollback). The current repository recovery instructions have not been run on the live host.
