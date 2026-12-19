from __future__ import annotations

from dataclasses import dataclass, field

from .moves import MOVEDEX, Move
from .types import Type


@dataclass
class Creature:
    name: str
    type: Type
    max_hp: int
    attack: int
    defense: int
    speed: int
    moves: tuple[Move, ...]
    hp: int = field(init=False)
    pp: list = field(init=False)
    atk_stage: int = 0
    poisoned: bool = False
    protected: bool = False       # protecting this turn
    protected_prev: bool = False  # protected last turn (consecutive use fails)

    def __post_init__(self):
        self.hp = self.max_hp
        self.pp = [m.pp if m.pp else 999 for m in self.moves]

    @property
    def fainted(self) -> bool:
        return self.hp <= 0

    def to_dict(self) -> dict:
        return dict(name=self.name, type=self.type.value, max_hp=self.max_hp, attack=self.attack,
                    defense=self.defense, speed=self.speed, moves=[m.name for m in self.moves])

    @staticmethod
    def from_dict(d: dict) -> "Creature":
        return Creature(d["name"], Type(d["type"]), d["max_hp"], d["attack"], d["defense"],
                        d["speed"], tuple(MOVEDEX[n] for n in d["moves"]))
