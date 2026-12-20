"""Replay six 60-second streams with a compact piecewise-constant link model."""
import csv
import json
from pathlib import Path
from statistics import mean

from bola import select_bitrate

DATA = Path(__file__).parent / "data"
# (wall-clock seconds, available bits per second)
LINKS = {
    1: [(0, 1_000_000)], 2: [(0, 1_000_000)], 3: [(0, 5_000_000)],
    4: [(0, 5_000_000), (15, 1_000_000), (30, 100_000), (40, 1_000_000), (60, 5_000_000)],
    5: [(0, 10_000)], 6: [(0, 10_000)],
}


def download_time(trace, start, size):
    remaining = 8 * size
    clock = start
    for index, (_, capacity) in enumerate(trace):
        end = trace[index+1][0] if index+1 < len(trace) else float("inf")
        if clock >= end:
            continue
        if remaining <= (end - clock) * capacity:
            return round(clock - start + remaining / capacity, 3)
        remaining -= (end - clock) * capacity
        clock = end


def replay(case, policy):
    if policy not in ("bola", "baseline"):
        raise ValueError(policy)
    clock = buffer = stalled = 0.0
    history = []
    with (DATA / "segments.csv").open() as f:
        for row in csv.DictReader(f):
            if int(row["case"]) != case:
                continue
            sizes = json.loads(row["sizes_bytes"])
            recorded = int(row[policy + "_bps"])
            rate = recorded
            if policy == "bola":
                rate = select_bitrate(None, None, {"time": buffer}, sizes, clock,
                                      {"time": 2}, stalled, None)
                if rate != recorded:
                    raise ValueError(f"Decision mismatch in case {case}, segment {row['segment']}")
            elapsed = download_time(LINKS[case], clock, sizes[str(rate)])
            delay = max(0, elapsed - buffer)
            history.append((clock, buffer, rate, delay))
            stalled += delay
            buffer = max(0, buffer - elapsed) + 2
            clock += elapsed
    rates = [x[2] for x in history]
    switches = sum(a != b for a, b in zip(rates, rates[1:]))
    return dict(avg_bps=mean(rates), stall_s=stalled, switches=switches,
                qoe=mean(rates) * 0.95**stalled * 0.92**switches), history


if __name__ == "__main__":
    print("Case  Policy       Mbps   Stall (s)   Switches           QoE")
    for case in LINKS:
        for policy in ("baseline", "bola"):
            m, _ = replay(case, policy)
            print(f"{case:4}  {policy:9}  {m['avg_bps']/1e6:6.3f}  {m['stall_s']:10.3f}"
                  f"  {m['switches']:9}  {m['qoe']:12.3f}")
