"""Segment-level view of the alternating link. Run from the project root."""
from pathlib import Path
from replay import replay

svg = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 396" width="1000" height="396">',
       '<rect width="1000" height="396" rx="14" fill="#102235"/>',
       '<g font-family="Arial,sans-serif" fill="#edf5ff" font-size="16">']


def label(x, y, value, size=16, color="#edf5ff", anchor="start"):
    svg.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" text-anchor="{anchor}">{value}</text>')


label(28, 38, "Changing bandwidth   /   30 video segments", 23)
label(970, 38, "Bitrate in Mbps", 16, "#b6cbda", "end")
for row, (policy, color) in enumerate([("baseline", "#ffbb73"), ("bola", "#61d9cc")]):
    bottom = 162 + row * 152
    metrics, history = replay(4, policy)
    label(28, bottom-64, "Baseline" if row == 0 else "BOLA", 20, color)
    label(28, bottom-34, f"{metrics['stall_s']:.3f} s", 19)
    label(28, bottom-11, "total stall", 15, "#b6cbda")
    for rate in (5, 1, 0.5):
        y = bottom - {5: 79, 1: 40, 0.5: 17}[rate]
        label(160, y+5, rate, 14, "#b6cbda", "end")
        svg.append(f'<path d="M172 {y}H952" stroke="#34506b"/>')
    for i, (_, _, rate, stall) in enumerate(history):
        x = 172 + 26*i
        h = {500000: 17, 1000000: 40, 5000000: 79}[rate]
        svg.append(f'<rect x="{x+2}" y="{bottom-h}" width="22" height="{h}" rx="2" fill="{color}"/>')
        if stall > 0:
            svg.append(f'<circle cx="{x+13}" cy="{bottom+11}" r="5" fill="#ff8095"/>')
        if row and (i == 0 or (i+1) % 5 == 0):
            label(x+13, bottom+38, i+1, 14, "#b6cbda", "middle")
svg.append('<circle cx="34" cy="375" r="5" fill="#ff8095"/>')
label(48, 380, "Stall during download, including startup", 15)
label(952, 380, "Segment number", 15, "#b6cbda", "end")
Path("data/alternating.svg").write_text("\n".join(svg+["</g></svg>"])+"\n")
