# Testing and backlog

## Automated
Run `python3 -m unittest -v` from vigil/. The 43 tests cover unit conversion, bounds, mapping and monotonicity, grid polarity, timestamp validation, whole-source preference/fallback/recovery, HTTP transport contract, VU write contract and explicit bench safety. Test fixtures are not deployed telemetry. No HA token or VU device is needed for the unit suite.

The repository sync on 2026-12-28 ran all 43 successfully, including the new grid-scale symmetry/endpoints test. Phase 2 analytics and display-clock tests also passed. See the [Argus commissioning record](../../argus-observatory/README.md#results-and-validation). The updated upgrade script was syntax-checked only.

## Physical commissioning evidence
| Check | Result |
| --- | --- |
| Four gauges detected and mapped | Verified |
| Live HA local telemetry | Verified; intermittent availability |
| NetZero fallback during gateway outage | Verified |
| NetZero primary selection | Verified |
| House scale / ordinary load and oven | Verified approximately |
| Solar 0.28 kW → 9% command | Verified |
| Revised solar low output near 0.3 kW | Provisionally verified against NetZero |
| Solar mid/high physical alignment | Pending |
| Battery and grid precision across range | Pending; Dec 27 battery VU command matched telemetry, but actual movement was not independently measured |
| VU command delivery after cached status mismatch | Intermittent issue, cause unresolved |
| Fresh installation from current source | Not tested |
| Long-duration reliability | Pending |

All four physical bench positions were photographed for 0%, 50%, 100%; grid needle did not follow all steps until separately addressed. Do not assume the old grid bench was valid. Solar projected pivot (~96, 234) and effective angles (−39.4°, −2.7°, +36.2°) are estimates on 200×144 artwork; perspective/parallax limits precision.

## Future work (not implemented)
- Scheduled low illumination / standby to reduce unnecessary operation.
- Potential Hue MotionAware wake trigger; explore persistent occupancy behaviour before adopting.
- Scenario-driven or manually selected display modes (e.g. bin day, infrastructure, aviation, environment).
- Improve detection/recovery of physical VU command delivery problems.
- Make verified source mapping configurable without losing same-site safeguards.
- Under-cupboard four-wide enclosure / concealed cables.
- Capture exact upstream dependency revision and automate reproducible fresh-install testing.

No physical Vigil knob exists. The existing ESPHome Sonos controller is a separate device. No power control is in scope.
