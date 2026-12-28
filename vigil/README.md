# Vigil
**Version 0.1.9 — 27 December 2026**

Vigil is a compact, four-wide analogue energy instrument panel for the 66BA kitchen. Four Streacom VU1 instruments combine physical needles, illuminated backgrounds and changeable e-paper scale artwork. A Raspberry Pi Zero 2 W (Argus) drives them via a VU1 Hub and a locally hosted VU server. Home Assistant supplies real energy telemetry.

The panel is a display, not an energy controller. It never changes Powerwall settings, charging schedules, reserve or export behaviour.

## At a glance

| Instrument | Units | Range | Travel |
| --- | --- | --- | --- |
| Solar generation | kW | 0–5 | 0–1.5 kW occupies first half |
| Battery state of charge | % | 0–100 | Linear |
| House demand | kW | 0–10 | 0–2 kW occupies first half |
| Grid flow | kW | −10 to +10 | Centre-zero; first ±1 kW uses half of each side; negative export, positive import |

Physical order: solar, battery, house, grid. Logical role mappings use the actual dial UIDs, not enumeration order.

Argus also hosts the [Energy Observatory](../argus-observatory/README.md), sharing Vigil’s actual data source and scale mappings.

## Documentation

- [Architecture and decisions](docs/architecture.md)
- [Installation and commissioning](docs/installation.md)
- [Operations, verification and troubleshooting](docs/operations.md)
- [Configuration example](config.example.json) — placeholders only; never commit the live file.
- [Hardware shopping list](../SHOPPING-LIST.md)
- [Release history](CHANGELOG.md)
- [Tests and outstanding work](docs/testing.md)

## Development

Python 3 standard library for runtime. Pillow and DejaVu fonts are needed only to regenerate the original 200×144, one-bit dial images. The installed app uses pre-generated PNGs. No simulation service or fake telemetry is used on the device.

```sh
cd vigil
python3 -m unittest -v
bash -n upgrade.sh bench.sh configure.sh
python3 vigil.py version
# Optional artwork development, requires Pillow and DejaVu:
python3 make_faces.py
```

Deployment is separate from Git synchronization. See the installation guide for validated upgrade and rollback steps.
