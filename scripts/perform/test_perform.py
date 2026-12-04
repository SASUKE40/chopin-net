"""Tests for the ABC parser and the performer. Run: python3 -m unittest discover scripts/perform"""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import abcparse  # noqa: E402
from performer import Performer  # noqa: E402

HEAD = "X:1\nT:Test\nM:4/4\nL:1/8\nQ:1/4=60\nK:C\n%%score {1 | 2}\nV:1\nV:2 clef=bass\n"


def rh(score):
    return sorted((n for n in score.notes if n.voice == "1"), key=lambda n: n.onset)


class TupletTest(unittest.TestCase):
    def test_multi_digit_tuplet_spreads_evenly(self):
        sc = abcparse.parse(HEAD + "[V:1] (11:6:11cdefgabc'd'e'f' g2 |\n[V:2] C,8 |\n")
        notes = rh(sc)
        self.assertEqual(len(notes), 12)
        step = 6 * 0.5 / 11
        for i, n in enumerate(notes[:11]):
            self.assertAlmostEqual(n.onset, i * step)
            self.assertAlmostEqual(n.dur, step)
            self.assertTrue(n.tuplet)
        self.assertAlmostEqual(notes[11].onset, 3.0)
        self.assertAlmostEqual(sc.bars[0][1], 4.0)

    def test_two_digit_r_and_q(self):
        sc = abcparse.parse(HEAD.replace("L:1/8", "L:1/16") +
                            "[V:1] (22:16:22" + "cdefgabc'" * 2 + "defgab |\n[V:2] C,16 |\n")
        notes = rh(sc)
        self.assertEqual(len(notes), 22)
        self.assertAlmostEqual(notes[-1].onset + notes[-1].dur, 4.0)

    def test_default_q_above_nine(self):
        sc = abcparse.parse(HEAD + "[V:1] (13cdefgabc'd'e'f'g'a' |\n[V:2] C,4 z4 |\n")
        notes = rh(sc)
        self.assertAlmostEqual(notes[-1].onset + notes[-1].dur, 4.0)   # 13 in the time of 8

    def test_single_digit_tuplets_unchanged(self):
        sc = abcparse.parse(HEAD + "[V:1] (3cde (5:4:5fgabc' d2 z2 |\n[V:2] C,8 |\n")
        notes = rh(sc)
        self.assertAlmostEqual(notes[3].onset, 1.0)
        self.assertAlmostEqual(notes[8].onset, 3.0)


class FiorituraTest(unittest.TestCase):
    def test_long_run_gets_rubato_and_stays_in_order(self):
        abc = HEAD + "[V:1] !p! c2 (11:6:11cdefgabc'd'e'f' | g8 |]\n[V:2] C,8 | G,,8 |]\n"
        perf = Performer(abcparse.parse(abc), "nocturne").render()
        run = sorted((p for p in perf.notes if p.role == "melody"), key=lambda p: p.start)[1:12]
        starts = [p.start for p in run]
        self.assertEqual(starts, sorted(starts))
        gaps = [b - a for a, b in zip(starts, starts[1:])]
        # Broad at the start and the end, faster in the middle.
        self.assertGreater(gaps[0], gaps[len(gaps) // 2])
        self.assertGreater(gaps[-1], gaps[len(gaps) // 2])

    def test_split_tuplets_form_one_run(self):
        abc = HEAD + "[V:1] c2 (6:3:6cdefga (5:3:5bc'd'e'f' | g8 |]\n[V:2] C,8 | G,,8 |]\n"
        p = Performer(abcparse.parse(abc), "nocturne")
        p.analyze()
        spans = {(r0, r1) for r0, r1, _ in p._runs().values()}
        self.assertEqual(spans, {(1.0, 4.0)})

    def test_deterministic(self):
        abc = HEAD + "[V:1] (11:6:11cdefgabc'd'e'f' g2 |]\n[V:2] C,8 |]\n"
        a = Performer(abcparse.parse(abc), "nocturne", seed=1).render().notes
        b = Performer(abcparse.parse(abc), "nocturne", seed=1).render().notes
        self.assertEqual([(p.start, p.vel) for p in a], [(p.start, p.vel) for p in b])


if __name__ == "__main__":
    unittest.main()
