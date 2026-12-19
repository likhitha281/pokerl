"""Type-aware heuristic: reasons about KOs, speed/priority, accuracy, healing, poison and Protect."""
from __future__ import annotations

from ..environment.moves import BOOST, DAMAGE, HEAL, POISON, PROTECT
from .base import Agent


def _ko_prob(lo: int, hi: int, hp: int, acc: float) -> float:
    if hi < hp:
        return 0.0
    frac = 1.0 if lo >= hp else (hi - hp + 1) / max(1, hi - lo + 1)
    return acc * min(1.0, frac)


class HeuristicAgent(Agent):
    name = "type-aware"

    def __init__(self, eps: float = 0.0, seed: int = 0):
        import random
        self.eps, self.rng = eps, random.Random(seed)

    def _threat(self, b, side):
        """(expected, max) damage the foe can do to us, from revealed moves or a generic assumption."""
        me, op = b.c[side], b.c[1 - side]
        ds, mx = [], 0
        for i in b.revealed[1 - side]:
            if op.moves[i].kind == DAMAGE:
                lo, hi = b.damage_range(1 - side, i)
                ds.append((lo + hi) / 2 * op.moves[i].accuracy / 100)
                mx = max(mx, hi)
        if not ds:  # assume a generic STAB-ish 70-power attack
            from ..environment.moves import Move
            g = Move("?", op.type, DAMAGE, 70, 100)
            d = b.calc_damage(op, me, g, .925)
            return d, int(d * 1.08)
        return max(ds), mx

    def act(self, b, side):
        if self.eps and self.rng.random() < self.eps:
            return self.rng.choice(b.legal_actions(side))
        me, op = b.c[side], b.c[1 - side]
        t_mean, t_max = self._threat(b, side)
        opp_prio = max([op.moves[i].priority for i in b.revealed[1 - side]] + [0])
        lethal = t_max >= me.hp
        scores = []
        for i, m in enumerate(me.moves):
            if me.pp[i] <= 0:
                scores.append(-9.0)
                continue
            if m.kind == DAMAGE:
                lo, hi = b.damage_range(side, i)
                acc = m.accuracy / 100
                first = (m.priority, me.speed) > (opp_prio, op.speed)
                p_ko = _ko_prob(lo, hi, op.hp, acc)
                v = acc * min((lo + hi) / 2, op.hp) / op.max_hp + 1.0 * p_ko
                if not first and lethal:
                    v *= 0.2
            elif m.kind == HEAL:
                gain = min(int(me.max_hp * m.magnitude), me.max_hp - me.hp)
                v = (gain - t_mean) / me.max_hp * 1.2 if me.hp / me.max_hp < 0.5 else 0.0
            elif m.kind == BOOST:
                v = 0.25 if (not lethal and me.atk_stage < 2 and me.hp > 0.6 * me.max_hp) else 0.0
            elif m.kind == POISON:
                v = 0.3 * m.accuracy / 100 if not op.poisoned and op.hp > 0.4 * op.max_hp else 0.0
            else:  # PROTECT
                v = 0.7 if (lethal and not me.protected) else (0.2 if op.poisoned else 0.0)
            scores.append(v)
        return max(range(len(scores)), key=lambda i: (scores[i], -i))
