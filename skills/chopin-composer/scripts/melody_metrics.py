#!/usr/bin/env python3
"""Measure how free the right-hand melody of a piano score is.

The melody is the top line of the right hand ("skyline"): the highest new note at
each onset, without inner notes that start under a held melody note. Tied notes
are one note. The measures and the Chopin ranges are in references/free-melody.md.

    python melody_metrics.py piece.musicxml [ballade]   # print the measures and the warnings
"""

from __future__ import annotations

import bisect
import math
import sys
from collections import Counter

from music21 import converter

EPS = 1e-4
ORNAMENTS = ("Trill", "Turn", "InvertedTurn", "Mordent", "InvertedMordent", "Shake", "Schleifer", "Tremolo")
REGULAR_TUPLETS = {1, 2, 3, 4, 6, 8, 12, 16, 24}

MAJOR = [6.35, 2.23, 3.48, 2.33, 4.38, 4.09, 2.52, 5.19, 2.39, 3.66, 2.29, 2.88]
MINOR = [6.33, 2.68, 3.52, 5.38, 2.60, 3.53, 2.54, 4.75, 3.98, 2.69, 3.34, 3.17]
SCALE = {"major": {0, 2, 4, 5, 7, 9, 11}, "minor": {0, 2, 3, 5, 7, 8, 9, 10, 11}}

