# Argus Energy Observatory

**Phase 2 — 27 December 2026**

Argus is the local web companion to [Vigil](../vigil/README.md): live gauges, energy flow, historical charts, seven focused analytical views and a browser-local cycling TV mode. It is a display only. See [installation and recovery](INSTALL.md) and the [hardware shopping list](../SHOPPING-LIST.md).

## Repository synchronisation — 28 December 2026
The source was recovered from the working Codex Phase 2 workspace on Hermes. The installer/service template comes from Phase 1 after removal of the application allowlist. The Octopus meter-specific entity prefix has been externalised as OBS_OCTOPUS_RATE_PREFIX for this repository; set it locally before installing. No live config, private meter identifiers, household telemetry captures, backup files or device UIDs are included. Existing application-specific entity names are retained (internal repository). The grid face was recreated from the previous artwork and the verified Phase 2 ticks, not copied from the current device. This sync ran 43 Vigil unit tests, the analytics/scales integration test, JS syntax checks and the cycling-display test successfully. SSH was unavailable in this session, so the live deployed files could not be byte-compared and no live service or host configuration changed. The commissioning record below describes the earlier verified deployment, not new on-device tests.

## Commissioning record
2026-12-26, 66BA / Doohickey

## RECAR
- Requirements: companion web display, live energy, storage and tariff context, historical chart, daily/weekly/monthly/yearly almanac, health, no settings changes.
- Expectations: actual HA telemetry, lightweight local service, no new database, retain Vigil and the four VU1 instruments.
- Compromise: HA local Powerwall entities currently unavailable. Existing Vigil 0.1.8 prefers fresh NetZero via HA and falls back to local Powerwall; Observatory imports that selection routine without altering Vigil. Historical energy is estimated from NetZero recorder power only; coverage is exposed, gaps omitted. No verified solar forecast or paid export telemetry exists. No forecast or export earnings are invented.
- Adjustments: actual Argus model confirmed Raspberry Pi Zero 2 W, Debian 13, 415 MiB reported RAM. Standalone Python stdlib server, separate service, vanilla web assets, archived daily aggregates in a small JSON file (not a database). History refreshed every 5 minutes and live reads every 15 seconds; backfills ten preceding days as available. HTTPS is used to HA, browser interface is HTTP on local network only.
- Results: all three services active; four VU1 UIDs found, UI rendered on Hermes, real HA readings and charts verified. Recorder available from part of Dec 23. No spend incurred, no packages installed and no HA, Powerwall, Vigil, VU1 or firewall configuration changed.

## Deployment
URL: http://argus:8080/
Files: /opt/argus-observatory/
Unit: /etc/systemd/system/argus-observatory.service, enabled at boot.
State: /var/lib/argus-observatory/days.json.
The service runs as the existing vigil account to reuse its existing HA and VU credentials; credentials remain in /etc/vigil/config.json and never reach the browser. Uses only GET to HA and VU dial list; HTTP server has no control routes.
Network access is governed by the existing 66BA UniFi network and firewall policy. There is no application-level source IP allowlist, authentication or browser TLS; no firewall or DNS changes have been made. Do not add application-level network restrictions unless Wil explicitly requests them.
Check: systemctl status argus-observatory; journalctl -u argus-observatory; curl http://127.0.0.1:8080/api/observatory
Rollback: sudo systemctl disable --now argus-observatory. Existing instrumentation continues running.

## Calculations and limitations
- Stored kWh = SOC × nominal 27 kWh, usable kWh above HA reserve; time until reserve assumes unchanged house load, no new generation or losses.
- Historical power step-integrated only if NetZero source timestamp is within 180s; history charts use 5-minute samples. Positive grid = import, positive battery power = discharge. Coverage is against calendar time to now; not whole period when partial. Daily JSON rollups retained beyond HA recorder retention.
- Energy import estimate uses HA current-rate history; excludes standing charge, free-hour credits, adjustments and export credits. Previous day supplier cost displayed separately.
- Estimated grid-to-home is grid import less charge, capped by house load. Estimated solar retained unavailable where simultaneous battery discharge and export creates ambiguity. These aren't exact source-attributed flows.
- Approximate round-trip efficiency uses a historical complete day with similar initial/final SOC (within 2 percentage points), charging >=5 kWh, >98% coverage, and discharge <= charge. Does not correct for residual SOC or metering uncertainty.
- Outstanding: local Powerwall integration unavailable (existing issue); actual solar forecast, export revenue, TLS and auth for browser, broader mode support, longer historical import/archival, and cross-VLAN/mobile testing.

