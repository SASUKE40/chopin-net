#!/usr/bin/env python3
"""Structure and freedom in the four Ballades, with modern bar numbers.

Inputs:
  * the NIFC kern reference of each Ballade (modern bar numbers, see
    scripts/collect_ballades.py),
  * the ASAP modern-edition MusicXML (extra dynamics), mapped to modern bars
    with results/analysis/ballade_bar_map.json,
  * the ASAP performances (38 recordings with downbeat annotations), for
    section durations, tempo curves and rubato.

For each Ballade the script computes:
  * the section map with proportions in bars and in median performed seconds,
    the golden-section bar and the climax bar,
  * notated freedom: tempo and character words, fermatas, irregular tuplets,
    grace-note runs, bars longer than the meter, hemiola, cross-rhythm,
  * performed freedom: bar durations against the local median tempo,
  * harmonic freedom: the first root-position tonic, deceptive cadences,
    unresolved dominants at section joins, chromatic bass lines,
  * texture: notes per bar and register span per section,
  * phrase lengths from a cadence heuristic,
  * the chord and the link at each section join.

Writes results/analysis/ballade_freedom.json and prints a summary.
"""

from __future__ import annotations

import ast
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from music21 import converter, dynamics

sys.path.insert(0, str(Path(__file__).resolve().parent))
import analyze_ballades as B  # noqa: E402
import analyze_corpus as A  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
KRN = ROOT / "data" / "raw" / "pl-wnifc_humdrum-chopin-first-editions" / "kern"
ASAP = ROOT / "data" / "raw" / "asap"
OUT = ROOT / "results" / "analysis"
GOLDEN = 0.618

# Section maps in modern bar numbers. Sources: key-signature, meter and tempo-word
# changes in the first editions, and theme returns (scripts/analyze_ballades.py).
WORKS = {
    "op23": {
        "file": "023-1-BH.krn", "asap": "1", "home": (7, "minor"), "title": "Ballade No. 1 in G minor, Op. 23",
        "sections": [
            (1, 7, "Introduction", "intro"), (8, 35, "T1", "theme1"), (36, 67, "Transition", "transition"),
            (68, 93, "T2", "theme2"), (94, 105, "T1 development", "development"),
            (106, 125, "T2 apotheosis", "apotheosis"), (126, 165, "Episode (valse)", "episode"),
            (166, 193, "T2 reprise", "reprise"), (194, 207, "T1 reprise", "reprise"), (208, 264, "Coda", "coda")],
    },
    "op38": {
        "file": "038-1-BH.krn", "asap": "2", "home": (5, "major"), "title": "Ballade No. 2 in F major, Op. 38",
        "sections": [
            (0, 45, "T1", "theme1"), (46, 81, "T2 (Presto con fuoco)", "theme2"), (82, 106, "T1 in far keys", "development"),
            (107, 139, "Development (stretto)", "development"), (140, 166, "T2 return", "reprise"),
            (167, 195, "Coda (Agitato)", "coda"), (196, 203, "T1 reminiscence", "coda")],
    },
    "op47": {
        "file": "047-1a-Sm.krn", "asap": "3", "home": (8, "major"), "title": "Ballade No. 3 in A-flat major, Op. 47",
        "sections": [
            (1, 51, "T1", "theme1"), (52, 64, "T2", "theme2"), (65, 102, "Episode", "episode"),
            (103, 115, "T2 in C", "development"), (116, 145, "Development", "development"),
            (146, 156, "T1 and T2 combined", "development"), (157, 193, "T2 in C-sharp minor", "apotheosis"),
            (194, 212, "Dominant preparation", "transition"), (213, 241, "T1 apotheosis and coda", "coda")],
    },
    "op52": {
        "file": "052-1-BH.krn", "asap": "4", "home": (5, "minor"), "title": "Ballade No. 4 in F minor, Op. 52",
        "sections": [
            (1, 7, "Introduction", "intro"), (8, 36, "T1", "theme1"), (37, 57, "Episode", "episode"),
            (58, 71, "T1 variation 1", "theme1"), (72, 83, "Transition", "transition"), (84, 99, "T2", "theme2"),
            (100, 128, "Development", "development"), (129, 134, "Introduction motif and cadenza", "intro"),
            (135, 151, "T1 reprise", "reprise"), (152, 167, "T1 variation 2", "reprise"),
            (168, 194, "T2 apotheosis", "apotheosis"), (195, 202, "Build-up", "transition"),
            (203, 210, "Pause before the coda", "transition"), (211, 239, "Coda", "coda")],
    },
}

