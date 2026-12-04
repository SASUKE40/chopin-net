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


TENOR = ("X:1\nT:Test\nM:4/4\nL:1/8\nQ:1/4=60\n%%score {1 | (2 4)}\nK:C\nV:1\nV:2 clef=bass\nV:4 clef=bass{flag}\n"
         "[V:1] " + "e2 g2 c'2 g2 | " * 4 + "\n"
         "[V:2] " + "C,2 [G,C]2 G,,2 [G,C]2 | " * 4 + "\n"
         "[V:4] x8 | x8 | E4 F2 G2 | A4 G4 |\n")
ALTO = ("X:1\nT:Test\nM:4/4\nL:1/8\nQ:1/4=60\n%%score {(1 3) | 2}\nK:C\nV:1\nV:3\nV:2 clef=bass\n"
        "[V:1] " + "c'4 d'4 | " * 4 + "\n"
        "[V:3] x8 | x8 | e4 f4 | g4 f4 |\n"
        "[V:2] " + "C,2 [G,C]2 G,,2 [G,C]2 | " * 4 + "\n")


class MiddleVoiceTest(unittest.TestCase):
    def roles(self, abc):
        p = Performer(abcparse.parse(abc), "ballade")
        perf = p.render()
        by_voice = {}
        for pn in perf.notes:
            by_voice.setdefault(p.notes[pn.src].voice, []).append(pn)
        return p, by_voice

    def test_heuristic_finds_tenor(self):
        p, _ = self.roles(TENOR.replace("{flag}", ""))
        self.assertEqual(p.middle_voices, {"4"})

    def test_flag_and_opt_out(self):
        p, _ = self.roles(TENOR.replace("{flag}", " perform=accomp"))
        self.assertEqual(p.middle_voices, set())
        sc = HEAD.replace("V:2 clef=bass", "V:2 clef=bass perform=mid") + "[V:1] c8 |\n[V:2] C,8 |\n"
        p, _ = self.roles(sc)
        self.assertEqual(p.middle_voices, {"2"})

    def test_heuristic_finds_alto(self):
        p, _ = self.roles(ALTO)
        self.assertEqual(p.middle_voices, {"3"})

    def test_order_melody_middle_accompaniment(self):
        for abc, mid, acc in ((TENOR.replace("{flag}", ""), "4", "2"), (ALTO, "3", "2")):
            p, v = self.roles(abc)
            bars = {2, 3}
            mean = lambda ps: sum(x.vel for x in ps) / len(ps)
            sel = lambda k: [x for x in v[k] if p.bar_at(p.notes[x.src].onset) in bars]
            self.assertTrue(all(x.role == "middle" for x in v[mid]))
            self.assertGreater(mean(sel("1")), mean(sel(mid)) + 2)
            self.assertGreater(mean(sel(mid)), mean(sel(acc)) + 3)


if __name__ == "__main__":
    unittest.main()