## 2026-12-26 — gauge scale alignment
Web generation and load gauges use Vigil 0.1.8's piecewise-linear scale and identical major/minor graduations: solar 0–1.5 kW and 1.5–5 kW each take half the sweep; load 0–2 kW and 2–10 kW each take half. Digital readings remain exact to the displayed precision and above-scale values are flagged. Battery/grid scales unchanged. Static frontend update only; no service restart or instrument writes.

## 2026-12-26 — network access correction
At Wil’s instruction, removed the redundant application-level source-IP allowlist and systemd OBS_ALLOW setting. Existing 66BA network controls remain authoritative. No firewall, DNS, HA, Powerwall or Vigil changes. Observatory restarted only.

## 2026-12-26 — wallboard mode
- Added /wallboard for a 16:9 TV with a full viewport layout; a Full screen button uses the browser fullscreen API when supported. Dashboard and Wallboard links are reciprocal. Narrow/portrait screens scroll naturally.
- Reuses existing gauge rendering, Vigil source selection, recorder history and almanac. Displays four instruments, flow, 24-hour power and SOC, storage/headroom, time to next cheap rate, current and 30-minute mean load autonomy, tariff, efficiency, today totals, period totals and system health. Added read-only Ohme status/power and recent weather-station solar irradiance to the same HA state response. No additional HA polling, control routes, subscriptions or network restrictions. Forecast/export revenue remain unverified.
- The 30-minute mean uses >=4 valid five-minute recorder samples and is a conditional estimate, not a forecast. Cost figures exclude standing charge and adjustments; estimated round-trip and self-sufficiency use existing method. Coverage shown for all periods.
- Observatory-only restart to add static routes. No changes to Vigil, gauges, Powerwall, HA, UniFi or DNS. £0 expenditure.

## 2026-12-27 — Observatory Phase 2 / RECAR

### Requirements and expectations
Implemented Wil's supplied Phase 2 brief over the existing Hermes → Argus SSH alias. Preserve real telemetry, history, read-only energy operation, existing network access and the four physical instruments. Vintage industrial instruments, midnight blue and muted gold; plain Python and JavaScript, no dependencies added to the deployed app.

### Compromises and adjustments
- Reuse the HA NetZero recorder and existing Vigil source selection. Local Powerwall was available in the commissioning snapshot; NetZero remains the selected fresh source. No HA, NetZero, Octopus, Powerwall settings, firewall, authentication or network changes.
- Calendar daily/weekly/monthly/annual totals show observed coverage. First archive date is 2026-12-23 (partial), then Dec 24–27. Do not interpret annual totals as an annual extrapolation. Detailed profiles are recorder-backed and memory-cached for at most eleven days; daily aggregates survive recorder expiry and service restarts. Backfill reloads profiles after restart; it cannot reconstruct data outside recorder retention. Never replace a stronger daily aggregate with substantially depleted recorder coverage.
- New historical tariff buckets use the recorder's actual Octopus off-peak binary state (cheap/peak/unknown), not guessed clock windows. Peak import/export, tariff-period consumption and import cost are recalculated where history permits. Unknown periods stay separate. Tariff cost is only populated where a recorded rate exists.
- Battery projection assumes current demand, no solar/grid charge or losses and nominal 27 kWh capacity; SOC projection may fall below the configured reserve, whereas autonomy is above reserve. Equivalent full cycles are observed discharge/27 kWh, not lifetime cycles. Approximate round-trip efficiency retains the nearly matched full-day method.
- Solar retention/self-consumption remains an estimate and is unavailable during ambiguous battery/export attribution. Live weather irradiance is displayed, but historical correlation is withheld without verified freshness pairing. Battery arbitrage and solar savings are not independently attributable with the present flow history; their views explicitly say so. The all-grid comparison uses contemporaneous rates and is affected by changes in stored battery energy.
- Today's cost adds one current standing charge to observed import energy cost. Historical calendar costs exclude standing charges, supplier adjustments, free-session credits and export revenue; no verified export-payment tariff is invented.
- Display protection reduces persistent static content; it cannot guarantee protection against panel ageing. Optional dimming changes browser content luminance, not the television's hardware brightness. Rest blacks the browser viewport, not the TV power state.

