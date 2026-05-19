from shelly_exporter.config import _parse_target_credentials, _parse_targets


def test_parse_targets_deduplicates_and_strips():
    targets = _parse_targets(" 10.0.0.1 ,10.0.0.2,10.0.0.1 ")

    assert targets == ["10.0.0.1", "10.0.0.2"]


def test_parse_target_credentials_from_json():
    raw = (
        '{"192.168.1.20":{"username":"admin","password":"pw1"},'
        '"192.168.1.21":{"username":"other","password":"pw2"}}'
    )

    parsed = _parse_target_credentials(raw)

    assert parsed["192.168.1.20"].username == "admin"
    assert parsed["192.168.1.20"].password == "pw1"
    assert parsed["192.168.1.21"].username == "other"
    assert parsed["192.168.1.21"].password == "pw2"
