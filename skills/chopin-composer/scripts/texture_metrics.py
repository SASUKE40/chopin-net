#!/usr/bin/env python3
"""Measure how free the left hand and the middle voices of a piano score are.

The left hand is the lowest part, the right hand the highest part. The bass is the
lowest left-hand note at each beat. A middle note is a note between the melody
(the right-hand skyline of melody_metrics.py) and the bass. The measures and the
Chopin ranges are in references/free-left-hand.md.

    python texture_metrics.py piece.musicxml [ballade]   # print the measures and the warnings
"""

from __future__ import annotations

import bisect
import sys
from collections import defaultdict

from music21 import converter

import melody_metrics as MM

EPS = MM.EPS

# Chopin ranges: 10th, 50th and 90th percentile for each family of works
# (lyrical: Ballades, Nocturnes, Impromptus, Scherzi). scripts/analyze_texture.py writes this block.
# BEGIN RANGES
RANGES: dict[str, dict[str, dict]] = {
    "all": {
        "lh_same_bar": {"p10": 0.0, "p50": 0.031, "p90": 0.165},
        "lh_shape_repeat": {"p10": 0.014, "p50": 0.136, "p90": 0.368},
        "lh_rhythm_repeat": {"p10": 0.29, "p50": 0.653, "p90": 0.942},
        "lh_new_figures": {"p10": 0.191, "p50": 0.4, "p90": 0.722},
        "lh_run_bars": {"p10": 1.01, "p50": 1.15, "p90": 1.524},
        "lh_change_at_phrase": {"p10": 0.68, "p50": 0.906, "p90": 1.0},
        "bass_step_share": {"p10": 0.048, "p50": 0.189, "p90": 0.364},
        "bass_chromatic_share": {"p10": 0.009, "p50": 0.091, "p90": 0.251},
        "chromatic_bass_lines_per10": {"p10": 0.0, "p50": 0.0, "p90": 0.266},
        "lament_bass_per10": {"p10": 0.0, "p50": 0.0, "p90": 0.232},
        "bass_mean_interval": {"p10": 5.128, "p50": 7.7, "p90": 10.638},
        "bass_range_8bars": {"p10": 14.0, "p50": 20.0, "p90": 26.6},
        "pedal_share": {"p10": 0.0, "p50": 0.147, "p90": 0.391},
        "lh_upper_step_share": {"p10": 0.029, "p50": 0.237, "p90": 0.481},
        "lh_upper_steps_per_bar": {"p10": 0.146, "p50": 0.65, "p90": 1.876},
        "inner_line_per_bar": {"p10": 0.114, "p50": 0.84, "p90": 1.768},
        "inner_chromatic_per_bar": {"p10": 0.044, "p50": 0.45, "p90": 1.096},
        "middle_bars": {"p10": 0.0, "p50": 0.032, "p90": 0.198},
        "contrary_share": {"p10": 0.297, "p50": 0.491, "p90": 0.706},
        "lh_alone_share": {"p10": 0.025, "p50": 0.202, "p90": 0.592},
        "cross_rhythm_per10": {"p10": 0.0, "p50": 0.0, "p90": 5.812},
        "wide_arpeggio_share": {"p10": 0.0, "p50": 0.0, "p90": 0.537},
        "lh_melody_bars": {"p10": 0.0, "p50": 0.018, "p90": 0.191},
    },
    "lyrical": {
        "lh_same_bar": {"p10": 0.0, "p50": 0.035, "p90": 0.085},
        "lh_shape_repeat": {"p10": 0.013, "p50": 0.119, "p90": 0.339},
        "lh_rhythm_repeat": {"p10": 0.484, "p50": 0.685, "p90": 0.956},
        "lh_new_figures": {"p10": 0.145, "p50": 0.497, "p90": 0.804},
        "lh_run_bars": {"p10": 1.01, "p50": 1.13, "p90": 1.455},
        "lh_change_at_phrase": {"p10": 0.712, "p50": 0.909, "p90": 1.0},
        "bass_step_share": {"p10": 0.059, "p50": 0.2, "p90": 0.359},
        "bass_chromatic_share": {"p10": 0.026, "p50": 0.098, "p90": 0.236},
        "chromatic_bass_lines_per10": {"p10": 0.0, "p50": 0.0, "p90": 0.265},
        "lament_bass_per10": {"p10": 0.0, "p50": 0.0, "p90": 0.215},
        "bass_mean_interval": {"p10": 5.045, "p50": 8.145, "p90": 11.515},
        "bass_range_8bars": {"p10": 14.0, "p50": 24.0, "p90": 28.0},
        "pedal_share": {"p10": 0.021, "p50": 0.145, "p90": 0.345},
        "lh_upper_step_share": {"p10": 0.049, "p50": 0.181, "p90": 0.333},
        "lh_upper_steps_per_bar": {"p10": 0.31, "p50": 0.705, "p90": 1.96},
        "inner_line_per_bar": {"p10": 0.16, "p50": 1.125, "p90": 2.24},
        "inner_chromatic_per_bar": {"p10": 0.07, "p50": 0.545, "p90": 1.27},
        "middle_bars": {"p10": 0.004, "p50": 0.071, "p90": 0.244},
        "contrary_share": {"p10": 0.373, "p50": 0.495, "p90": 0.605},
        "lh_alone_share": {"p10": 0.171, "p50": 0.376, "p90": 0.633},
        "cross_rhythm_per10": {"p10": 0.0, "p50": 1.665, "p90": 7.38},
        "wide_arpeggio_share": {"p10": 0.0, "p50": 0.183, "p90": 0.696},
        "lh_melody_bars": {"p10": 0.0, "p50": 0.034, "p90": 0.221},
    },
    "mazurka": {
        "lh_same_bar": {"p10": 0.0, "p50": 0.021, "p90": 0.167},
        "lh_shape_repeat": {"p10": 0.033, "p50": 0.166, "p90": 0.368},
        "lh_rhythm_repeat": {"p10": 0.296, "p50": 0.625, "p90": 0.856},
        "lh_new_figures": {"p10": 0.192, "p50": 0.33, "p90": 0.45},
        "lh_run_bars": {"p10": 1.03, "p50": 1.185, "p90": 1.528},
        "lh_change_at_phrase": {"p10": 0.679, "p50": 0.885, "p90": 1.0},
        "bass_step_share": {"p10": 0.043, "p50": 0.16, "p90": 0.294},
        "bass_chromatic_share": {"p10": 0.011, "p50": 0.081, "p90": 0.246},
        "chromatic_bass_lines_per10": {"p10": 0.0, "p50": 0.0, "p90": 0.158},
        "lament_bass_per10": {"p10": 0.0, "p50": 0.0, "p90": 0.13},
        "bass_mean_interval": {"p10": 5.796, "p50": 7.715, "p90": 9.652},
        "bass_range_8bars": {"p10": 14.0, "p50": 19.0, "p90": 24.0},
        "pedal_share": {"p10": 0.013, "p50": 0.158, "p90": 0.401},
        "lh_upper_step_share": {"p10": 0.101, "p50": 0.266, "p90": 0.508},
        "lh_upper_steps_per_bar": {"p10": 0.206, "p50": 0.535, "p90": 1.146},
        "inner_line_per_bar": {"p10": 0.252, "p50": 0.855, "p90": 1.428},
        "inner_chromatic_per_bar": {"p10": 0.094, "p50": 0.47, "p90": 0.89},
        "middle_bars": {"p10": 0.0, "p50": 0.029, "p90": 0.102},
        "contrary_share": {"p10": 0.324, "p50": 0.502, "p90": 0.759},
        "lh_alone_share": {"p10": 0.042, "p50": 0.137, "p90": 0.254},
        "cross_rhythm_per10": {"p10": 0.0, "p50": 0.0, "p90": 0.0},
        "wide_arpeggio_share": {"p10": 0.0, "p50": 0.0, "p90": 0.0},
        "lh_melody_bars": {"p10": 0.0, "p50": 0.013, "p90": 0.087},
    },
    "prelude": {
        "lh_same_bar": {"p10": 0.0, "p50": 0.056, "p90": 0.2},
        "lh_shape_repeat": {"p10": 0.0, "p50": 0.086, "p90": 0.583},
        "lh_rhythm_repeat": {"p10": 0.069, "p50": 0.711, "p90": 0.953},
        "lh_new_figures": {"p10": 0.251, "p50": 0.521, "p90": 0.82},
        "lh_run_bars": {"p10": 1.0, "p50": 1.09, "p90": 2.794},
        "lh_change_at_phrase": {"p10": 0.516, "p50": 1.0, "p90": 1.0},
        "bass_step_share": {"p10": 0.019, "p50": 0.222, "p90": 0.53},
        "bass_chromatic_share": {"p10": 0.0, "p50": 0.111, "p90": 0.342},
        "chromatic_bass_lines_per10": {"p10": 0.0, "p50": 0.0, "p90": 0.566},
        "lament_bass_per10": {"p10": 0.0, "p50": 0.0, "p90": 0.47},
        "bass_mean_interval": {"p10": 3.96, "p50": 6.65, "p90": 12.114},
        "bass_range_8bars": {"p10": 11.2, "p50": 20.0, "p90": 27.0},
        "pedal_share": {"p10": 0.0, "p50": 0.049, "p90": 0.391},
        "lh_upper_step_share": {"p10": 0.001, "p50": 0.227, "p90": 0.57},
        "lh_upper_steps_per_bar": {"p10": 0.012, "p50": 0.82, "p90": 2.358},
        "inner_line_per_bar": {"p10": 0.0, "p50": 0.56, "p90": 1.986},
        "inner_chromatic_per_bar": {"p10": 0.0, "p50": 0.38, "p90": 0.984},
        "middle_bars": {"p10": 0.0, "p50": 0.0, "p90": 0.286},
        "contrary_share": {"p10": 0.127, "p50": 0.471, "p90": 0.603},
        "lh_alone_share": {"p10": 0.0, "p50": 0.164, "p90": 0.736},
        "cross_rhythm_per10": {"p10": 0.0, "p50": 0.11, "p90": 9.332},
        "wide_arpeggio_share": {"p10": 0.0, "p50": 0.262, "p90": 0.74},
        "lh_melody_bars": {"p10": 0.0, "p50": 0.0, "p90": 0.352},
    },
}
# END RANGES
FAMILY = {"ballade": "lyrical", "nocturne": "lyrical", "impromptu": "lyrical", "scherzo": "lyrical",
          "berceuse": "lyrical", "barcarolle": "lyrical", "mazurka": "mazurka", "prelude": "prelude"}