### Architecture and changed files
- `vigil.py` 0.1.9: symmetric piecewise grid mapping. Positions at −10/−1/0/+1/+10 kW are 0/25/50/75/100%. Solar and house mappings unchanged; battery remains linear. `make_faces.py` generates only the grid face using the existing physical geometry, with nonlinear labelled ticks and minor graduations. Only `/opt/vigil/vigil.py` and `/opt/vigil/faces/grid.png` changed for instrumentation. Existing actuator rounding is 1% travel. Digital values retain actual readings.
- `observatory.py`: additive `/analytics`, `/cycle` and asset routes; tariff-period integration, import/export peaks, on-demand historical profiles (`/api/observatory?profiles=1`). Same collector intervals: live 15 seconds, history 5 minutes; no new collector or database. No energy control endpoints.
- `app.js`: nonlinear grid needle and ticks; keyboard/click navigation from each gauge. `style.css`: focus/cursor cues. `index.html`, `wallboard.html`: navigation links. Existing static wallboard remains at `/wallboard`.
- New `analytics.html`, `phase2.js`, `phase2.css`: seven focused presentations, live polling without page reload, manual view selection, pause/resume, next/previous, browser-local preferences, optional full-screen request. `/cycle` defaults to a 60-second rotation across all views. Historical profile payload is excluded from TV polling (approximately 21 KB observed versus 157 KB with profiles).
- Screen preferences: 3-pixel shifts once a minute, low-luminance TV palette, controls hide after six idle seconds, optional UK-local overnight dimming, optional periodic black rest and input wake. Dimming/rest disabled by default; pixel shift enabled. Rotation waits while settings are open. Preferences use `argus.display.v2` in localStorage; denied storage falls back to session defaults. Touch/keyboard/mouse controls supported.

### Results and validation
- Backup captured before changes: `/var/backups/argus-phase2-20261227/` (mode 0700), containing the complete original observatory directory, `vigil.py`, faces and `days.json`. No secrets copied to the browser or documentation. Historical days remain present after deployment.
- Python integration/scaling tests pass: scale endpoints, monotonicity, symmetric grid travel; known-energy integration, recorded rate cost, tariff buckets, peaks, no-data and 180-second timestamp expiry. JavaScript parses successfully. Automated display-clock tests pass: included-view rotation, pause/resume, previous, black-rest start/end, wake, idle control hiding, pixel shift and UK overnight dimming. Test-only fixtures are isolated and never used as telemetry.
- Real tariff subtotals reconcile with the daily imported energy and household consumption. Live NetZero readings, source freshness and all four detected dials verified after deployment. The battery server position was 83%, matching 82.85% telemetry after actuator rounding; value/image updates were no longer pending and no dial was flagged unresponsive. This verifies server delivery state, not a new visual/photographic calibration of the physical needle.
- One necessary Vigil restart loaded the new runtime scale, no VU service restart or hardware disconnect. Observatory-only restarts loaded backend additions. All three services active afterward.
- Browser checks on Hermes: all seven TV views fit 1920×1080 (measured footer bottoms 743–1021 px, width 1920); responsive layout and grid-gauge click-through at 390×844; manual selection, historical date profile rendering, automatic rotation, saved preferences across reload, dimming, actual pixel shifts and idle controls. No page console errors in the checked final views. Full-screen request is rejected by the embedded test browser and falls back to “Use browser full screen”; fullscreen on the actual LG/browser remains to be verified. Rest timer verified by automated clock tests rather than prolonged physical-TV observation.
- Deployed routes returned HTTP 200. Local Argus static-response timings observed approximately 3–63 ms; these are server timings, not client frame-rate measurements. Plain SVG, no heavy animation, no external fonts/services/frameworks. Actual LG television and Raspberry Pi 2 browser performance/long-duration soak are not measured in this commissioning session.
- Test helpers and this commissioning record are saved with the deployed project. Code/repository-recoverable results are kept here rather than duplicated into Notion memory.

### URLs
- Main: http://argus:8080/
- Cycling TV: http://argus:8080/cycle
- Static TV: http://argus:8080/wallboard
- Analytics: http://argus:8080/analytics?view=solar (also `home`, `battery`, `grid`, `economics`, `almanac`, `overview`).

### Rollback
Run over SSH. Stop only the observatory while restoring its application files. Keep current historical data by default:

```
sudo systemctl stop argus-observatory
sudo cp -a /var/backups/argus-phase2-20261227/argus-observatory/. /opt/argus-observatory/
sudo cp -a /var/backups/argus-phase2-20261227/vigil.py /opt/vigil/vigil.py
sudo cp -a /var/backups/argus-phase2-20261227/faces/grid.png /opt/vigil/faces/grid.png
sudo systemctl restart vigil
sudo systemctl start argus-observatory
systemctl is-active argus-observatory vigil vudials
```

The previous Python backend ignores additive archive keys. Do not restore the old `days.json` unless deliberately recovering a damaged archive, because doing so discards new observations. New unreferenced assets can remain harmlessly on disk. To reset this browser's display preferences, use browser site storage controls or edit Display settings; no server setting changes are required.