TEMPO_CATS = {
    "ritenuto": r"riten|rite-nuto|ten\.?$",
    "rallentando": r"rall|ritard|calando|smorz",
    "accelerando": r"accel|accele",
    "stretto": r"stretto|più mosso|piu mosso|più animato|piu animato|agitato|presto",
    "a_tempo": r"a tempo|in tempo|tempo primo|tempo i\b",
    "meno_mosso": r"meno mosso|sostenuto|lento|andant|moderato|allegretto",
}
DYN_LEVEL = {"ppp": 0, "pp": 1, "p": 2, "mp": 3, "mf": 4, "f": 5, "ff": 6, "fff": 7}


def section_of(sections, bar):
    for s in sections:
        if s[0] <= bar <= s[1]:
            return s
    return None


def tempo_words(texts):
    out = []
    for bar, t in texts:
        tl = t.lower().strip(" ._")
        if tl in ("p", "loco", "m.g.", "fine"):
            continue
        for cat, pat in TEMPO_CATS.items():
            if re.search(pat, tl):
                if cat == "ritenuto" and tl in ("ten", "ten."):
                    cat = "tenuto"
                out.append({"bar": bar, "text": t.strip(" _"), "type": cat})
                break
    return out


def asap_dynamics(asap_n, bar_map):
    s = converter.parse(str(ASAP / "Chopin" / "Ballades" / asap_n / "xml_score.musicxml"))
    out = []
    for p in s.parts:
        for m in p.getElementsByClass("Measure"):
            for d in m.recurse().getElementsByClass(dynamics.Dynamic):
                if d.value in DYN_LEVEL:
                    mb = bar_map.get(str(m.number))
                    if mb is not None:
                        out.append((mb, d.value))
    return sorted(set(out))


def performances(asap_n, bar_map):
    """Return {modern_bar: [seconds per performance]} and total durations."""
    ann = json.load(open(ASAP / "asap_annotations.json"))
    xml = converter.parse(str(ASAP / "Chopin" / "Ballades" / asap_n / "xml_score.musicxml"))
    numbers = [m.number for m in xml.parts[0].getElementsByClass("Measure")]
    per_bar = defaultdict(list)
    totals = []
    names = []
    for key, v in ann.items():
        if not key.startswith(f"Chopin/Ballades/{asap_n}/") or "midi_score" in key:
            continue
        lit = lambda x: ast.literal_eval(v[x]) if isinstance(v[x], str) else v[x]
        pdb, mp = lit("performance_downbeats"), lit("downbeats_score_map")
        bar_secs = defaultdict(float)
        for i in range(len(pdb) - 1):
            k = mp[i]
            if k is None or k >= len(numbers):
                continue
            mb = bar_map.get(str(numbers[k]))
            if mb is not None:
                bar_secs[mb] += pdb[i + 1] - pdb[i]
        for b, sec in bar_secs.items():
            per_bar[b].append(sec)
        totals.append(pdb[-1] - pdb[0])
        names.append(key.split("/")[-1])
    return per_bar, totals, names


