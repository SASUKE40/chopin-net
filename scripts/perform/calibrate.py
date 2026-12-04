#!/usr/bin/env python3
"""Measure expressive-performance statistics from real Chopin recordings.

This is analysis, not training: it summarizes a handful of magnitudes
(rubato depth, final ritardando, chord spread, melody lead, pedal habits,
velocity ranges) that the rule-based renderer in perform.py reads from
calibration.json.

Sources (not vendored; pass their local paths):
  ASAP    https://github.com/fosfrancesco/asap-dataset  (score-aligned beats)
  MAESTRO https://magenta.tensorflow.org/datasets/maestro (v3 MIDI)

  python3 scripts/perform/calibrate.py --asap path/to/asap-dataset --maestro path/to/maestro-v3.0.0
"""
from __future__ import annotations

import argparse
import csv
import glob
import json
import os
from collections import defaultdict

import numpy as np
import pretty_midi

GENRES = ["mazurka", "nocturne", "waltz", "polonaise", "ballade", "scherzo",
          "etude", "prelude", "sonata", "barcarolle", "berceuse", "impromptu", "fantaisie"]


def genre_of(title: str) -> str:
    t = title.lower()
    for g in GENRES:
        if g in t:
            return g
    if "fantasy" in t:
        return "fantaisie"
    return "other"


def note_stats(pm: pretty_midi.PrettyMIDI) -> dict:
    """Unaligned statistics computable from a performance MIDI alone."""
    notes = sorted((n for i in pm.instruments for n in i.notes), key=lambda n: n.start)
    if len(notes) < 50:
        return {}
    onsets = np.array([n.start for n in notes])
    vel = np.array([n.velocity for n in notes], float)
    pitch = np.array([n.pitch for n in notes])

    # Group near-simultaneous onsets into chords (gap < 35 ms from the previous onset).
    clusters, cur = [], [0]
    for i in range(1, len(notes)):
        if onsets[i] - onsets[cur[0]] < 0.06 and onsets[i] - onsets[i - 1] < 0.035:
            cur.append(i)
        else:
            clusters.append(cur)
            cur = [i]
    clusters.append(cur)

    spread, lead_t, lead_v, inner_v, bass_v = [], [], [], [], []
    tops = [notes[max(c, key=lambda i: pitch[i])] for c in clusters]
    for c in clusters:
        if len(c) < 3:
            continue
        c = np.array(c)
        top = c[np.argmax(pitch[c])]
        low = c[np.argmin(pitch[c])]
        others = c[c != top]
        inner = c[(c != top) & (c != low)]
        if pitch[top] - pitch[low] < 7:
            continue
        spread.append(onsets[c].max() - onsets[c].min())
        lead_t.append(onsets[others].mean() - onsets[top])
        lead_v.append(vel[top] - vel[others].mean())
        if len(inner):
            inner_v.append(vel[inner].mean() - vel[top])
            bass_v.append(vel[low] - vel[inner].mean())

    # Key-overlap time (Repp's KOT) along the top line: successive onset-group
    # top notes a step apart (1-3 semitones), 150-700 ms apart, above E4.
    overlaps = []
    for a, b in zip(tops, tops[1:]):
        ioi = b.start - a.start
        if 0.15 < ioi < 0.7 and 1 <= abs(a.pitch - b.pitch) <= 3 and min(a.pitch, b.pitch) >= 64:
            overlaps.append((a.end - b.start, ioi))

    ped = sorted((cc.time, cc.value) for i in pm.instruments for cc in i.control_changes if cc.number == 64)
    down_time, presses, last_t, is_down = 0.0, 0, 0.0, False
    for t, v in ped:
        d = v >= 64
        if is_down:
            down_time += t - last_t
        if d and not is_down:
            presses += 1
        is_down, last_t = d, t
    # Pedal timing relative to the nearest onset group ("legato"/syncopated pedalling).
    starts = np.array([onsets[c[0]] for c in clusters])
    press_lat, release_lat, prev_down = [], [], False
    for t, v in ped:
        d = v >= 64
        if d != prev_down:
            j = np.searchsorted(starts, t) - 1
            if d and j >= 0 and t - starts[j] < 0.5:
                press_lat.append(t - starts[j])
            if not d:
                k = np.argmin(np.abs(starts - t))
                if abs(starts[k] - t) < 0.3:
                    release_lat.append(t - starts[k])
        prev_down = d
    dur = max(onsets[-1] - onsets[0], 1.0)
    uc = [cc for i in pm.instruments for cc in i.control_changes if cc.number == 67 and cc.value >= 64]

    ov = np.array(overlaps) if overlaps else np.zeros((0, 2))
    return {
        "vel_mean": float(vel.mean()),
        "vel_p05": float(np.percentile(vel, 5)),
        "vel_p95": float(np.percentile(vel, 95)),
        "vel_sd": float(vel.std()),
        "chord_spread_ms": float(np.median(spread) * 1000) if spread else None,
        "melody_lead_ms": float(np.median(lead_t) * 1000) if lead_t else None,
        "melody_vel_gap": float(np.median(lead_v)) if lead_v else None,
        "inner_vs_top_vel": float(np.median(inner_v)) if inner_v else None,
        "bass_vs_inner_vel": float(np.median(bass_v)) if bass_v else None,
        "legato_overlap_ms": float(np.median(ov[:, 0]) * 1000) if len(ov) else None,
        "legato_overlap_frac": float(np.median(ov[:, 0] / ov[:, 1])) if len(ov) else None,
        "pedal_down_frac": down_time / dur,
        "pedal_presses_per_s": presses / dur,
        "pedal_press_after_onset_ms": float(np.median(press_lat) * 1000) if press_lat else None,
        "pedal_release_vs_onset_ms": float(np.median(release_lat) * 1000) if release_lat else None,
        "una_corda_used": bool(uc),
    }


