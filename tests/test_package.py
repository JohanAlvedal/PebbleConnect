"""Static checks for integration packaging and read-only safety boundaries."""

import ast
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
COMPONENT = ROOT / "custom_components" / "pebble_connect"


class PackageTests(unittest.TestCase):
    def test_manifest(self):
        manifest = json.loads((COMPONENT / "manifest.json").read_text())
        self.assertEqual(manifest["domain"], COMPONENT.name)
        self.assertTrue(manifest["config_flow"])
        self.assertIn("bluetooth_adapters", manifest["dependencies"])
        self.assertEqual(manifest["bluetooth"], [{"local_name": "Pebble*", "connectable": False}])
        self.assertEqual(manifest["iot_class"], "local_polling")

    def test_translation_keys_available(self):
        strings = json.loads((COMPONENT / "strings.json").read_text())
        english = json.loads((COMPONENT / "translations/en.json").read_text())
        self.assertEqual(strings, english)
        self.assertEqual(set(strings["entity"]["sensor"]), {"rssi", "last_seen", "source"})
        self.assertIn("recently_advertising", strings["entity"]["binary_sensor"])

    def test_no_connection_or_write_api_calls(self):
        prohibited = {"BleakClient", "BleakScanner", "async_get_scanner",
                      "async_ble_device_from_address", "write_gatt_char",
                      "read_gatt_char", "connect", "pair", "start_notify"}
        for path in COMPONENT.glob("*.py"):
            tree = ast.parse(path.read_text())
            for node in ast.walk(tree):
                if isinstance(node, ast.Call):
                    f = node.func
                    name = f.attr if isinstance(f, ast.Attribute) else f.id if isinstance(f, ast.Name) else None
                    with self.subTest(file=path.name, identifier=name):
                        self.assertNotIn(name, prohibited)

    def test_hacs_metadata(self):
        config = json.loads((ROOT / "hacs.json").read_text())
        self.assertEqual(config["name"], "PebbleConnect")
