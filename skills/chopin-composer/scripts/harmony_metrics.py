#!/usr/bin/env python3
"""Measure the harmonic surprise of a piano score.

One chord for each beat (template match on the sounding notes, lowest note as bass),
a key for each 4-bar window (Krumhansl profiles on 8 bars). A chord token is the
root degree in the local key, the chord quality and the mode of the key, for example
"m:7:Mm7" (V7 in minor). The surprise of a chord change is -log2 P(next | previous)
in a bigram model of Chopin's chord changes (harmony_model.json). The measures, the
surprise devices and the Chopin ranges are in references/harmonic-surprise.md.

    python harmony_metrics.py piece.musicxml [ballade]   # print the measures, devices and warnings
"""

from __future__ import annotations

import json
import math
import sys
from collections import Counter, defaultdict
from pathlib import Path

from music21 import converter

import melody_metrics as MM
import texture_metrics as TM

EPS = MM.EPS
MODEL_PATH = Path(__file__).resolve().parent / "harmony_model.json"
QUALITIES = {
    "M": (0, 4, 7), "m": (0, 3, 7), "o": (0, 3, 6), "+": (0, 4, 8), "Mm7": (0, 4, 7, 10),
    "MM7": (0, 4, 7, 11), "mm7": (0, 3, 7, 10), "%7": (0, 3, 6, 10), "o7": (0, 3, 6, 9),
}
SCALE = {"M": {0, 2, 4, 5, 7, 9, 11}, "m": {0, 2, 3, 5, 7, 8, 10, 11}}
DIATONIC = {
    "M": {(0, "M"), (2, "m"), (4, "m"), (5, "M"), (7, "M"), (9, "m"), (11, "o"), (7, "Mm7"), (0, "MM7"),
          (5, "MM7"), (2, "mm7"), (4, "mm7"), (9, "mm7"), (11, "%7")},
    "m": {(0, "m"), (2, "o"), (3, "M"), (5, "m"), (7, "M"), (8, "M"), (10, "M"), (11, "o"), (7, "Mm7"),
          (11, "o7"), (2, "%7"), (5, "mm7"), (3, "MM7"), (8, "MM7"), (0, "mm7"), (10, "Mm7")},
}
BETA = 5.0

