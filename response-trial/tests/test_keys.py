"""Verify the public task decks and recompute all pilot answers offline."""

import json
import unittest
from collections import Counter, deque
from itertools import combinations, permutations
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PILOT = json.loads((ROOT / "pilot.json").read_text(encoding="utf-8"))
EXTENDED = json.loads((ROOT / "tasks.json").read_text(encoding="utf-8"))


class DeckTests(unittest.TestCase):
    def test_size_and_coverage(self):
        self.assertEqual(len(PILOT), 10)
        self.assertEqual(len(EXTENDED), 40)
        counts = Counter(task["category"] for task in EXTENDED)
        self.assertEqual(len(counts), 8)
        self.assertEqual(set(counts.values()), {5})

    def test_schema(self):
        for task in PILOT + EXTENDED:
            with self.subTest(task=task.get("id")):
                self.assertEqual(set(task), {"id", "category", "prompt", "answer"})
                for value in task.values():
                    self.assertIsInstance(value, str)
                    self.assertTrue(value)
                    self.assertEqual(value.strip(), value)
                for field in ("id", "category"):
                    self.assertRegex(task[field], r"^[a-z0-9]+(-[a-z0-9]+)*$")
                self.assertEqual(task["answer"].splitlines(), [task["answer"]])

    def test_unique_prompts_and_ids(self):
        tasks = PILOT + EXTENDED
        for field in ("prompt", "id"):
            self.assertEqual(len({task[field] for task in tasks}), len(tasks))


class PilotKeyTests(unittest.TestCase):
    keys = {task["id"]: task["answer"] for task in PILOT}

    def test_seating(self):
        solutions = []
        for line in permutations("ACELN"):
            a, c, e, ell, n = map(line.index, "ACELN")
            if a < e and ell == a + 2 and c == n + 1 and n != 0:
                solutions.append("".join(line))
        self.assertEqual(solutions, [self.keys["pilot-seating"]])

    def test_discount(self):
        discounted_cents = 12000 * 85 // 100 - 1200
        total_cents = discounted_cents * 1075 // 1000
        self.assertEqual(f"{total_cents // 100}.{total_cents % 100:02d}",
                         self.keys["pilot-discount"])

    def test_filter(self):
        count = sum(n % 7 == 3 and n % 5 != 0 and "4" not in str(n)
                    for n in range(100, 700))
        self.assertEqual(str(count), self.keys["pilot-filter"])

    def test_release(self):
        ready = 11 * 60 + 45 + 18 + 35
        deployment = ready + (-ready % 30)
        self.assertEqual(f"{deployment // 60:02d}:{deployment % 60:02d}",
                         self.keys["pilot-release"])

    def test_rotate(self):
        digits = deque("519483276")
        for _ in range(7):
            digits.rotate(-2)
            prefix = [digits.popleft() for _ in range(4)]
            digits.extendleft(prefix)
        self.assertEqual("".join(digits), self.keys["pilot-rotate"])

    def test_packs(self):
        numbers = [3, 5, 6, 8, 9, 11, 14, 15, 17, 20, 21, 24, 26]
        count = sum(sum(group) == 40 for group in combinations(numbers, 4))
        self.assertEqual(str(count), self.keys["pilot-packs"])

    def test_remainder(self):
        largest = max(n for n in range(1, 1000)
                      if n % 9 == 4 and n % 11 == 8 and n % 7 == 1)
        self.assertEqual(str(largest), self.keys["pilot-remainder"])

    def test_ledger(self):
        outstanding = 19 - 7
        working = 64 + 8 - outstanding - 4
        self.assertEqual(str(working), self.keys["pilot-ledger"])

    def test_bits(self):
        strings = (f"{n:011b}" for n in range(2 ** 11))
        count = sum(s.count("1") == 5 and s[0] != s[-1] and "111" not in s
                    for s in strings)
        self.assertEqual(str(count), self.keys["pilot-bits"])

    def test_logic(self):
        solutions = [box for box in "XYZ"
                     if sum((box == "X", box != "Y", box != "X")) == 1]
        self.assertEqual(solutions, [self.keys["pilot-logic"]])
