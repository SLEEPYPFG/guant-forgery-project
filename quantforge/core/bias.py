"""POL-11: window-fit is bias.

A pack that turns a known pain window green while gutting the long book
is not an edge. Call window_fit_fail() after every BASE vs RULE compare.
"""
from __future__ import annotations

# Crash window that produced the HTF-gate false edge (do not fit this again).
PAIN_WINDOW = ("2026-10-16", "2026-10-31")


def window_fit_fail(base: dict, rule: dict, *,
                    stitch_floor_ok: float = 900.0,
                    min_stitch_frac: float = 0.70,
                    min_duka_frac: float = 0.70) -> tuple[bool, str]:
    """True = FAIL POL-11 (window-fit / identity kill).

    base/rule keys: stitch_net, duka_net, window_net, stitch_worst (optional).
    """
    b_s = float(base.get("stitch_net", 0))
    r_s = float(rule.get("stitch_net", 0))
    b_d = float(base.get("duka_net", 0))
    r_d = float(rule.get("duka_net", 0))
    b_w = float(base.get("window_net", 0))
    r_w = float(rule.get("window_net", 0))
    worst = rule.get("stitch_worst")

    window_saved = (b_w < 0 and r_w > b_w + 50) or (r_w > 0 and b_w <= 0)
    stitch_killed = b_s > 0 and r_s < b_s * min_stitch_frac
    duka_killed = b_d > 0 and r_d < b_d * min_duka_frac
    floor_broke = worst is not None and float(worst) < stitch_floor_ok

    if window_saved and (stitch_killed or duka_killed or floor_broke):
        why = []
        if stitch_killed:
            why.append(f"18m ${b_s:.0f}→${r_s:.0f}")
        if duka_killed:
            why.append(f"duka ${b_d:.0f}→${r_d:.0f}")
        if floor_broke:
            why.append(f"floor ${float(worst):.0f}")
        return True, "POL-11 FAIL window-fit (" + ", ".join(why) + ")"
    if window_saved and not stitch_killed and not duka_killed:
        return False, "POL-11 pass: window improved without gutting 18m/Duka"
    return False, "POL-11 no window-only save"


def print_gate(base: dict, rule: dict, name: str = "RULE") -> None:
    fail, msg = window_fit_fail(base, rule)
    tag = "FAIL" if fail else "ok"
    print(f"  POL-11 {tag}  {name}: {msg}")