# Chopin ranges: 10th, 50th and 90th percentile for each family of works.
# scripts/analyze_texture.py writes this block.
# BEGIN RANGES
RANGES: dict[str, dict[str, dict]] = {
    "all": {
        "chords_per_bar": {"p10": 1.404, "p50": 1.89, "p90": 2.992},
        "surprise_mean": {"p10": 4.402, "p50": 5.808, "p90": 6.77},
        "surprise_bar_peak": {"p10": 5.25, "p50": 7.296, "p90": 8.991},
        "surprise_per10": {"p10": 0.22, "p50": 1.85, "p90": 3.42},
        "longest_plain_bars": {"p10": 9.0, "p50": 19.0, "p90": 43.0},
        "event_spacing_cv": {"p10": 0.354, "p50": 0.984, "p90": 1.35},
        "event_coda_share": {"p10": 0.0, "p50": 0.069, "p90": 0.25},
        "chromatic_chord_share": {"p10": 0.246, "p50": 0.429, "p90": 0.564},
        "key_changes_per10": {"p10": 0.554, "p50": 1.06, "p90": 1.506},
        "third_key_changes_per10": {"p10": 0.0, "p50": 0.3, "p90": 0.662},
        "deceptive_per10": {"p10": 0.0, "p50": 0.0, "p90": 0.266},
        "mixture_per10": {"p10": 0.15, "p50": 0.87, "p90": 2.418},
        "neapolitan_per10": {"p10": 0.0, "p50": 0.09, "p90": 0.536},
        "aug6_per10": {"p10": 0.0, "p50": 0.0, "p90": 0.306},
        "dim7_per10": {"p10": 0.0, "p50": 0.37, "p90": 1.752},
        "dim7_chain_per10": {"p10": 0.0, "p50": 0.0, "p90": 0.098},
        "dim7_pivot_per10": {"p10": 0.0, "p50": 0.2, "p90": 0.922},
        "chromatic_sequence_per10": {"p10": 0.0, "p50": 0.0, "p90": 0.05},
        "dom7_down_semitone_per10": {"p10": 0.0, "p50": 0.0, "p90": 0.318},
        "dominant_chain_per10": {"p10": 0.0, "p50": 0.0, "p90": 0.588},
        "chromatic_mediant_per10": {"p10": 0.0, "p50": 0.11, "p90": 0.694},
        "unprepared_per10": {"p10": 0.0, "p50": 0.03, "p90": 0.486},
        "tonic_delay_bars": {"p10": 0.0, "p50": 2.0, "p90": 41.8},
        "transposed_returns_per10": {"p10": 0.0, "p50": 0.13, "p90": 0.456},
    },
    "lyrical": {
        "chords_per_bar": {"p10": 1.455, "p50": 1.91, "p90": 3.195},
        "surprise_mean": {"p10": 4.9, "p50": 6.133, "p90": 6.651},
        "surprise_bar_peak": {"p10": 6.358, "p50": 7.712, "p90": 9.331},
        "surprise_per10": {"p10": 1.075, "p50": 2.005, "p90": 3.875},
        "longest_plain_bars": {"p10": 10.5, "p50": 18.5, "p90": 51.5},
        "event_spacing_cv": {"p10": 0.736, "p50": 1.067, "p90": 1.349},
        "event_coda_share": {"p10": 0.0, "p50": 0.118, "p90": 0.242},
        "chromatic_chord_share": {"p10": 0.348, "p50": 0.436, "p90": 0.542},
        "key_changes_per10": {"p10": 0.58, "p50": 1.265, "p90": 1.625},
        "third_key_changes_per10": {"p10": 0.0, "p50": 0.4, "p90": 0.715},
        "deceptive_per10": {"p10": 0.0, "p50": 0.0, "p90": 0.34},
        "mixture_per10": {"p10": 0.47, "p50": 0.92, "p90": 2.44},
        "neapolitan_per10": {"p10": 0.0, "p50": 0.22, "p90": 0.62},
        "aug6_per10": {"p10": 0.0, "p50": 0.0, "p90": 0.205},
        "dim7_per10": {"p10": 0.0, "p50": 0.485, "p90": 1.685},
        "dim7_chain_per10": {"p10": 0.0, "p50": 0.0, "p90": 0.22},
        "dim7_pivot_per10": {"p10": 0.0, "p50": 0.315, "p90": 0.82},
        "chromatic_sequence_per10": {"p10": 0.0, "p50": 0.0, "p90": 0.275},
        "dom7_down_semitone_per10": {"p10": 0.0, "p50": 0.01, "p90": 0.37},
        "dominant_chain_per10": {"p10": 0.0, "p50": 0.055, "p90": 0.365},
        "chromatic_mediant_per10": {"p10": 0.0, "p50": 0.25, "p90": 0.82},
        "unprepared_per10": {"p10": 0.0, "p50": 0.13, "p90": 0.515},
        "tonic_delay_bars": {"p10": 0.0, "p50": 2.0, "p90": 115.5},
        "transposed_returns_per10": {"p10": 0.0, "p50": 0.14, "p90": 0.42},
    },
    "mazurka": {
        "chords_per_bar": {"p10": 1.583, "p50": 2.03, "p90": 2.271},
        "surprise_mean": {"p10": 4.044, "p50": 5.441, "p90": 6.364},
        "surprise_bar_peak": {"p10": 5.132, "p50": 6.877, "p90": 8.564},
        "surprise_per10": {"p10": 0.156, "p50": 1.66, "p90": 2.794},
        "longest_plain_bars": {"p10": 12.0, "p50": 22.5, "p90": 54.5},
        "event_spacing_cv": {"p10": 0.474, "p50": 0.972, "p90": 1.351},
        "event_coda_share": {"p10": 0.0, "p50": 0.098, "p90": 0.279},
        "chromatic_chord_share": {"p10": 0.233, "p50": 0.41, "p90": 0.56},
        "key_changes_per10": {"p10": 0.66, "p50": 0.99, "p90": 1.494},
        "third_key_changes_per10": {"p10": 0.0, "p50": 0.3, "p90": 0.622},
        "deceptive_per10": {"p10": 0.0, "p50": 0.0, "p90": 0.248},
        "mixture_per10": {"p10": 0.288, "p50": 0.925, "p90": 1.805},
        "neapolitan_per10": {"p10": 0.0, "p50": 0.03, "p90": 0.314},
        "aug6_per10": {"p10": 0.0, "p50": 0.0, "p90": 0.27},
        "dim7_per10": {"p10": 0.0, "p50": 0.3, "p90": 1.593},
        "dim7_chain_per10": {"p10": 0.0, "p50": 0.0, "p90": 0.0},
        "dim7_pivot_per10": {"p10": 0.0, "p50": 0.17, "p90": 0.65},
        "chromatic_sequence_per10": {"p10": 0.0, "p50": 0.0, "p90": 0.0},
        "dom7_down_semitone_per10": {"p10": 0.0, "p50": 0.0, "p90": 0.171},
        "dominant_chain_per10": {"p10": 0.0, "p50": 0.12, "p90": 0.973},
        "chromatic_mediant_per10": {"p10": 0.0, "p50": 0.035, "p90": 0.387},
        "unprepared_per10": {"p10": 0.0, "p50": 0.0, "p90": 0.587},
        "tonic_delay_bars": {"p10": 0.0, "p50": 2.0, "p90": 33.1},
        "transposed_returns_per10": {"p10": 0.0, "p50": 0.145, "p90": 0.454},
    },
    "prelude": {
        "chords_per_bar": {"p10": 0.916, "p50": 1.74, "p90": 2.78},
        "surprise_mean": {"p10": 4.692, "p50": 6.042, "p90": 7.376},
        "surprise_bar_peak": {"p10": 5.963, "p50": 7.38, "p90": 9.41},
        "surprise_per10": {"p10": 0.674, "p50": 1.76, "p90": 5.306},
        "longest_plain_bars": {"p10": 5.4, "p50": 12.0, "p90": 25.6},
        "event_spacing_cv": {"p10": 0.179, "p50": 0.864, "p90": 1.14},
        "event_coda_share": {"p10": 0.0, "p50": 0.0, "p90": 0.04},
        "chromatic_chord_share": {"p10": 0.239, "p50": 0.435, "p90": 0.569},
        "key_changes_per10": {"p10": 0.482, "p50": 1.05, "p90": 1.47},
        "third_key_changes_per10": {"p10": 0.0, "p50": 0.22, "p90": 0.652},
        "deceptive_per10": {"p10": 0.0, "p50": 0.0, "p90": 0.176},
        "mixture_per10": {"p10": 0.0, "p50": 0.71, "p90": 2.422},
        "neapolitan_per10": {"p10": 0.0, "p50": 0.0, "p90": 0.92},
        "aug6_per10": {"p10": 0.0, "p50": 0.0, "p90": 0.404},
        "dim7_per10": {"p10": 0.0, "p50": 0.12, "p90": 2.044},
        "dim7_chain_per10": {"p10": 0.0, "p50": 0.0, "p90": 0.272},
        "dim7_pivot_per10": {"p10": 0.0, "p50": 0.0, "p90": 1.168},
        "chromatic_sequence_per10": {"p10": 0.0, "p50": 0.0, "p90": 0.0},
        "dom7_down_semitone_per10": {"p10": 0.0, "p50": 0.0, "p90": 0.0},
        "dominant_chain_per10": {"p10": 0.0, "p50": 0.0, "p90": 0.438},
        "chromatic_mediant_per10": {"p10": 0.0, "p50": 0.0, "p90": 0.472},
        "unprepared_per10": {"p10": 0.0, "p50": 0.0, "p90": 0.278},
        "tonic_delay_bars": {"p10": 0.0, "p50": 7.0, "p90": 24.2},
        "transposed_returns_per10": {"p10": 0.0, "p50": 0.0, "p90": 0.468},
    },
}
# END RANGES
WARN_KEYS = {
    "surprise_mean": "both", "surprise_per10": "both", "longest_plain_bars": "high",
    "chromatic_chord_share": "low", "key_changes_per10": "low",
}
LABELS = {
    "chords_per_bar": "chord changes per bar",
    "surprise_mean": "mean surprise of a chord change (bits)",
    "surprise_bar_peak": "mean of the highest surprise in each bar (bits)",
    "surprise_per10": "surprising chord changes, per 10 bars",
    "longest_plain_bars": "longest stretch without a surprising change (bars)",
    "event_spacing_cv": "spread of the gaps between surprising changes (CV)",
    "event_coda_share": "share of surprising changes in the last 15%",
    "chromatic_chord_share": "share of chromatic chords",
    "key_changes_per10": "key changes, per 10 bars",
    "third_key_changes_per10": "key changes by a 3rd, per 10 bars",
    "deceptive_per10": "deceptive cadences (V-VI), per 10 bars",
    "mixture_per10": "chords from the other mode, per 10 bars",
    "neapolitan_per10": "Neapolitan chords, per 10 bars",
    "aug6_per10": "augmented sixth chords, per 10 bars",
    "dim7_per10": "diminished seventh chords, per 10 bars",
    "dim7_chain_per10": "chains of diminished sevenths, per 10 bars",
    "dim7_pivot_per10": "diminished sevenths that change the key, per 10 bars",
    "chromatic_sequence_per10": "chromatic sequences (3+ chords), per 10 bars",
    "dom7_down_semitone_per10": "dominant sevenths that fall a semitone (German sixth use), per 10 bars",
    "dominant_chain_per10": "dominant sevenths that go to another dominant seventh, per 10 bars",
    "chromatic_mediant_per10": "chromatic third relations between chords, per 10 bars",
    "unprepared_per10": "dim7, Neapolitan or augmented sixth straight after a tonic, per 10 bars",
    "tonic_delay_bars": "bars before the first root-position tonic",
    "transposed_returns_per10": "melody returns at a new pitch level, per 10 bars",
}
DEVICE_KEYS = [k for k in LABELS if k.endswith("_per10") and k not in ("surprise_per10", "key_changes_per10",
                                                                       "third_key_changes_per10")]
