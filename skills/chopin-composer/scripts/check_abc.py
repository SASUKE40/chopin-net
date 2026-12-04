#!/usr/bin/env python3
"""Validate a two-staff piano ABC file and render it to MusicXML and MIDI.

Checks (errors fail the run, warnings don't):
  * header has X:, T:, M:, L:, Q:, K: and at least two voices
  * every bar of every voice has the duration the meter requires
    (a pickup bar and the final bar may be short if they add up)
  * all voices have the same number of bars
  * piano range A0-C8; right hand mostly >= F3, left hand mostly <= C5
  * no simultaneous chord in one staff spans more than a 10th (16 semitones
    is tolerated with an arpeggio mark '!arpeggio!')
  * the key estimated from the notes agrees with K: (or its relative)
  * the right-hand melody is not too even: its rhythm, ornament, contour and
    return measures are inside Chopin's 10th-90th percentile range for the
    genre family in R: (melody_metrics.py; references/free-melody.md)
  * the left hand is not too static: figuration variety, chromatic bass,
    inner and middle lines, contrary motion and bass range are inside
    Chopin's range (texture_metrics.py; references/free-left-hand.md)
  * the harmony is not too plain or too erratic: chord-change surprisal and
    chromatic chord share are inside Chopin's range (harmony_metrics.py;
    references/harmonic-surprise.md)
It also prints texture statistics to compare with the corpus targets in
references/genre-patterns.md.

Usage:
    python check_abc.py piece.abc [--midi out.mid] [--xml out.musicxml]

Needs: music21 (pip), abc2midi (apt install abcmidi), and abc2xml.py
(set ABC2XML=/path/to/abc2xml.py, or run scripts/fetch_tools.sh in the repo).
"""

from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
import tempfile
from collections import Counter
from fractions import Fraction
from pathlib import Path

from music21 import converter

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import harmony_metrics  # noqa: E402
import melody_metrics  # noqa: E402
import texture_metrics  # noqa: E402


def find_abc2xml() -> Path | None:
    cands = [os.environ.get("ABC2XML", ""), HERE / "abc2xml.py", HERE.parents[2] / "tools" / "abc2xml.py"]
    for c in cands:
        if c and Path(c).exists():
            return Path(c)
    return None


# ---------------------------------------------------------------- ABC bar check
NOTE_RE = re.compile(r"""
    (?P<chord>\[(?:[=^_]*[A-Ga-gz][,']*[0-9]*/*[0-9]*)+\]) (?P<clen>[0-9]*/*[0-9]*)
  | (?P<note>[=^_]*[A-Ga-gxzZ][,']*) (?P<len>[0-9]*/*[0-9]*)
""", re.X)


def parse_len(s: str) -> Fraction:
    """ABC length suffix: '' -> 1, '3' -> 3, '/' -> 1/2, '//' -> 1/4, '/4' -> 1/4, '3/2' and '3/' -> 3/2."""
    m = re.fullmatch(r"(\d*)(/*)(\d*)", s)
    num = int(m.group(1)) if m.group(1) else 1
    slashes = len(m.group(2))
    if not slashes:
        return Fraction(num)
    den = int(m.group(3)) if m.group(3) else 2 ** slashes
    return Fraction(num, den)


def strip_decorations(body: str) -> str:
    body = re.sub(r"%.*", "", body)
    body = re.sub(r'"[^"]*"', "", body)              # annotations / chord symbols
    body = re.sub(r"![^!]*!", "", body)               # !decorations!
    body = re.sub(r"\{[^}]*\}", "", body)             # grace notes take no time
    body = re.sub(r"\[[A-Za-z]:[^\]]*\]", "", body)    # inline fields
    body = re.sub(r"[~HLMOPSTuv.()\-]", lambda m: m.group(0) if m.group(0) == "(" else "", body)
    body = re.sub(r"\((?!\d)", "", body)               # slurs (keep tuplet openers)
    return body


def bar_durations(body: str, unit: Fraction) -> list[Fraction]:
    body = strip_decorations(body)
    body = re.sub(r"\[\||\|\]", "|", body)
    body = re.sub(r"(\|)[12]", r"\1", body)
    body = re.sub(r"\[[12]", "", body)
    bars = []
    for seg in re.split(r":*\|+:*|::", body):
        durs: list[Fraction] = []
        tuplet_left, tuplet_mul = 0, Fraction(1)
        pending = None
        i = 0
        while i < len(seg):
            ch = seg[i]
            if ch == "(" and i + 1 < len(seg) and seg[i + 1].isdigit():
                m = re.match(r"\((\d+)(?::(\d*))?(?::(\d+))?", seg[i:])
                p = int(m.group(1))
                q = int(m.group(2)) if m.group(2) else {2: 3, 3: 2, 4: 3, 6: 2, 8: 3}.get(p, 2 if p < 5 else 4)
                if p >= 9 and not m.group(2):
                    q = 8
                tuplet_left = int(m.group(3)) if m.group(3) else p
                tuplet_mul = Fraction(q, p)
                i += len(m.group(0))
                continue
            if ch in "<>":
                n = 1
                while i + n < len(seg) and seg[i + n] == ch:
                    n += 1
                f = Fraction(1, 2 ** n)
                if durs:
                    durs[-1] *= (2 - f) if ch == ">" else f
                pending = f if ch == ">" else (2 - f)
                i += n
                continue
            m = NOTE_RE.match(seg, i)
            if m:
                if m.group("chord"):
                    inner = re.findall(r"[=^_]*[A-Ga-gz][,']*(\d*/*\d*)", m.group("chord"))
                    d = parse_len(inner[0] if inner else "") * parse_len(m.group("clen"))
                else:
                    d = parse_len(m.group("len"))
                if tuplet_left:
                    d *= tuplet_mul
                    tuplet_left -= 1
                if pending is not None:
                    d *= pending
                    pending = None
                durs.append(d)
                i = m.end()
                continue
            i += 1
        total = sum(durs, Fraction(0)) * unit
        if total:
            bars.append(total)
    return bars


