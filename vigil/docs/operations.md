# Operations and recovery

All examples run on Argus unless prefixed with SSH.

```sh
python3 /opt/vigil/vigil.py version
sudo systemctl is-active vudials vigil
sudo systemctl is-enabled vudials vigil
sudo -u vigil python3 /opt/vigil/vigil.py check
sudo journalctl -u vigil -n 50 --no-pager
```

`check` prints the selected source, sample age/reason, actual HA entity, measured value and commanded travel. It does not move needles. `once` performs a real-data update; stop continuous operation first to avoid competing writers. Run `run` only through the service for normal operation.

### VU server UI
From Hermes: `ssh -N -L 5340:127.0.0.1:5340 argus`; open http://127.0.0.1:5340/. Close the tunnel when no longer needed.

### Fault finding
- NETZERO preferred: expected when its timestamp and all four values are valid.
- LOCAL: NetZero invalid or unavailable and complete local group valid.
- FAULT: no valid group or HA connection unavailable. Investigate HA connectivity, TLS, permissions and data timestamp. A steady zero is legitimate when fresh.
- Needle mismatch: compare actual selected HA reading, commanded integer travel, artwork and physical needle. Server's status may be cached; it is not proof of mechanical motion. Inspect physical response before making calibration changes.
- Missing gauges: check USB enumeration, VU server logs and physical cabling. Do not use factory reset as a first resort.
- Bench mode: `sudo bash bench.sh` from the matching version, in an interactive terminal. It pauses the service, explicitly displays NOT LIVE at 0/50/100%, restores real data and restores service state on exit. It is not a normal telemetry source.

### Backups
Create a root-only backup on the host, including live config (contains secrets), artwork, application and service definitions. Never upload this archive to Git.

```sh
sudo sh -c 'umask 077; mkdir -p /var/backups/vigil; tar -C / -czf /var/backups/vigil/vigil-backup.tar.gz etc/vigil opt/vigil/vigil.py opt/vigil/faces etc/systemd/system/vigil.service etc/systemd/system/vudials.service'
```

### Rollback
Use the exact backup directory printed by upgrade.sh. Stop vigil.service, restore vigil.py and the faces from that directory, verify with check, then restore the previous service state. No HA or VU credentials need changing. If returning to a stopped state, use one real-data update to restore the physical display. Validate both logical and physical behaviour.

Infrastructure note: retain the existing authorised network placement and firewall configuration. Host-level monitoring does not prove the telemetry or display is healthy.