_MODEL: dict | None = None


def load_model(force: bool = False) -> dict:
    global _MODEL
    if _MODEL is None or force:
        _MODEL = json.loads(MODEL_PATH.read_text()) if MODEL_PATH.exists() else {"uni": {}, "bi": {}, "V": 240}
    return _MODEL


def _chord(pcw: list[float], bass: int | None):
    total = sum(pcw)
    if total <= 0 or sum(1 for w in pcw if w > 0.05 * total) < 2:
        return None
    best = None
    for root in range(12):
        for name, ivs in QUALITIES.items():
            pcs = [(root + i) % 12 for i in ivs]
            if len(ivs) == 4 and pcw[pcs[3]] < 0.14 * total:
                continue
            inside = sum(pcw[p] for p in pcs) / total
            missing = sum(1 for p in pcs if pcw[p] < 0.03 * total)
            score = inside - 0.18 * missing - (0.04 if len(ivs) == 4 else 0) + (0.08 if bass == root else 0) \
                - (0.06 if name == "+" else 0)
            if best is None or score > best[0]:
                best = (score, root, name)
    score, root, name = best
    return (root, name) if score >= 0.55 else None


def analyze(score, x: dict | None = None) -> dict:
    """Chord tokens with their bars, and the raw chords for the device search."""
    x = x or MM.extract(score)
    bars = x["bars"]
    nb = len(bars)
    hands = MM._hands(score)
    notes = TM.notes_of(hands[0]) + TM.notes_of(hands[1])
    S = TM.Sounding(notes)
    bar_pcw = [[0.0] * 12 for _ in range(nb)]
    for e in notes:
        if 0 <= e["bar"] < nb:
            bar_pcw[e["bar"]][e["p"] % 12] += e["end"] - e["t"]
    keys = {}
    for w in range(0, nb, 4):
        pcw = [sum(bar_pcw[b][i] for b in range(max(0, w - 2), min(nb, w + 6))) for i in range(12)]
        t, mode = MM._key(pcw)
        keys[w // 4] = (t, "M" if mode == "major" else "m")
    raw = []
    for b, bt, beat in TM._beats(bars):
        lo, hi = bt, bt + beat
        pcw = [0.0] * 12
        snd = [e for e in S.at(lo)] + [e for e in S.starting(lo + EPS, hi)]
        for e in snd:
            pcw[e["p"] % 12] += min(e["end"], hi) - max(e["t"], lo)
        bass = min((e["p"] for e in snd), default=None)
        ch = _chord(pcw, bass % 12 if bass is not None else None)
        if ch is None:
            continue
        root, name = ch
        tonic, mode = keys[b // 4]
        if name in ("Mm7", "M") and bass is not None and (bass - tonic) % 12 == 8 and pcw[(tonic + 6) % 12] > 0.08 * sum(pcw):
            name = "aug6"
            root = (tonic + 8) % 12
        if raw and raw[-1]["root"] == root and raw[-1]["q"] == name:
            continue
        raw.append({"bar": b, "t": bt, "root": root, "q": name, "bass": bass % 12 if bass is not None else None,
                    "tonic": tonic, "mode": mode, "deg": (root - tonic) % 12})
    tokens = [f"{c['mode']}:{c['deg']}:{c['q']}" for c in raw]
    return {"tokens": tokens, "raw": raw, "keys": keys, "bars": nb,
            "treturns": sorted(MM.return_bars(x, transposed=True))}


def counts(seqs) -> dict:
    uni, bi = Counter(), defaultdict(Counter)
    for s in seqs:
        uni.update(s)
        for a, b in zip(s, s[1:]):
            bi[a][b] += 1
    return {"uni": dict(uni), "bi": {a: dict(c) for a, c in bi.items()}}


def train(seqs) -> dict:
    m = counts(seqs)
    m["V"] = 2 * 12 * (len(QUALITIES) + 1)
    return m


def surprisals(tokens, leave_out: dict | None = None) -> list[float]:
    m = load_model()
    uni, bi, V = m["uni"], m["bi"], m["V"]
    lu = (leave_out or {}).get("uni", {})
    lb = (leave_out or {}).get("bi", {})
    N = sum(uni.values()) - sum(lu.values())
    out = []
    for a, b in zip(tokens, tokens[1:]):
        pu = (max(0, uni.get(b, 0) - lu.get(b, 0)) + 0.5) / (N + 0.5 * V)
        row = bi.get(a, {})
        lrow = lb.get(a, {})
        cab = max(0, row.get(b, 0) - lrow.get(b, 0))
        ca = max(cab, sum(row.values()) - sum(lrow.values()))
        out.append(-math.log2((cab + BETA * pu) / (ca + BETA)))
    return out


def devices(raw, keys: dict, treturns: list[int] | None = None) -> dict[str, list[int]]:
    """Bars of each surprise device."""
    d: dict[str, list[int]] = defaultdict(list)
    is_dom = lambda c: c["q"] in ("Mm7", "M") and c["deg"] == 7
    is_tonic = lambda c: c["deg"] == 0 and c["q"] in ("M", "m", "MM7", "mm7")
    key_change_bars = [4 * w for w in sorted(keys) if w and keys[w] != keys[w - 1]]
    for i, c in enumerate(raw):
        p = raw[i - 1] if i else None
        n = raw[i + 1] if i + 1 < len(raw) else None
        if p and is_dom(p) and c["tonic"] == p["tonic"] and c["deg"] in (8, 9) and c["q"] in ("M", "m"):
            d["deceptive_per10"].append(c["bar"])
        if (c["mode"] == "M" and (c["deg"], c["q"]) in {(8, "M"), (3, "M"), (10, "M"), (5, "m"), (0, "m")}) or \
                (c["mode"] == "m" and (c["deg"], c["q"]) in {(0, "M"), (5, "M")} and not (n and n["deg"] == 5 and c["deg"] == 0)):
            d["mixture_per10"].append(c["bar"])
        if c["deg"] == 1 and c["q"] == "M":
            d["neapolitan_per10"].append(c["bar"])
        if c["q"] == "aug6":
            d["aug6_per10"].append(c["bar"])
        if c["q"] == "o7":
            d["dim7_per10"].append(c["bar"])
            if p and p["q"] == "o7":
                d["dim7_chain_per10"].append(c["bar"])
            if any(c["bar"] <= kb <= c["bar"] + 4 for kb in key_change_bars):
                d["dim7_pivot_per10"].append(c["bar"])
        if c["q"] in ("o7", "aug6") or (c["deg"] == 1 and c["q"] == "M"):
            if p and is_tonic(p):
                d["unprepared_per10"].append(c["bar"])
        if c["q"] == "Mm7" and n and (n["root"] - c["root"]) % 12 == 11:
            d["dom7_down_semitone_per10"].append(c["bar"])
        if c["q"] == "Mm7" and n and n["q"] == "Mm7" and (n["root"] - c["root"]) % 12 in (5, 11, 1, 7):
            d["dominant_chain_per10"].append(c["bar"])
        if p and c["q"] == p["q"] and c["q"] in ("M", "m") and (c["root"] - p["root"]) % 12 in (3, 4, 8, 9):
            if (c["deg"], c["q"]) not in DIATONIC[c["mode"]] or (p["deg"], p["q"]) not in DIATONIC[p["mode"]]:
                d["chromatic_mediant_per10"].append(c["bar"])
        if i >= 2:
            a, b2 = raw[i - 2], raw[i - 1]
            s1, s2 = (b2["root"] - a["root"]) % 12, (c["root"] - b2["root"]) % 12
            if a["q"] == b2["q"] == c["q"] and s1 == s2 and s1 in (1, 2, 10, 11):
                d["chromatic_sequence_per10"].append(c["bar"])
    if treturns is not None:
        tr = treturns
        d["transposed_returns_per10"] = [b for k, b in enumerate(tr) if k == 0 or tr[k - 1] < b - 1]
    return d


def profile(an: dict, leave_out: dict | None = None, threshold: float | None = None) -> dict:
    raw, keys, nb = an["raw"], {int(k): tuple(v) for k, v in an["keys"].items()}, an["bars"]
    s = surprisals(an["tokens"], leave_out)
    thr = threshold if threshold is not None else load_model().get("threshold", 6.0)
    bars_of = [c["bar"] for c in raw[1:]]
    ev = [b for b, v in zip(bars_of, s) if v >= thr]
    peak = defaultdict(float)
    for b, v in zip(bars_of, s):
        peak[b] = max(peak[b], v)
    gaps, last = [], 0
    for b in ev + [nb]:
        gaps.append(b - last)
        last = b
    mean_gap = sum(gaps) / len(gaps) if gaps else 0
    cv = (sum((g - mean_gap) ** 2 for g in gaps) / len(gaps)) ** 0.5 / mean_gap if mean_gap else 0
    kseq = [keys[w] for w in sorted(keys)]
    kch = [(a, b) for a, b in zip(kseq, kseq[1:]) if a != b]
    third = sum(1 for a, b in kch if (b[0] - a[0]) % 12 in (3, 4, 8, 9))
    chrom = sum(1 for c in raw if (c["deg"], c["q"]) not in DIATONIC[c["mode"]])
    tonic_delay = next((c["bar"] for c in raw if c["deg"] == 0 and c["q"] in ("M", "m") and c["bass"] == c["root"]
                        and c["tonic"] == kseq[0][0]), nb) if kseq else nb
    per10 = 10.0 / nb
    dev = devices(raw, keys, an.get("treturns"))
    res = {
        "chords_per_bar": round(len(raw) / nb, 2),
        "surprise_mean": round(sum(s) / len(s), 3) if s else 0,
        "surprise_bar_peak": round(sum(peak.values()) / len(peak), 3) if peak else 0,
        "surprise_per10": round(len(ev) * per10, 2),
        "longest_plain_bars": max(gaps) if gaps else nb,
        "event_spacing_cv": round(cv, 3),
        "event_coda_share": round(sum(1 for b in ev if b >= 0.85 * nb) / len(ev), 3) if ev else 0,
        "chromatic_chord_share": round(chrom / len(raw), 3) if raw else 0,
        "key_changes_per10": round(len(kch) * per10, 2),
        "third_key_changes_per10": round(third * per10, 2),
        "tonic_delay_bars": tonic_delay,
    }
    for k in DEVICE_KEYS:
        res[k] = round(len(dev.get(k, [])) * per10, 2)
    res["_surprisals"] = s
    res["_events"] = [(b, round(v, 2)) for b, v in zip(bars_of, s) if v >= thr]
    res["_devices"] = {k: v for k, v in dev.items()}
    return res


def warnings(m: dict, genre: str = "") -> list[str]:
    out = []
    fam = TM.family(genre)
    ranges = RANGES.get(fam, RANGES.get("all", {}))
    for k, side in WARN_KEYS.items():
        r = ranges.get(k)
        if not r or k not in m:
            continue
        v = m[k]
        low = side in ("low", "both") and v < r["p10"]
        high = side in ("high", "both") and v > r["p90"]
        if low or high:
            what = "harmony too plain" if (low and k != "longest_plain_bars") or (high and k == "longest_plain_bars") \
                else "harmony too erratic"
            out.append(f"{what}: {LABELS[k]} = {v} (Chopin {fam} p10-p90 {r['p10']}-{r['p90']}, "
                       f"median {r['p50']}); see references/harmonic-surprise.md")
    return out


def main() -> int:
    genre = sys.argv[2] if len(sys.argv) > 2 else ""
    ranges = RANGES.get(TM.family(genre), RANGES.get("all", {}))
    score = converter.parse(sys.argv[1])
    m = profile(analyze(score))
    for k, v in m.items():
        if k.startswith("_"):
            continue
        r = ranges.get(k)
        print(f"{k:28s} {v!s:>8}" + (f"   Chopin p10/p50/p90 {r['p10']}/{r['p50']}/{r['p90']}" if r else ""))
    print("surprising changes (bar: bits):", " ".join(f"{b + 1}:{v}" for b, v in m["_events"]))
    for k, bs in m["_devices"].items():
        if bs:
            print(f"device {k[:-6]}: bars " + " ".join(str(b + 1) for b in bs))
    for w in warnings(m, genre):
        print("warning:", w)
    return 0


if __name__ == "__main__":
    sys.exit(main())