def bar_metrics(events, measures):
    bars = list(measures)
    m = {b: {"notes": 0, "onsets": set(), "top": None, "low": None, "grace": 0, "fermata": 0, "tuplets": Counter(),
             "end": 0.0, "hands": set()} for b in bars}
    for h in ("rh", "lh"):
        for e in events[h]:
            b = e["bar"]
            if b not in m:
                continue
            r = m[b]
            r["hands"].add(h)
            if e["grace"]:
                r["grace"] += len(e["mids"])
                continue
            r["notes"] += len(e["mids"])
            r["onsets"].add(round(e["local"], 3))
            r["top"] = max(r["top"] or 0, e["mids"][-1])
            r["low"] = min(r["low"] or 200, e["mids"][0])
            r["end"] = max(r["end"], e["local"] + e["dur"])
            if "Fermata" in e["expr"]:
                r["fermata"] += 1
            for t in e["tup"]:
                r["tuplets"][(h, t)] += 1
    return m


def metric_freedom(events, measures, sections):
    """Strict hemiola, syncopation in the top line, and off-beat accompaniment.

    * hemiola: in 6/8 or 6/4, one hand plays three equal values of two sub-beats
      that start on sub-beats 0, 2 and 4;
    * syncopation: a top-line note starts off a main beat and continues over the
      next main beat or the bar line;
    * off-beat accompaniment: the LH plays in the bar but has no onset on the
      first sub-beat of each main beat.
    """
    hemiola, synco, offbeat = [], [], []
    for b, info in measures.items():
        compound = info["ts"] in ("6/8", "6/4")
        sub = info["ql"] / 6 if compound else (info["beat"] or 1.0) / 2
        beat = info["beat"] or 1.0
        hand = {h: [e for e in events[h] if e["bar"] == b and not e["grace"]] for h in ("rh", "lh")}
        if compound:
            for h, evs in hand.items():
                starts = {round(e["local"] / sub, 2): round(e["dur"] / sub, 2) for e in evs}
                if all(starts.get(float(k)) == 2.0 for k in (0, 2, 4)) and 3.0 not in starts:
                    hemiola.append({"bar": b, "hand": h})
                    break
        top = {}
        for e in hand["rh"]:
            top[round(e["local"], 3)] = max(top.get(round(e["local"], 3), 0), e["dur"])
        for on, d in top.items():
            k = on / beat
            if abs(k - round(k)) > 1e-3 and (np.floor(k) + 1) * beat < on + d - 1e-3:
                synco.append(b)
                break
        lh_on = {round(e["local"], 3) for e in hand["lh"]}
        beats = {round(i * beat, 3) for i in range(int(round(info["ql"] / beat)))}
        if len(lh_on) >= 2 and not (lh_on & beats):
            offbeat.append(b)
    per_section = []
    for s in sections:
        n = s[1] - s[0] + 1
        per_section.append({"section": s[2], "syncopated_share": round(sum(1 for b in synco if s[0] <= b <= s[1]) / n, 2),
                            "offbeat_lh_share": round(sum(1 for b in offbeat if s[0] <= b <= s[1]) / n, 2),
                            "hemiola_bars": [h["bar"] for h in hemiola if s[0] <= h["bar"] <= s[1]]})
    return {"hemiola_bars": hemiola, "syncopated_bars": synco, "offbeat_lh_bars": offbeat, "per_section": per_section}


def performed_phrase_ends(rel, sections, threshold=1.12):
    """Phrase ends as the performers hear them: local maxima of bar duration in thematic sections."""
    out = []
    for s in sections:
        if s[3] not in ("theme1", "theme2", "reprise", "intro"):
            continue
        ends = []
        for b in range(s[0], s[1] + 1):
            r = rel.get(b)
            if r is None or r < threshold:
                continue
            if r >= rel.get(b - 1, 0) and r >= rel.get(b + 1, 0):
                if ends and b - ends[-1] < 2:
                    if r > rel[ends[-1]]:
                        ends[-1] = b
                else:
                    ends.append(b)
        if not ends or ends[-1] != s[1]:
            ends.append(s[1])
        prev = s[0] - 1
        for b in ends:
            out.append({"section": s[2], "from_bar": prev + 1, "to_bar": b, "bars": b - prev})
            prev = b
    return out


