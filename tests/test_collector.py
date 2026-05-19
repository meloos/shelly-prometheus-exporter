from shelly_exporter.collector import ShellyCollector, parse_switch_status
from shelly_exporter.config import Settings, TargetCredential


def test_parse_switch_status_extracts_pm_fields():
    payload = {
        "switch:0": {
            "output": True,
            "apower": 31.2,
            "voltage": 231.4,
            "current": 0.135,
            "freq": 50.0,
            "pf": 0.98,
            "aenergy": {"total": 123.4},
            "ret_aenergy": {"total": 10.5},
            "temperature": {"tC": 41.3},
        }
    }

    statuses = parse_switch_status(payload)

    assert len(statuses) == 1
    switch = statuses[0]
    assert switch.switch_id == "0"
    assert switch.output == 1.0
    assert switch.apower == 31.2
    assert switch.aenergy_total == 123.4
    assert switch.temperature_c == 41.3


def test_collector_prefers_per_target_credentials(monkeypatch):
    used_credentials = {}

    class FakeClient:
        def __init__(self, target, timeout_seconds, username=None, password=None):
            used_credentials[target] = (username, password)

        def get_device_info(self):
            class Info:
                device_id = "device-1"
                model = "S4PL-00416EU"
                app = "PowerStripZB"
                firmware_version = "1.0"
                generation = "4"

            return Info()

        def get_status(self):
            return {"switch:0": {"output": True, "apower": 1.0}}

    monkeypatch.setattr("shelly_exporter.collector.ShellyClient", FakeClient)

    settings = Settings(
        targets=["192.168.1.20", "192.168.1.21"],
        username="global_user",
        password="global_pass",
        timeout_seconds=5,
        target_credentials={
            "192.168.1.21": TargetCredential(username="target_user", password="target_pass")
        },
    )
    collector = ShellyCollector(settings)

    list(collector.collect())

    assert used_credentials["192.168.1.20"] == ("global_user", "global_pass")
    assert used_credentials["192.168.1.21"] == ("target_user", "target_pass")
