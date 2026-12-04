#!/usr/bin/env python3
"""Render ABC pieces as expressive (performed) piano MIDI.

  python3 scripts/perform/perform.py                    # every piece in the repo
  python3 scripts/perform/perform.py pieces/x.abc       # writes pieces/x.mid
  python3 scripts/perform/perform.py x.abc -o out.mid --seed 3
  python3 scripts/perform/perform.py x.abc --deadpan -o x-plain.mid   # mechanical reference
  python3 scripts/perform/perform.py x.abc --report     # compare with calibration targets
"""
from __future__ import annotations

import argparse
import glob
import os
import re
import sys

import mido

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import abcparse  # noqa: E402
from performer import Performance, Performer, genre_of  # noqa: E402

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
SOURCES = ["pieces", "examples", "skills/*/examples", "skills/*/pieces"]
TPB = 960


def find_pieces() -> list[str]:
    out = []
    for pat in SOURCES:
        out += glob.glob(os.path.join(ROOT, pat, "**", "*.abc"), recursive=True)
    return sorted(set(out))


def write_midi(perf: Performance, path: str) -> None:
    # One constant tempo (the nominal tempo of the score). All expressive
    # time is in the note times.
    mid = mido.MidiFile(type=1, ticks_per_beat=TPB)
    tempo = int(round(60_000_000 / perf.qpm))
    ticks_per_s = TPB * 1_000_000 / tempo
    meta = mido.MidiTrack()
    title = (perf.title or "Piano").encode("latin-1", "replace").decode("latin-1")
    meta.append(mido.MetaMessage("track_name", name=title, time=0))
    meta.append(mido.MetaMessage("set_tempo", tempo=tempo, time=0))
    meta.append(mido.MetaMessage("end_of_track", time=0))
    mid.tracks.append(meta)

    # One channel for the whole piano so the pedal applies to both hands; a
    # re-struck pitch first releases the sounding one.
    notes = sorted(perf.notes, key=lambda p: (p.start, p.pitch))
    sounding: dict[int, object] = {}
    for p in notes:
        prev = sounding.get(p.pitch)
        if prev is not None and prev.end > p.start - 0.004:
            prev.end = max(prev.start + 0.02, p.start - 0.004)
        sounding[p.pitch] = p
    for hand, name in ((0, "Right hand"), (1, "Left hand")):
        ev = []
        for p in notes:
            if p.track != hand:
                continue
            ev.append((p.start, 1, mido.Message("note_on", note=p.pitch, velocity=p.vel, channel=0)))
            ev.append((p.end, 0, mido.Message("note_off", note=p.pitch, velocity=0, channel=0)))
        if hand == 0:
            for t, c, v in perf.cc:
                ev.append((t, 0 if v == 0 else 2, mido.Message("control_change", control=c, value=v, channel=0)))
            ev.append((0.0, -1, mido.Message("program_change", program=0, channel=0)))
        ev.sort(key=lambda e: (e[0], e[1]))
        tr = mido.MidiTrack()
        tr.append(mido.MetaMessage("track_name", name=name, time=0))
        last = 0
        for t, _, msg in ev:
            tick = max(0, int(round(t * ticks_per_s)))
            tr.append(msg.copy(time=tick - last))
            last = tick
        tr.append(mido.MetaMessage("end_of_track", time=TPB))
        mid.tracks.append(tr)
    mid.save(path)


def render_file(src: str, out: str | None = None, seed: int = 0, deadpan: bool = False,
                genre: str | None = None, report: bool = False) -> str:
    with open(src, encoding="utf-8", errors="replace") as f:
        text = f.read()
    if len(re.findall(r"^X:", text, re.M)) > 1 and out is None:
        print(f"{os.path.relpath(src, ROOT)}: skipped (more than one tune; the site pairs a .mid with one tune only)")
        return ""
    score = abcparse.parse(text)
    g = genre or genre_of(score, src)
    perf = Performer(score, g, seed=seed, expressive=not deadpan).render()
    out = out or os.path.splitext(src)[0] + ".mid"
    write_midi(perf, out)
    dur = max(p.end for p in perf.notes) if perf.notes else 0
    print(f"{os.path.relpath(src, ROOT)} -> {os.path.relpath(out, ROOT)}  [{g}, {len(perf.notes)} notes, {dur:.1f}s]")
    if report:
        print_report(out, perf, g)
    return out


def print_report(path: str, perf: Performance, genre: str) -> None:
    """Measure the rendered MIDI with the same statistics as calibrate.py."""
    import pretty_midi
    from calibrate import asap_timing, note_stats
    from performer import load_calibration

    cal = load_calibration(genre)
    got = note_stats(pretty_midi.PrettyMIDI(path)) or {}
    qs = [q for q, _ in perf.beat_times]
    ts = [t for _, t in perf.beat_times]
    got.update(asap_timing(ts, qs, ["b"] * len(qs), None) or {})
    keys = ["tempo_rsd_phrase_log2", "tempo_rsd_beat_log2", "final_rit_last2_ratio", "chord_spread_ms",
            "melody_lead_ms", "melody_vel_gap", "inner_vs_top_vel", "vel_p05", "vel_p95",
            "pedal_down_frac", "pedal_presses_per_s", "pedal_press_after_onset_ms"]
    print(f"  {'statistic':30s} {'target':>8s} {'rendered':>9s}")
    for k in keys:
        a, b = cal.get(k), got.get(k)
        fa = f"{a:8.3f}" if isinstance(a, (int, float)) else f"{'-':>8s}"
        fb = f"{b:9.3f}" if isinstance(b, (int, float)) else f"{'-':>9s}"
        print(f"  {k:30s} {fa} {fb}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("abc", nargs="*", help="ABC files (default: every piece in the repo)")
    ap.add_argument("-o", "--out", help="output MIDI (single input only; default: same base name .mid)")
    ap.add_argument("--seed", type=int, default=0, help="humanization seed (deterministic)")
    ap.add_argument("--genre", help="override genre detection (mazurka, waltz, nocturne, polonaise, ballade, ...)")
    ap.add_argument("--deadpan", action="store_true", help="mechanical score playback instead of a performance")
    ap.add_argument("--report", action="store_true", help="print rendered statistics against calibration targets")
    args = ap.parse_args()
    files = [os.path.abspath(f) for f in args.abc] or find_pieces()
    if args.out and len(files) != 1:
        ap.error("-o needs exactly one input")
    for f in files:
        render_file(f, args.out, args.seed, args.deadpan, args.genre, args.report)


if __name__ == "__main__":
    main()