def cross_rhythms(metrics, measures):
    """Bars where one hand has a tuplet that the meter does not have and the other hand does not have it."""
    out = []
    for b, r in metrics.items():
        ts = measures[b]["ts"]
        native = {(3, 2)} if ts in ("4/4", "2/2", "3/4") else set()
        hands = defaultdict(set)
        for (h, t), n in r["tuplets"].items():
            if t not in native and n >= 2:
                hands[h].add(t)
        if hands and len(r["hands"]) == 2:
            for h, ts_ in hands.items():
                other = "lh" if h == "rh" else "rh"
                if not hands.get(other):
                    for t in sorted(ts_):
                        out.append({"bar": b, "hand": h, "ratio": f"{t[0]}:{t[1]}"})
    return out


def harmony(events, measures, home):
    """Chords on each half bar in the local key, and the lowest note on each beat."""
    bars = list(measures)
    idx = {b: i for i, b in enumerate(bars)}
    pc = np.zeros((len(bars), 12))
    for h in ("rh", "lh"):
        for e in events[h]:
            if not e["grace"] and e["bar"] in idx:
                for p in e["mids"]:
                    pc[idx[e["bar"]], p % 12] += e["dur"]
    local = []
    for i in range(len(bars)):
        t, mode, _ = A.best_key(pc[max(0, i - 3):i + 4].sum(0))
        local.append((t, mode))
    chords = []
    bass_line = []
    allev = sorted([e for h in events for e in events[h] if not e["grace"]], key=lambda e: e["t"])
    for b in bars:
        info = measures[b]
        half = info["ql"] / 2
        for k in (0, 1):
            t0, t1 = info["offset"] + k * half, info["offset"] + (k + 1) * half
            w = np.zeros(12)
            bass = None
            for e in allev:
                if e["t"] >= t1:
                    break
                if e["t"] + e["dur"] > t0:
                    ov = min(t1, e["t"] + e["dur"]) - max(t0, e["t"])
                    for p in e["mids"]:
                        w[p % 12] += ov
                    lo = e["mids"][0]
                    bass = lo if bass is None or lo < bass else bass
            if bass is None:
                chords.append((b, k, None, None))
                continue
            c = A.identify_chord(w, bass % 12, local[idx[b]])
            chords.append((b, k, c[0] if c else None, local[idx[b]]))
            hc = A.identify_chord(w, bass % 12, home)
            chords[-1] = chords[-1] + (hc[0] if hc else None, bass)
        beat = info["beat"] or 1.0
        t = info["offset"]
        while t + 1e-6 < info["offset"] + info["ql"]:
            lows = [e["mids"][0] for e in allev if e["t"] <= t + 1e-6 < e["t"] + e["dur"]]
            bass_line.append((b, min(lows) if lows else None))
            t += beat
    return chords, bass_line, local


def chromatic_bass(bass_line, min_steps=5):
    runs = []
    i = 0
    while i < len(bass_line) - 1:
        j = i
        direction = 0
        while j + 1 < len(bass_line):
            a, b = bass_line[j][1], bass_line[j + 1][1]
            if a is None or b is None:
                break
            d = b - a
            if d == 0:
                j += 1
                continue
            if abs(d) == 1 and (direction == 0 or np.sign(d) == direction):
                direction = int(np.sign(d))
                j += 1
                continue
            break
        steps = sum(1 for x in range(i, j) if bass_line[x + 1][1] != bass_line[x][1])
        if steps >= min_steps:
            runs.append({"from_bar": bass_line[i][0], "to_bar": bass_line[j][0], "steps": steps,
                         "direction": "down" if direction < 0 else "up"})
            i = j
        else:
            i += 1
    return runs


