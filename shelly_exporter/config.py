from __future__ import annotations

import json
import os
from dataclasses import dataclass


@dataclass(frozen=True)
class TargetCredential:
    username: str
    password: str


@dataclass(frozen=True)
class Settings:
    targets: list[str]
    username: str | None
    password: str | None
    timeout_seconds: float
    target_credentials: dict[str, TargetCredential]


def _parse_targets(raw: str | None) -> list[str]:
    if not raw:
        return []

    targets = [x.strip() for x in raw.split(",") if x.strip()]
    deduped: list[str] = []
    seen: set[str] = set()
    for target in targets:
        if target not in seen:
            deduped.append(target)
            seen.add(target)
    return deduped


def _parse_target_credentials(raw: str | None) -> dict[str, TargetCredential]:
    if not raw:
        return {}

    try:
        payload = json.loads(raw)
    except json.JSONDecodeError:
        return {}

    if not isinstance(payload, dict):
        return {}

    parsed: dict[str, TargetCredential] = {}
    for target, cfg in payload.items():
        if not isinstance(target, str) or not isinstance(cfg, dict):
            continue

        username = cfg.get("username")
        password = cfg.get("password")

        if isinstance(username, str) and username and isinstance(password, str) and password:
            parsed[target.strip()] = TargetCredential(username=username, password=password)

    return parsed


def get_settings() -> Settings:
    targets = _parse_targets(os.getenv("SHELLY_TARGETS"))
    username = os.getenv("SHELLY_USERNAME") or None
    password = os.getenv("SHELLY_PASSWORD") or None
    timeout_seconds = float(os.getenv("SHELLY_TIMEOUT_SECONDS", "5"))
    target_credentials = _parse_target_credentials(os.getenv("SHELLY_TARGET_CREDENTIALS_JSON"))

    return Settings(
        targets=targets,
        username=username,
        password=password,
        timeout_seconds=timeout_seconds,
        target_credentials=target_credentials,
    )