WARN_KEYS = {
    "lh_same_bar": "high", "lh_shape_repeat": "high", "lh_new_figures": "low", "lh_run_bars": "high",
    "bass_chromatic_share": "low", "chromatic_bass_lines_per10": "low", "lh_upper_step_share": "low",
    "inner_line_per_bar": "low", "middle_bars": "low", "contrary_share": "low", "lh_alone_share": "low",
    "bass_range_8bars": "low",
}
LABELS = {
    "lh_same_bar": "share of bars with the LH notes of the bar before",
    "lh_shape_repeat": "share of bars with the LH figure of the bar before (any pitch)",
    "lh_rhythm_repeat": "share of bars with the LH rhythm of the bar before",
    "lh_new_figures": "different LH figures per bar",
    "lh_run_bars": "mean length of a run of one LH figure (bars)",
    "lh_change_at_phrase": "share of 4-bar boundaries where the LH figure changes",
    "bass_step_share": "share of bass moves by step",
    "bass_chromatic_share": "share of bass moves by a semitone",
    "chromatic_bass_lines_per10": "chromatic bass lines (3+ semitone steps), per 10 bars",
    "lament_bass_per10": "falling bass lines by step over a 4th or more, per 10 bars",
    "bass_mean_interval": "mean bass interval (semitones)",
    "bass_range_8bars": "median bass range in 8 bars (semitones)",
    "pedal_share": "share of bars on a pedal point (4+ bars)",
    "lh_upper_step_share": "share of steps in the top line of the LH",
    "lh_upper_steps_per_bar": "steps in the top line of the LH, per bar",
    "inner_line_per_bar": "middle notes that continue a line by step, per bar",
    "inner_chromatic_per_bar": "middle notes that continue a line by a semitone, per bar",
    "middle_bars": "share of bars with an independent middle line",
    "contrary_share": "share of contrary motion between melody and bass",
    "lh_alone_share": "share of LH onsets without an RH onset",
    "cross_rhythm_per10": "beats with a cross-rhythm (3 against 2, 7 against 4...), per 10 bars",
    "wide_arpeggio_share": "share of beats with a wide LH arpeggio (10th or more)",
    "lh_melody_bars": "share of bars where the LH has the melody",
}