def phrase_ends(events, measures, sections):
    """Phrase lengths in the thematic sections.

    A phrase ends in a bar where the top line holds a note of at least two thirds of a
    beat that starts in the second half of the bar, or where the top line rests at the
    end of the bar. Ends closer than two bars merge.
    """
    rh = [e for e in events["rh"] if not e["grace"]]
    by_bar = defaultdict(list)
    for e in rh:
        by_bar[e["bar"]].append(e)
    out = []
    for s in sections:
        if s[3] not in ("theme1", "theme2", "reprise"):
            continue
        ends = []
        for b in range(s[0], s[1] + 1):
            if b not in measures:
                continue
            info = measures[b]
            beat = info["beat"] or 1.0
            evs = by_bar.get(b, [])
            if not evs:
                continue
            top_end = max(e["local"] + e["dur"] for e in evs)
            last_on = max(e["local"] for e in evs)
            last = [e for e in evs if e["local"] == last_on]
            long_end = last_on >= info["ql"] / 2 - 1e-6 and max(e["dur"] for e in last) >= 2 * beat / 3 - 1e-6
            rest_end = top_end < info["ql"] - beat / 3 + 1e-6
            if long_end or rest_end:
                if ends and b - ends[-1] < 2:
                    ends[-1] = b
                else:
                    ends.append(b)
        prev = s[0] - 1
        for b in ends:
            out.append({"section": s[2], "from_bar": prev + 1, "to_bar": b, "bars": b - prev})
            prev = b
    return out