def asap_timing(perf_beats, score_beats, beat_types, perf_notes) -> dict:
    """Score-aligned beat timing: rubato depth, smoothness, final rit, metric profile."""
    pb, sb = np.asarray(perf_beats), np.asarray(score_beats)
    if len(pb) < 24:
        return {}
    pi, si = np.diff(pb), np.diff(sb)
    ok = (si > 1e-3) & (pi > 1e-3)
    r = np.where(ok, pi / np.where(si > 1e-3, si, 1), np.nan)
    lr = np.log2(r / np.nanmedian(r))  # >0 = slower than the piece's median tempo
    lr = np.clip(lr, -1.5, 1.5)
    valid = ~np.isnan(lr)

    def rolling(x, k, fn):
        h = k // 2
        return np.array([fn(x[max(0, i - h): i + h + 1]) for i in range(len(x))])

    # Section tempo (32-beat rolling median) is removed so tempo-marking changes
    # don't count as rubato; what remains splits into a phrase-level arc
    # (8-beat mean) and a beat-level residual.
    section = rolling(lr, 32, np.nanmedian)
    smooth = rolling(lr, 8, np.nanmean)
    phrase = smooth - section
    resid = lr - smooth
    rv = resid[valid]
    ac1 = float(np.corrcoef(rv[:-1], rv[1:])[0, 1]) if len(rv) > 3 else None

    def rsd(x):
        x = x[~np.isnan(x)]
        return float(1.4826 * np.median(np.abs(x - np.median(x))))

    # Position inside the bar from downbeat markers.
    pos, p = [], 0
    for t in beat_types[:-1]:
        p = 0 if t.startswith("db") else p + 1
        pos.append(p)
    pos = np.array(pos)
    bar_profile = {}
    for q in range(0, 4):
        m = (pos == q) & valid
        if m.sum() > 10:
            bar_profile[q] = float(np.mean(2 ** resid[m]))

    # Velocity accent by metric position: notes within 40 ms of a beat.
    vel_by_pos = defaultdict(list)
    if perf_notes:
        on = np.array([n.start for n in perf_notes])
        ve = np.array([n.velocity for n in perf_notes], float)
        for b, q in zip(pb[:-1], pos):
            m = np.abs(on - b) < 0.04
            if m.any():
                vel_by_pos[int(q)].append(ve[m].max())
    db = np.mean(vel_by_pos[0]) if vel_by_pos.get(0) else None
    off = [v for q, vs in vel_by_pos.items() if q > 0 for v in vs]

    n = len(lr)
    ref = np.nanmedian(lr[-40:-8]) if n > 48 else 0.0
    return {
        "tempo_rsd_phrase_log2": rsd(phrase),
        "tempo_rsd_beat_log2": rsd(resid),
        "beat_resid_ac1": ac1,
        "final_rit_last2_ratio": float(2 ** (np.nanmean(lr[-2:]) - ref)),
        "final_rit_last4_ratio": float(2 ** (np.nanmean(lr[-4:]) - ref)),
        "bar_profile": bar_profile,
        "downbeat_vel_accent": float(db - np.mean(off)) if db is not None and off else None,
        "n_beats": int(n),
    }


