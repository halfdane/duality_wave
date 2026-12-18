"""Print how long to cut the wire of each net.

Run `task wire-lengths`. A wire is soldered to the XIAO first and then pulled through the channel and the trenches, so it is cut before it is soldered.
The length is an upper bound: the drop from the pad to the channel, the run through the channel, every trench of the net and a margin.
The part that is left over at the last terminal is cut off.
The cut length is the longer one of the two halves, so a wired XIAO fits either half.
"""
import argparse
import math

import numpy as np

from duality_wave.cli.common import case_context
from duality_wave.models.xiao import Xiao
from duality_wave.paths import WIRING_FILE
from duality_wave.wiring import check
from duality_wave.wiring.geometry import inside
from duality_wave.wiring.nets import Net
from duality_wave.wiring.plan import SIDES, WiringPlan

DROP = 2 * Xiao.dims.d.X
MARGIN = 10.0
ROUND_UP_TO = 5.0


def trench_length(net: Net) -> float:
    return float(sum(np.linalg.norm(np.diff(check.polyline(path), axis=0), axis=1).sum() for path in net.paths))


def channel_run(half: check.Half, net: Net) -> float:
    """From the end of the net in the channel to the edge of the XIAO pocket."""
    ends = [np.array(v[:2]) for path in net.paths for v in (path[0], path[-1]) if inside(np.array(v[:2]), half.plan.channel)]
    pocket = half.plate.xiao_pocket
    return min(float(np.abs(end[0] - pocket[:, 0]).min()) for end in ends)


def cut_length(half: check.Half, net: Net) -> float:
    total = DROP + channel_run(half, net) + trench_length(net) + MARGIN
    return math.ceil(total / ROUND_UP_TO) * ROUND_UP_TO


def main(argv: list[str]) -> None:
    argparse.ArgumentParser(prog="wire-lengths", description=__doc__.splitlines()[0]).parse_args(argv)
    ctx = case_context()
    plan = WiringPlan.load(WIRING_FILE)
    halves = {side: check.Half.of(ctx, plan, side) for side in SIDES}
    print(f"drop {DROP:.1f} mm, margin {MARGIN:.0f} mm, rounded up to {ROUND_UP_TO:.0f} mm")
    print(f"\n{'net':8}" + "".join(f"{side + ' trenches':>18}" for side in SIDES) + f"{'cut at':>12}")
    for left_net in halves["left"].nets:
        nets = {side: next(n for n in half.nets if n.name == left_net.name) for side, half in halves.items()}
        cut = max(cut_length(halves[side], nets[side]) for side in SIDES)
        print(f"{left_net.name:8}" + "".join(f"{trench_length(nets[side]):>15.1f} mm" for side in SIDES) + f"{cut:>9.0f} mm")