# Chopin ranges: 10th, 50th and 90th percentile for each family of works
# (lyrical: Ballades, Nocturnes, Impromptus). scripts/analyze_melody.py writes this block.
# BEGIN RANGES
RANGES: dict[str, dict[str, dict]] = {
    "all": {
        "melody_notes": {"p10": 125.9, "p50": 358.5, "p90": 861.7},
        "notes_per_bar": {"p10": 3.267, "p50": 4.345, "p90": 8.512},
        "ioi_entropy": {"p10": 0.775, "p50": 2.197, "p90": 2.964},
        "bar_variety": {"p10": 1.248, "p50": 2.244, "p90": 2.914},
        "uniform_bars": {"p10": 0.03, "p50": 0.223, "p90": 0.797},
        "fine_share": {"p10": 0.045, "p50": 0.207, "p90": 0.515},
        "long_short": {"p10": 0.04, "p50": 0.168, "p90": 0.256},
        "dotted": {"p10": 0.0, "p50": 0.053, "p90": 0.169},
        "syncopation": {"p10": 0.0, "p50": 0.001, "p90": 0.021},
        "ties_over_bar_per10": {"p10": 0.0, "p50": 0.32, "p90": 1.43},
        "offset_from_bass": {"p10": 0.0, "p50": 0.058, "p90": 0.179},
        "irregular_groups_per10": {"p10": 0.0, "p50": 0.0, "p90": 0.582},
        "fast_runs_per10": {"p10": 0.0, "p50": 0.0, "p90": 1.578},
        "run_length": {"p10": 0.0, "p50": 0.0, "p90": 32.83},
        "held_then_run": {"p10": 0.0, "p50": 0.0, "p90": 0.71},
        "grace_per10": {"p10": 0.0, "p50": 0.87, "p90": 3.173},
        "ornaments_per10": {"p10": 0.0, "p50": 1.405, "p90": 4.299},
        "mean_interval": {"p10": 2.029, "p50": 2.785, "p90": 4.228},
        "leap_share": {"p10": 0.097, "p50": 0.182, "p90": 0.346},
        "big_leap_share": {"p10": 0.022, "p50": 0.071, "p90": 0.208},
        "leap_recovery": {"p10": 0.514, "p50": 0.72, "p90": 0.876},
        "chromatic_share": {"p10": 0.043, "p50": 0.109, "p90": 0.172},
        "chromatic_step_share": {"p10": 0.012, "p50": 0.048, "p90": 0.103},
        "range_4bars": {"p10": 10.0, "p50": 13.5, "p90": 20.0},
        "climax_position": {"p10": 0.24, "p50": 0.43, "p90": 0.59},
        "varied_returns": {"p10": 0.0, "p50": 0.2, "p90": 0.549},
        "rhythm_repeat": {"p10": 0.05, "p50": 0.203, "p90": 0.704},
    },
    "lyrical": {
        "melody_notes": {"p10": 343.0, "p50": 622.0, "p90": 1281.0},
        "notes_per_bar": {"p10": 4.97, "p50": 6.78, "p90": 10.97},
        "ioi_entropy": {"p10": 1.5, "p50": 2.724, "p90": 3.179},
        "bar_variety": {"p10": 1.517, "p50": 2.16, "p90": 2.965},
        "uniform_bars": {"p10": 0.07, "p50": 0.293, "p90": 0.707},
        "fine_share": {"p10": 0.172, "p50": 0.334, "p90": 0.549},
        "long_short": {"p10": 0.056, "p50": 0.131, "p90": 0.251},
        "dotted": {"p10": 0.012, "p50": 0.042, "p90": 0.071},
        "syncopation": {"p10": 0.0, "p50": 0.006, "p90": 0.024},
        "ties_over_bar_per10": {"p10": 0.07, "p50": 0.52, "p90": 2.0},
        "offset_from_bass": {"p10": 0.011, "p50": 0.096, "p90": 0.204},
        "irregular_groups_per10": {"p10": 0.0, "p50": 0.27, "p90": 1.29},
        "fast_runs_per10": {"p10": 0.08, "p50": 0.64, "p90": 3.46},
        "run_length": {"p10": 7.2, "p50": 17.1, "p90": 57.9},
        "held_then_run": {"p10": 0.0, "p50": 0.286, "p90": 0.875},
        "grace_per10": {"p10": 0.13, "p50": 1.64, "p90": 3.51},
        "ornaments_per10": {"p10": 0.2, "p50": 2.1, "p90": 5.11},
        "mean_interval": {"p10": 2.02, "p50": 2.79, "p90": 4.5},
        "leap_share": {"p10": 0.105, "p50": 0.196, "p90": 0.355},
        "big_leap_share": {"p10": 0.024, "p50": 0.077, "p90": 0.209},
        "leap_recovery": {"p10": 0.619, "p50": 0.73, "p90": 0.886},
        "chromatic_share": {"p10": 0.075, "p50": 0.128, "p90": 0.164},
        "chromatic_step_share": {"p10": 0.029, "p50": 0.069, "p90": 0.099},
        "range_4bars": {"p10": 10.0, "p50": 15.0, "p90": 20.0},
        "climax_position": {"p10": 0.27, "p50": 0.43, "p90": 0.56},
        "varied_returns": {"p10": 0.092, "p50": 0.333, "p90": 0.804},
        "rhythm_repeat": {"p10": 0.028, "p50": 0.197, "p90": 0.407},
    },
    "mazurka": {
        "melody_notes": {"p10": 201.6, "p50": 343.0, "p90": 611.8},
        "notes_per_bar": {"p10": 3.423, "p50": 3.96, "p90": 4.607},
        "ioi_entropy": {"p10": 1.73, "p50": 2.2, "p90": 2.771},
        "bar_variety": {"p10": 1.983, "p50": 2.331, "p90": 2.88},
        "uniform_bars": {"p10": 0.012, "p50": 0.161, "p90": 0.392},
        "fine_share": {"p10": 0.05, "p50": 0.144, "p90": 0.272},
        "long_short": {"p10": 0.117, "p50": 0.188, "p90": 0.251},
        "dotted": {"p10": 0.025, "p50": 0.098, "p90": 0.175},
        "syncopation": {"p10": 0.0, "p50": 0.0, "p90": 0.015},
        "ties_over_bar_per10": {"p10": 0.0, "p50": 0.33, "p90": 1.171},
        "offset_from_bass": {"p10": 0.001, "p50": 0.056, "p90": 0.121},
        "irregular_groups_per10": {"p10": 0.0, "p50": 0.0, "p90": 0.07},
        "fast_runs_per10": {"p10": 0.0, "p50": 0.0, "p90": 0.0},
        "run_length": {"p10": 0.0, "p50": 0.0, "p90": 0.0},
        "held_then_run": {"p10": 0.0, "p50": 0.0, "p90": 0.0},
        "grace_per10": {"p10": 0.015, "p50": 0.985, "p90": 3.001},
        "ornaments_per10": {"p10": 0.172, "p50": 1.58, "p90": 4.209},
        "mean_interval": {"p10": 2.236, "p50": 2.74, "p90": 3.524},
        "leap_share": {"p10": 0.1, "p50": 0.161, "p90": 0.264},
        "big_leap_share": {"p10": 0.022, "p50": 0.059, "p90": 0.119},
        "leap_recovery": {"p10": 0.553, "p50": 0.721, "p90": 0.833},
        "chromatic_share": {"p10": 0.035, "p50": 0.094, "p90": 0.171},
        "chromatic_step_share": {"p10": 0.016, "p50": 0.043, "p90": 0.108},
        "range_4bars": {"p10": 10.0, "p50": 13.0, "p90": 17.0},
        "climax_position": {"p10": 0.24, "p50": 0.415, "p90": 0.591},
        "varied_returns": {"p10": 0.0, "p50": 0.159, "p90": 0.473},
        "rhythm_repeat": {"p10": 0.086, "p50": 0.178, "p90": 0.354},
    },
    "prelude": {
        "melody_notes": {"p10": 61.8, "p50": 157.0, "p90": 538.8},
        "notes_per_bar": {"p10": 2.56, "p50": 4.67, "p90": 13.82},
        "ioi_entropy": {"p10": 0.055, "p50": 1.732, "p90": 2.881},
        "bar_variety": {"p10": 1.006, "p50": 1.938, "p90": 2.629},
        "uniform_bars": {"p10": 0.021, "p50": 0.413, "p90": 1.0},
        "fine_share": {"p10": 0.001, "p50": 0.194, "p90": 0.663},
        "long_short": {"p10": 0.0, "p50": 0.059, "p90": 0.295},
        "dotted": {"p10": 0.0, "p50": 0.008, "p90": 0.211},
        "syncopation": {"p10": 0.0, "p50": 0.0, "p90": 0.02},
        "ties_over_bar_per10": {"p10": 0.0, "p50": 0.0, "p90": 1.616},
        "offset_from_bass": {"p10": 0.0, "p50": 0.018, "p90": 0.453},
        "irregular_groups_per10": {"p10": 0.0, "p50": 0.0, "p90": 0.664},
        "fast_runs_per10": {"p10": 0.0, "p50": 0.0, "p90": 1.116},
        "run_length": {"p10": 0.0, "p50": 0.0, "p90": 288.0},
        "held_then_run": {"p10": 0.0, "p50": 0.0, "p90": 0.533},
        "grace_per10": {"p10": 0.0, "p50": 0.29, "p90": 1.524},
        "ornaments_per10": {"p10": 0.0, "p50": 0.3, "p90": 2.868},
        "mean_interval": {"p10": 1.368, "p50": 3.05, "p90": 6.698},
        "leap_share": {"p10": 0.07, "p50": 0.231, "p90": 0.638},
        "big_leap_share": {"p10": 0.008, "p50": 0.086, "p90": 0.384},
        "leap_recovery": {"p10": 0.333, "p50": 0.667, "p90": 0.944},
        "chromatic_share": {"p10": 0.03, "p50": 0.091, "p90": 0.176},
        "chromatic_step_share": {"p10": 0.0, "p50": 0.034, "p90": 0.091},
        "range_4bars": {"p10": 8.8, "p50": 14.0, "p90": 24.0},
        "climax_position": {"p10": 0.202, "p50": 0.5, "p90": 0.612},
        "varied_returns": {"p10": 0.0, "p50": 0.2, "p90": 0.333},
        "rhythm_repeat": {"p10": 0.039, "p50": 0.391, "p90": 0.988},
    },
}
# END RANGES
FAMILY = {"ballade": "lyrical", "nocturne": "lyrical", "impromptu": "lyrical", "berceuse": "lyrical",
          "barcarolle": "lyrical", "mazurka": "mazurka", "prelude": "prelude"}