def summarize(rows: list[dict]) -> dict:
    out = {}
    keys = {k for r in rows for k in r if not isinstance(r[k], dict)}
    for k in sorted(keys):
        vals = [r[k] for r in rows if isinstance(r.get(k), (int, float)) and not isinstance(r.get(k), bool)]
        if vals:
            out[k] = round(float(np.median(vals)), 4)
        bools = [r[k] for r in rows if isinstance(r.get(k), bool)]
        if bools:
            out[k] = round(sum(bools) / len(bools), 3)
    bp = defaultdict(list)
    for r in rows:
        for q, v in (r.get("bar_profile") or {}).items():
            bp[str(q)].append(v)
    if bp:
        out["bar_profile"] = {q: round(float(np.median(v)), 4) for q, v in sorted(bp.items())}
    out["n"] = len(rows)
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--asap", required=True, help="ASAP checkout (Chopin/ subtree is enough)")
    ap.add_argument("--maestro", required=True, help="unzipped MAESTRO v3 MIDI directory")
    ap.add_argument("-o", "--out", default=os.path.join(os.path.dirname(__file__), "calibration.json"))
    args = ap.parse_args()

    by_genre: dict[str, list[dict]] = defaultdict(list)

    ann = json.load(open(os.path.join(args.asap, "asap_annotations.json")))
    n_asap = 0
    for path, a in ann.items():
        if not path.startswith("Chopin/") or not a.get("score_and_performance_aligned"):
            continue
        full = os.path.join(args.asap, path)
        if not os.path.exists(full):
            continue
        g = genre_of(path.split("/")[1].rstrip("s"))
        try:
            pm = pretty_midi.PrettyMIDI(full)
        except Exception:
            continue
        notes = sorted((n for i in pm.instruments for n in i.notes), key=lambda n: n.start)
        downs = set(a["performance_downbeats"])
        types = ["db" if b in downs else "b" for b in a["performance_beats"]]
        row = asap_timing(a["performance_beats"], a["midi_score_beats"], types, notes)
        if row:
            row["source"] = "asap"
            by_genre[g].append(row)
            n_asap += 1

    meta = glob.glob(os.path.join(args.maestro, "**", "maestro-v3.0.0.csv"), recursive=True)[0]
    n_maestro = 0
    for rec in csv.DictReader(open(meta)):
        if "Chopin" not in rec["canonical_composer"] or "/" in rec["canonical_composer"]:
            continue
        g = genre_of(rec["canonical_title"])
        try:
            pm = pretty_midi.PrettyMIDI(os.path.join(os.path.dirname(meta), rec["midi_filename"]))
        except Exception:
            continue
        row = note_stats(pm)
        if row:
            row["source"] = "maestro"
            by_genre[g].append(row)
            n_maestro += 1

    result = {
        "_about": "Medians over real Chopin performances. ASAP: score-aligned beat timing "
                  "(tempo_* in log2 units of beat-duration ratio, >0 slower). MAESTRO: unaligned "
                  "note/pedal statistics. Generated by scripts/perform/calibrate.py.",
        "_counts": {"asap_performances": n_asap, "maestro_performances": n_maestro},
        "all": summarize([r for rows in by_genre.values() for r in rows]),
        "genres": {g: summarize(rows) for g, rows in sorted(by_genre.items())},
    }
    with open(args.out, "w") as f:
        json.dump(result, f, indent=2)
        f.write("\n")
    print(f"wrote {args.out} (ASAP {n_asap}, MAESTRO {n_maestro})")


if __name__ == "__main__":
    main()