def family(genre: str) -> str:
    return FAMILY.get((genre or "").strip().lower(), "all")


def notes_of(part) -> list[dict]:
    """All notes of one part as {t, end, p, bar}; tied notes are one note."""
    out, open_ties = [], {}
    bar_ql = 4.0
    for i, m in enumerate(part.getElementsByClass("Measure")):
        ts = m.timeSignature or m.getContextByClass("TimeSignature")
        if ts is not None:
            bar_ql = float(ts.barDuration.quarterLength)
        mo = float(m.offset)
        actual = float(m.duration.quarterLength)
        if i == 0 and 0 < actual < bar_ql - EPS:
            mo -= bar_ql - actual
        for n in m.flatten().notes:
            if n.duration.isGrace:
                continue
            t, d = mo + float(n.offset), float(n.duration.quarterLength)
            for x in (n.notes if n.isChord else [n]):
                p = x.pitch.midi
                tie = x.tie or n.tie
                ty = tie.type if tie is not None else None
                o = open_ties.get(p)
                if ty in ("stop", "continue") and o is not None and abs(o["end"] - t) < 0.05:
                    o["end"] = t + d
                    if ty == "stop":
                        del open_ties[p]
                    continue
                e = {"t": t, "end": t + d, "p": p, "bar": i}
                out.append(e)
                if ty == "start":
                    open_ties[p] = e
    out.sort(key=lambda e: (e["t"], e["p"]))
    return out


