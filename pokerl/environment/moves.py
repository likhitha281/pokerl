"""Move definitions. Every move is registered in MOVEDEX by name (used for replay)."""
from __future__ import annotations

from dataclasses import dataclass

from .types import ALL_TYPES, Type

DAMAGE, HEAL, BOOST, POISON, PROTECT = "damage", "heal", "boost", "poison", "protect"


@dataclass(frozen=True)
class Move:
    name: str
    type: Type
    kind: str = DAMAGE
    power: int = 0
    accuracy: int = 100
    priority: int = 0
    magnitude: float = 0.0  # heal fraction for HEAL, stage delta for BOOST
    pp: int = 0             # uses per battle; 0 = unlimited

    def describe(self) -> str:
        pp = f" ({self.pp} uses)" if self.pp else ""
        if self.kind == DAMAGE:
            extra = f", Acc {self.accuracy}%" if self.accuracy < 100 else ""
            extra += f", Priority {self.priority:+d}" if self.priority else ""
            return f"{self.name} — {self.type.value} — Power {self.power}{extra}"
        return {
            HEAL: f"{self.name} — restores {int(self.magnitude * 100)}% HP{pp}",
            BOOST: f"{self.name} — raises Attack",
            POISON: f"{self.name} — poisons the target (Acc {self.accuracy}%)",
            PROTECT: f"{self.name} — blocks all attacks this turn, fails if used twice in a row{pp}",
        }[self.kind]


_NAMES = {
    Type.NORMAL: ("Giga Impact", "Body Slam", "Quick Strike"),
    Type.FIRE: ("Inferno Blast", "Flame Burst", "Ember Dash"),
    Type.WATER: ("Hydro Surge", "Water Blast", "Splash Dart"),
    Type.GRASS: ("Solar Lash", "Leaf Slash", "Vine Flick"),
    Type.ELECTRIC: ("Thunder Crash", "Volt Bolt", "Spark Dash"),
    Type.ROCK: ("Boulder Crush", "Rock Hurl", "Pebble Shot"),
    Type.ICE: ("Blizzard Smash", "Frost Shard", "Sleet Dart"),
    Type.STEEL: ("Iron Hammer", "Metal Claw", "Steel Jab"),
    Type.PSYCHIC: ("Mind Crush", "Psy Pulse", "Mind Flick"),
    Type.GHOST: ("Shadow Maul", "Spook Claw", "Wisp Touch"),
}

MOVEDEX: dict[str, Move] = {}
ATTACKS_BY_TYPE: dict[Type, list[Move]] = {}
for _t in ALL_TYPES:
    heavy, medium, quick = _NAMES[_t]
    ms = [Move(heavy, _t, DAMAGE, 100, 75), Move(medium, _t, DAMAGE, 70, 100),
          Move(quick, _t, DAMAGE, 40, 100, priority=1)]
    ATTACKS_BY_TYPE[_t] = ms
    for m in ms:
        MOVEDEX[m.name] = m

UTILITY = [
    Move("Recover", Type.NORMAL, HEAL, magnitude=0.5, pp=3),
    Move("Focus", Type.NORMAL, BOOST, magnitude=1),
    Move("Toxic", Type.NORMAL, POISON, accuracy=90),
    Move("Protect", Type.NORMAL, PROTECT, priority=4, pp=4),
]
for _m in UTILITY:
    MOVEDEX[_m.name] = _m

# Not in the random-team pool: used only by the reward-hacking demo's "boss" that can heal forever.
MOVEDEX["Regenerate"] = Move("Regenerate", Type.NORMAL, HEAL, magnitude=0.25)
