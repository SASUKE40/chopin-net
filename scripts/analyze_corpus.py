#!/usr/bin/env python3
"""Quantitative style analysis of the deduped Chopin corpus.

Reads results/catalog/works.csv, parses every solo-piano primary score with
music21 and computes per-work features (keys and modulations, beat-level chord
labels, harmonic devices, cadence candidates, form, melody, ornaments, rhythm,
left-hand figuration, register, texture, markings). Writes:

    results/analysis/per_work.csv      flat numeric features per work
    results/analysis/per_work.json     full per-work feature dicts
    results/analysis/genre_stats.json  aggregated distributions per genre

Chord labels are heuristic (template matching over beat-level pitch-class
weights, relative to a windowed Temperley-Kostka-Payne key). They follow DCML
numeral conventions so that analyze_dcml.py can validate them on the mazurkas.
"""

from __future__ import annotations

import csv
import json
import re
import sys
import traceback
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

import converter21
import numpy as np
from music21 import converter

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results" / "analysis"
SCORE_FORMATS = {"krn", "musicxml", "mxl", "xml"}

# Temperley-Kostka-Payne key profiles: 84% global-key accuracy vs NIFC metadata (KK: 72%).
PROFILE_MAJOR = np.array([0.748, 0.06, 0.488, 0.082, 0.67, 0.46, 0.096, 0.715, 0.104, 0.366, 0.057, 0.4])
PROFILE_MINOR = np.array([0.712, 0.084, 0.474, 0.618, 0.049, 0.46, 0.105, 0.747, 0.404, 0.067, 0.133, 0.33])
PC_NAMES = ["C", "C#", "D", "Eb", "E", "F", "F#", "G", "Ab", "A", "Bb", "B"]
DEGREE_MAJOR = {0: "I", 1: "bII", 2: "II", 3: "bIII", 4: "III", 5: "IV", 6: "#IV", 7: "V", 8: "bVI", 9: "VI", 10: "bVII", 11: "VII"}
DEGREE_MINOR = {0: "I", 1: "bII", 2: "II", 3: "III", 4: "#III", 5: "IV", 6: "#IV", 7: "V", 8: "VI", 9: "#VI", 10: "VII", 11: "#VII"}
SCALE_MAJOR = {0, 2, 4, 5, 7, 9, 11}
SCALE_MINOR = {0, 2, 3, 5, 7, 8, 10, 11}  # natural + raised leading tone
CHORD_TYPES = {  # name: (intervals, suffix, is_minor_case)
    "M": ((0, 4, 7), "", False),
    "m": ((0, 3, 7), "", True),
    "o": ((0, 3, 6), "o", True),
    "+": ((0, 4, 8), "+", False),
    "Mm7": ((0, 4, 7, 10), "7", False),
    "MM7": ((0, 4, 7, 11), "M7", False),
    "mm7": ((0, 3, 7, 10), "7", True),
    "%7": ((0, 3, 6, 10), "%7", True),
    "o7": ((0, 3, 6, 9), "o7", True),
}
TEXT_MARKERS = {
    "rubato": r"rubato",
    "ritardando": r"\brit(?:ard|\.|\b)|ritenuto|riten\.|rallent|rall\.",
    "accelerando": r"accel",
    "stretto": r"stretto|stringendo|string\.",
    "a_tempo": r"a tempo|tempo i\b|tempo primo|tempo 1",
    "smorzando": r"smorz|calando|morendo|perdendosi|mancando",
    "sostenuto": r"sostenuto|sost\.",
    "dolce": r"dolce|dolciss",
    "espressivo": r"espress|espr\.|con espressione",
    "cantabile": r"cantabile|cantando",
    "sotto_voce": r"sotto voce|sotto\s*v\.",
    "leggiero": r"leggier",
    "agitato": r"agitato|agitazione",
    "con_forza": r"con forza|energico|con fuoco|risoluto|appassionato",
    "legato": r"legato|legatiss",
    "fermata_text": r"lunga|fermata",
}
DYNAMICS = ["ppp", "pp", "p", "mp", "mf", "f", "ff", "fff", "sf", "sfz", "fz", "rf", "rfz"]


def load_score(path: Path):
    """Parse with converter21 (handles Humdrum spine splits); fall back to music21's own parser."""
    if path.suffix == ".krn":
        try:
            sc = converter21.HumdrumConverter()
            sc.parseFile(str(path))
            return sc.stream, "converter21"
        except Exception:
            pass
    return converter.parse(str(path), forceSource=True), "music21"


def rotate(v: np.ndarray, k: int) -> np.ndarray:
    return np.roll(v, k)


def best_key(pcw: np.ndarray) -> tuple[int, str, float]:
    if pcw.sum() <= 0:
        return 0, "major", 0.0
    best = (0, "major", -2.0)
    for t in range(12):
        for mode, prof in (("major", PROFILE_MAJOR), ("minor", PROFILE_MINOR)):
            r = np.corrcoef(pcw, rotate(prof, t))[0, 1]
            if r > best[2]:
                best = (t, mode, float(r))
    return best


def key_name(t: int, mode: str) -> str:
    return PC_NAMES[t] + (" major" if mode == "major" else " minor")


def parse_key_text(s: str) -> tuple[int, str] | None:
    m = re.match(r"\s*([A-Ga-g])(?:[- ]?(sharp|flat|#|b|-))?\s*(major|minor|dur|moll)?", s or "")
    if not m or not m.group(3):
        return None
    base = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}[m.group(1).upper()]
    acc = m.group(2) or ""
    base += 1 if acc in ("sharp", "#") else -1 if acc in ("flat", "b", "-") else 0
    return base % 12, "major" if m.group(3) in ("major", "dur") else "minor"