class Sounding:
    """Fast lookup of the notes that sound at a time."""

    def __init__(self, notes):
        self.notes = sorted(notes, key=lambda e: e["t"])
        self.ts = [e["t"] for e in self.notes]
        self.maxdur = max((e["end"] - e["t"] for e in self.notes), default=0.0)

    def at(self, t):
        lo = bisect.bisect_left(self.ts, t - self.maxdur - EPS)
        hi = bisect.bisect_right(self.ts, t + EPS)
        return [e for e in self.notes[lo:hi] if e["t"] <= t + EPS and e["end"] > t + EPS]

    def starting(self, t0, t1):
        lo = bisect.bisect_left(self.ts, t0 - EPS)
        hi = bisect.bisect_left(self.ts, t1 - EPS)
        return self.notes[lo:hi]


def _runs(moves, test, min_len):
    count, cur = 0, 0
    for k, d in enumerate(moves):
        if test(d) and (cur == 0 or (d > 0) == (moves[k - 1] > 0)):
            cur += 1
        else:
            if cur >= min_len:
                count += 1
            cur = 1 if test(d) else 0
    return count + (cur >= min_len)


def _beats(bars):
    for b, (mo, bql, beat) in enumerate(bars):
        k = 0
        while k * beat < bql - EPS:
            yield b, mo + k * beat, beat
            k += 1


