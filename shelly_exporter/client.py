from __future__ import annotations

from dataclasses import dataclass

import requests
from requests.auth import HTTPDigestAuth


class ShellyApiError(Exception):
    pass


@dataclass(frozen=True)
class ShellyDeviceInfo:
    device_id: str
    model: str
    app: str
    firmware_version: str
    generation: str


class ShellyClient:
    def __init__(
        self,
        target: str,
        timeout_seconds: float = 5,
        username: str | None = None,
        password: str | None = None,
    ) -> None:
        self.target = target
        self.timeout_seconds = timeout_seconds
        self.base_url = f"http://{target}"
        self._auth = HTTPDigestAuth(username, password) if username and password else None

    def get_device_info(self) -> ShellyDeviceInfo:
        payload = self._call_rpc("Shelly.GetDeviceInfo")
        return ShellyDeviceInfo(
            device_id=str(payload.get("id", "unknown")),
            model=str(payload.get("model", "unknown")),
            app=str(payload.get("app", "unknown")),
            firmware_version=str(payload.get("ver", "unknown")),
            generation=str(payload.get("gen", "unknown")),
        )

    def get_status(self) -> dict:
        return self._call_rpc("Shelly.GetStatus")

    def _call_rpc(self, method: str) -> dict:
        url = f"{self.base_url}/rpc/{method}"

        try:
            response = requests.get(url, timeout=self.timeout_seconds, auth=self._auth)
            response.raise_for_status()
        except requests.RequestException as exc:
            raise ShellyApiError(f"request failed for {self.target}: {exc}") from exc

        try:
            data = response.json()
        except ValueError as exc:
            raise ShellyApiError(f"invalid JSON response from {self.target}") from exc

        if not isinstance(data, dict):
            raise ShellyApiError(f"unexpected response shape from {self.target}")

        return data
