# SPDX-License-Identifier: MIT
"""IronCube Trace Replay. Offline, one layer, equal-sized expert blocks."""
from __future__ import annotations

import argparse
import json
from collections import OrderedDict
from pathlib import Path


def simulate(rows, capacity=2, policy="off"):
    """Replay the same ordered requests with demand loading or one speculative load.

    Blocks are keyed by expert ID. A True cache value means that the block
    arrived speculatively and has not yet been demanded. Loading is assumed
    instantaneous. No metric here measures wall time or physical disk traffic.
    """
    if type(capacity) is not int or capacity < 1:
        raise ValueError("capacity must be a positive integer")
    if policy not in ("off", "transition"):
        raise ValueError("unknown policy")
    if not isinstance(rows, (list, tuple)) or not rows:
        raise ValueError("expected a nonempty sequence of tokens")
    cache = OrderedDict()
    successor = {}
    previous = None
    requests = hits = prefetch_reads = useful = 0
    peak = 0

    def load(expert, speculative):
        if len(cache) == capacity:
            cache.popitem(last=False)
        cache[expert] = speculative

    for index, row in enumerate(rows):
        if (not isinstance(row, (list, tuple)) or not row
                or any(type(e) is not int or e < 0 for e in row)
                or len(set(row)) != len(row)):
            raise ValueError(f"token {index}: expected unique nonnegative integer IDs")
        # Only past transitions and current cache contents feed the predictor.
        if policy == "transition":
            for candidate in successor.get(previous, ()):
                if candidate not in cache:
                    load(candidate, True)
                    prefetch_reads += 1
                    break

        for expert in row:
            requests += 1
            if expert in cache:
                hits += 1
                useful += int(cache[expert])
                cache[expert] = False
                cache.move_to_end(expert)
            else:
                load(expert, False)
        peak = max(peak, len(cache))

        if policy == "transition":
            current = tuple(row)
            if previous is not None:
                successor[previous] = current
            previous = current

    demand = requests - hits
    return {
        "tokens": len(rows),
        "requests": requests,
        "hits": hits,
        "demand_reads": demand,
        "prefetch_reads": prefetch_reads,
        "useful_prefetches": useful,
        "wasted_prefetches": prefetch_reads - useful,
        "total_reads": demand + prefetch_reads,
        "peak_blocks": peak,
    }


def compare(rows, capacity):
    runs = {p: simulate(rows, capacity, p) for p in ("off", "transition")}
    delta = {k: runs["transition"][k] - runs["off"][k]
             for k in ("demand_reads", "total_reads")}
    return {"capacity_blocks": capacity, **runs, "transition_minus_off": delta}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("trace", type=Path, help="JSON list of ordered expert-ID lists")
    cli.add_argument("--capacity", type=int, default=2, help="equal-size blocks, default 2")
    args = cli.parse_args()
    try:
        rows = json.loads(args.trace.read_text(encoding="utf-8"))
        result = compare(rows, args.capacity)
    except (ValueError, OSError) as exc:
        cli.error(str(exc))
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
