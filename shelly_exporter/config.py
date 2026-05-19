from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    targets: list[str]
    username: str | None
    password: str | None
    timeout_seconds: float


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


def get_settings() -> Settings:
    targets = _parse_targets(os.getenv("SHELLY_TARGETS"))
    username = os.getenv("SHELLY_USERNAME") or None
    password = os.getenv("SHELLY_PASSWORD") or None
    timeout_seconds = float(os.getenv("SHELLY_TIMEOUT_SECONDS", "5"))

    return Settings(
        targets=targets,
        username=username,
        password=password,
        timeout_seconds=timeout_seconds,
    )
