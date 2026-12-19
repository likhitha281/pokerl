from __future__ import annotations

import random

from ..environment.battle import Battle


class Agent:
    name = "agent"

    def act(self, battle: Battle, side: int) -> int:
        raise NotImplementedError