def relation(home: tuple[int, str], other: tuple[int, str]) -> str:
    d = (other[0] - home[0]) % 12
    deg = (DEGREE_MAJOR if home[1] == "major" else DEGREE_MINOR)[d]
    return deg.lower() if other[1] == "minor" else deg


def chord_label(root: int, ctype: str, bass: int, key: tuple[int, str]) -> str:
    deg = (DEGREE_MAJOR if key[1] == "major" else DEGREE_MINOR)[(root - key[0]) % 12]
    ivs, _, minor_case = CHORD_TYPES[ctype]
    lab = deg.lower() if minor_case else deg
    qual = {"o": "o", "+": "+", "MM7": "M", "%7": "%", "o7": "o"}.get(ctype, "")
    inv = (bass - root) % 12
    idx = ivs.index(inv) if inv in ivs else 0
    fig = ("", "6", "64")[idx] if len(ivs) == 3 else ("7", "65", "43", "2")[idx]
    return lab + qual + fig


def identify_chord(pcw: np.ndarray, bass: int, key: tuple[int, str]) -> tuple[str, int, str] | None:
    total = pcw.sum()
    if total <= 0 or (pcw > 0.05 * total).sum() < 2:
        return None
    k = key[0]
    rel = lambda iv: pcw[(k + iv) % 12] / total
    # Augmented sixths: b6 and #4 above the local tonic, b6 in the bass.
    if rel(8) > 0.08 and rel(6) > 0.08 and (bass - k) % 12 == 8:
        if rel(3) > 0.06:
            return "Ger6", (k + 8) % 12, "Ger6"
        if rel(2) > 0.06:
            return "Fr6", (k + 8) % 12, "Fr6"
        if rel(0) > 0.06:
            return "It6", (k + 8) % 12, "It6"
    best = None
    for root in range(12):
        for name, (ivs, _, _) in CHORD_TYPES.items():
            pcs = {(root + i) % 12 for i in ivs}
            if len(ivs) == 4 and pcw[(root + ivs[3]) % 12] < 0.14 * total:
                continue  # a weak 7th is a passing/added tone, not a seventh chord
            inside = sum(pcw[p] for p in pcs) / total
            missing = sum(1 for p in pcs if pcw[p] < 0.03 * total)
            score = inside - 0.18 * missing - (0.04 if len(ivs) == 4 else 0) + (0.08 if bass == root else 0) - (0.06 if name == "+" else 0)
            if root == (k + 7) % 12 and name in ("M", "Mm7"):
                score += 0.02
            if best is None or score > best[0]:
                best = (score, root, name)
    score, root, name = best
    if score < 0.55:
        return None
    return chord_label(root, name, bass, key), root, name


def note_events(score):
    """Return per-hand note events and per-measure info."""
    parts = [p for p in score.parts if p.recurse().notes]
    if not parts:
        return None
    means = []
    for p in parts:
        mids = [x.midi for n in p.recurse().notes for x in n.pitches]
        means.append(sum(mids) / len(mids))
    order = sorted(range(len(parts)), key=lambda i: -means[i])
    hand_of = {}
    if len(parts) == 1:
        hand_of[order[0]] = "split"
    else:
        hand_of[order[0]] = "rh"
        hand_of[order[-1]] = "lh"
        for i in order[1:-1]:
            hand_of[i] = "rh" if means[i] >= 60 else "lh"
    events = {"rh": [], "lh": []}
    measures = {}
    for pi, p in enumerate(parts):
        ts = None
        for m in p.getElementsByClass("Measure"):
            if m.timeSignature is not None:
                ts = m.timeSignature
            mo = float(m.offset)
            num = m.number
            bar_ql = float(m.barDuration.quarterLength) if ts else 4.0
            if num not in measures or pi == 0:
                measures.setdefault(num, {"offset": mo, "ql": bar_ql, "ts": ts.ratioString if ts else "4/4",
                                          "beat": float(ts.beatDuration.quarterLength) if ts else 1.0,
                                          "barline": m.rightBarline.type if m.rightBarline is not None else "",
                                          "repeat": bool(m.rightBarline is not None and "Repeat" in type(m.rightBarline).__name__)
                                          or bool(m.leftBarline is not None and "Repeat" in type(m.leftBarline).__name__),
                                          "keysig": m.keySignature.sharps if m.keySignature is not None else None})
            for n in m.flatten().notes:
                mids = sorted(x.midi for x in n.pitches)
                ev = {
                    "t": mo + float(n.offset), "local": float(n.offset), "bar": num,
                    "dur": float(n.duration.quarterLength), "mids": mids,
                    "grace": bool(n.duration.isGrace),
                    "expr": [type(e).__name__ for e in n.expressions],
                    "art": [type(a).__name__ for a in n.articulations],
                    "tup": [(t.numberNotesActual, t.numberNotesNormal) for t in n.duration.tuplets],
                    "dotted": n.duration.dots > 0,
                }
                h = hand_of[pi]
                if h == "split":
                    hi = [x for x in mids if x >= 60]
                    lo = [x for x in mids if x < 60]
                    if hi:
                        events["rh"].append({**ev, "mids": hi})
                    if lo:
                        events["lh"].append({**ev, "mids": lo})
                else:
                    events[h].append(ev)
    for h in events:
        events[h].sort(key=lambda e: (e["t"], -e["mids"][-1]))
    return events, dict(sorted(measures.items(), key=lambda kv: kv[1]["offset"]))


