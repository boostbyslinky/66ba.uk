# Vigil project instructions

Vigil (formerly Doohickey) is a physical, network-connected analogue instrument panel for 66BA, based on four Streacom VU1 gauges and a Raspberry Pi Zero 2 W. Its initial purpose is displaying live domestic energy telemetry from Home Assistant. Future operating modes may include infrastructure, networking, aviation and environmental monitoring.

Follow Wil's RECAR method: requirements, expectations, compromise, adjustments, results. Verify feasibility before implementation. Use actual telemetry in deployment, never substitute simulated data for a working integration. Prioritise local operation, reliability, maintainability and appropriate network security.

Keep the implementation read-only; do not modify Powerwall settings or introduce energy control functions without explicit approval. Maintain accurate architectural decisions, configuration guidance, expenditure, outstanding issues and testing records.

The aesthetic direction is vintage industrial instrumentation with subtle steampunk influences. The physical goal is a four-wide under-cupboard panel. Do not assume there is a knob on Vigil or implement speculative future modes without approval.

Keep credentials, live configuration, physical UIDs, private network details, logs and backups out of source control. Treat the existing installation-specific entity mappings as internal. Do not deploy unapproved changes. Test changes and distinguish automated from physical verification.
