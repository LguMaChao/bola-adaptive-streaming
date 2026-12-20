import csv
import unittest

from bola import select_bitrate
from replay import DATA, LINKS, download_time, replay


def choose(seconds, ladder=None, duration=2, throughput=0):
    if ladder is None:
        ladder = {"500000": 126029, "1000000": 244250, "5000000": 1259637}
    return select_bitrate(throughput, throughput, {"time": seconds}, ladder,
                          0, {"time": duration}, 0, 0)


class PolicyTests(unittest.TestCase):
    def test_startup_and_full_buffer(self):
        self.assertEqual(choose(0), 500000)
        self.assertEqual(choose(12), 5000000)

    def test_no_wait_fallback(self):
        self.assertEqual(choose(20), 500000)

    def test_normalized_queue(self):
        self.assertEqual(choose(12), choose(6, duration=1))

    def test_bandwidth_independence_and_order(self):
        rates = {1000000: 244250, 5000000: 1259637, 500000: 126029}
        self.assertEqual(choose(10), choose(10, rates, throughput=10**9))

    def test_bad_inputs(self):
        for ladder in ({}, {1: 0}, {-2: 4}, {1: float("nan")}):
            with self.assertRaises(ValueError):
                choose(1, ladder)
        with self.assertRaises(ValueError):
            choose(1, duration=0)

    def test_bandwidth_change_during_download(self):
        self.assertEqual(download_time([(0, 8000), (1, 4000)], 0, 1500), 2)

    def test_replay(self):
        with (DATA / "metrics.csv").open() as source:
            rows = list(csv.DictReader(source))
        self.assertEqual({(int(r["case"]), r["policy"]) for r in rows},
                         {(i, p) for i in LINKS for p in ("bola", "baseline")})
        for row in rows:
            metrics, history = replay(int(row["case"]), row["policy"])
            self.assertEqual(len(history), 30)
            for key, value in metrics.items():
                self.assertAlmostEqual(value, float(row[key]), delta=1e-6)
