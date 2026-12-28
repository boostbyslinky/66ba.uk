# Architecture and RECAR

```mermaid
flowchart LR
  PW[Powerwall local gateway] --> HA[Home Assistant]
  Cloud[Tesla cloud via NetZero integration] --> HA
  HA -->|HTTPS GET /api/states| V[Vigil on Argus]
  HA -->|HTTPS GET states and history| O[Argus Observatory]
  V -. shared source selection .-> O
  O -->|HTTP on LAN| TV[Browser / kitchen LG]
  V -->|Loopback VU API| S[VU Server]
  S -->|USB serial| H[VU1 Hub]
  H --> D[Four physical gauges]
```

**Requirements:** local display operation; reliable readings; physical readability; fixed scales; read-only Home Assistant access. No battery control or fabricated readings. Four-wide under-cupboard mounting is the physical goal.

**Expectations:** prefer a complete, valid NetZero snapshot; if invalid, use a complete, valid local gateway snapshot. Never mix groups. Return to NetZero automatically on recovery. If both are invalid, the dial indicates NO LIVE DATA in red and retains the previous needle position. Nominal poll interval is five seconds.

**Compromises:** NetZero is cloud-sourced and updates more slowly (roughly one minute in observed operation). Both integrations depend on Home Assistant. Its states response and the cloud sample timestamp are not guaranteed atomic. The local gateway peer-freshness heuristic allows unchanged readings when other verified states from the same gateway are fresh; this is not a proof of independent sensor freshness. Local and cloud SOC may differ. The VU API can report cached commands even when physical output is stuck.

**Adjustments:** local gateway connectivity was observed to be intermittent; NetZero became the preferred source in 0.1.7. Power values are normalised from W or kW to kW. Battery values remain actual reported percentages. NetZero timestamps older than 180 seconds or over 30 seconds ahead are rejected. Local timestamps normally have a 300-second age limit. The four local and cloud entity mappings are specific to the original 66BA installation; the source currently hard-codes the verified entity-name relationship to avoid switching to unrelated sensors. No credentials are in source. Generalising mappings is separate future work.

**Results:** live local and NetZero readings were verified during commissioning, along with automatic source selection. House demand geometry was adjusted against bench photos in 0.1.5 and tested with an oven load. Solar transfer function was revised in 0.1.7 and its artwork alignment corrected in 0.1.8; low sunlight (about 0.3 kW) gave a consistent physical indication. Higher-output alignment is still to be verified.

## Scale mapping
The face generator and runtime share the same scale function. Solar fraction is x/3 for 0–1.5 kW; 0.5 + (x−1.5)/7 for 1.5–5 kW. House fraction is x/4 for 0–2 kW; 0.5 + (x−2)/16 for 2–10 kW. Grid fraction is 0.5 + sign(x) × 0.25 × |x| for |x| ≤ 1 kW, and 0.5 + sign(x) × (0.25 + 0.25 × (|x|−1)/9) for 1–10 kW. Battery fraction is x/100. The runtime clamps to the endpoints for over-range values and rounds actuator position to integer percent; over-range uses amber illumination. No value is silently extrapolated.

## Security boundary
VU Server binds to 127.0.0.1:5340. Access the UI via SSH forwarding. Do not expose it to the LAN or internet. Service identities are separate: `vudials` owns the server and needs serial-device access; `vigil` reads a protected config and talks only to HA and loopback VU Server. Retain verified HTTPS for HA and use dedicated scoped credentials. No direct cloud credentials required on Argus.

## Hardware and costs
Raspberry Pi Zero 2 W, four VU1 gauges (one hub plus three dials), microSD, USB/power accessories and connecting cables. Verified Pimoroni order subtotal recorded as £38.40; full project expenditure has not been reconciled. No further purchases in releases 0.1.6–0.1.9 or Observatory Phase 2. See the [hardware inventory and shopping list](../../SHOPPING-LIST.md).
