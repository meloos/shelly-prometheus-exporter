from shelly_exporter.config import _parse_targets


def test_parse_targets_deduplicates_and_strips():
    targets = _parse_targets(" 10.0.0.1 ,10.0.0.2,10.0.0.1 ")

    assert targets == ["10.0.0.1", "10.0.0.2"]