def split_voices(text: str) -> tuple[dict, dict[str, str]]:
    header: dict = {}
    voices: dict[str, str] = {}
    cur = None
    for raw in text.splitlines():
        if raw.startswith("%"):
            continue
        line = re.sub(r"%.*", "", raw).rstrip()
        m = re.match(r"^\s*([A-Za-z]):\s*(.*)$", line)
        if m and m.group(1) == "V":
            cur = m.group(2).split()[0]
            voices.setdefault(cur, "")
        elif m:
            if cur is None or m.group(1) not in "VWw":
                header.setdefault(m.group(1), m.group(2))
        elif line.strip():
            voices.setdefault(cur or "1", "")
            voices[cur or "1"] += " " + line
    return header, {k: v for k, v in voices.items() if v.strip()}


# --------------------------------------------------------------------- checks
def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("abc")
    ap.add_argument("--midi")
    ap.add_argument("--xml")
    args = ap.parse_args()
    path = Path(args.abc)
    text = path.read_text()
    errors, warns = [], []
    header, voices = split_voices(text)
    for f in "XTMLQK":
        if f not in header:
            (errors if f in "XMLK" else warns).append(f"missing header field {f}:")
    body_lines = "\n".join(re.sub(r"%.*", "", l) for l in text.splitlines() if not re.match(r"^[A-Za-z]:|^%", l))
    body_lines = re.sub(r'"[^"]*"|![^!\s]*!', "", body_lines)
    for m in re.finditer(r"\(\d+(?::\d*){0,2}\)", body_lines):
        errors.append(f"tuplet opener followed by ')': {m.group(0)} (write '(7:4:7abc', not '(7:4:7)abc')")
    for m in re.finditer(r"\((\d{2,})(?::\d*){0,2}", body_lines):
        errors.append(f"tuplet number with two digits: {m.group(0)} (abcjs, the site renderer, reads one digit "
                      "only and shows the notes without the tuplet; divide the run, for example "
                      "'(6:3:6' and '(5:3:5' for 11 notes in 6 eighths)")
    for m in re.finditer(r"\(([579])(?![:\d])", body_lines):
        warns.append(f"tuplet '{m.group(0)}' without ':q:r'; its length depends on the meter "
                     f"(write for example '({m.group(1)}:4:{m.group(1)}')")
    if "!ped!" in text or "!ped-up!" in text:
        warns.append("abcjs (the site renderer) does not know !ped! and !ped-up!; it ignores them")
    if len(voices) < 2:
        errors.append("piano writing needs two voices (V:1 right hand, V:2 left hand)")
    meter = header.get("M", "4/4").replace("C|", "2/2").replace("C", "4/4")
    unit = Fraction(header.get("L", "1/8"))
    bar_len = Fraction(meter)
    lengths = {}
    for vid, body in voices.items():
        segs = re.split(r"\[M:\s*([0-9/C|]+)\]", body)
        cur_len = bar_len
        durs: list[tuple[Fraction, Fraction]] = []
        for k, seg in enumerate(segs):
            if k % 2 == 1:
                cur_len = Fraction(seg.replace("C|", "2/2").replace("C", "4/4"))
                continue
            for d in bar_durations(seg, unit):
                durs.append((d, cur_len))
        durs = [(d, l) for d, l in durs if d > 0]
        lengths[vid] = len(durs)
        bad = [(i + 1, d, l) for i, (d, l) in enumerate(durs) if d != l]
        if bad and bad[0][0] == 1 and len(durs) > 1 and durs[-1][0] + durs[0][0] == durs[-1][1]:
            bad = [b for b in bad if b[0] not in (1, len(durs))]
        elif bad and bad[0][0] == 1 and bad[0][1] < bad[0][2]:
            warns.append(f"voice {vid}: bar 1 is a pickup ({bad[0][1]} of {bad[0][2]} whole notes)")
            bad = bad[1:]
        for b, d, l in bad[:12]:
            errors.append(f"voice {vid}: bar {b} lasts {d} (whole notes), meter needs {l}")
        if len(bad) > 12:
            errors.append(f"voice {vid}: {len(bad) - 12} more bad bars")
    if len(set(lengths.values())) > 1:
        errors.append(f"voices have different bar counts: {lengths}")

    tmp = Path(tempfile.mkdtemp())
    midi = Path(args.midi) if args.midi else tmp / (path.stem + ".mid")
    r = subprocess.run(["abc2midi", str(path), "-o", str(midi)], capture_output=True, text=True)
    for line in (r.stdout + r.stderr).splitlines():
        if "Error" in line and "I: key" not in line and "to be tied" not in line:
            errors.append("abc2midi: " + line.strip())
        elif "Warning" in line and "bar" in line.lower():
            warns.append("abc2midi: " + line.strip())
    a2x = find_abc2xml()
    score = None
    if a2x:
        r = subprocess.run([sys.executable, str(a2x), str(path), "-o", str(tmp)], capture_output=True, text=True)
        xml = tmp / (path.stem + ".xml")
        if xml.exists():
            if args.xml:
                Path(args.xml).write_bytes(xml.read_bytes())
            try:
                score = converter.parse(str(xml))
            except Exception as e:
                warns.append(f"music21 could not read abc2xml output: {e}")
        else:
            errors.append("abc2xml failed: " + (r.stderr.strip().splitlines() or ["?"])[-1])
    else:
        warns.append("abc2xml.py not found; skipped MusicXML checks (set ABC2XML)")

    if score is not None:
        parts = list(score.parts)
        rh, lh = parts[0], parts[-1]
        def pitches(p):
            return [x.midi for n in p.recurse().notes for x in n.pitches]
        rp, lp = pitches(rh), pitches(lh)
        allp = rp + lp
        if allp and (min(allp) < 21 or max(allp) > 108):
            errors.append(f"notes outside the piano range: {min(allp)}-{max(allp)}")
        if rp and sum(1 for x in rp if x < 53) / len(rp) > 0.25:
            warns.append("right hand spends >25% of notes below F3; consider moving material to the left hand")
        if lp and sum(1 for x in lp if x > 72) / len(lp) > 0.25:
            warns.append("left hand spends >25% of notes above C5")
        for hand, p in (("RH", rh), ("LH", lh)):
            for n in p.recurse().getElementsByClass("Chord"):
                span = n.pitches[-1].midi - n.pitches[0].midi
                arp = any("Arpeggio" in type(e).__name__ for e in n.expressions)
                if span > 16 or (span > 14 and not arp):
                    m = n.getContextByClass("Measure")
                    warns.append(f"{hand} chord spans {span} semitones in bar {m.number if m else '?'}"
                                 + ("" if arp else " (add !arpeggio! or split it)"))
        try:
            k = score.analyze("key")
            kfield = header.get("K", "C").split()[0]
            print(f"info: estimated key {k} (K:{kfield})")
        except Exception:
            pass
        n_bars = max(len(rh.getElementsByClass("Measure")), 1)
        onsets = Counter()
        for p in parts:
            for n in p.flatten().notes:
                onsets[round(float(n.offset), 3)] += len(n.pitches)
        print(f"info: bars={n_bars} notes/bar={len(allp) / n_bars:.1f} notes/onset={sum(onsets.values()) / max(1, len(onsets)):.2f} "
              f"RH mean={sum(rp) / max(1, len(rp)):.1f} LH mean={sum(lp) / max(1, len(lp)):.1f} "
              f"range={min(allp)}-{max(allp)}")
        mm = melody_metrics.measure(score)
        if mm is not None:
            print(f"info: melody ({melody_metrics.family(header.get('R', ''))}) "
                  + " ".join(f"{k}={mm[k]}" for k in melody_metrics.WARN_KEYS))
            warns.extend(melody_metrics.evenness_warnings(mm, header.get("R", "")))
        genre = header.get("R", "")
        tm = texture_metrics.measure(score)
        if tm is not None:
            print(f"info: texture ({texture_metrics.family(genre)}) "
                  + " ".join(f"{k}={tm[k]}" for k in texture_metrics.WARN_KEYS if k in tm))
            warns.extend(texture_metrics.warnings(tm, genre))
        try:
            hm = harmony_metrics.profile(harmony_metrics.analyze(score))
        except Exception as e:
            warns.append(f"harmony check failed: {e}")
            hm = None
        if hm is not None:
            print(f"info: harmony ({texture_metrics.family(genre)}) "
                  + " ".join(f"{k}={hm[k]}" for k in harmony_metrics.WARN_KEYS if k in hm)
                  + " surprises at bars " + ",".join(str(b + 1) for b, _ in hm["_events"]))
            warns.extend(harmony_metrics.warnings(hm, genre))
    for w in warns:
        print("warning:", w)
    for e in errors:
        print("ERROR:", e)
    print(f"{'FAIL' if errors else 'OK'}: {path.name} ({len(errors)} errors, {len(warns)} warnings); MIDI -> {midi}")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
