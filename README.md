# Buffer-based adaptive video streaming

**What does a smoother minute of video cost in picture quality?** On a link that dropped from 5 Mbps to 100 kbps before recovering, BOLA-BASIC cut simulated stall time from **27.341 s to 0.784 s**. Average selected bitrate fell from **3.817 to 1.717 Mbps**.

![Thirty segment decisions on the alternating link. BOLA switches six times and the baseline switches ten times. Pink dots mark stalls.](data/alternating.svg)

The two rows line up by segment number. Their download clocks diverge. The three bar heights mark discrete bitrate levels.

## Same bitrate, different outcome

Both policies requested **segment 13** at 5 Mbps. Earlier decisions changed when they reached it.

| Policy | Download start | Buffered video | Stall on this segment |
| --- | ---: | ---: | ---: |
| BOLA-BASIC | 13.372 s | 10.830 s | 0 s |
| Buffer-based baseline | 24.928 s | 3.004 s | 15.967 s |

The link slowed to 1 Mbps at 15 seconds and to 100 kbps at 30 seconds. By the second drop, the baseline was still fetching segment 13 and had exhausted its buffer. BOLA had already finished that segment. This example uses one-based segment numbers. The [data file](data/segments.csv) starts at zero.

## Run the comparison

Use Python 3.9+ with the standard library. No media downloads or network services are needed.

```sh
python3 replay.py
python3 -m unittest -v
python3 chart.py
```

The [replay](replay.py) recomputes all 180 BOLA choices and compares them with the recorded decisions. It reuses recorded choices for the reference policy. For both policies it integrates available bandwidth across each download, rounds download time to milliseconds and updates the playback buffer. The [tests](test_bola.py) check all 12 runs against the [reference metrics](data/metrics.csv). The chart command regenerates the figure.

## Six simulated streams

Each case contains 30 two-second segments. Cases 1–4 use a 0.5 / 1 / 5 Mbps ladder. Cases 5–6 use 0.05 / 0.1 / 0.5 Mbps. Cases with the same link rate have different segment sizes. Stall time includes startup.

| Case | Link | Stall seconds, baseline → BOLA | Switches, baseline → BOLA | Higher QoE |
| --- | --- | ---: | ---: | --- |
| 1 | 1 Mbps | 72.180 → 1.001 | 22 → 3 | BOLA |
| 2 | 1 Mbps | 73.026 → 1.012 | 23 → 3 | BOLA |
| 3 | 5 Mbps | 0.202 → 0.202 | 2 → 2 | Baseline |
| 4 | 5 → 1 → 0.1 → 1 → 5 Mbps | 27.341 → 0.784 | 10 → 6 | BOLA |
| 5 | 10 kbps | 246.381 → 246.381 | 0 → 0 | Tie |
| 6 | 10 kbps | 242.584 → 242.584 | 0 → 0 | Tie |

The simulator scores quality of experience as `mean bitrate (bps) × 0.95^stall_seconds × 0.92^switches`. On the stable 5 Mbps link, the baseline averaged 4.567 Mbps against BOLA's 4.117 Mbps with equal penalties. At 10 kbps even the lowest representation exceeded capacity. These six deterministic cases illustrate trade-offs under this scoring rule. They do not establish performance on unseen links.

## Decision rule

My [Python implementation](bola.py) uses the BOLA-BASIC objective from Spiteri, Urgaonkar and Sitaraman, [BOLA: Near-Optimal Bitrate Adaptation for Online Videos](https://doi.org/10.1109/TNET.2020.2996964).

```text
Q = buffered seconds / segment duration
utility = ln(bitrate / minimum bitrate)
score = (0.93 × (utility + 5.0) − Q) / next segment size in bytes
```

The highest positive score wins, with ties going to the lower bitrate. This policy uses the actual size of each candidate segment and no throughput forecast. The simulator requires a bitrate even when every score is nonpositive. In that case the implementation chooses the minimum rate in place of the paper's wait action.

## Experiment provenance

The original simulator by Zach Peats and the reference buffer policy credited to Nathan A-M supplied the comparison environment. For this release, both policies ran through that simulator with the JSON exchange performed in memory. The public replay, tests and chart are additions for inspecting the results. The replay models these six runs only and omits the simulator's byte-capacity retry path. The simulator, baseline source and paper PDFs are excluded.
