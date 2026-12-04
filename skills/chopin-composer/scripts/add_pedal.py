#!/usr/bin/env python3
"""Add sustain-pedal changes (MIDI CC64) to a MIDI file from abc2midi.

The script makes a legato pedal: at each change point the pedal goes up, and
it goes down again a short time later. The change points are the start of each
bar, or the start of each half bar (default). The script reads the meter
changes in the file.

The bar grid comes from the ABC file, because abc2midi makes each fermata
note twice as long. Thus the bars in the MIDI file are longer than the meter.

Usage:
    python add_pedal.py piece.abc piece.mid [--every bar|half] [--skip 87,88] [-o out.mid]

Bars in --skip get no pedal (for example, a fast chromatic run).
"""

from __future__ import annotations

import argparse
import re
from fractions import Fraction
from pathlib import Path

import mido

from check_abc import NOTE_RE, bar_durations, split_voices, strip_decorations

DOWN_DELAY = 0.06  # fraction of a quarter note between pedal up and pedal down


def bar_grid(abc_text: str) -> list[tuple[Fraction, Fraction, int]]:
    """Return (start, length, meter numerator) of each bar of voice 1, in quarter notes."""
    header, voices = split_voices(abc_text)
    body = next(iter(voices.values()))
    unit = Fraction(header.get("L", "1/8"))
    num = int(header.get("M", "4/4").split("/")[0]) if "/" in header.get("M", "") else 4
    grid = []
    start = Fraction(0)
    segs = re.split(r"\[M:\s*([0-9/]+)\]", body)
    for k, seg in enumerate(segs):
        if k % 2:
            num = int(seg.split("/")[0])
            continue
        clean = re.sub(r"\[\||\|\]", "|", re.sub(r"%.*", "", seg))
        bars = [b for b in re.split(r":*\|+:*", clean) if NOTE_RE.search(strip_decorations(b))]
        for bar_text, dur in zip(bars, bar_durations(seg, unit)):
            extra = Fraction(0)
            for m in re.finditer(r"!fermata!\s*((?:\[[^\]]*\]|[=^_]*[A-Ga-gz][,']*)(\d*/*\d*))", bar_text):
                extra += bar_durations(m.group(1), unit)[0]
            length = (dur + extra) * 4
            grid.append((start, length, num))
            start += length
    return grid


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("abc")
    ap.add_argument("midi")
    ap.add_argument("--every", choices=["bar", "half"], default="half")
    ap.add_argument("--skip", default="", help="comma-separated bar numbers without pedal")
    ap.add_argument("-o", "--out")
    args = ap.parse_args()
    skip = {int(b) for b in args.skip.split(",") if b}
    mid = mido.MidiFile(args.midi)
    delay = int(mid.ticks_per_beat * DOWN_DELAY)
    events: list[tuple[int, int]] = []
    tpq = mid.ticks_per_beat
    grid = bar_grid(Path(args.abc).read_text())
    for bar, (start, length, num) in enumerate(grid, 1):
        parts = 1 if args.every == "bar" or num % 2 else 2
        for k in range(parts):
            tick = int((start + length * k / parts) * tpq)
            events.append((tick, 0))
            if bar not in skip:
                events.append((tick + delay, 127))
    events.append((int((grid[-1][0] + grid[-1][1]) * tpq), 0))

    done: set[int] = set()
    for track in mid.tracks:
        channels = sorted({m.channel for m in track if m.type == "note_on"} - done)
        if not channels:
            continue
        done |= set(channels)
        absolute = []
        t = 0
        for msg in track:
            t += msg.time
            if msg.is_meta and msg.type == "end_of_track":
                continue
            if msg.type == "control_change" and msg.control == 64:
                continue
            absolute.append((t, msg))
        for ch in channels:
            absolute += [(tick, mido.Message("control_change", channel=ch, control=64, value=v)) for tick, v in events]
        absolute.sort(key=lambda x: x[0])
        track.clear()
        last = 0
        for tick, msg in absolute:
            track.append(msg.copy(time=tick - last))
            last = tick
        track.append(mido.MetaMessage("end_of_track", time=0))
    out = Path(args.out or args.midi)
    mid.save(out)
    print(f"added {len(events)} pedal events to each note channel -> {out}")


if __name__ == "__main__":
    main()