def analyze(wid, spec, bar_maps):
    path = KRN / spec["file"]
    score, _ = A.load_score(path)
    events, measures = A.note_events(score)
    kev = B.kern_events(path)
    bars = list(measures)
    first, last = bars[0], bars[-1]
    secs = spec["sections"]
    metrics = bar_metrics(events, measures)
    asap_map = next(v for k, v in bar_maps[wid].items() if k.startswith("asap:"))
    per_bar, totals, perf_names = performances(spec["asap"], asap_map)
    med_bar = {b: float(np.median(v)) for b, v in per_bar.items() if len(v) >= max(1, len(perf_names) // 2)}
    total_med = float(np.median(totals))

    # Notated freedom.
    words = tempo_words(kev["text"])
    for w in words:
        s = section_of(secs, w["bar"])
        w["section"] = s[2] if s else None
        w["position"] = None if not s else ("start" if w["bar"] - s[0] <= 2 else "end" if s[1] - w["bar"] <= 4 else "middle")
    fermatas = sorted({b for b, r in metrics.items() if r["fermata"]})
    raw_ferm = []
    bar = 0
    for line in path.read_text(errors="replace").splitlines():
        if line.startswith("="):
            mm = re.match(r"=(\d+)", line)
            bar = int(mm.group(1)) if mm else bar
            continue
        if not line.startswith(("!", "*")) and ";" in line:
            raw_ferm.append(bar)
    fermatas = sorted(set(fermatas) | set(raw_ferm))
    irregular_tuplets = []
    for b, r in metrics.items():
        for (h, t), n in r["tuplets"].items():
            if t[0] not in (2, 3, 4, 6) or t[0] >= 7:
                irregular_tuplets.append({"bar": b, "hand": h, "group": f"{t[0]} in the time of {t[1]}"})
    grace_runs = [{"bar": b, "grace_notes": r["grace"]} for b, r in metrics.items() if r["grace"] >= 4]
    long_bars = [{"bar": b, "beats_written": round(r["end"], 2), "meter_beats": measures[b]["ql"]}
                 for b, r in metrics.items() if r["end"] > measures[b]["ql"] + 0.25]
    metric = metric_freedom(events, measures, secs)
    xr = cross_rhythms(metrics, measures)

    # Dynamics: the first edition and the modern edition.
    dyn = sorted({(b, d) for b, ds in kev["dyn"].items() for d in ds} |
                 set(asap_dynamics(spec["asap"], asap_map)))
    # Texture.
    sec_rows = []
    climax = None
    intensity = {}
    cur_dyn = 2
    dyn_at = defaultdict(list)
    for b, d in dyn:
        dyn_at[b].append(DYN_LEVEL[d])
    for b in bars:
        if dyn_at.get(b):
            cur_dyn = max(dyn_at[b])
        r = metrics[b]
        span = (r["top"] - r["low"]) if r["top"] and r["low"] < 200 else 0
        intensity[b] = (r["notes"], span, cur_dyn)
    notes = np.array([intensity[b][0] for b in bars], float)
    spans = np.array([intensity[b][1] for b in bars], float)
    dl = np.array([intensity[b][2] for b in bars], float)
    z = lambda x: (x - x.mean()) / (x.std() + 1e-9)
    score_i = z(np.convolve(notes, np.ones(4) / 4, "same")) + z(np.convolve(spans, np.ones(4) / 4, "same")) + z(dl)
    climax = bars[int(np.argmax(score_i))]
    peaks = []
    for i in np.argsort(-score_i):
        if all(abs(bars[i] - p) >= 20 for p in peaks):
            peaks.append(bars[i])
        if len(peaks) == 3:
            break
    n_bars = last - first + 1
    golden_bar = first + round(GOLDEN * n_bars)
    # Golden section by time.
    cum = 0.0
    golden_time_bar = None
    tmed = sum(med_bar.get(b, 0) for b in bars)
    for b in bars:
        cum += med_bar.get(b, 0)
        if golden_time_bar is None and cum >= GOLDEN * tmed:
            golden_time_bar = b
    climax_time = sum(med_bar.get(b, 0) for b in bars if b < climax)
    # Performed tempo: each bar against the median of its section (bar seconds per notated beat).
    rel = {}
    for s in secs:
        sb = [b for b in bars if s[0] <= b <= s[1] and b in med_bar]
        q = {b: med_bar[b] / measures[b]["ql"] for b in sb}
        if not q:
            continue
        m = float(np.median(list(q.values())))
        for b in sb:
            rel[b] = q[b] / m
    piece_q = float(np.median([med_bar[b] / measures[b]["ql"] for b in med_bar]))
    for s in secs:
        sb = [b for b in bars if s[0] <= b <= s[1]]
        r_notes = [metrics[b]["notes"] for b in sb]
        tops = [metrics[b]["top"] for b in sb if metrics[b]["top"]]
        lows = [metrics[b]["low"] for b in sb if metrics[b]["low"] and metrics[b]["low"] < 200]
        perf = [b for b in sb if b in med_bar]
        q = [med_bar[b] / measures[b]["ql"] for b in perf]
        rels = [rel[b] for b in perf if b in rel]
        sec_rows.append({
            "bars": f"{s[0]}-{s[1]}", "name": s[2], "role": s[3], "n_bars": len(sb),
            "share_bars": round(len(sb) / n_bars, 3),
            "seconds": round(sum(med_bar.get(b, 0) for b in sb), 1),
            "share_time": round(sum(med_bar.get(b, 0) for b in sb) / tmed, 3) if tmed else None,
            "tempo_vs_piece": round(piece_q / float(np.median(q)), 2) if q else None,
            "rubato_cv": round(float(np.std(rels)), 3) if rels else None,
            "notes_per_bar": round(float(np.mean(r_notes)), 1),
            "max_notes_bar": int(max(r_notes)),
            "register": [int(min(lows)) if lows else None, int(max(tops)) if tops else None],
            "meter": Counter(measures[b]["ts"] for b in sb).most_common(1)[0][0],
        })
    slowest = sorted(((b, r) for b, r in rel.items()), key=lambda x: -x[1])[:15]
    slow_rows = []
    for b, r in slowest:
        s = section_of(secs, b)
        slow_rows.append({"bar": b, "ratio": round(r, 2), "section": s[2] if s else None,
                          "bars_to_section_end": (s[1] - b) if s else None,
                          "marks": [w["text"] for w in words if abs(w["bar"] - b) <= 1] + (["fermata"] if b in fermatas else [])})
    joins_slow = []
    for s in secs[:-1]:
        tail = [rel[b] for b in range(s[1] - 1, s[1] + 1) if b in rel]
        body = [rel[b] for b in range(s[0], s[1] - 1) if b in rel]
        if tail and body:
            joins_slow.append(round(float(np.mean(tail)) / float(np.median(body)), 2))

    # Harmony.
    chords, bass_line, local = harmony(events, measures, spec["home"])
    tonic_re = re.compile(r"^(i|I)$")
    first_tonic = next((b for (b, k, c, key, hc, bass) in [x for x in chords if len(x) == 6]
                        if hc and tonic_re.match(hc) and bass % 12 == spec["home"][0]), None)
    seq = [(b, k, c) for (b, k, c, *_r) in chords if c]
    deceptive, unresolved = [], []
    for (b1, k1, c1), (b2, k2, c2) in zip(seq, seq[1:]):
        if re.match(r"^V7?$", c1) and re.match(r"^(VI|vi)$", c2):
            deceptive.append(b2)
        if re.match(r"^V7$", c1) and not re.match(r"^(i|I|V|V7|vii|VI|vi)", c2):
            unresolved.append(b2)
    chrom = chromatic_bass(bass_line)
    joins = []
    by_bar = defaultdict(list)
    for x in chords:
        by_bar[x[0]].append(x)
    for s, n in zip(secs, secs[1:]):
        end_c = [x[2] for x in by_bar.get(s[1], []) if x[2]]
        start_c = [x[2] for x in by_bar.get(n[0], []) if x[2]]
        k_end = A.key_name(*local[bars.index(s[1])]) if s[1] in bars else None
        k_start = A.key_name(*local[min(len(bars) - 1, bars.index(n[0]) + 3)]) if n[0] in bars else None
        marks = [w["text"] for w in words if s[1] - 2 <= w["bar"] <= n[0]]
        if s[1] in fermatas or n[0] - 1 in fermatas:
            marks.append("fermata")
        joins.append({"at_bar": n[0], "from": s[2], "to": n[2], "end_chord": end_c[-1] if end_c else None,
                      "key_before": k_end, "key_after": k_start, "start_chord": start_c[0] if start_c else None,
                      "marks": marks, "notes_last_bar": metrics[s[1]]["notes"], "notes_first_bar": metrics[n[0]]["notes"]})
    phrases = performed_phrase_ends(rel, secs)
    top_line_phrases = phrase_ends(events, measures, secs)
    plen = Counter(p["bars"] for p in phrases)
    regular = sum(v for k, v in plen.items() if k in (2, 4, 8, 16))
    return {
        "work_id": wid, "title": spec["title"], "bars": [first, last], "n_bars": n_bars,
        "performances": len(perf_names), "median_duration_s": round(total_med, 1),
        "sections": sec_rows,
        "golden_section_bar": golden_bar, "golden_section_bar_by_time": golden_time_bar,
        "climax_bar": climax, "intensity_peaks": peaks, "climax_position_bars": round((climax - first) / n_bars, 3),
        "climax_position_time": round(climax_time / tmed, 3) if tmed else None,
        "meter_changes": kev["meter"], "key_signature_changes": kev["keysig"],
        "tempo_words": words, "fermatas": fermatas, "irregular_tuplets": irregular_tuplets,
        "grace_runs": grace_runs, "long_bars": long_bars, "metric": metric, "cross_rhythms": xr,
        "dynamics": dyn, "dynamic_range": [min((d for _, d in dyn), key=DYN_LEVEL.get, default=None),
                                           max((d for _, d in dyn), key=DYN_LEVEL.get, default=None)],
        "loudest_bars": [b for b, d in dyn if DYN_LEVEL[d] == max(DYN_LEVEL[x] for _, x in dyn)],
        "slowest_bars": slow_rows, "performed_bar_ratio": {b: round(r, 2) for b, r in sorted(rel.items())}, "section_end_slowdown": joins_slow,
        "first_root_tonic_bar": first_tonic, "deceptive_bars": deceptive[:30], "unresolved_v7_bars": unresolved[:30],
        "chromatic_bass_runs": chrom, "joins": joins,
        "phrase_lengths": dict(sorted(plen.items())), "phrase_regular_share": round(regular / max(1, sum(plen.values())), 2),
        "irregular_phrases": [p for p in phrases if p["bars"] not in (2, 4, 8, 16)][:40],
        "phrases": phrases, "top_line_phrases": top_line_phrases,
    }


def main() -> None:
    bar_maps = json.loads((OUT / "ballade_bar_map.json").read_text())
    res = {}
    for wid, spec in WORKS.items():
        r = analyze(wid, spec, bar_maps)
        res[wid] = r
        print(f"\n== {r['title']}: bars {r['bars']}, {r['performances']} performances, median {r['median_duration_s']} s")
        print(f"   golden bar {r['golden_section_bar']} (by time {r['golden_section_bar_by_time']}), climax {r['climax_bar']} "
              f"at {r['climax_position_bars']} of bars / {r['climax_position_time']} of time; first root tonic {r['first_root_tonic_bar']}")
        for s in r["sections"]:
            print(f"   {s['bars']:>8} {s['name'][:28]:28} {s['share_bars']:.2f} bars {s['seconds']:6.1f}s tempo {s['tempo_vs_piece']} "
                  f"cv {s['rubato_cv']} notes {s['notes_per_bar']} reg {s['register']} {s['meter']}")
        print("   fermatas", r["fermatas"], "long bars", r["long_bars"])
        print("   hemiola", [h["bar"] for h in r["metric"]["hemiola_bars"]])
        for ps in r["metric"]["per_section"]:
            print(f"     metric {ps['section'][:24]:24} synco {ps['syncopated_share']} offbeat-LH {ps['offbeat_lh_share']} hemiola {ps['hemiola_bars']}")
        print("   cross", [(c["bar"], c["ratio"]) for c in r["cross_rhythms"]][:30])
        print("   irregular tuplets", [(t["bar"], t["group"]) for t in r["irregular_tuplets"]])
        print("   grace runs", [(g["bar"], g["grace_notes"]) for g in r["grace_runs"]])
        print("   slowest", [(s["bar"], s["ratio"], s["bars_to_section_end"], s["marks"]) for s in r["slowest_bars"]])
        print("   section-end slowdown", r["section_end_slowdown"])
        print("   dynamics", r["dynamic_range"], "loudest", r["loudest_bars"])
        print("   deceptive", r["deceptive_bars"][:15], "unresolved V7", r["unresolved_v7_bars"][:15])
        print("   chromatic bass", [(c["from_bar"], c["to_bar"], c["steps"], c["direction"]) for c in r["chromatic_bass_runs"]])
        print("   intensity peaks", r["intensity_peaks"], "loudest at", [round((b - r["bars"][0]) / r["n_bars"], 2) for b in r["loudest_bars"]])
        print("   phrases", r["phrase_lengths"], "regular share", r["phrase_regular_share"])
        by = defaultdict(list)
        for p in r["phrases"]:
            by[p["section"]].append(f"{p['from_bar']}-{p['to_bar']}({p['bars']})")
        for k, v in by.items():
            print(f"     {k}: {' '.join(v)}")
        for j in r["joins"]:
            print(f"   join {j['at_bar']}: {j['end_chord']} ({j['key_before']}) -> {j['start_chord']} ({j['key_after']}) "
                  f"marks {j['marks']} notes {j['notes_last_bar']}->{j['notes_first_bar']}")
    (OUT / "ballade_freedom.json").write_text(json.dumps(res, indent=1, ensure_ascii=False, default=str))


if __name__ == "__main__":
    main()
