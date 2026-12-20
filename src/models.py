"""Entity types được sinh tất định từ design."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass
class GameScore:
    wins: int
    losses: int
    draws: int
