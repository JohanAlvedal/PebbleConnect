# Phase 1 hardware validation

Run on a test Home Assistant instance with an active Bluetooth scanner or ESPHome proxy. Do not pair from Home Assistant, write GATT characteristics, disable security, or replace watch firmware.

| Scenario | Evidence / result to record |
| --- | --- |
| Unpaired watch near proxy | Advertised local name, service UUIDs, manufacturer ID, address type and whether it is connectable |
| Watch paired to phone | Whether normal advertisements continue; mobile notifications and connection must still work |
| Screen awake / asleep; watch app open / closed | Advertisement intervals and gaps |
| Move between two proxies | HA-selected scanner, RSSI and age; no assumption of room accuracy |
| Leave radio range / return | Recent-advertising state transitions; last-seen does not advance without a new observation |
| Disable all scanners | Recent-advertising entity must become unavailable; no inferred away state |
| Restart HA | Old packets must not appear fresh; last-seen may be unknown until Bluetooth observes the address |
| Address rotates | No automatic association with another address; document rotation behavior |
| Two watches | Entries remain independent; identical name does not merge them |
| Unload and reload integration | No duplicate entities or extra polling processes |

Use synthetic or redacted captured data for regression fixtures. Never publish raw MAC addresses, serial numbers, authentication material, pairing secrets or private health information. No direct GATT experimentation until this matrix is complete and the watch owner's normal phone connection can be preserved.

## Phase 2 API investigation

Pebble's app SDK exposes watch-side APIs and AppMessage; phone-side PebbleKit JS can make network requests. The system PPoGATT protocol and firmware APIs are a separate layer and not automatically available to a normal watchapp. The companion bridge must authenticate with HA over a trusted network/HTTPS, with no token in diagnostics or source code. Background execution on iOS, battery overhead, data sensitivity, and feature availability need explicit testing before implementation.
