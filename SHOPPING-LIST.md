# Doohickey / Vigil / Argus — hardware inventory and shopping list

Status: 28 December 2026. This is the bill of materials for reproducing the working energy observatory and the remaining kitchen installation work. No order has been placed.

## Core physical instruments (already commissioned)

| Qty | Item | Notes / status |
| --- | --- | --- |
| 1 | Streacom VU1 Hub | USB-connected instrument/hub |
| 3 | Streacom VU1 Dial | Companion instruments; four needles total |
| 1 | Raspberry Pi Zero 2 W | Argus, confirmed hardware; 64-bit Debian 13 |
| 1 | microSD card | Existing; 16–32 GB or larger high-endurance recommended for replacement |
| 1 | Suitable 5 V micro-USB Pi power supply | Existing; verify current rating and connector |
| 1 | USB OTG data adapter/cable | Pi Zero data port to the VU1 hub; use data-capable cable |
| As needed | VU1 interconnect cables / USB accessories | Use approved vendor cable arrangement; verify quantities against the existing kit |
| As needed | Powered USB hub | Only if required by observed power/port needs; existing arrangement to be checked |

The existing Pi, dials and cables should not be bought again to add the web wallboard. Home Assistant, NetZero and Octopus integrations are existing prerequisites, not new hardware. Upstream [VU-Server](https://github.com/SasaKaranovic/VU-Server) is used locally.

## Physical mounting — remaining work

- [ ] Four-wide under-cupboard panel or enclosure, designed around measured dial dimensions, mounting points and cable bend clearance.
- [ ] Mounting brackets / screws appropriate to the cupboard construction.
- [ ] Cable clips, trunking or sleeve, and strain relief.
- [ ] Accessible Pi/microSD mount with ventilation and access for servicing.
- [ ] Reuse existing power arrangement if suitable; no speculative mains wiring changes.

Confirm dimensions and finish before fabrication. Vintage industrial instrumentation, with restrained steampunk accents.

## Optional dedicated LG wallboard client

The existing LG browser can already be used directly. The alternative is a standalone Pi 2 Model B browser kiosk on the LG's HDMI input, with no wired Ethernet required.

| Qty | Item | Status / selection notes |
| --- | --- | --- |
| 1 | Raspberry Pi 2 Model B | Reuse if available; check actual board revision |
| 1 | USB Wi-Fi adapter | Required if using the Pi 2 wirelessly; select one with a Linux driver supported by the chosen Pi OS, compatible with the kitchen SSID |
| 1 | microSD card | 16–32 GB high-endurance recommended for kiosk OS, separate from Argus |
| 1 | HDMI cable (full-size HDMI at Pi end) | Connect Pi to LG; reuse if available |
| 1 | 5 V micro-USB supply suitable for Pi 2 and Wi-Fi dongle | Reuse suitable existing supply |
| 1 | Pi 2 case/mount | Optional if not already owned; ventilation and safe attachment |
| 1 | USB keyboard/mouse | Setup only; reuse or use existing remote management |

Do not buy another Pi or a wired network adapter unless the existing hardware proves unsuitable. The Pi 2 browser's 1080p performance, sustained rotation, Wi-Fi reliability, automatic kiosk startup and TV input behaviour still require on-device testing. The Pi 2 is a browser client only; the data collector and web server stay on Argus.

## Expenditure

- Previously recorded verified Pimoroni order subtotal: **£38.40** (not a reconciled whole-project total).
- Observatory Phase 1 and Phase 2: **£0 additional expenditure** (commissioning record).
- Complete original VU1/hardware costs, exact cable counts, enclosure dimensions and optional TV-client costs remain unverified. No fabricated prices or claims of stock; obtain current quotes before ordering.
