"""Causal entry-quality scoring primitives.

A score is a research feature, not a live rule. Thresholds must be compared on
holdout data against the unfiltered signal stream.
"""
from __future__ import annotations
from dataclasses import dataclass
import pandas as pd

@dataclass(frozen=True)
class QualityConfig:
    adx_floor: float = 15.0
    adx_strong: float = 25.0
    chop_max: float = 60.0
    movement_atr_min: float = 1.0
    body_atr_min: float = .25

def score_completed_bar(df: pd.DataFrame, cfg: QualityConfig=QualityConfig()) -> pd.DataFrame:
    """Score only information known at each completed bar.

    Inputs expected: `open high low close atr adx chop`; score is designed to
    be shifted before use for an order. Features are intentionally interpretable.
    """
    out=pd.DataFrame(index=df.index)
    body=(df.close-df.open).abs()/df.atr.replace(0,float('nan'))
    move=(df.high.rolling(15).max()-df.low.rolling(15).min())/df.atr.replace(0,float('nan'))
    out['adx_quality']=(df.adx>=cfg.adx_floor).astype(int)+(df.adx>=cfg.adx_strong).astype(int)
    out['chop_quality']=(df.chop<cfg.chop_max).astype(int)
    out['movement_quality']=(move>=cfg.movement_atr_min).astype(int)
    out['body_quality']=(body>=cfg.body_atr_min).astype(int)
    out['quality_score']=out[['adx_quality','chop_quality','movement_quality','body_quality']].sum(axis=1)
    return out
