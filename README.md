# PebbleConnect

Local-first Pebble smartwatch integration for Home Assistant with Bluetooth proxy support.

**Status: experimental discovery prototype (0.1.0). Not hardware-validated or a released integration.**

PebbleConnect observes BLE advertisements through Home Assistant's existing Bluetooth integration, including ESPHome Bluetooth proxies. It does not pair with, connect to, modify, or send commands to a watch.

## Phase 1: discovery

- Experimental discovery of advertisements named `Pebble*`, with explicit user confirmation.
- Manual setup for a known, recently observed Bluetooth address; supports multiple independent entries.
- Local read-only entities: recently advertising, Bluetooth signal strength, last seen, and selected Bluetooth scanner.
- Redacted diagnostics.

The name is only a discovery hint, not proof of identity. Pebble Time 2 advertising behavior, address stability, capability identification, and simultaneous operation with the phone are **not verified**. A watch might not advertise while paired; an address may rotate. Absence of advertisements is not equivalent to the wearer being away. Do not use this prototype for critical presence automations or infer a room from RSSI.

### Development install (test Home Assistant only)

Copy `custom_components/pebble_connect` to your Home Assistant configuration directory under `custom_components/`. Restart Home Assistant, then add PebbleConnect via Settings → Devices & services or confirm a discovered candidate. Determine the watch's address independently before confirming. Remove the entry when testing ends. Existing ESPHome proxies require no changes.

No HACS release is published yet. Do not install on a production HA system before the discovery implementation has been validated against supported HA versions and real watch data.

## Validation

```sh
python -m unittest discover -s tests -v
python -m compileall -q custom_components
```

The dependency-free tests exercise the BLE observation model, address validation, stale/repeated data, scanner loss and recovery. They do not prove Home Assistant runtime compatibility. See [hardware validation plan](docs/hardware-validation.md).

## Pebble's open APIs

Pebble Time 2 has a documented SDK, open-source PebbleOS, Alloy (JavaScript), AppMessage and PebbleKit JS, as well as a documented system BLE protocol (PPoGATT). These are different layers. The companion bridge can use official app APIs without taking over the phone's encrypted system session. An open protocol alone does not establish that a normal watchapp can advertise its own GATT service or that concurrent phone/proxy connections are supported.

## Next steps

1. Confirm real BLE observations on Pebble Time 2, both connected to and disconnected from the phone; document the actual advertisement signature, address rotation, and proxy behavior.
2. Validate config flow, entities, reload/unload, and Bluetooth API in a real test Home Assistant instance.
3. Build a separate Pebble companion app using the official SDK and AppMessage/PebbleKit JS, with authenticated access to specific user-selected data.
4. Evaluate encrypted direct BLE only if the official Pebble protocol, connection limits and coexistence allow it without disrupting the phone. No firmware modifications.

Official sources: [HA Bluetooth integration API](https://contributors.home-assistant.io/core/integrations/bluetooth/), [Pebble SDK](https://developer.repebble.com/), [Pebble AppMessage](https://developer.repebble.com/docs/c/Foundation/AppMessage/), [Pebble protocol transports](https://developer.repebble.com/pebbleos/docs/subsystems/pp/transports/).