def measure(score, x: dict | None = None) -> dict | None:
    x = x or MM.extract(score)
    if x is None or not x["bars"]:
        return None
    hands = MM._hands(score)
    rh, lh = hands
    R, L = notes_of(rh), notes_of(lh)
    if len(L) < 16:
        return None
    bars, mel = x["bars"], x["mel"]
    nb = len(bars)
    per10 = 10.0 / nb
    SR, SL, SM = Sounding(R), Sounding(L), Sounding([{"t": e["t"], "end": e["end"], "p": e["p"]} for e in mel])

    # Figuration, bar by bar.
    content, shape, rhythm = {}, {}, {}
    by_bar = defaultdict(list)
    for e in L:
        by_bar[e["bar"]].append(e)
    for b, es in by_bar.items():
        mo, bql, beat = bars[b]
        loc = [(round((e["t"] - mo) / beat, 3), e["p"]) for e in es]
        rank = {p: i for i, p in enumerate(sorted({p for _, p in loc}))}
        content[b] = tuple(loc)
        shape[b] = tuple((t, rank[p]) for t, p in loc)
        rhythm[b] = tuple(sorted({t for t, _ in loc}))
    pairs = [b for b in content if b - 1 in content]
    same = sum(1 for b in pairs if content[b] == content[b - 1])
    srep = sum(1 for b in pairs if shape[b] == shape[b - 1])
    rrep = sum(1 for b in pairs if rhythm[b] == rhythm[b - 1])
    runs, cur = [], 1
    for b in range(1, nb):
        if b in shape and b - 1 in shape and shape[b] == shape[b - 1]:
            cur += 1
        else:
            runs.append(cur)
            cur = 1
    runs.append(cur)
    bnd = [b for b in range(4, nb, 4) if b in shape and b - 1 in shape]
    chg = sum(1 for b in bnd if shape[b] != shape[b - 1])

    # Bass line: the lowest LH note that starts in each beat.
    bass, down = [], []
    for b, bt, beat in _beats(bars):
        st = SL.starting(bt, bt + beat)
        if st:
            p = min(e["p"] for e in st)
            if not bass or bass[-1][1] != p:
                bass.append((bt, p, b))
        snd = SL.at(bt)
        if abs(bt - bars[b][0]) < EPS:
            down.append(min(e["p"] for e in snd) if snd else None)
    moves = [q[1] - p[1] for p, q in zip(bass, bass[1:])]
    am = [abs(d) for d in moves]
    rng = []
    for w in range(0, nb, 8):
        ps = [p for _, p, b in bass if w <= b < w + 8]
        if len(ps) >= 3:
            rng.append(max(ps) - min(ps))
    lament = 0
    k = 0
    while k < len(moves):
        j = k
        while j < len(moves) and moves[j] in (-1, -2):
            j += 1
        if j - k >= 4 and sum(moves[k:j]) <= -5:
            lament += 1
        k = max(j, k + 1)
    ped_bars, b = 0, 0
    while b < nb:
        j = b
        while j + 1 < nb and down[b] is not None and down[j + 1] is not None and down[j + 1] % 12 == down[b] % 12:
            j += 1
        if j - b + 1 >= 4:
            sets = {frozenset(e["p"] % 12 for e in SR.at(bars[i][0] + EPS)) for i in range(b, j + 1)}
            if len(sets) >= 2:
                ped_bars += j - b + 1
        b = j + 1

    # Top line of the LH.
    groups = defaultdict(list)
    for e in L:
        groups[round(e["t"], 4)].append(e["p"])
    tops = [max(groups[t]) for t in sorted(groups)]
    tmoves = [b - a for a, b in zip(tops, tops[1:]) if b != a]
    tsteps = sum(1 for d in tmoves if abs(d) <= 2)

    # Middle notes that continue a line.
    mel_on = {round(e["t"], 3) for e in mel}
    mel_set = {(round(e["t"], 3), e["p"]) for e in mel}
    lines = chrom_lines = 0
    mid_bar = defaultdict(lambda: [0, 0])
    mid_notes = []
    for hand, notes in (("R", R), ("L", L)):
        on = defaultdict(list)
        for e in notes:
            on[round(e["t"], 4)].append(e)
        prev_t, prev_mid = None, []
        for t in sorted(on):
            mp = [m["p"] for m in SM.at(t)]
            lowest = SL.at(t)
            bp = min((e["p"] for e in lowest), default=None)
            mids = [e for e in on[t] if (round(e["t"], 3), e["p"]) not in mel_set
                    and bp is not None and e["p"] > bp and (not mp or e["p"] < max(mp))]
            if not mids:
                continue
            beat = bars[mids[0]["bar"]][2]
            if prev_t is not None and t - prev_t <= beat + EPS and prev_mid:
                movers = []
                for e in mids:
                    d = min(prev_mid, key=lambda q: abs(q - e["p"]))
                    if e["p"] != d:
                        movers.append((e, e["p"] - d))
                if len(movers) == 1 and abs(movers[0][1]) <= 2:
                    e, d = movers[0]
                    lines += 1
                    chrom_lines += abs(d) == 1
                    mid_bar[e["bar"]][0] += 1
                    mid_bar[e["bar"]][1] += round(t, 3) not in mel_on
                    mid_notes.append((e, hand))
            prev_t, prev_mid = t, [e["p"] for e in mids]
    middle = {b for b, (n, ind) in mid_bar.items() if n >= 2 and ind >= 1}

    # Contrary motion, rhythmic independence, cross-rhythm, arpeggio span.
    con = sim = 0
    prev = None
    cross = wide = beats_n = 0
    r_on = {round(e["t"], 3) for e in R}
    l_on = sorted({round(e["t"], 3) for e in L})
    alone = sum(1 for t in l_on if t not in r_on)
    for b, bt, beat in _beats(bars):
        beats_n += 1
        m = SM.at(bt)
        lo = SL.at(bt)
        cur = (max(e["p"] for e in m), min(e["p"] for e in lo)) if m and lo else None
        if cur and prev:
            dm, db = cur[0] - prev[0], cur[1] - prev[1]
            if dm and db:
                if (dm > 0) != (db > 0):
                    con += 1
                else:
                    sim += 1
        prev = cur
        divs = []
        for S in (SR, SL):
            fr = {round(((e["t"] - bt) / beat) % 1, 3) for e in S.starting(bt, bt + beat)}
            three = any(abs(f - 1 / 3) < 0.02 or abs(f - 2 / 3) < 0.02 for f in fr)
            two = any(abs(f - 0.5) < 0.02 or abs(f - 0.25) < 0.02 or abs(f - 0.75) < 0.02 for f in fr)
            odd = any(min(abs(f * 12 - round(f * 12)), 1) > 0.05 for f in fr)
            divs.append((three, two, odd))
        (r3, r2, ro), (l3, l2, lo_) = divs
        if (r3 and l2 and not l3) or (l3 and r2 and not r3) or ((ro or lo_) and (r2 or r3 or ro) and (l2 or l3 or lo_)):
            cross += 1
        st = SL.starting(bt, bt + beat)
        if len({round(e["t"], 3) for e in st}) >= 3 and max(e["p"] for e in st) - min(e["p"] for e in st) >= 15:
            wide += 1

    lh_mel = 0
    for b in range(nb):
        mo, bql, _ = bars[b]
        lt = [max(groups[t]) for t in sorted(groups) if mo - EPS <= t < mo + bql - EPS]
        st = sum(1 for a, c in zip(lt, lt[1:]) if 0 < abs(c - a) <= 2)
        r_n = len({round(e["t"], 3) for e in SR.starting(mo, mo + bql)})
        if st >= 3 and len(lt) >= r_n:
            lh_mel += 1

    res = {
        "bars": nb,
        "lh_same_bar": MM._pct(same / len(pairs)) if pairs else 0,
        "lh_shape_repeat": MM._pct(srep / len(pairs)) if pairs else 0,
        "lh_rhythm_repeat": MM._pct(rrep / len(pairs)) if pairs else 0,
        "lh_new_figures": MM._pct(len(set(shape.values())) / len(shape)) if shape else 0,
        "lh_run_bars": round(sum(runs) / len(runs), 2),
        "lh_change_at_phrase": MM._pct(chg / len(bnd)) if bnd else 0,
        "bass_step_share": MM._pct(sum(1 for d in am if d <= 2) / len(am)) if am else 0,
        "bass_chromatic_share": MM._pct(sum(1 for d in am if d == 1) / len(am)) if am else 0,
        "chromatic_bass_lines_per10": round(_runs(moves, lambda d: abs(d) == 1, 3) * per10, 2),
        "lament_bass_per10": round(lament * per10, 2),
        "bass_mean_interval": round(sum(am) / len(am), 2) if am else 0,
        "bass_range_8bars": sorted(rng)[len(rng) // 2] if rng else 0,
        "pedal_share": MM._pct(ped_bars / nb),
        "lh_upper_step_share": MM._pct(tsteps / len(tmoves)) if tmoves else 0,
        "lh_upper_steps_per_bar": round(tsteps / nb, 2),
        "inner_line_per_bar": round(lines / nb, 2),
        "inner_chromatic_per_bar": round(chrom_lines / nb, 2),
        "middle_bars": MM._pct(len(middle) / nb),
        "contrary_share": MM._pct(con / (con + sim)) if con + sim else 0,
        "lh_alone_share": MM._pct(alone / len(l_on)) if l_on else 0,
        "cross_rhythm_per10": round(cross * per10, 2),
        "wide_arpeggio_share": MM._pct(wide / beats_n) if beats_n else 0,
        "lh_melody_bars": MM._pct(lh_mel / nb),
    }
    res["_middle"] = sorted(middle)
    res["_mid_notes"] = mid_notes
    res["_bass"] = bass
    return res


def warnings(m: dict, genre: str = "") -> list[str]:
    out = []
    fam = family(genre)
    ranges = RANGES.get(fam, RANGES.get("all", {}))
    for k, side in WARN_KEYS.items():
        r = ranges.get(k)
        if not r or k not in m:
            continue
        v = m[k]
        if (side == "low" and v < r["p10"]) or (side == "high" and v > r["p90"]):
            out.append(f"left hand too static: {LABELS[k]} = {v} (Chopin {fam} p10-p90 {r['p10']}-{r['p90']}, "
                       f"median {r['p50']}); see references/free-left-hand.md")
    return out


def main() -> int:
    genre = sys.argv[2] if len(sys.argv) > 2 else ""
    ranges = RANGES.get(family(genre), RANGES.get("all", {}))
    m = measure(converter.parse(sys.argv[1]))
    if m is None:
        print("no two-hand texture found")
        return 1
    for k, v in m.items():
        if k.startswith("_"):
            continue
        r = ranges.get(k)
        print(f"{k:28s} {v!s:>8}" + (f"   Chopin p10/p50/p90 {r['p10']}/{r['p50']}/{r['p90']}" if r else ""))
    for w in warnings(m, genre):
        print("warning:", w)
    return 0


if __name__ == "__main__":
    sys.exit(main())
