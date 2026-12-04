#!/usr/bin/env python3
"""Measure how loud real pianists play a middle voice (alto or tenor line).

This is analysis, not training. It reads the ASAP Chopin scores (MusicXML
voices), finds middle-voice segments, matches the score notes to each
performance through the ASAP beat annotations, and compares the velocity of
the melody, the middle voice and the accompaniment in the same bar.

A middle-voice segment is one voice in one measure that:
- is not the voice with the highest notes (upper staff) or the lowest notes
  (lower staff) in that measure,
- is in at most half of the measures,
- has 2 or more notes, mostly single notes (not chords), a mean duration of
  an eighth or more, and 2 or more pitches.

The melody is the highest upper-staff note at each onset outside the middle
voice. The accompaniment is all other notes.

  python3 scripts/perform/calibrate_middle.py --asap path/to/asap-dataset [--write]

--write adds these keys to "all" in calibration.json:
  middle_gap_frac       median over pieces of (melody - middle) / (melody - accompaniment)
  middle_vs_top_vel     median over pieces of (middle - melody)
  middle_vs_accomp_vel  median over pieces of (middle - accompaniment)
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import statistics
import warnings
from collections import Counter, defaultdict

import numpy as np
import pretty_midi
import music21

HERE = os.path.dirname(os.path.abspath(__file__))


def xml_notes(path):
    """(staff, measure, voice, quarter, pitch, in_chord, quarter_length) per note."""
    s = music21.converter.parse(path)
    try:
        s = s.expandRepeats()
    except Exception:
        pass
    out = []
    for si, part in enumerate(s.parts[:2]):
        for mi, m in enumerate(part.getElementsByClass("Measure")):
            groups = [(v.id, v.notes) for v in m.voices]
            if m.notes or not groups:
                groups.append(("0", m.notes))
            for vid, ns in groups:
                for n in ns:
                    if n.duration.isGrace:
                        continue
                    for pt in n.pitches:
                        out.append((si, mi, vid, float(m.offset + n.offset), pt.midi,
                                    len(n.pitches) > 1, float(n.quarterLength)))
    return out


def read_beats(path):
    return [float(line.split()[0]) for line in open(path) if line.strip()]


def middle_segments(xn):
    seg = defaultdict(list)
    for x in xn:
        seg[(x[0], x[1], x[2])].append(x)
    nmeas = max(x[1] for x in xn) + 1
    vbars = Counter((st, v) for (st, mi, v) in seg)
    middle = set()
    for (st, mi, v), ns in seg.items():
        if len(ns) < 2 or vbars[(st, v)] > 0.5 * nmeas:
            continue
        if sum(x[5] for x in ns) > 0.2 * len(ns):
            continue
        if np.mean([x[6] for x in ns]) < 0.5 or len({x[4] for x in ns}) < 2:
            continue
        others = [seg[k] for k in seg if k[0] == st and k[1] == mi and k[2] != v]
        if not others:
            continue
        mp = np.mean([x[4] for x in ns])
        om = [np.mean([x[4] for x in o]) for o in others]
        if (st == 0 and mp < max(om) - 2) or (st == 1 and mp > min(om) + 2):
            middle.add((st, mi, v))
    return middle


def analyse(d):
    """Per-bar mean velocities in all performances of one ASAP score folder."""
    xn = xml_notes(os.path.join(d, "xml_score.musicxml"))
    if not xn:
        return []
    sm = pretty_midi.PrettyMIDI(os.path.join(d, "midi_score.mid"))
    idx = defaultdict(list)
    for i in sm.instruments:
        for n in i.notes:
            q = sm.time_to_tick(n.start) / sm.resolution
            idx[(round(q * 4) / 4, n.pitch)].append((q, n.start))
    mapped = []
    for x in xn:
        cand = [t for q, t in idx.get((round(x[3] * 4) / 4, x[4]), []) if abs(q - x[3]) < 0.03]
        if cand:
            mapped.append(x + (cand[0],))
    if len(mapped) < 0.9 * len(xn):
        return []      # the score MIDI does not follow the MusicXML (repeats)
    middle = middle_segments(xn)
    if not middle:
        return []
    sb = read_beats(os.path.join(d, "midi_score_annotations.txt"))
    rows = []
    for pa in glob.glob(os.path.join(d, "*_annotations.txt")):
        if pa.endswith("midi_score_annotations.txt"):
            continue
        pb = read_beats(pa)
        if len(pb) != len(sb):
            continue
        perf = pretty_midi.PrettyMIDI(pa.replace("_annotations.txt", ".mid"))
        by_pitch = defaultdict(list)
        for i in perf.instruments:
            for n in i.notes:
                by_pitch[n.pitch].append((n.start, n.velocity))
        used, vel = set(), {}
        for k, x in enumerate(mapped):
            t = float(np.interp(x[7], sb, pb))
            best = None
            for j, (s, v) in enumerate(by_pitch.get(x[4], [])):
                if abs(s - t) < 0.12 and (x[4], j) not in used and (best is None or abs(s - t) < best[0]):
                    best = (abs(s - t), j, v)
            if best:
                used.add((x[4], best[1]))
                vel[k] = best[2]
        by_meas = defaultdict(list)
        for k, x in enumerate(mapped):
            if k in vel:
                by_meas[x[1]].append((k, x, vel[k]))
        for mi, items in by_meas.items():
            mids = [(x, v) for k, x, v in items if x[:3] in middle]
            if not mids:
                continue
            top = {}
            for k, x, v in items:
                if x[0] == 0 and x[:3] not in middle:
                    q = round(x[3], 3)
                    if q not in top or x[4] > top[q][0]:
                        top[q] = (x[4], k)
            mel_k = {k for _, k in top.values()}
            mel = [v for k, x, v in items if k in mel_k]
            acc = [v for k, x, v in items if k not in mel_k and x[:3] not in middle]
            if mel and acc:
                rows.append(dict(staff=mids[0][0][0], mel=float(np.mean(mel)),
                                 mid=float(np.mean([v for _, v in mids])), acc=float(np.mean(acc))))
    return rows


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--asap", required=True, help="path to the ASAP dataset")
    ap.add_argument("--write", action="store_true", help="add the results to calibration.json")
    args = ap.parse_args()
    warnings.filterwarnings("ignore")
    groups = {}
    folders = sorted({os.path.dirname(p) for p in
                      glob.glob(os.path.join(args.asap, "Chopin", "**", "xml_score.musicxml"), recursive=True)})
    for d in folders:
        try:
            rows = analyse(d)
        except Exception as e:     # a score that music21 cannot read
            print(f"skip {d}: {e}")
            continue
        for st in (0, 1):
            rr = [r for r in rows if r["staff"] == st]
            if rr:
                groups[(d, st)] = rr
    if not groups:
        raise SystemExit("no middle-voice segments found")
    med = statistics.median
    frac, top, acc = [], [], []
    for rr in groups.values():
        mel_mid = med([r["mel"] - r["mid"] for r in rr])
        mel_acc = med([r["mel"] - r["acc"] for r in rr])
        top.append(-mel_mid)
        acc.append(med([r["mid"] - r["acc"] for r in rr]))
        if mel_acc > 3:
            frac.append(mel_mid / mel_acc)
    res = {"middle_gap_frac": round(med(frac), 3), "middle_vs_top_vel": round(med(top), 2),
           "middle_vs_accomp_vel": round(med(acc), 2)}
    n_bars = sum(len(rr) for rr in groups.values())
    print(f"{len({d for d, _ in groups})} pieces, {len(groups)} piece-staff groups, {n_bars} bar measurements")
    print(json.dumps(res, indent=2))
    if args.write:
        path = os.path.join(HERE, "calibration.json")
        with open(path) as f:
            data = json.load(f)
        data["all"].update(res)
        data["_counts"]["asap_middle_voice_groups"] = len(groups)
        with open(path, "w") as f:
            json.dump(data, f, indent=2)
            f.write("\n")


if __name__ == "__main__":
    main()
