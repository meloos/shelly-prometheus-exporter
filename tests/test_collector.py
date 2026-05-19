from shelly_exporter.collector import parse_switch_status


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