# The direction tells which side is "too even": "low" warns below p10, "high" warns above p90.
WARN_KEYS = {
    "ioi_entropy": "low", "bar_variety": "low", "uniform_bars": "high", "fine_share": "low",
    "long_short": "low", "dotted": "low", "syncopation": "low", "ties_over_bar_per10": "low",
    "offset_from_bass": "low", "ornaments_per10": "low", "chromatic_step_share": "low",
    "leap_recovery": "low", "varied_returns": "low", "rhythm_repeat": "high",
}
LABELS = {
    "ioi_entropy": "rhythm entropy (bits)",
    "bar_variety": "different note values in each bar",
    "uniform_bars": "share of bars with one note value",
    "fine_share": "share of notes off the eighth grid",
    "long_short": "share of long-short pairs",
    "dotted": "share of dotted (3:1) pairs",
    "syncopation": "share of syncopated notes",
    "ties_over_bar_per10": "notes held over the bar line, per 10 bars",
    "offset_from_bass": "share of bass beats where the melody enters late",
    "irregular_groups_per10": "irregular groups (5, 7, 9...), per 10 bars",
    "fast_runs_per10": "fioriture (6+ fast notes), per 10 bars",
    "run_length": "mean fioritura length (notes)",
    "held_then_run": "share of fioriture after a held note",
    "grace_per10": "grace-note groups, per 10 bars",
    "ornaments_per10": "grace notes and ornaments, per 10 bars",
    "mean_interval": "mean interval (semitones)",
    "leap_share": "share of leaps (4th or more)",
    "big_leap_share": "share of leaps of a 6th or more",
    "leap_recovery": "share of leaps followed by a turn back",
    "chromatic_share": "share of chromatic notes",
    "chromatic_step_share": "share of chromatic passing and neighbour notes",
    "range_4bars": "median range in 4 bars (semitones)",
    "climax_position": "mean climax position in 8 bars (0-1)",
    "varied_returns": "share of returns that are varied",
    "rhythm_repeat": "share of bars with the rhythm of the bar before",
}


