# Changelog

## 0.1.8 — 2026-12-24
- Solar-only artwork geometry corrected against the measured 0/50/100% bench photographs.
- Mathematics, source selection and remaining faces unchanged.
- 42 automated tests passed; low-output reading provisionally verified on hardware (~0.3 kW). Further alignment checks pending.

## 0.1.7 — 2026-12-23
- Prefer NetZero, fall back to local gateway as a complete group.
- Solar midpoint 1.5 kW, full-scale 5 kW; shared artwork and runtime mapping.
- 42 automated tests passed. Deployed.

## 0.1.6 — 2026-12-23
- Added NetZero HA integration as secondary source using explicit cloud sample freshness.
- Single HA states request per cycle, complete-source selection and fault signalling.
- 37 tests passed; real fallback verified while local Powerwall data was unavailable.

## 0.1.5 — 2026-12-23
- Non-linear house demand artwork aligned using the physical bench photographs.
- Verified with ordinary load and oven test.

## 0.1.3–0.1.4 — 2026-12-23
- Bench testing and artwork refinement, including non-linear house demand range.

## 0.1.0–0.1.2 — 2026-12-23
- Initial Doohickey prototype renamed Vigil; four real HA telemetry mappings commissioned.
- Local source freshness and night-time zero handling.
- Initial services and configuration.

Earlier release packages were maintained separately. This repository starts from the verified 0.1.8 source rather than inventing Git history.
