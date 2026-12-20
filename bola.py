"""BOLA-BASIC bitrate selection for segmented video streaming.

The simulator exposes the buffer occupancy in seconds and the size of each
available representation for the next segment. BOLA's queue is measured in
segments, so buffer seconds are normalized by the segment duration.
"""

from __future__ import annotations

import math
from typing import Mapping, Any


# Parameters used by the paper's worked example (Spiteri et al., Sec. IV-A).
# Keep these fixed across test cases rather than tuning to the provided traces.
BOLA_V = 0.93
BOLA_GAMMA = 5.0


def _as_int_rate(rate: Any) -> int:
    """Normalize JSON object keys and numeric values to an integer bitrate."""
    try:
        return int(rate)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"Invalid available bitrate: {rate!r}") from exc


def select_bitrate(
    Measured_Bandwidth,
    Previous_Throughput,
    Buffer_Occupancy,
    Available_Bitrates,
    Video_Time,
    Chunk,
    Rebuffering_Time,
    Preferred_Bitrate,
):
    """Return a bitrate from Available_Bitrates using BOLA's buffer objective.

    Bandwidth and throughput estimates are intentionally ignored: BOLA makes
    its decision from buffer occupancy. If all BOLA scores are non-positive,
    the lowest representation is returned because this simulator has no
    explicit "wait" action in its decision interface.
    """
    if not isinstance(Available_Bitrates, Mapping) or not Available_Bitrates:
        raise ValueError("Available_Bitrates must be a non-empty mapping")

    representations = []
    for rate_key, size_value in Available_Bitrates.items():
        rate = _as_int_rate(rate_key)
        size = float(size_value)
        if rate <= 0 or size <= 0 or not math.isfinite(size):
            raise ValueError("Bitrates and segment sizes must be positive and finite")
        representations.append((rate, size))
    representations.sort(key=lambda item: item[0])

    segment_duration = float(Chunk.get("time", 0))
    if segment_duration <= 0 or not math.isfinite(segment_duration):
        raise ValueError("Chunk time must be positive and finite")

    # The paper measures Q in buffered segments. The simulator also exposes
    # buffer time, which is the equivalent representation for fixed durations.
    buffer_seconds = float(Buffer_Occupancy.get("time", 0))
    if not math.isfinite(buffer_seconds) or buffer_seconds < 0:
        buffer_seconds = 0.0
    queue_segments = buffer_seconds / segment_duration

    lowest_rate = representations[0][0]
    scored = []
    for rate, segment_size in representations:
        utility = math.log(rate / lowest_rate)
        score = (BOLA_V * (utility + BOLA_GAMMA) - queue_segments) / segment_size
        scored.append((score, rate))

    positive = [item for item in scored if item[0] > 0]
    if not positive:
        return lowest_rate

    # Stable tie-breaking toward the lower bitrate reduces unnecessary quality
    # jumps when two representations have effectively identical objective.
    return max(positive, key=lambda item: (item[0], -item[1]))[1]