def _key(pcw: list[float]) -> tuple[int, str]:
    best, res = -2.0, (0, "major")
    mean_w = sum(pcw) / 12
    if mean_w <= 0:
        return res
    for t in range(12):
        for mode, prof in (("major", MAJOR), ("minor", MINOR)):
            rot = [prof[(i - t) % 12] for i in range(12)]
            mp = sum(rot) / 12
            num = sum((a - mean_w) * (b - mp) for a, b in zip(pcw, rot))
            den = math.sqrt(sum((a - mean_w) ** 2 for a in pcw) * sum((b - mp) ** 2 for b in rot))
            r = num / den if den else -2
            if r > best:
                best, res = r, (t, mode)
    return res


def _hands(score):
    parts = [p for p in score.parts if p.recurse().notes]
    if len(parts) < 2:
        return None
    def mean(p):
        mids = [x.midi for n in p.recurse().notes for x in n.pitches]
        return sum(mids) / len(mids)
    parts.sort(key=mean)
    return parts[-1], parts[0]


def _events(part):
    """Return note events, grace/ornament counts and the bar list of one part."""
    evs, bars, numbers, graces, orns = [], [], [], Counter(), Counter()
    prev_grace = False
    beat, bar_ql = 1.0, 4.0
    for i, m in enumerate(part.getElementsByClass("Measure")):
        ts = m.timeSignature or m.getContextByClass("TimeSignature")
        if ts is not None:
            beat, bar_ql = float(ts.beatDuration.quarterLength), float(ts.barDuration.quarterLength)
        mo = float(m.offset)
        actual = float(m.duration.quarterLength)
        if i == 0 and 0 < actual < bar_ql - EPS:
            mo -= bar_ql - actual
        bars.append((mo, bar_ql, beat))
        numbers.append(m.number)
        for n in m.flatten().notes:
            if n.duration.isGrace:
                if not prev_grace:
                    graces[i] += 1
                prev_grace = True
                continue
            prev_grace = False
            notes = list(n.notes) if n.isChord else [n]
            top = max(notes, key=lambda x: x.pitch.midi)
            tie = (top.tie or n.tie)
            orns[i] += sum(1 for e in n.expressions if type(e).__name__ in ORNAMENTS)
            tup = n.duration.tuplets
            evs.append({"t": mo + float(n.offset), "dur": float(n.duration.quarterLength), "p": top.pitch.midi,
                        "pcs": [x.pitch.pitchClass for x in notes], "bar": i,
                        "tie": tie.type if tie is not None else None,
                        "tup": tup[0].numberNotesActual if tup else 1})
    evs.sort(key=lambda e: (e["t"], -e["p"]))
    return evs, bars, numbers, graces, orns


def skyline(evs):
    mel = []
    i = 0
    while i < len(evs):
        e = evs[i]
        j = i
        while j < len(evs) and abs(evs[j]["t"] - e["t"]) < EPS:
            j += 1
        i = j
        if e["tie"] in ("stop", "continue") and mel and mel[-1]["p"] == e["p"] and abs(mel[-1]["end"] - e["t"]) < 0.05:
            mel[-1]["end"] = e["t"] + e["dur"]
            continue
        if mel and e["t"] < mel[-1]["end"] - EPS and e["p"] < mel[-1]["p"]:
            continue
        if mel and e["t"] < mel[-1]["end"] - EPS:
            mel[-1]["end"] = e["t"]
        mel.append({"t": e["t"], "p": e["p"], "end": e["t"] + e["dur"], "bar": e["bar"], "tup": e["tup"]})
    return mel


