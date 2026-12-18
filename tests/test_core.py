import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import core


class CoreTests(unittest.TestCase):
    def test_inventory_normalizes_single_adapter(self):
        payload = {
            "Adapters": {"Name": "Ethernet", "Status": "Up"},
            "IP": {"InterfaceAlias": "Ethernet"},
        }
        with patch.object(core, "ps", return_value=json.dumps(payload)):
            result = core.inventory()
        self.assertEqual(result["Adapters"][0]["Name"], "Ethernet")
        self.assertEqual(result["IP"][0]["InterfaceAlias"], "Ethernet")

    def test_inventory_normalizes_null_arrays(self):
        with patch.object(core, "ps", return_value='{"Adapters":null,"IP":null}'):
            result = core.inventory()
        self.assertEqual(result["Adapters"], [])
        self.assertEqual(result["IP"], [])

    def test_set_dns_rejects_invalid_ip_before_snapshot(self):
        with patch.object(core, "snapshot") as snapshot:
            with self.assertRaises(ValueError):
                core.set_dns("Ethernet", "not-an-ip")
        snapshot.assert_not_called()

    def test_set_dns_quotes_adapter_and_validates_addresses(self):
        with patch.object(core, "snapshot", return_value=Path("backup.json")), patch.object(core, "ps") as ps:
            core.set_dns("Ethernet' ; Get-Process", "1.1.1.1, 1.0.0.1")
        command = ps.call_args.args[0]
        self.assertIn("Ethernet'' ; Get-Process", command)
        self.assertIn("'1.1.1.1','1.0.0.1'", command)

    def test_restore_dhcp_snapshot_and_dns(self):
        payload = {
            "adapters": [{
                "Name": "Ethernet", "Dhcp": "Enabled",
                "IP": None, "Prefix": None, "Gateway": None, "DNS": []
            }]
        }
        with tempfile.TemporaryDirectory() as folder:
            backup = Path(folder) / "backup.json"
            backup.write_text(json.dumps(payload), encoding="utf-8")
            with patch.object(core, "snapshot", return_value=Path("rollback.json")), patch.object(core, "ps") as ps:
                result = core.restore_snapshot(backup)
        command = ps.call_args.args[0]
        self.assertIn("-Dhcp Enabled", command)
        self.assertIn("-ResetServerAddresses", command)
        self.assertIn("rollback.json", result)

    def test_restore_static_ip_and_gateway(self):
        payload = {
            "adapters": [{
                "Name": "Ethernet", "Dhcp": "Disabled",
                "IP": "192.168.1.50", "Prefix": 24,
                "Gateway": "192.168.1.1", "DNS": ["1.1.1.1"]
            }]
        }
        with tempfile.TemporaryDirectory() as folder:
            backup = Path(folder) / "backup.json"
            backup.write_text(json.dumps(payload), encoding="utf-8")
            with patch.object(core, "snapshot", return_value=Path("rollback.json")), patch.object(core, "ps") as ps:
                core.restore_snapshot(backup)
        command = ps.call_args.args[0]
        self.assertIn("-Dhcp Disabled", command)
        self.assertIn("-IPAddress '192.168.1.50'", command)
        self.assertIn("-DefaultGateway '192.168.1.1'", command)
        self.assertIn("'1.1.1.1'", command)


if __name__ == "__main__":
    unittest.main()