def analyze_raw_text(path: Path, n_bars: int) -> dict:
    text = path.read_text(errors="replace")
    low = text.lower()
    res = {}
    if path.suffix == ".krn":
        dyn_tokens = Counter()
        spines = None
        for line in text.splitlines():
            if line.startswith("**"):
                spines = line.split("\t")
                continue
            if not spines or not line or line[0] in "!*=":
                continue
            cols = line.split("\t")
            for sp, tok in zip(spines, cols):
                if sp == "**dynam" and tok != ".":
                    for t in tok.split():
                        t = t.strip("()[]")
                        if t in DYNAMICS:
                            dyn_tokens[t] += 1
                        elif t.startswith("<"):
                            dyn_tokens["cresc_hairpin"] += 1
                        elif t.startswith(">"):
                            dyn_tokens["dim_hairpin"] += 1
        texts = " ".join(re.findall(r"t=([^:\t\n]+)", text)).lower() + " " + " ".join(re.findall(r"^!!!OMD:\s*(.*)$", text, re.M)).lower()
        dyn_tokens["cresc_text"] = len(re.findall(r"cresc", texts))
        dyn_tokens["dim_text"] = len(re.findall(r"dim\.|diminuendo|decresc", texts))
        pedal_on = len(re.findall(r"^\*ped\b|\t\*ped\b", text, re.M))
        pedal_off = len(re.findall(r"\*Xped\b", text))
    else:
        dyn_tokens = Counter()
        for d in DYNAMICS:
            dyn_tokens[d] = len(re.findall(rf"<{d}\s*/>", low))
        dyn_tokens["cresc_hairpin"] = len(re.findall(r'<wedge[^>]*type="crescendo"', low))
        dyn_tokens["dim_hairpin"] = len(re.findall(r'<wedge[^>]*type="diminuendo"', low))
        texts = " ".join(re.findall(r"<words[^>]*>([^<]*)</words>", low))
        dyn_tokens["cresc_text"] = len(re.findall(r"cresc", texts))
        dyn_tokens["dim_text"] = len(re.findall(r"dim\.|diminuendo|decresc", texts))
        pedal_on = len(re.findall(r'<pedal[^>]*type="start"', low))
        pedal_off = len(re.findall(r'<pedal[^>]*type="stop"', low))
    per100 = 100.0 / max(n_bars, 1)
    res["dynamics_per100"] = {k: round(v * per100, 2) for k, v in dyn_tokens.items() if v}
    res["dynamic_marks_total_per100"] = round(sum(v for k, v in dyn_tokens.items() if k in DYNAMICS) * per100, 2)
    res["hairpins_per100"] = round((dyn_tokens["cresc_hairpin"] + dyn_tokens["dim_hairpin"]) * per100, 2)
    res["pedal_marks_per100"] = round(pedal_on * per100, 2)
    res["pedal_release_per100"] = round(pedal_off * per100, 2)
    res["text_markers"] = {k: len(re.findall(p, texts)) for k, p in TEXT_MARKERS.items() if re.search(p, texts)}
    return res


def top_line(rh: list[dict]) -> list[dict]:
    out = []
    for e in rh:
        if e["grace"]:
            continue
        if out and abs(out[-1]["t"] - e["t"]) < 1e-6:
            if e["mids"][-1] > out[-1]["p"]:
                out[-1] = {"t": e["t"], "p": e["mids"][-1], "dur": e["dur"], "bar": e["bar"], "local": e["local"]}
            continue
        out.append({"t": e["t"], "p": e["mids"][-1], "dur": e["dur"], "bar": e["bar"], "local": e["local"]})
    return out


def classify_lh_bar(evs: list[dict], beat: float) -> str:
    evs = [e for e in evs if not e["grace"]]
    if not evs:
        return "rest"
    onsets = sorted({round(e["local"], 3) for e in evs})
    sizes = [len(e["mids"]) for e in evs]
    allp = [p for e in evs for p in e["mids"]]
    span = max(allp) - min(allp)
    if len(onsets) <= 1:
        return "sustained"
    by_on = defaultdict(list)
    for e in evs:
        by_on[round(e["local"], 3)].extend(e["mids"])
    med = float(np.median(allp))
    beat_starts = [o for o in onsets if abs(o / beat - round(o / beat)) < 1e-3]
    low_on_beat = [o for o in beat_starts if len(set(by_on[o])) <= 2 and min(by_on[o]) <= med]
    bass_ref = min(by_on[onsets[0]])
    chordal_off = [o for o in onsets if o not in beat_starts and len(set(by_on[o])) >= 2 and min(by_on[o]) > bass_ref + 4]
    off = [o for o in onsets if o not in beat_starts]
    if 0.0 in low_on_beat and off and len(chordal_off) >= 0.6 * len(off):
        return "bass+chords (oom-pah)"
    if len(onsets) in (2, 3) and 0.0 in low_on_beat and all(len(set(by_on[o])) >= 2 for o in onsets[1:]):
        return "bass+chords (oom-pah)"
    if all(s == 2 and e["mids"][1] - e["mids"][0] == 12 for s, e in zip(sizes, evs)):
        return "octaves"
    if all(s >= 3 for s in sizes):
        return "block chords"
    singles = sum(1 for s in sizes if s == 1) / len(sizes)
    if singles >= 0.7 and len(onsets) >= 4:
        return "wide broken chords" if span >= 15 else "broken chords / arpeggio" if span >= 9 else "running line"
    if singles >= 0.7:
        return "melodic bass line"
    return "mixed"


