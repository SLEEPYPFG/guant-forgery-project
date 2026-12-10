"""Causal entry throttling policies for indicator signals.

Policies are deliberately separate from signal generation so they can be tested
without changing an indicator's meaning.
"""
from __future__ import annotations
from dataclasses import dataclass
import pandas as pd

@dataclass(frozen=True)
class EntryPolicy:
    cooldown_bars: int = 10
    allow_opposite_during_cooldown: bool = True
    one_position_at_a_time: bool = True
    # An opposite signal is only eligible while no simulated position is open.
    # A live strategy must never use this to stack or hedge unnoticed exposure.

def apply_entry_policy(raw_signal: pd.Series, position_open: pd.Series | None = None, policy: EntryPolicy = EntryPolicy()) -> pd.Series:
    """Return accepted signals without using future information.

    During the cooldown window, same-direction repeats are rejected. The first
    opposite-direction signal may be accepted only if `allow_opposite_during_cooldown`
    is enabled and no position is marked open. This implements both BUY→SELL
    and SELL→BUY symmetrically.
    """
    raw = raw_signal.fillna(0).astype(int)
    accepted = pd.Series(0, index=raw.index, dtype=int)
    last_side = 0
    last_bar = -10**9
    for i, side in enumerate(raw):
        if side == 0:
            continue
        in_position = bool(position_open.iloc[i]) if position_open is not None else False
        if policy.one_position_at_a_time and in_position:
            continue
        within = i - last_bar < policy.cooldown_bars
        opposite = last_side != 0 and side == -last_side
        if not within or (policy.allow_opposite_during_cooldown and opposite):
            accepted.iloc[i] = side
            last_side, last_bar = side, i
    return accepted
