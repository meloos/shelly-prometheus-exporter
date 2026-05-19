from __future__ import annotations

import time
from dataclasses import dataclass

from prometheus_client.core import CounterMetricFamily, GaugeMetricFamily

from shelly_exporter.client import ShellyApiError, ShellyClient
from shelly_exporter.config import Settings


@dataclass(frozen=True)
class SwitchStatus:
    switch_id: str
    output: float | None
    apower: float | None
    voltage: float | None
    current: float | None
    freq: float | None
    pf: float | None
    aenergy_total: float | None
    ret_aenergy_total: float | None
    temperature_c: float | None


def parse_switch_status(status_payload: dict) -> list[SwitchStatus]:
    switches: list[SwitchStatus] = []

    for key, value in status_payload.items():
        if not key.startswith("switch:"):
            continue
        if not isinstance(value, dict):
            continue

        switch_id = key.split(":", 1)[1]
        aenergy = value.get("aenergy", {})
        ret_aenergy = value.get("ret_aenergy", {})
        temperature = value.get("temperature", {})

        switches.append(
            SwitchStatus(
                switch_id=switch_id,
                output=1.0 if value.get("output") is True else 0.0 if value.get("output") is False else None,
                apower=_to_float(value.get("apower")),
                voltage=_to_float(value.get("voltage")),
                current=_to_float(value.get("current")),
                freq=_to_float(value.get("freq")),
                pf=_to_float(value.get("pf")),
                aenergy_total=_to_float(aenergy.get("total")) if isinstance(aenergy, dict) else None,
                ret_aenergy_total=_to_float(ret_aenergy.get("total")) if isinstance(ret_aenergy, dict) else None,
                temperature_c=_to_float(temperature.get("tC")) if isinstance(temperature, dict) else None,
            )
        )

    return switches


def _to_float(value: object) -> float | None:
    if value is None:
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


class ShellyCollector:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    def collect(self):
        target_labels = ["target"]
        switch_labels = ["target", "switch_id"]
        device_labels = ["target", "device_id", "model", "app", "firmware_version", "generation"]

        scrape_success = GaugeMetricFamily(
            "shelly_scrape_success",
            "Whether the scrape for a target succeeded (1) or failed (0).",
            labels=target_labels,
        )
        scrape_duration = GaugeMetricFamily(
            "shelly_scrape_duration_seconds",
            "Time spent scraping a Shelly target.",
            labels=target_labels,
        )
        device_info = GaugeMetricFamily(
            "shelly_device_info",
            "Shelly device metadata.",
            labels=device_labels,
        )

        switch_output = GaugeMetricFamily(
            "shelly_switch_output",
            "Current relay output state (1=on, 0=off).",
            labels=switch_labels,
        )
        switch_apower = GaugeMetricFamily(
            "shelly_switch_active_power_watts",
            "Instantaneous active power in watts.",
            labels=switch_labels,
        )
        switch_voltage = GaugeMetricFamily(
            "shelly_switch_voltage_volts",
            "Measured voltage in volts.",
            labels=switch_labels,
        )
        switch_current = GaugeMetricFamily(
            "shelly_switch_current_amperes",
            "Measured current in amperes.",
            labels=switch_labels,
        )
        switch_frequency = GaugeMetricFamily(
            "shelly_switch_frequency_hz",
            "Measured network frequency in hertz.",
            labels=switch_labels,
        )
        switch_power_factor = GaugeMetricFamily(
            "shelly_switch_power_factor_ratio",
            "Measured power factor ratio.",
            labels=switch_labels,
        )
        switch_energy = CounterMetricFamily(
            "shelly_switch_energy_joules_total",
            "Total active energy consumed in joules.",
            labels=switch_labels,
        )
        switch_returned_energy = CounterMetricFamily(
            "shelly_switch_returned_energy_joules_total",
            "Total active energy returned in joules.",
            labels=switch_labels,
        )
        switch_temperature = GaugeMetricFamily(
            "shelly_switch_temperature_celsius",
            "Switch component temperature in degrees Celsius.",
            labels=switch_labels,
        )

        for target in self.settings.targets:
            started = time.perf_counter()
            target_creds = self.settings.target_credentials.get(target)
            username = target_creds.username if target_creds else self.settings.username
            password = target_creds.password if target_creds else self.settings.password
            client = ShellyClient(
                target=target,
                timeout_seconds=self.settings.timeout_seconds,
                username=username,
                password=password,
            )

            try:
                info = client.get_device_info()
                status_payload = client.get_status()
                switches = parse_switch_status(status_payload)
                scrape_success.add_metric([target], 1)

                device_info.add_metric(
                    [target, info.device_id, info.model, info.app, info.firmware_version, info.generation],
                    1,
                )

                for sw in switches:
                    labels = [target, sw.switch_id]
                    if sw.output is not None:
                        switch_output.add_metric(labels, sw.output)
                    if sw.apower is not None:
                        switch_apower.add_metric(labels, sw.apower)
                    if sw.voltage is not None:
                        switch_voltage.add_metric(labels, sw.voltage)
                    if sw.current is not None:
                        switch_current.add_metric(labels, sw.current)
                    if sw.freq is not None:
                        switch_frequency.add_metric(labels, sw.freq)
                    if sw.pf is not None:
                        switch_power_factor.add_metric(labels, sw.pf)
                    if sw.aenergy_total is not None:
                        switch_energy.add_metric(labels, sw.aenergy_total * 3600.0)
                    if sw.ret_aenergy_total is not None:
                        switch_returned_energy.add_metric(labels, sw.ret_aenergy_total * 3600.0)
                    if sw.temperature_c is not None:
                        switch_temperature.add_metric(labels, sw.temperature_c)

            except ShellyApiError:
                scrape_success.add_metric([target], 0)
            finally:
                scrape_duration.add_metric([target], max(time.perf_counter() - started, 0))

        yield scrape_success
        yield scrape_duration
        yield device_info
        yield switch_output
        yield switch_apower
        yield switch_voltage
        yield switch_current
        yield switch_frequency
        yield switch_power_factor
        yield switch_energy
        yield switch_returned_energy
        yield switch_temperature