def detect_polonaise_rhythm(onsets: list[float], bar_ql: float) -> bool:
    if abs(bar_ql - 3.0) > 1e-6:
        return False
    s = {round(o * 4) / 4 for o in onsets}
    return {0.0, 0.5, 0.75}.issubset(s) and s.issuperset({1.0, 2.0}) and 0.25 not in s


def beat1_pattern(onsets: list[float], beat: float) -> str:
    s = sorted({round(o / beat * 12) / 12 for o in onsets if o < beat - 1e-6})
    return ",".join(f"{x:g}" for x in s)


def analyze_work(row: dict) -> dict:
    path = ROOT / row["primary_path"]
    score, parser = load_score(path)
    got = note_events(score)
    if got is None:
        raise ValueError("no notes")
    events, measures = got
    bars = list(measures)
    n_bars = len(bars)
    bar_index = {b: i for i, b in enumerate(bars)}
    allev = sorted(events["rh"] + events["lh"], key=lambda e: e["t"])
    res: dict = {"work_id": row["work_id"], "genre": row["genre"], "title": row["title"],
                 "source": row["primary_source"], "parser": parser, "n_bars": n_bars}

    # Meter
    ts_counts = Counter(measures[b]["ts"] for b in bars)
    res["time_signatures"] = dict(ts_counts)
    res["main_meter"] = ts_counts.most_common(1)[0][0]
    res["meter_changes"] = sum(1 for a, b in zip(bars, bars[1:]) if measures[a]["ts"] != measures[b]["ts"])

    # Keys: windowed pitch-class durations per bar
    pc_bar = np.zeros((n_bars, 12))
    for e in allev:
        if e["grace"] or e["bar"] not in bar_index:
            continue
        for p in e["mids"]:
            pc_bar[bar_index[e["bar"]], p % 12] += e["dur"]
    meta_key = parse_key_text(row.get("key", ""))
    gk = best_key(pc_bar.sum(0) + 2 * pc_bar[-2:].sum(0))
    home = meta_key or (gk[0], gk[1])
    res["home_key"] = key_name(*home)
    res["home_key_source"] = "metadata" if meta_key else "tkp-profile"
    res["mode"] = home[1]
    win = 6
    local = []
    for i in range(n_bars):
        lo, hi = max(0, i - win // 2), min(n_bars, i + win // 2 + 1)
        t, mode, _ = best_key(pc_bar[lo:hi].sum(0))
        local.append((t, mode))
    # Hysteresis: a new key must persist >= 4 bars; otherwise keep the previous area.
    areas = []
    i = 0
    cur = home
    smooth = []
    while i < n_bars:
        j = i
        while j < n_bars and local[j] == local[i]:
            j += 1
        if j - i >= 4:
            cur = local[i]
        smooth.extend([cur] * (j - i))
        i = j
    for k in smooth:
        if not areas or areas[-1][0] != k:
            areas.append([k, 1])
        else:
            areas[-1][1] += 1
    res["key_areas"] = [{"key": key_name(*k), "rel": relation(home, k), "bars": n} for k, n in areas]
    res["modulations"] = max(0, len(areas) - 1)
    res["modulations_per100"] = round(res["modulations"] * 100 / n_bars, 2)
    res["modulation_targets"] = dict(Counter(relation(home, k) for k, _ in areas if k != home))
    res["ends_in_home_key"] = smooth[-1] == home if smooth else True
    res["final_area_rel"] = relation(home, smooth[-1]) if smooth else "I"

    # Beat-level harmony
    beats = []
    for b in bars:
        m = measures[b]
        bd = m["beat"] if m["beat"] > 0 else 1.0
        t = m["offset"]
        k = 0
        while t + 1e-6 < m["offset"] + m["ql"]:
            beats.append((t, min(bd, m["offset"] + m["ql"] - t), b, k))
            t += bd
            k += 1
    sorted_ev = [e for e in allev if not e["grace"]]
    starts = np.array([e["t"] for e in sorted_ev])
    ends = np.array([e["t"] + e["dur"] for e in sorted_ev])
    chords = []
    for (t, d, b, k) in beats:
        idx = np.where((starts < t + d - 1e-6) & (ends > t + 1e-6))[0]
        if len(idx) == 0:
            chords.append(None)
            continue
        pcw = np.zeros(12)
        bass = None
        bass_at_start = None
        for i in idx:
            e = sorted_ev[i]
            ov = min(ends[i], t + d) - max(starts[i], t)
            for p in e["mids"]:
                pcw[p % 12] += ov
            lowp = e["mids"][0]
            if bass is None or lowp < bass:
                bass = lowp
            if starts[i] <= t + 1e-6 and (bass_at_start is None or lowp < bass_at_start):
                bass_at_start = lowp
        bassp = bass_at_start if bass_at_start is not None else bass
        key = smooth[bar_index[b]]
        lab = identify_chord(pcw, bassp % 12, key)
        top = max(sorted_ev[i]["mids"][-1] for i in idx)
        chords.append({"t": t, "bar": b, "beat": k, "key": key, "bass": bassp, "top": top,
                       "label": lab[0] if lab else None, "root": lab[1] if lab else None,
                       "type": lab[2] if lab else None})
    labeled = [c for c in chords if c and c["label"]]
    res["beats_labeled_frac"] = round(len(labeled) / max(1, len(beats)), 3)
    # collapse repeats
    seq = []
    for c in labeled:
        if seq and seq[-1]["label"] == c["label"] and seq[-1]["key"] == c["key"]:
            seq[-1]["len"] += 1
            continue
        seq.append({**c, "len": 1})
    res["harmonic_rhythm_changes_per_bar"] = round(len(seq) / max(1, n_bars), 2)
    strip_inv = lambda l: re.sub(r"(64|65|43|6|2)$", lambda m: "7" if m.group(1) in ("65", "43", "2") else "", l) if l not in ("Ger6", "Fr6", "It6") else l
    deg_seq = [strip_inv(c["label"]) for c in seq]
    res["chord_vocab"] = dict(Counter(deg_seq).most_common(40))
    res["chord_types"] = dict(Counter(c["type"] for c in seq))
    big = Counter()
    for a, b in zip(deg_seq, deg_seq[1:]):
        if a != b:
            big[f"{a}->{b}"] += 1
    res["bigrams"] = dict(big.most_common(30))
    # Devices
    dev = Counter()
    applied_targets = Counter()
    for i, c in enumerate(seq):
        key = c["key"]
        scale = SCALE_MAJOR if key[1] == "major" else SCALE_MINOR
        ivs = CHORD_TYPES.get(c["type"], ((),))[0] if c["type"] in CHORD_TYPES else ()
        pcs = {(c["root"] + iv) % 12 for iv in ivs}
        rel_root = (c["root"] - key[0]) % 12
        nxt = seq[i + 1] if i + 1 < len(seq) else None
        chromatic = any(((p - key[0]) % 12) not in scale for p in pcs)
        if c["type"] in ("Ger6", "Fr6", "It6"):
            dev["aug6"] += 1
            dev[c["type"]] += 1
            continue
        if c["type"] == "M" and rel_root == 1:
            dev["neapolitan"] += 1
            if (c["bass"] - c["root"]) % 12 == 4:
                dev["neapolitan_6"] += 1
        if c["type"] == "o7":
            dev["dim7"] += 1
        target = None
        if c["type"] in ("M", "Mm7") and rel_root != 7 and (chromatic or c["type"] == "Mm7") and rel_root != 0:
            target = (c["root"] + 5) % 12
        elif c["type"] == "Mm7" and rel_root == 0:
            target = (c["root"] + 5) % 12  # V7/IV
        elif c["type"] in ("o", "o7", "%7") and rel_root != 11:
            target = (c["root"] + 1) % 12
        if target is not None:
            trel = (target - key[0]) % 12
            if trel in scale and trel != 0 or (c["type"] == "Mm7" and rel_root == 0):
                dev["applied_dominant"] += 1
                tname = (DEGREE_MAJOR if key[1] == "major" else DEGREE_MINOR)[trel]
                applied_targets[tname] += 1
                if nxt and nxt["root"] == target:
                    dev["applied_dominant_resolved"] += 1
        if key[1] == "major" and ((c["type"] == "m" and rel_root == 5) or (c["type"] == "M" and rel_root in (8, 3, 10))
                                  or (c["type"] in ("o", "%7") and rel_root == 2)):
            dev["modal_mixture"] += 1
        if c["type"] == "+":
            dev["augmented_triad"] += 1
    res["devices_per100bars"] = {k: round(v * 100 / n_bars, 2) for k, v in dev.items()}
    res["applied_dominant_targets"] = dict(applied_targets)
    # Chromatic voice-leading: bass line semitone motion, descending chromatic bass runs
    basses = [c["bass"] for c in chords if c]
    bmoves = [b - a for a, b in zip(basses, basses[1:]) if b != a]
    res["bass_semitone_motion_frac"] = round(sum(1 for d in bmoves if abs(d) == 1) / max(1, len(bmoves)), 3)
    runs, run = 0, 0
    for d in bmoves:
        if d == -1:
            run += 1
            if run == 3:
                runs += 1
        else:
            run = 0
    res["chromatic_descending_bass_runs_per100"] = round(runs * 100 / n_bars, 2)
    # Non-diatonic share of all notes (relative to local key)
    nd, tot = 0, 0
    for e in sorted_ev:
        if e["bar"] not in bar_index:
            continue
        key = smooth[bar_index[e["bar"]]]
        scale = SCALE_MAJOR if key[1] == "major" else SCALE_MINOR
        for p in e["mids"]:
            tot += 1
            nd += ((p - key[0]) % 12) not in scale
    res["chromatic_note_frac"] = round(nd / max(1, tot), 3)
    # Pedal points: same bass pitch for >= 2 full bars with >= 2 different chords above
    ped = Counter()
    i = 0
    cl = [c for c in chords if c]
    while i < len(cl):
        j = i
        while j < len(cl) and cl[j]["bass"] % 12 == cl[i]["bass"] % 12:
            j += 1
        span_bars = len({c["bar"] for c in cl[i:j]})
        labs = {c["label"] for c in cl[i:j] if c["label"]}
        if span_bars >= 3 and len(labs) >= 2:
            rel_b = (cl[i]["bass"] - cl[i]["key"][0]) % 12
            ped["tonic" if rel_b == 0 else "dominant" if rel_b == 7 else "other"] += 1
        i = j
    res["pedal_points"] = dict(ped)
    res["pedal_points_per100"] = round(sum(ped.values()) * 100 / n_bars, 2)

    # Cadence candidates (dominant -> tonic arriving on beat 1)
    cad = Counter()
    cad_bars = []
    for a, b in zip(seq, seq[1:]):
        if a["key"] != b["key"]:
            continue
        ar = (a["root"] - a["key"][0]) % 12
        br = (b["root"] - b["key"][0]) % 12
        dom = (ar == 7 and a["type"] in ("M", "Mm7")) or (ar == 11 and a["type"] in ("o", "o7", "%7"))
        if dom and b["beat"] == 0:
            if br == 0 and b["type"] in ("M", "m"):
                tonic_pc = b["key"][0]
                if b["bass"] % 12 == tonic_pc and b["top"] % 12 == tonic_pc and ar == 7:
                    cad["PAC"] += 1
                else:
                    cad["IAC"] += 1
                cad_bars.append(bar_index[b["bar"]])
            elif br in (8, 9) and b["type"] in ("M", "m"):
                cad["DC"] += 1
    # Half cadence: root-position V on beat 1 lasting a full bar and followed by a non-tonic change of bar or a rest.
    for a, b in zip(seq, seq[1:]):
        ar = (a["root"] - a["key"][0]) % 12
        if ar == 7 and a["type"] == "M" and a["beat"] == 0 and a["bass"] % 12 == a["root"] and a["len"] >= 2:
            br = (b["root"] - b["key"][0]) % 12
            if br != 0:
                cad["HC"] += 1
    res["cadences_per100"] = {k: round(v * 100 / n_bars, 2) for k, v in cad.items()}
    res["cadence_spans_bars"] = [b - a for a, b in zip(cad_bars, cad_bars[1:]) if b - a >= 2]

    # Form
    dbl = [bar_index[b] for b in bars if measures[b]["barline"] in ("double", "light-light", "final", "light-heavy") or measures[b]["repeat"]]
    res["section_boundaries"] = len(dbl)
    ks = [measures[b]["keysig"] for b in bars if measures[b]["keysig"] is not None]
    res["key_signature_changes"] = sum(1 for a, b in zip(ks, ks[1:]) if a != b)
    line = top_line(events["rh"])
    res["form_opening_returns"] = []
    # Beat-sampled top line (robust to ornamental variants of a returning theme)
    rh_sorted = [e for e in events["rh"] if not e["grace"]]
    rs = np.array([e["t"] for e in rh_sorted]) if rh_sorted else np.array([])
    re_ = np.array([e["t"] + e["dur"] for e in rh_sorted]) if rh_sorted else np.array([])
    samp = []
    for (t, d, b, k) in beats:
        idx = np.where((rs <= t + 1e-6) & (re_ > t + 1e-6))[0] if len(rs) else []
        samp.append((bar_index[b], max(rh_sorted[i]["mids"][-1] for i in idx) if len(idx) else None))
    first = next((i for i, (_, p) in enumerate(samp) if p is not None), None)
    if first is not None:
        bpb = max(3, round(len(beats) / n_bars))
        L = max(6, 2 * bpb)
        sig = [p for _, p in samp[first:first + L]]
        for i in range(first + 1, len(samp) - L):
            if samp[i][0] - samp[first][0] < 4:
                continue
            win = [p for _, p in samp[i:i + L]]
            eq = sum(1 for a_, b_ in zip(sig, win) if a_ is not None and a_ == b_)
            if eq >= 0.75 * L:
                res["form_opening_returns"].append(round(samp[i][0] / n_bars, 3))
    rets = sorted(set(round(x, 2) for x in res["form_opening_returns"]))
    # collapse returns closer than 8 bars
    collapsed = []
    for r in rets:
        if not collapsed or (r - collapsed[-1]) * n_bars >= 8:
            collapsed.append(r)
    res["form_opening_returns"] = collapsed
    raw = path.read_text(errors="replace")
    res["da_capo_or_segno"] = bool(re.search(r"d\.\s?c\.|da capo|dal segno|d\.\s?s\.|\*>\[|%%segno", raw, re.I))
    late = [r for r in collapsed if r >= 0.4]
    if res["da_capo_or_segno"] and not late:
        late = [1.0]
    res["form_shape"] = ("reprise of opening (ternary/ABA')" if late and len(collapsed) <= 2 else
                         "multiple returns (rondo-like/strophic)" if len(collapsed) >= 3 else
                         "no literal return (through-composed or varied)")

    # Melody
    pits = [x["p"] for x in line]
    ivs = [b - a for a, b in zip(pits, pits[1:])]
    absiv = [abs(i) for i in ivs if i != 0]
    rep = sum(1 for i in ivs if i == 0)
    res["melody"] = {
        "n_notes": len(pits),
        "ambitus": (max(pits) - min(pits)) if pits else 0,
        "mean_pitch": round(float(np.mean(pits)), 1) if pits else 0,
        "repeat_frac": round(rep / max(1, len(ivs)), 3),
        "step_frac": round(sum(1 for i in absiv if i <= 2) / max(1, len(absiv)), 3),
        "semitone_frac": round(sum(1 for i in absiv if i == 1) / max(1, len(absiv)), 3),
        "third_frac": round(sum(1 for i in absiv if i in (3, 4)) / max(1, len(absiv)), 3),
        "leap_frac": round(sum(1 for i in absiv if i >= 5) / max(1, len(absiv)), 3),
        "octave_plus_frac": round(sum(1 for i in absiv if i >= 12) / max(1, len(absiv)), 3),
        "up_frac": round(sum(1 for i in ivs if i > 0) / max(1, len(ivs) - rep), 3),
    }
    rec, leaps = 0, 0
    for a, b in zip(ivs, ivs[1:]):
        if abs(a) >= 5:
            leaps += 1
            if b != 0 and (a > 0) != (b > 0) and abs(b) <= 2:
                rec += 1
    res["melody"]["leap_recovery_frac"] = round(rec / max(1, leaps), 3)
    # Agogic accent: beat of the longest top-line note per bar (3-beat meters)
    agog = Counter()
    by_bar = defaultdict(list)
    for x in line:
        by_bar[x["bar"]].append(x)
    for b, xs in by_bar.items():
        m = measures.get(b)
        if not m or abs(m["ql"] / m["beat"] - 3) > 1e-6 or len(xs) < 2:
            continue
        longest = max(xs, key=lambda x: x["dur"])
        if sum(1 for x in xs if abs(x["dur"] - longest["dur"]) < 1e-6) == 1:
            agog[int(longest["local"] // m["beat"]) + 1] += 1
    res["agogic_accent_beat"] = dict(sorted(agog.items()))

    # Ornaments and fioriture
    orn = Counter()
    tup_sizes = Counter()
    grace_run = 0
    for e in events["rh"] + events["lh"]:
        if e["grace"]:
            orn["grace_notes"] += 1
            grace_run += 1
        else:
            if grace_run >= 3:
                orn["grace_runs_3plus"] += 1
            grace_run = 0
        for x in e["expr"]:
            name = ("trill" if "Trill" in x else "turn" if "Turn" in x else "mordent" if "Mordent" in x
                    else "fermata" if "Fermata" in x else "arpeggio" if "Arpeggio" in x else x.lower())
            orn[name] += 1
        for a, n in e["tup"]:
            tup_sizes[a] += 1
    acc_beats = Counter()
    for e in events["rh"] + events["lh"]:
        if any(a in ("Accent", "StrongAccent") for a in e["art"]):
            m = measures.get(e["bar"])
            if m:
                acc_beats[int(e["local"] // m["beat"]) + 1] += 1
    res["accent_beats"] = dict(sorted(acc_beats.items()))
    # irrational groups (fioriture): notes inside tuplets with >= 5 actual notes
    res["ornaments_per100"] = {k: round(v * 100 / n_bars, 2) for k, v in orn.items()}
    res["fioritura_notes_per100"] = round(sum(v for k, v in tup_sizes.items() if k >= 5 and k not in (6, 12)) * 100 / n_bars, 2)
    res["max_tuplet"] = max(tup_sizes) if tup_sizes else 0
    res["tuplet_sizes"] = {str(k): v for k, v in sorted(tup_sizes.items())}

    # Rhythm
    rh_d = [e["dur"] for e in events["rh"] if not e["grace"]]
    res["rh_dotted_frac"] = round(sum(1 for e in events["rh"] if e["dotted"] and not e["grace"]) / max(1, len(rh_d)), 3)
    res["rh_duration_hist"] = dict(Counter(str(round(d, 3)) for d in rh_d).most_common(8))
    pol, b1 = 0, Counter()
    onsets_by_bar = defaultdict(list)
    for e in allev:
        if not e["grace"]:
            onsets_by_bar[e["bar"]].append(e["local"])
    for b, ons in onsets_by_bar.items():
        m = measures.get(b)
        if not m:
            continue
        if detect_polonaise_rhythm(ons, m["ql"]):
            pol += 1
        b1[beat1_pattern(ons, m["beat"])] += 1
    res["polonaise_rhythm_bar_frac"] = round(pol / max(1, n_bars), 3)
    res["beat1_onset_patterns"] = dict(b1.most_common(6))

    # Left hand
    lh_by_bar = defaultdict(list)
    for e in events["lh"]:
        lh_by_bar[e["bar"]].append(e)
    fig = Counter(classify_lh_bar(lh_by_bar.get(b, []), measures[b]["beat"]) for b in bars)
    res["lh_figuration"] = {k: round(v / n_bars, 3) for k, v in fig.most_common()}

    # Register / texture
    def stats(evs):
        ps = [p for e in evs if not e["grace"] for p in e["mids"]]
        if not ps:
            return {}
        return {"min": min(ps), "max": max(ps), "mean": round(float(np.mean(ps)), 1),
                "p05": int(np.percentile(ps, 5)), "p95": int(np.percentile(ps, 95)),
                "notes_per_bar": round(len(ps) / n_bars, 2),
                "mean_chord_size": round(float(np.mean([len(e["mids"]) for e in evs if not e["grace"]])), 2)}
    res["register_rh"] = stats(events["rh"])
    res["register_lh"] = stats(events["lh"])
    allp = [p for e in allev if not e["grace"] for p in e["mids"]]
    res["range_total"] = max(allp) - min(allp)
    res["frac_above_C6"] = round(sum(1 for p in allp if p >= 84) / len(allp), 3)
    res["frac_below_C2"] = round(sum(1 for p in allp if p < 36) / len(allp), 3)
    grid = defaultdict(int)
    for e in allev:
        if not e["grace"]:
            grid[round(e["t"], 3)] += len(e["mids"])
    res["notes_per_onset"] = round(float(np.mean(list(grid.values()))), 2)
    res["notes_per_bar"] = round(len(allp) / n_bars, 2)
    res["markings"] = analyze_raw_text(path, n_bars)
    return res


def flatten(r: dict) -> dict:
    f = {k: r[k] for k in ("work_id", "genre", "source", "n_bars", "main_meter", "home_key", "mode", "modulations",
                           "modulations_per100", "harmonic_rhythm_changes_per_bar", "bass_semitone_motion_frac",
                           "chromatic_note_frac", "chromatic_descending_bass_runs_per100", "pedal_points_per100",
                           "rh_dotted_frac", "polonaise_rhythm_bar_frac", "fioritura_notes_per100", "max_tuplet",
                           "range_total", "frac_above_C6", "frac_below_C2", "notes_per_onset", "notes_per_bar",
                           "section_boundaries", "key_signature_changes", "form_shape", "beats_labeled_frac")}
    for k, v in r["devices_per100bars"].items():
        f[f"dev_{k}"] = v
    for k, v in r["cadences_per100"].items():
        f[f"cad_{k}"] = v
    for k, v in r["melody"].items():
        f[f"mel_{k}"] = v
    for k, v in r["ornaments_per100"].items():
        f[f"orn_{k}"] = v
    for k, v in r["lh_figuration"].items():
        f[f"lh_{k}"] = v
    for h in ("rh", "lh"):
        for k, v in r[f"register_{h}"].items():
            f[f"{h}_{k}"] = v
    m = r["markings"]
    f["dyn_marks_per100"] = m["dynamic_marks_total_per100"]
    f["hairpins_per100"] = m["hairpins_per100"]
    f["pedal_per100"] = m["pedal_marks_per100"]
    for k, v in m["text_markers"].items():
        f[f"txt_{k}"] = v
    return f


def aggregate(results: list[dict]) -> dict:
    by_g = defaultdict(list)
    for r in results:
        by_g[r["genre"]].append(r)
    by_g["ALL"] = results
    out = {}
    for g, rs in sorted(by_g.items(), key=lambda kv: -len(kv[1])):
        flat = [flatten(r) for r in rs]
        nums = defaultdict(list)
        for f in flat:
            for k, v in f.items():
                if isinstance(v, (int, float)) and not isinstance(v, bool):
                    nums[k].append(v)
        n = len(rs)
        med = {k: round(float(np.median(v + [0] * (n - len(v)))), 3) for k, v in nums.items()
               if k.startswith(("dev_", "cad_", "orn_", "lh_", "txt_"))}
        med.update({k: round(float(np.median(v)), 3) for k, v in nums.items()
                    if not k.startswith(("dev_", "cad_", "orn_", "lh_", "txt_"))})
        mean = {k: round(float(np.sum(v) / n), 3) for k, v in nums.items() if k.startswith(("dev_", "cad_", "orn_", "lh_", "txt_"))}
        pooled = lambda key: sum((Counter(r[key]) for r in rs), Counter())
        agog = pooled("agogic_accent_beat")
        accb = pooled("accent_beats")
        spans = Counter(s for r in rs for s in r["cadence_spans_bars"])
        out[g] = {
            "n_works": n,
            "works": [r["work_id"] for r in rs],
            "median": med,
            "mean_rates": mean,
            "modes": dict(Counter(r["mode"] for r in rs)),
            "home_keys": dict(Counter(r["home_key"] for r in rs).most_common()),
            "meters": dict(Counter(r["main_meter"] for r in rs).most_common()),
            "modulation_targets": dict(pooled("modulation_targets").most_common(12)),
            "applied_dominant_targets": dict(pooled("applied_dominant_targets").most_common(8)),
            "chord_vocab_top": dict(pooled("chord_vocab").most_common(25)),
            "bigrams_top": dict(pooled("bigrams").most_common(25)),
            "chord_types": dict(pooled("chord_types").most_common()),
            "beat1_onset_patterns": dict(pooled("beat1_onset_patterns").most_common(8)),
            "agogic_accent_beat": dict(sorted(agog.items())),
            "accent_mark_beat": dict(sorted(accb.items())),
            "lh_figuration_mean": {k: round(sum(r["lh_figuration"].get(k, 0) for r in rs) / n, 3)
                                   for k in sorted({k for r in rs for k in r["lh_figuration"]})},
            "form_shapes": dict(Counter(r["form_shape"] for r in rs)),
            "cadence_span_hist": dict(sorted(spans.items())[:24]),
            "n_bars_range": [min(r["n_bars"] for r in rs), max(r["n_bars"] for r in rs)],
            "tuplet_sizes": dict(sorted(pooled("tuplet_sizes").items(), key=lambda kv: int(kv[0]))),
            "pedal_point_kinds": dict(pooled("pedal_points")),
            "text_markers_total": dict(pooled_markers(rs).most_common()),
        }
    return out


def pooled_markers(rs):
    c = Counter()
    for r in rs:
        c.update(r["markings"]["text_markers"])
    return c


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    with open(ROOT / "results" / "catalog" / "works.csv") as f:
        works = [w for w in csv.DictReader(f) if w["solo_piano"] == "True" and w["primary_format"] in SCORE_FORMATS]
    keys = {}
    with open(ROOT / "results" / "catalog" / "encodings.csv") as f:
        for e in csv.DictReader(f):
            if e["key"] and e["work_id"] and e["work_id"] not in keys:
                keys[e["work_id"]] = e["key"]
    for w in works:
        w["key"] = keys.get(w["work_id"], "")
    only = set(sys.argv[1:])
    if only:
        works = [w for w in works if w["work_id"] in only]
    results, failed = [], []
    with ProcessPoolExecutor(max_workers=4) as ex:
        futs = {ex.submit(analyze_work, w): w for w in works}
        for fu in as_completed(futs):
            w = futs[fu]
            try:
                results.append(fu.result())
            except Exception as e:
                failed.append({"work_id": w["work_id"], "error": repr(e)})
                traceback.print_exc()
    results.sort(key=lambda r: r["work_id"])
    print(f"analyzed {len(results)} works, {len(failed)} failed")
    if only:
        print(json.dumps(results, indent=1, default=str)[:6000])
        return
    (OUT / "per_work.json").write_text(json.dumps(results, indent=1, default=str))
    flat = [flatten(r) for r in results]
    cols = sorted({k for f in flat for k in f}, key=lambda k: (k not in flat[0], k))
    with open(OUT / "per_work.csv", "w", newline="") as f:
        w = csv.DictWriter(f, cols)
        w.writeheader()
        w.writerows(flat)
    agg = aggregate(results)
    agg["_failed"] = failed
    (OUT / "genre_stats.json").write_text(json.dumps(agg, indent=1, default=str))


if __name__ == "__main__":
    main()