def _entropy(values) -> float:
    c = Counter(values)
    n = sum(c.values())
    return -sum(v / n * math.log2(v / n) for v in c.values()) if n else 0.0


def _pct(x: float) -> float:
    return round(x, 3)


def extract(score) -> dict | None:
    """Return the melody, the bars (offset, length, beat), the bar numbers and the ornament counts."""
    hands = _hands(score)
    if hands is None:
        return None
    rh, lh = hands
    revs, bars, numbers, graces, orns = _events(rh)
    levs = _events(lh)[0]
    mel = skyline(revs)
    for k, e in enumerate(mel):
        nxt = mel[k + 1]["t"] if k + 1 < len(mel) else e["end"]
        e["ioi"] = max(nxt - e["t"], EPS)
        e["beat"] = bars[e["bar"]][2]
        e["local"] = e["t"] - bars[e["bar"]][0]
    return {"mel": mel, "bars": bars, "numbers": numbers, "graces": graces, "orns": orns,
            "revs": revs, "levs": levs}


def measure(score) -> dict | None:
    x = extract(score)
    if x is None or len(x["mel"]) < 16 or not x["bars"]:
        return None
    mel, bars, revs, levs = x["mel"], x["bars"], x["revs"], x["levs"]
    graces, orns = sum(x["graces"].values()), sum(x["orns"].values())
    n_bars = len(bars)
    per10 = 10.0 / n_bars
    bar_end = lambda b: bars[b][0] + bars[b][1]

    q = lambda x, b: round(x / b * 24) / 24
    iois = [q(min(e["ioi"], 2 * bars[e["bar"]][1]), e["beat"]) for e in mel]

    by_bar: dict[int, list] = {}
    for e in mel:
        by_bar.setdefault(e["bar"], []).append(e)
    variety, uniform, multi = [], 0, 0
    for b, es in by_bar.items():
        vals = [q(min(e["ioi"], bar_end(b) - e["t"]), e["beat"]) for e in es]
        if len(es) >= 2:
            variety.append(len(set(vals)))
        if len(es) >= 3:
            multi += 1
            uniform += len(set(vals[:-1])) == 1 and vals[-1] >= vals[0] - EPS
    fine = sum(1 for e in mel if abs((e["local"] / 0.5) - round(e["local"] / 0.5)) > 0.01)

    pairs = [(a["ioi"], b["ioi"]) for a, b in zip(mel, mel[1:]) if a["end"] >= b["t"] - EPS]
    long_short = sum(1 for a, b in pairs if a >= 1.9 * b)
    dotted = sum(1 for a, b in pairs if abs(a - 3 * b) < 0.02)

    sync = ties = 0
    for e in mel:
        beat = e["beat"]
        pos = e["local"] / beat
        on_beat = abs(pos - round(pos)) < 0.01
        nxt_beat = bars[e["bar"]][0] + (math.floor(pos + 0.01) + 1) * beat
        if not on_beat and e["end"] > nxt_beat + 0.01 and e["ioi"] > nxt_beat - e["t"] + 0.01:
            sync += 1
        if e["end"] > bar_end(e["bar"]) + 0.01 and e["ioi"] > bar_end(e["bar"]) - e["t"] + 0.01:
            ties += 1

    lh_on = {round(e["t"], 3) for e in levs}
    mel_on = sorted(round(e["t"], 3) for e in mel)
    active = late = 0
    for (mo, bql, beat) in bars:
        k = 0
        while k * beat < bql - EPS:
            bt = round(mo + k * beat, 3)
            k += 1
            if bt not in lh_on:
                continue
            i0 = bisect.bisect_left(mel_on, bt - 0.002)
            i1 = bisect.bisect_left(mel_on, bt + beat - 0.002)
            if i1 <= i0:
                continue
            active += 1
            if abs(mel_on[i0] - bt) > 0.01:
                late += 1

    groups = 0
    prev = 1
    for e in mel:
        if e["tup"] not in REGULAR_TUPLETS and e["tup"] != prev:
            groups += 1
        prev = e["tup"]
    runs, run = [], []
    for k, e in enumerate(mel):
        if e["ioi"] <= 0.25 + EPS:
            run.append(k)
        else:
            if len(run) >= 6:
                runs.append(run)
            run = []
    if len(run) >= 6:
        runs.append(run)
    held = sum(1 for r in runs if r[0] > 0 and mel[r[0] - 1]["ioi"] >= mel[r[0] - 1]["beat"] - EPS)

    ints = [b["p"] - a["p"] for a, b in zip(mel, mel[1:]) if b["t"] - a["end"] <= a["beat"] + EPS]
    abs_i = [abs(x) for x in ints]
    leaps = [k for k, x in enumerate(ints) if abs(x) >= 5]
    recov = sum(1 for k in leaps if k + 1 < len(ints) and ints[k + 1] * ints[k] < 0)

    chrom = chrom_step = 0
    win_key = {}
    for w in range(0, n_bars, 4):
        pcw = [0.0] * 12
        for e in revs + levs:
            if w <= e["bar"] < w + 4:
                for pc in e["pcs"]:
                    pcw[pc] += e["dur"]
        win_key[w // 4] = _key(pcw)
    for k, e in enumerate(mel):
        t, mode = win_key[e["bar"] // 4]
        if (e["p"] - t) % 12 not in SCALE[mode]:
            chrom += 1
            if 0 < k < len(mel) - 1 and abs(e["p"] - mel[k - 1]["p"]) <= 2 and abs(mel[k + 1]["p"] - e["p"]) <= 2:
                chrom_step += 1

    ranges, climax = [], []
    for w in range(0, n_bars, 4):
        ps = [e["p"] for e in mel if w <= e["bar"] < w + 4]
        if len(ps) >= 4:
            ranges.append(max(ps) - min(ps))
    for w in range(0, n_bars - 7, 8):
        es = [e for e in mel if w <= e["bar"] < w + 8]
        if len(es) >= 6:
            top = max(es, key=lambda e: e["p"])
            span = bars[min(w + 7, n_bars - 1)][0] + bars[min(w + 7, n_bars - 1)][1] - bars[w][0]
            climax.append((top["t"] - bars[w][0]) / span)

    def window(b):
        pts = []
        for bb in (b, b + 1):
            if bb >= n_bars:
                return None
            mo, bql, beat = bars[bb]
            for k in range(int(round(bql / beat))):
                bt = mo + k * beat
                snd = [e for e in by_bar.get(bb, []) + by_bar.get(bb - 1, []) if e["t"] <= bt + EPS < e["end"] + EPS]
                if not snd:
                    return None
                pts.append(max(snd, key=lambda e: e["t"])["p"])
        if len(set(pts)) < 3:
            return None
        return tuple(x - pts[0] for x in pts)

    def surface(b):
        es = by_bar.get(b, []) + by_bar.get(b + 1, [])
        if not es:
            return None
        return tuple((round(e["t"] - bars[b][0], 3), e["p"] - es[0]["p"]) for e in es)

    seen: dict[tuple, int] = {}
    returns = varied = 0
    for b in range(n_bars - 1):
        sk = window(b)
        if sk is None:
            continue
        if sk in seen and b - seen[sk] >= 2:
            returns += 1
            varied += surface(b) != surface(seen[sk])
        seen.setdefault(sk, b)

    rhythm = {b: tuple(round(e["t"] - bars[b][0], 3) for e in es) for b, es in by_bar.items()}
    rep_pairs = [(b, b - 1) for b in rhythm if b - 1 in rhythm and len(rhythm[b]) >= 2]
    rep = sum(1 for b, a in rep_pairs if rhythm[a] == rhythm[b])

    return {
        "bars": n_bars, "melody_notes": len(mel), "notes_per_bar": round(len(mel) / n_bars, 2),
        "ioi_entropy": round(_entropy(iois), 3),
        "bar_variety": round(sum(variety) / len(variety), 3) if variety else 0,
        "uniform_bars": _pct(uniform / multi) if multi else 0,
        "fine_share": _pct(fine / len(mel)),
        "long_short": _pct(long_short / len(pairs)) if pairs else 0,
        "dotted": _pct(dotted / len(pairs)) if pairs else 0,
        "syncopation": _pct(sync / len(mel)),
        "ties_over_bar_per10": round(ties * per10, 2),
        "offset_from_bass": _pct(late / active) if active else 0,
        "irregular_groups_per10": round(groups * per10, 2),
        "fast_runs_per10": round(len(runs) * per10, 2),
        "run_length": round(sum(len(r) for r in runs) / len(runs), 1) if runs else 0,
        "held_then_run": _pct(held / len(runs)) if runs else 0,
        "grace_per10": round(graces * per10, 2),
        "ornaments_per10": round((graces + orns) * per10, 2),
        "mean_interval": round(sum(abs_i) / len(abs_i), 2) if abs_i else 0,
        "leap_share": _pct(len(leaps) / len(ints)) if ints else 0,
        "big_leap_share": _pct(sum(1 for x in abs_i if x >= 8) / len(ints)) if ints else 0,
        "leap_recovery": _pct(recov / len(leaps)) if leaps else 0,
        "chromatic_share": _pct(chrom / len(mel)),
        "chromatic_step_share": _pct(chrom_step / len(mel)),
        "range_4bars": sorted(ranges)[len(ranges) // 2] if ranges else 0,
        "climax_position": round(sum(climax) / len(climax), 2) if climax else 0,
        "returns": returns,
        "varied_returns": _pct(varied / returns) if returns else 1.0,
        "rhythm_repeat": _pct(rep / len(rep_pairs)) if rep_pairs else 0,
    }


def skeletons(x: dict) -> dict[int, tuple[tuple, int]]:
    """Beat-pitch skeleton of each 2-bar window (transposition-free) and its first pitch."""
    mel, bars = x["mel"], x["bars"]
    by_bar: dict[int, list] = {}
    for e in mel:
        by_bar.setdefault(e["bar"], []).append(e)
    out = {}
    for b in range(len(bars) - 1):
        pts = []
        for bb in (b, b + 1):
            mo, bql, beat = bars[bb]
            for k in range(int(round(bql / beat))):
                bt = mo + k * beat
                snd = [e for e in by_bar.get(bb, []) + by_bar.get(bb - 1, []) if e["t"] <= bt + EPS < e["end"] + EPS]
                if not snd:
                    pts = None
                    break
                pts.append(max(snd, key=lambda e: e["t"])["p"])
            if pts is None:
                break
        if pts and len(set(pts)) >= 3:
            out[b] = (tuple(p - pts[0] for p in pts), pts[0])
    return out


def return_bars(x: dict, transposed: bool = False) -> set[int]:
    """Bars where a 2-bar melody skeleton comes back (only at a new pitch level if transposed)."""
    seen: dict[tuple, tuple[int, int]] = {}
    out = set()
    for b, (sk, p0) in sorted(skeletons(x).items()):
        if sk in seen and b - seen[sk][0] >= 2:
            if not transposed or (p0 - seen[sk][1]) % 12:
                out.update((b, b + 1))
        seen.setdefault(sk, (b, p0))
    return out


def family(genre: str) -> str:
    return FAMILY.get((genre or "").strip().lower(), "all")


def evenness_warnings(m: dict, genre: str = "") -> list[str]:
    out = []
    fam = family(genre)
    ranges = RANGES.get(fam, RANGES.get("all", {}))
    for k, side in WARN_KEYS.items():
        r = ranges.get(k)
        if not r or k not in m:
            continue
        v = m[k]
        if k == "varied_returns" and m.get("returns", 0) < 3:
            continue
        if (side == "low" and v < r["p10"]) or (side == "high" and v > r["p90"]):
            out.append(f"melody too even: {LABELS[k]} = {v} (Chopin {fam} p10-p90 {r['p10']}-{r['p90']}, "
                       f"median {r['p50']}); see references/free-melody.md")
    return out


def main() -> int:
    genre = sys.argv[2] if len(sys.argv) > 2 else ""
    ranges = RANGES.get(family(genre), RANGES.get("all", {}))
    m = measure(converter.parse(sys.argv[1]))
    if m is None:
        print("no two-hand melody found")
        return 1
    for k, v in m.items():
        r = ranges.get(k)
        print(f"{k:24s} {v!s:>8}" + (f"   Chopin p10/p50/p90 {r['p10']}/{r['p50']}/{r['p90']}" if r else ""))
    for w in evenness_warnings(m, genre):
        print("warning:", w)
    return 0


if __name__ == "__main__":
    sys.exit(main())
