# SPDX-License-Identifier: MIT
"""Behavioral tests for the one-layer LRU trace simulator."""

import random
import unittest
from copy import deepcopy

from replay import simulate


class ReplayTests(unittest.TestCase):
    def check_counts(self, rows, capacity, policy, *, hits, demand, useful=0, wasted=0):
        result = simulate(rows, capacity=capacity, policy=policy)
        expected = {
            "tokens": len(rows),
            "requests": sum(map(len, rows)),
            "hits": hits,
            "demand_reads": demand,
            "prefetch_reads": useful + wasted,
            "useful_prefetches": useful,
            "wasted_prefetches": wasted,
            "total_reads": demand + useful + wasted,
        }
        self.assertEqual({key: result[key] for key in expected}, expected)

    def test_defaults_and_lru_refresh(self):
        # Refreshing 1 before loading 3 evicts 2, so the next 1 still hits.
        rows = [[1, 2], [1, 3], [1, 2]]
        self.assertEqual(simulate(rows), simulate(rows, capacity=2, policy="off"))
        self.check_counts(rows, 2, "off", hits=2, demand=4)

    def test_transition_requires_observed_successor(self):
        rows = [[0], [1], [0], [1], [0]]
        self.check_counts(rows[:3], 1, "transition", hits=0, demand=3)
        self.check_counts(rows, 1, "transition", hits=2, demand=3, useful=2)
        self.check_counts(rows, 1, "off", hits=0, demand=5)

    def test_no_redundant_reads_for_resident_predictions(self):
        self.check_counts([[0], [1], [0], [1], [0]], 2, "transition",
                          hits=3, demand=2)

    def test_skips_resident_and_prefetches_only_first_missing(self):
        # At the last token the learned successor is (0, 1, 2). Only 0 is
        # resident, so 1 is prefetched and 2 still needs a demand read.
        self.check_counts([[0], [0, 1, 2], [0], [1, 2]], 1, "transition",
                          hits=2, demand=5, useful=1)

    def test_transition_key_is_the_ordered_full_row(self):
        for previous in ([2, 1], [1, 4], [4, 2]):
            with self.subTest(previous=previous):
                self.check_counts([[1, 2], [3], previous, [3]], 1, "transition",
                                  hits=0, demand=6)

    def test_new_successor_replaces_old_one_after_misprediction(self):
        # The fourth token evicts the prediction of 1 and teaches 0 -> 2.
        self.check_counts([[0], [1], [0], [2], [0], [2]], 1, "transition",
                          hits=1, demand=5, useful=1, wasted=1)

    def test_unused_resident_prediction_counts_as_waste_at_end(self):
        self.check_counts([[0], [1], [2], [0], [0]], 2, "transition",
                          hits=1, demand=4, wasted=1)

    def test_repeated_hits_credit_each_prefetch_only_once(self):
        self.check_counts([[0], [1], [2], [0], [1], [1]], 2, "transition",
                          hits=2, demand=4, useful=1, wasted=1)

    def test_deterministic_accounting_and_no_input_mutation(self):
        rng = random.Random(81)
        patterns = [[0], [0, 1], [2, 3, 4], [1, 0], [5], [3, 1, 2, 4]]
        rows = [list(rng.choice(patterns)) for _ in range(200)]
        original = deepcopy(rows)
        for capacity in (1, 2, 4, 6):
            for policy in ("off", "transition"):
                with self.subTest(capacity=capacity, policy=policy):
                    out = simulate(rows, capacity=capacity, policy=policy)
                    self.assertEqual(out, simulate(rows, capacity=capacity, policy=policy))
                    self.assertEqual(rows, original)
                    self.assertEqual(out["tokens"], len(rows))
                    self.assertEqual(out["requests"], sum(map(len, rows)))
                    self.assertEqual(out["requests"], out["hits"] + out["demand_reads"])
                    self.assertEqual(out["total_reads"],
                                     out["demand_reads"] + out["prefetch_reads"])
                    self.assertEqual(out["prefetch_reads"],
                                     out["useful_prefetches"] + out["wasted_prefetches"])
                    self.assertLessEqual(out["useful_prefetches"], out["hits"])
                    self.assertLessEqual(out["prefetch_reads"], len(rows))
                    if policy == "off":
                        self.assertEqual(out["prefetch_reads"], 0)

    def test_invalid_rows(self):
        for rows in ([], [[]], [[0], []], [[0, 1, 0]], [[-1]], [[True]],
                     [[False]], [[1.0]], [["1"]], [[None]]):
            with self.subTest(rows=rows), self.assertRaises(ValueError):
                simulate(rows)

    def test_invalid_capacity(self):
        for capacity in (0, -1, 1.5, 2.0, True, False, "2", None):
            with self.subTest(capacity=capacity), self.assertRaises(ValueError):
                simulate([[0]], capacity=capacity)

    def test_invalid_policy(self):
        with self.assertRaises(ValueError):
            simulate([[0]], policy="unknown")


if __name__ == "__main__":
    unittest.main()
