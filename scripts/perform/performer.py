"""Rule-based expressive piano performance of a parsed ABC score.

Every magnitude marked "calib" comes from calibration.json (medians over real
Chopin performances in ASAP and MAESTRO, see calibrate.py); the rest are
documented rule constants from the performance-research literature.
"""
from __future__ import annotations

import bisect
import hashlib
import json
import math
import os
import random
import re
from collections import Counter, defaultdict
from dataclasses import dataclass, field

import abcparse

HERE = os.path.dirname(os.path.abspath(__file__))
STEPS = {"pppp": -1, "ppp": 0, "pp": 1, "p": 2, "mp": 3, "mf": 4, "f": 5, "ff": 6, "fff": 7, "ffff": 8}
ACCENT_DYN = {"sfz": 2.0, "sf": 2.0, "sffz": 2.5, "rfz": 1.5, "fz": 2.0}

GENRE_WORDS = [("mazurka", "mazurka"), ("waltz", "waltz"), ("valse", "waltz"), ("nocturne", "nocturne"),
               ("polonaise", "polonaise"), ("ballade", "ballade"), ("ballad", "ballade"),
               ("scherzo", "scherzo"), ("etude", "etude"), ("étude", "etude"), ("study", "etude"),
               ("prelude", "prelude"), ("prélude", "prelude"), ("berceuse", "berceuse"),
               ("lullaby", "berceuse"), ("barcarolle", "barcarolle"), ("impromptu", "impromptu"),
               ("fantais", "fantaisie"), ("fantasy", "fantaisie"), ("sonata", "sonata")]

# Style knobs per genre. Timing profiles: mazurka from the CHARM Mazurka
# Project findings (beat 1 short, beat 2 long; Cook 2007, Sapp 2008); waltz
# "lift" on the bass downbeat; polonaise from ASAP (calib, filled in below).
STYLE = {
    "default":   dict(rubato=1.0, mel_rubato=1.0, dyn="mp", qpm=88, narrative=0.3, bar_profile=None,
                      cantabile=False, accomp=0.0, final=None),
    "nocturne":  dict(rubato=1.25, mel_rubato=1.7, dyn="p", qpm=60, narrative=0.3, cantabile=True, accomp=-2.0),
    "mazurka":   dict(rubato=1.15, mel_rubato=1.2, dyn="p", qpm=126, narrative=0.3,
                      bar_profile=[0.93, 1.09, 0.98]),
    "waltz":     dict(rubato=1.0, mel_rubato=1.1, dyn="mf", qpm=150, narrative=0.3,
                      bar_profile=[1.04, 0.97, 0.99]),
    "polonaise": dict(rubato=0.8, mel_rubato=0.7, dyn="f", qpm=96, narrative=0.6),
    "ballade":   dict(rubato=1.2, mel_rubato=1.3, dyn="p", qpm=72, narrative=1.0, cantabile=True),
    "berceuse":  dict(rubato=0.8, mel_rubato=1.3, dyn="p", qpm=60, narrative=0.2, cantabile=True, accomp=-3.0),
    "barcarolle": dict(rubato=1.0, mel_rubato=1.3, dyn="mp", qpm=66, narrative=0.6, cantabile=True),
    "etude":     dict(rubato=0.6, mel_rubato=0.6, dyn="mf", qpm=100, narrative=0.4),
    "scherzo":   dict(rubato=1.0, mel_rubato=0.9, dyn="f", qpm=160, narrative=0.8),
    "prelude":   dict(rubato=1.0, mel_rubato=1.0, dyn="p", qpm=80, narrative=0.3),
    "impromptu": dict(rubato=1.0, mel_rubato=1.1, dyn="mf", qpm=110, narrative=0.5, cantabile=True),
    "fantaisie": dict(rubato=1.1, mel_rubato=1.2, dyn="mf", qpm=80, narrative=0.8, cantabile=True),
    "sonata":    dict(rubato=0.9, mel_rubato=1.0, dyn="mf", qpm=100, narrative=0.6),
}

TEMPLATES = {"maj": ([0, 4, 7], 0.0), "min": ([0, 3, 7], 0.1), "dim": ([0, 3, 6], 0.7),
             "aug": ([0, 4, 8], 0.8), "dom7": ([0, 4, 7, 10], 0.65), "min7": ([0, 3, 7, 10], 0.3),
             "hdim7": ([0, 3, 6, 10], 0.75), "dim7": ([0, 3, 6, 9], 0.9), "maj7": ([0, 4, 7, 11], 0.3)}

TEXT_TEMPO = [
    (r"\b(a tempo|tempo i|tempo primo|in tempo)\b", "reset"),
    (r"\b(rit|ritard|rall|allarg|calando|smorz|slentando|morendo|perdendosi)", "rit"),
    (r"\b(riten|ten\.)", "riten"),
    (r"\b(accel|string|stretto|più mosso|piu mosso|agitato)", "accel"),
    (r"\b(meno mosso|sostenuto|lento|largo)\b", "slower"),
]


def genre_of(score: abcparse.Score, path: str = "") -> str:
    hay = " ".join([score.genre, score.title, os.path.basename(path)]).lower()
    for w, g in GENRE_WORDS:
        if w in hay:
            return g
    return "default"


def load_calibration(genre: str) -> dict:
    with open(os.path.join(HERE, "calibration.json")) as f:
        data = json.load(f)
    cal = dict(data["all"])
    for k, v in data["genres"].get(genre, {}).items():
        if v is not None:
            cal[k] = v
    return cal


@dataclass
class PNote:
    start: float
    end: float
    pitch: int
    vel: int
    track: int
    src: int = -1
    role: str = ""


@dataclass
class Performance:
    notes: list = field(default_factory=list)
    cc: list = field(default_factory=list)      # (time, controller, value)
    title: str = ""
    qpm: float = 120.0
    beat_times: list = field(default_factory=list)   # (score quarter, seconds) for reporting


def smoothstep(u: float) -> float:
    u = min(1.0, max(0.0, u))
    return u * u * (3 - 2 * u)


class Performer:
    def __init__(self, score: abcparse.Score, genre: str = "default", seed: int = 0, expressive: bool = True):
        self.sc = score
        self.genre = genre
        self.style = dict(STYLE["default"])
        self.style.update(STYLE.get(genre, {}))
        self.cal = load_calibration(genre)
        if genre == "polonaise" and self.cal.get("bar_profile"):
            bp = [self.cal["bar_profile"][k] for k in sorted(self.cal["bar_profile"])][:3]
            m = sum(bp) / len(bp)
            self.style["bar_profile"] = [x / m for x in bp]
        self.expressive = expressive
        h = hashlib.sha256(f"{score.title}|{seed}".encode()).hexdigest()
        self.rng = random.Random(int(h[:16], 16))
        self.notes = [n for n in score.notes]

    # ------------------------------------------------------------------ analysis
    def analyze(self):
        sc = self.sc
        by_voice = defaultdict(list)
        for n in self.notes:
            if not n.grace:
                by_voice[n.voice.split("&")[0]].append(n.pitch)
        means = {v: sum(p) / len(p) for v, p in by_voice.items() if p}
        voices = [v for v in sc.voices if v in means]
        hand = {}
        for i, v in enumerate(voices):
            props = sc.voice_props.get(v, "")
            if "clef=bass" in props or "bass" in props.split():
                hand[v] = 1
            elif i == 0:
                hand[v] = 0 if means[v] >= 55 else 1
            else:
                hand[v] = 0 if means[v] >= 60 else 1
        staves = [[v for v in s if v in means] for s in sc.staves]
        staves = [s for s in staves if s]
        if len(staves) >= 2:
            for si, s in enumerate(staves):
                for v in s:
                    hand[v] = 0 if si == 0 else 1
        if voices and all(h == 1 for h in hand.values()):
            hand[max(voices, key=lambda v: means[v])] = 0
        self.hand = hand
        rh = [v for v in voices if hand[v] == 0]
        self.top_voice = max(rh, key=lambda v: means[v]) if rh else None
        single = len(voices) == 1
        self.middle_voices = self._middle_voices(staves, means)

        # Melody = the top line of the right hand (highest note at an onset, if
        # no higher right-hand note still sounds); bass = the same for the
        # lowest left-hand note. Single-staff scores split by register.
        # Middle voices (an alto or tenor line) keep the role "middle".
        self.role = {}
        for n in self.notes:
            if not n.grace and n.voice.split("&")[0] in self.middle_voices:
                self.role[n.idx] = "middle"
        for h in (0, 1):
            ns = [n for n in self.notes if not n.grace and n.idx not in self.role
                  and (single or hand.get(n.voice.split("&")[0], 0) == h)]
            by_t = defaultdict(list)
            for n in ns:
                by_t[round(n.onset, 6)].append(n)
            held = []
            for t in sorted(by_t):
                held = [m for m in held if m.onset + m.dur > t + 1e-6]
                grp = sorted(by_t[t], key=lambda n: n.pitch)
                top, low = grp[-1], grp[0]
                for n in grp:
                    if single:
                        if h == 1:
                            continue
                        r = "melody" if n is top and n.pitch >= 55 else ("bass" if n is low and n.pitch < 60 else "inner")
                    elif h == 0:
                        r = "melody" if n is top and not any(m.pitch > n.pitch for m in held) else "inner"
                    else:
                        r = "bass" if n is low and not any(m.pitch < n.pitch for m in held) else "inner"
                    self.role[n.idx] = r
                held += grp
        for n in self.notes:
            if n.grace:
                self.role[n.idx] = "grace"
        self.melody = sorted((n for n in self.notes if self.role.get(n.idx) == "melody"), key=lambda n: n.onset)

        self.bars = sc.bars or [(0.0, sc.end, 4, 4)]
        self.bar_starts = [b[0] for b in self.bars]
        # Middle lines: top note per onset, entries after a rest of a beat or more.
        self.middle_mean, self.middle_entries, self.middle_next = {}, set(), {}
        for v in self.middle_voices:
            tops = {}
            for n in self.notes:
                if self.role.get(n.idx) == "middle" and n.voice.split("&")[0] == v:
                    k = round(n.onset, 6)
                    if k not in tops or n.pitch > tops[k].pitch:
                        tops[k] = n
            line = [tops[k] for k in sorted(tops)]
            if not line:
                continue
            self.middle_mean[v] = sum(n.pitch for n in line) / len(line)
            end = None
            for a in line:
                if end is None or a.onset - end >= self.beat_len(self.bar_at(a.onset)) - 1e-6:
                    self.middle_entries.add(a.idx)
                end = max(end or 0.0, a.onset + a.dur)
            for a, b in zip(line, line[1:]):
                self.middle_next[a.idx] = b
        self._beats()
        self._harmony()
        self._phrases()
        self._levels()

    def _middle_voices(self, staves, means) -> set:
        """Voices that carry a middle melody (alto on the upper staff, tenor on
        the lower staff). `perform=mid` on the V: line sets the role and
        `perform=accomp` stops it. (abcjs reads the word `middle` as the clef
        property `middle=`, so the flag cannot use it.) Otherwise a voice is a
        middle voice if it is not the first voice of its staff, plays in at
        most half of the bars, is mostly single notes of an eighth or longer,
        and is below the first voice (upper staff) or above it (lower staff)."""
        sc = self.sc
        starts = [b[0] for b in sc.bars] or [0.0]
        by_voice = defaultdict(list)
        for n in self.notes:
            if not n.grace:
                by_voice[n.voice.split("&")[0]].append(n)
        flags = {v: re.findall(r"\bperform\s*=\s*(\w+)", p) for v, p in sc.voice_props.items()}
        res = {v for v, f in flags.items() if "mid" in f and v in means}
        for staff in staves if len(staves) >= 2 else []:
            for v in staff[1:]:
                ns = by_voice.get(v, [])
                if v in res or "accomp" in flags.get(v, []) or len(ns) < 4:
                    continue
                bars = {bisect.bisect_right(starts, n.onset + 1e-9) for n in ns}
                size = Counter(n.chord for n in ns)
                chord_notes = sum(1 for n in ns if size[n.chord] > 1)
                durs = sorted(n.dur for n in ns)
                upper = self.hand.get(v, 0) == 0
                side = means[v] < means[staff[0]] if upper else means[v] > means[staff[0]]
                if len(bars) <= 0.5 * max(1, len(sc.bars)) and chord_notes <= 0.2 * len(ns) \
                        and durs[len(durs) // 2] >= 0.5 - 1e-6 and side:
                    res.add(v)
        return res

    def bar_at(self, q: float) -> int:
        return max(0, bisect.bisect_right(self.bar_starts, q + 1e-9) - 1)

    def beat_len(self, b: int) -> float:
        _, _, num, den = self.bars[b]
        if den == 8 and num % 3 == 0 and num > 3:
            return 1.5
        return 4.0 / den

    def metric(self, q: float):
        """(bar index, beat index, fraction within beat, beats per bar)."""
        b = self.bar_at(q)
        start, length, num, den = self.bars[b]
        full = num * 4.0 / den
        pos = q - start + (full - length if b == 0 and length < full - 1e-6 else 0.0)
        bl = self.beat_len(b)
        nbeats = max(1, round(full / bl))
        k = min(int(pos / bl + 1e-6), nbeats - 1)
        return b, k, pos / bl - k, nbeats

    def _beats(self):
        beats = []
        for b, (start, length, num, den) in enumerate(self.bars):
            bl = self.beat_len(b)
            full = num * 4.0 / den
            off = full - length if b == 0 and length < full - 1e-6 else 0.0
            k = math.ceil(off / bl - 1e-6)
            while True:
                q = start + k * bl - off
                if q >= start + length - 1e-6:
                    break
                beats.append(q)
                k += 1
        beats.append(self.sc.end)
        self.beats = beats

    def _harmony(self):
        """Chord label per beat by template matching; segments where harmony changes."""
        notes = [n for n in self.notes if not n.grace]
        starts = sorted(notes, key=lambda n: n.onset)
        self.beat_chord = []
        prev = None
        segs = []
        for i in range(len(self.beats) - 1):
            a, b = self.beats[i], self.beats[i + 1]
            w = defaultdict(float)
            bass = None
            for n in starts:
                if n.onset >= b:
                    break
                if n.onset + n.dur <= a:
                    continue
                ov = min(b, n.onset + n.dur) - max(a, n.onset)
                if ov <= 0:
                    continue
                r = self.role.get(n.idx)
                w[n.pitch % 12] += ov * (1.6 if r == "bass" else 1.0)
                if r == "bass" or self.hand.get(n.voice.split("&")[0]) == 1:
                    if bass is None or n.pitch < bass[0]:
                        bass = (n.pitch, n.onset >= a - 1e-6)
            best = None
            for root in range(12):
                for name, (iv, ten) in TEMPLATES.items():
                    pcs = {(root + x) % 12 for x in iv}
                    s = sum(v for p, v in w.items() if p in pcs) - 0.7 * sum(v for p, v in w.items() if p not in pcs)
                    s -= 0.05 * len(iv)
                    if bass and bass[0] % 12 == root:
                        s += 0.3
                    if best is None or s > best[0]:
                        best = (s, root, name, pcs, ten)
            if not w:
                self.beat_chord.append(None)
                continue
            _, root, name, pcs, ten = best
            tonic = self._key_at(a)[0]
            if root == (tonic + 7) % 12:
                ten += 0.15
            chord = dict(root=root, name=name, pcs=pcs, tension=min(1.0, ten), bass=bass[0] % 12 if bass else None,
                         bass_attack=bool(bass and bass[1]))
            chord["bass_pitch"] = bass[0] if bass else None
            self.beat_chord.append(chord)
            new_bass = chord["bass_attack"] and chord["bass"] is not None and prev is not None and chord["bass"] != prev.get("bass")
            if new_bass and prev.get("bass_pitch") is not None and chord["bass_pitch"] > prev["bass_pitch"] + 2 \
                    and prev["bass"] in pcs and self.metric(a)[1] > 0:
                # "Oom-pah" chords above a downbeat bass keep the bass's harmony.
                new_bass = False
            change = prev is None or new_bass or (
                len(set(w) - prev["allpcs"]) >= 2 and (chord["root"], chord["name"]) != (prev["root"], prev["name"]))
            if change:
                segs.append(a)
                prev = dict(chord, allpcs=set(pcs) | set(w))
            else:
                prev["allpcs"] |= set(w)
        self.harmony_changes = segs

    def _key_at(self, q):
        k = (0, False)
        for t, pc, mi in self.sc.keys:
            if t <= q + 1e-9:
                k = (pc, mi)
        return k

    def chord_at(self, q):
        i = max(0, bisect.bisect_right(self.beats, q + 1e-9) - 1)
        return self.beat_chord[i] if i < len(self.beat_chord) else None

    def _phrases(self):
        nb = len(self.bars)
        mel = self.melody
        rest_times = [(t0, t1) for v, t0, t1 in self.sc.rests if v == self.top_voice]
        sections = set(round(t, 3) for t in self.sc.sections)
        ferm = [t for t, _ in self.sc.fermatas]

        def score_at(i):
            """Strength of a phrase boundary at the start of bar i (end of bar i-1)."""
            t = self.bars[i][0]
            s = 0.0
            if round(t, 3) in sections:
                s += 3.0
            last = [n for n in mel if self.bars[i - 1][0] - 1e-6 <= n.onset < t]
            if last:
                ln = last[-1]
                bl = self.beat_len(i - 1)
                if ln.dur >= 2 * bl - 1e-6:
                    s += 2.5
                elif ln.dur >= bl - 1e-6:
                    s += 1.2
                if any(n.onset + n.dur >= t - 1e-6 for n in last) and ln.dur >= bl:
                    s += 0.3
                if "slur_end" in ln.decos:
                    s += 0.8
            if any(t0 <= t + 1e-6 and t1 >= t - self.beat_len(i - 1) for t0, t1 in rest_times):
                s += 1.5
            if any(self.bars[i - 1][0] <= f < t for f in ferm):
                s += 2.5
            ch = self.chord_at(self.bars[i - 1][0])
            chp = self.chord_at(self.bars[i - 1][0] - 0.01) if i >= 2 else None
            tonic, minor = self._key_at(t)
            if ch and chp and ch["root"] == tonic and chp["root"] == (tonic + 7) % 12:
                s += 1.5
            return s

        bscore = [0.0] + [score_at(i) for i in range(1, nb)] + [5.0]
        barsec = self.bars[min(1, nb - 1)][1] * 60 / self.style["qpm"]
        pen = {1: 3.0, 2: 1.4, 3: 1.4, 4: 0.0, 5: 1.6, 6: 0.9, 7: 1.9, 8: 0.6 if barsec < 2.0 else 1.5}
        first = 1 if nb > 1 and self.bars[0][1] < self.bars[1][1] - 1e-6 else 0
        INF = 1e9
        best = [INF] * (nb + 1)
        prev = [-1] * (nb + 1)
        best[0] = 0.0
        for j in range(1, nb + 1):
            for L in range(1, 9):
                i = j - L
                if i < 0 or best[i] >= INF:
                    continue
                Le = L - (first if i == 0 else 0)
                c = best[i] + pen.get(max(Le, 1), 2.5) - bscore[j] * 0.9
                if c < best[j]:
                    best[j], prev[j] = c, i
        cuts, j = [], nb
        while j > 0:
            cuts.append(j)
            j = prev[j]
        cuts = [0] + cuts[::-1]
        self.phrases = []
        for a, b in zip(cuts, cuts[1:]):
            s = self.bars[a][0]
            e = self.bars[b - 1][0] + self.bars[b - 1][1]
            pm = [n for n in mel if s - 1e-6 <= n.onset < e]
            peak = s + 0.6 * (e - s)
            if pm:
                def pscore(n):
                    u = (n.onset - s) / max(e - s, 1e-6)
                    return n.pitch - 8 * abs(u - 0.6) + (3 if "accent" in n.decos else 0) + 0.5 * min(n.dur, 2)
                peak = max(pm, key=pscore).onset
            strength = min(1.0, bscore[b] / 3.0) if b < nb else 1.0
            self.phrases.append(dict(start=s, end=e, peak=peak, strength=max(0.3, strength),
                                     mean_pitch=sum(n.pitch for n in pm) / len(pm) if pm else 72, bars=b - a))

    def _levels(self):
        """Dynamic level (in steps, pp=1 ... ff=6) as a function of score time."""
        sc = self.sc
        marks = []
        for t, m, v in sc.dynamics:
            if m in STEPS:
                marks.append((t, STEPS[m]))
            elif m == "fp":
                marks.append((t, STEPS["f"]))
                marks.append((t + 0.25, STEPS["p"]))
        marks.sort()
        default = STEPS[self.style["dyn"]]
        if not marks or marks[0][0] > 0.01:
            marks.insert(0, (0.0, default))
        self.marks = marks
        ramps = []
        for t0, t1, kind, _ in sc.hairpins:
            ramps.append((t0, max(t1, t0 + 0.5), kind))
        for t, txt, _ in sc.texts:
            low = txt.lower()
            if re.search(r"\bcresc", low):
                ramps.append((t, t + 2 * self.bars[self.bar_at(t)][1], "cresc"))
            elif re.search(r"\b(dim|decresc|calando|smorz|morendo)", low):
                ramps.append((t, t + 2 * self.bars[self.bar_at(t)][1], "dim"))
        self.ramps = sorted(ramps)
        self.accent_dyn = [(t, ACCENT_DYN[m]) for t, m, _ in sc.dynamics if m in ACCENT_DYN]
        grid = []
        for t0, t1, kind in self.ramps:
            nxt = [m for m in marks if t0 < m[0] <= t1 + self.bars[self.bar_at(t1)][1] + 1e-6]
            grid.append((t0, t1, kind, nxt[0] if nxt else None))
        self.ramp_targets = grid

    def level(self, q: float) -> float:
        """Last dynamic mark, then any hairpins that start after it, in order.
        A hairpin goes to the next mark (if it is in the same direction) or
        one step up/down, and holds that level until the next mark."""
        mark_t, lv = self.marks[0]
        for t, s in self.marks:
            if t <= q + 1e-9:
                mark_t, lv = t, s
        for t0, t1, kind, nxt in self.ramp_targets:
            if t0 < mark_t - 1e-9 or t0 > q:
                continue
            up = kind == "cresc"
            target = nxt[1] if nxt and (up == (nxt[1] > lv)) else lv + (1.2 if up else -1.2)
            u = min(1.0, max(0.0, (q - t0) / max(t1 - t0, 1e-6)))
            lv = lv + (target - lv) * u
        return max(-1.0, min(8.0, lv))

    def _mark_before(self, q):
        s = self.marks[0][1]
        for t, v in self.marks:
            if t <= q + 1e-9:
                s = v
        return s

    # -------------------------------------------------------------------- timing
    def build_time_map(self):
        sc, st, cal = self.sc, self.style, self.cal
        step = 1.0 / 48
        n = int(math.ceil(sc.end / step)) + 2
        L = [0.0] * n
        qpm = [st["qpm"]] * n
        if sc.tempos:
            for i in range(n):
                q = i * step
                cur = sc.tempos[0][1]
                for t, v in sc.tempos:
                    if t <= q + 1e-9:
                        cur = v
                qpm[i] = cur
        self.pauses = []
        if not self.expressive:
            self._integrate(L, qpm, step)
            return

        # Phrase arcs: a calibrated fraction of ASAP's phrase-level rubato (calib
        # tempo_rsd_phrase_log2); an arc of amplitude A has a robust SD near 0.45 A.
        A0 = cal.get("tempo_rsd_phrase_log2", 0.08) / 0.45 * 1.0 * st["rubato"]
        final_rit = cal.get("final_rit_last2_ratio", 1.4)
        final_rit = max(1.15, min(final_rit, 1.6))
        nph = len(self.phrases)
        levels = [self._phrase_level(p) for p in self.phrases]
        mean_lv = sum(levels) / max(1, len(levels))
        top_lv = max(levels) if levels else 0
        for pi, ph in enumerate(self.phrases):
            s, e, pk = ph["start"], ph["end"], ph["peak"]
            A = A0 * min(1.0, 0.45 + 0.15 * ph["bars"])
            lv = levels[pi]
            narrative = st["narrative"]
            # Narrative pacing: louder phrases press forward, soft ones relax;
            # the opening phrase and the climax are given room.
            sec_shift = -0.05 * narrative * (lv - mean_lv)
            if pi == 0:
                sec_shift += 0.06 * narrative
            i0, i1 = int(s / step), min(n, int(e / step) + 1)
            for i in range(i0, i1):
                q = i * step
                if q < pk:
                    u = (q - s) / max(pk - s, 1e-6)
                    arc = 0.35 - 0.85 * smoothstep(u)
                else:
                    u = (q - pk) / max(e - pk, 1e-6)
                    arc = -0.5 + 0.8 * smoothstep(u)
                L[i] += A * arc + sec_shift
            # Cadential ritardando over the last beats of the phrase.
            bl = self.beat_len(self.bar_at(e - 0.01))
            last = pi == nph - 1
            span = (5 if last else 2) * bl
            R = (math.log2(final_rit) / 0.65) if last else 0.28 * ph["strength"] * st["rubato"]
            # The ramp peaks at the last attack; a held final note keeps part of it.
            ce = e
            if last:
                ce = max(x.onset for x in self.notes if x.onset < e) + 1e-6
            for i in range(max(0, int((ce - span) / step)), i1):
                u = (i * step - (ce - span)) / span
                if 0 <= u <= 1:
                    L[i] += R * u * u
                elif u > 1:
                    L[i] += 0.4 * R
            # Agogic accent: take time just before the phrase peak.
            for i in range(max(0, int((pk - 0.5 * bl) / step)), int(pk / step)):
                L[i] += 0.10 * st["rubato"]
            if lv == top_lv and narrative > 0.5 and nph > 2:
                for i in range(max(0, int((pk - bl) / step)), min(n, int((pk + bl) / step))):
                    L[i] += 0.12 * narrative
            # Breath before the next phrase (longer at section boundaries).
            if not last:
                gap = 0.05 + 0.10 * ph["strength"]
                if any(abs(e - t) < 1e-3 for t in sc.sections):
                    gap += 0.25 * narrative
                self.pauses.append((e, gap))

        # Metric profile within the bar (genre feel) and harmonic-tension agogics.
        prof = st.get("bar_profile")
        for i in range(n):
            q = i * step
            b, k, frac, nbeats = self.metric(q)
            if prof and nbeats == len(prof):
                L[i] += math.log2(prof[k])
        # Long fioriture (9 or more notes) take more time as a whole.
        spans = defaultdict(int)
        for r0, r1, _ in self._runs().values():
            spans[(r0, r1)] += 1
        for (r0, r1), count in spans.items():
            if count >= 9:
                for i in range(int(r0 / step), min(n, int(r1 / step))):
                    L[i] += (0.04 + 0.004 * min(count, 28)) * st["mel_rubato"]
        for n_ in self.melody:
            ch = self.chord_at(n_.onset)
            if ch and self._is_appoggiatura(n_, ch):
                for i in range(int(n_.onset / step), min(n, int((n_.onset + min(n_.dur, 1.0)) / step))):
                    L[i] += 0.07 * st["rubato"]
            if "accent" in n_.decos or "tenuto" in n_.decos:
                for i in range(max(0, int((n_.onset - 0.25) / step)), int(n_.onset / step)):
                    L[i] += 0.05

        # Fermatas: hold about 1.9x (1.6x on a final chord, which already
        # carries the final ritardando) and lean into them.
        for t, d in set(sc.fermatas):
            fin = t + d >= sc.end - 1e-6
            f = math.log2(1.6 if fin else 1.9)
            for i in range(int(t / step), min(n, int((t + d) / step) + 1)):
                L[i] += f
            for i in range(max(0, int((t - 1.0) / step)), int(t / step)):
                L[i] += 0.18 * (1 - (t - i * step))
            if not fin:
                self.pauses.append((t + d, 0.25))

        # Tempo words. Each one acts until the next tempo word, Q: change or
        # section boundary. A word next to an explicit Q: change is already in
        # the Q: value, so only its character (e.g. agitato) is kept.
        events, bounds = [], {sc.end}
        bounds |= {t for t, _ in sc.tempos if t > 0} | set(sc.sections)
        for t, txt, _ in sc.texts:
            low = txt.lower()
            for pat, kind in TEXT_TEMPO:
                if re.search(pat, low):
                    bounds.add(t)
                    with_q = any(abs(tq - t) <= self.bars[self.bar_at(t)][1] for tq, _ in sc.tempos if tq > 0)
                    if "agitato" in low:
                        kind = "agitato"
                    elif kind == "slower" and with_q:
                        break
                    events.append((t, kind, 0.5 if "poco" in low else 1.0))
                    break
        bounds = sorted(bounds)
        for t, kind, amt in sorted(events):
            end = next((b for b in bounds if b > t + 1e-6), sc.end)
            bar = self.bars[self.bar_at(t)][1]
            for i in range(int(t / step), min(n, int(end / step))):
                q = i * step
                u = min(1.0, (q - t) / (2 * bar))
                if kind == "rit":
                    L[i] += 0.45 * amt * u
                elif kind == "accel":
                    L[i] -= 0.25 * amt * u
                elif kind == "agitato":
                    L[i] -= 0.07 * amt
                elif kind == "riten":
                    L[i] += 0.25 * amt if q - t < bar else 0
                elif kind == "slower":
                    L[i] += 0.15 * amt

        # Beat-level timing noise: AR(1), small (beat-level ASAP residual is
        # mostly annotation and fast-note jitter; we keep 1/4 of calib).
        sd = cal.get("tempo_rsd_beat_log2", 0.14) / 4
        phi = 0.5
        x = 0.0
        bi = 0
        for i in range(n):
            q = i * step
            while bi + 1 < len(self.beats) and self.beats[bi + 1] <= q:
                bi += 1
                x = phi * x + math.sqrt(1 - phi * phi) * self.rng.gauss(0, sd)
            L[i] += x
        L = [min(1.6, max(-0.6, v)) for v in L]
        self._integrate(L, qpm, step)

    def _phrase_level(self, ph):
        qs = [ph["start"] + (ph["end"] - ph["start"]) * k / 8 for k in range(8)]
        return sum(self.level(q) for q in qs) / len(qs)

    def _is_appoggiatura(self, n, ch):
        if n.pitch % 12 in ch["pcs"] or n.dur < 0.5:
            return False
        _, k, frac, _ = self.metric(n.onset)
        if frac > 0.05:
            return False
        nxt = [m for m in self.melody if m.onset > n.onset]
        return bool(nxt) and 1 <= abs(nxt[0].pitch - n.pitch) <= 2 and nxt[0].pitch % 12 in ch["pcs"] | {nxt[0].pitch % 12}

    def _integrate(self, L, qpm, step):
        self.step = step
        cum = [0.0]
        for i in range(len(L)):
            cum.append(cum[-1] + step * 60.0 / qpm[i] * (2 ** L[i]))
        self.cum = cum
        self.pauses.sort()
        self.pause_t = [t for t, _ in self.pauses]
        acc, self.pause_acc = 0.0, []
        for _, g in self.pauses:
            acc += g
            self.pause_acc.append(acc)
        self.lead_in = 0.25

    def sec(self, q: float, side: str = "right") -> float:
        x = q / self.step
        i = int(x)
        i = max(0, min(i, len(self.cum) - 2))
        s = self.cum[i] + (self.cum[i + 1] - self.cum[i]) * (x - i)
        if self.pause_t:
            j = bisect.bisect_right(self.pause_t, q + 1e-9) if side == "right" else bisect.bisect_left(self.pause_t, q - 1e-9)
            if j > 0:
                s += self.pause_acc[j - 1]
        return s + self.lead_in

    # ----------------------------------------------------------------- velocity
    def melody_vel(self, s: float) -> float:
        """Melody velocity for a dynamic step: pp near the calib 5th percentile
        (plus the melody gap), ff near the calib 95th percentile."""
        lo, hi = self.cal.get("vel_p05", 35), self.cal.get("vel_p95", 93)
        g = 0.6 * self.cal.get("melody_vel_gap", 11)
        return lo + g + (s - 1) * (hi - 3 - lo - g) / 5.0

    def velocity(self, n) -> float:
        st, cal = self.style, self.cal
        role = self.role.get(n.idx, "inner")
        lv = self.level(n.onset)
        gap = cal.get("melody_vel_gap", 11)
        if not self.expressive:
            return self.melody_vel(lv) - gap * 0.5
        v = self.melody_vel(lv)
        upper = self.hand.get(n.voice.split("&")[0], 0) == 0
        if role == "middle":
            # Between the melody and the accompaniment of the same hand (calib
            # middle_gap_frac: share of that gap below the melody).
            acc = cal.get("inner_vs_top_vel", -9) - (3 if upper else 0) + st.get("accomp", 0.0)
            v += cal.get("middle_gap_frac", 0.5) * acc
            if n.idx in self.middle_entries:
                v += 2
            v += max(-3, min(3, 0.3 * (n.pitch - self.middle_mean[n.voice.split("&")[0]])))
        elif role != "melody":
            v += cal.get("inner_vs_top_vel", -9)
            if role == "inner" and upper:
                v -= 3      # inner voices under the melody in the same hand
            if role == "bass":
                v += max(cal.get("bass_vs_inner_vel", -4), -2) + 2
            v += st.get("accomp", 0.0)
        ph = self._phrase_of(n.onset)
        if ph:
            s, e, pk = ph["start"], ph["end"], ph["peak"]
            u = (n.onset - s) / max(pk - s, 1e-6) if n.onset < pk else 1 - (n.onset - pk) / max(e - pk, 1e-6)
            arch = -0.4 + 1.4 * smoothstep(u) if n.onset < pk else -0.5 + 1.5 * smoothstep(u)
            v += 5.0 * arch * {"melody": 1.0, "middle": 0.7}.get(role, 0.6)
            if role == "melody":
                v += max(-6, min(6, 0.5 * (n.pitch - ph["mean_pitch"])))
            if n.onset >= e - self.beat_len(self.bar_at(n.onset)) - 1e-6 and ph["strength"] > 0.5:
                v -= 3
        ch = self.chord_at(n.onset)
        if ch:
            v += 4.0 * ch["tension"] - 1.0
            if role == "melody" and self._is_appoggiatura(n, ch):
                v += 5
        b, k, frac, nbeats = self.metric(n.onset)
        on_beat = frac < 0.02
        if on_beat and k == 0:
            v += max(1.5, min(cal.get("downbeat_vel_accent", 1.5), 6))
        elif not on_beat and role == "melody" and n.dur < 0.5:
            v -= 2
        g = self.genre
        if g == "mazurka" and on_beat and nbeats == 3:
            if k == self._mazurka_accent_beat(b):
                v += 6
            if k == 0 and role != "bass":
                v -= 2
        elif g == "waltz" and on_beat and nbeats == 3:
            if k == 0 and role == "bass":
                v += 7
            elif k > 0 and role not in ("melody", "middle"):
                v -= 5
        elif g == "polonaise" and on_beat:
            v += {0: 5, 1: 2}.get(k, 0)
        if "accent" in n.decos:
            v += 9
        if "marcato" in n.decos:
            v += 12
        for t, a in self.accent_dyn:
            if abs(t - n.onset) < 1e-6:
                v += 9 * a / 2
        if self._una_corda(n.onset):
            v -= 3
        if v > 96:
            v = 96 + 0.5 * (v - 96)
        return v

    def _phrase_of(self, q):
        for ph in self.phrases:
            if ph["start"] - 1e-6 <= q < ph["end"]:
                return ph
        return self.phrases[-1] if self.phrases else None

    def _mazurka_accent_beat(self, b):
        start = self.bars[b][0]
        mel = [n for n in self.melody if start - 1e-6 <= n.onset < start + self.bars[b][1]]
        best, k = None, 1
        for n in mel:
            _, kk, frac, _ = self.metric(n.onset)
            if frac < 0.02 and kk in (1, 2):
                s = n.dur + (2 if "accent" in n.decos else 0)
                if best is None or s > best + 0.01:
                    best, k = s, kk
        return k

    def _una_corda(self, q):
        if not self.expressive:
            return False
        lv = self.level(q)
        for t, txt, _ in reversed(self.sc.texts):
            if t <= q + 1e-9:
                low = txt.lower()
                if re.search(r"tre corde|t\.\s?c\.", low):
                    break
                if re.search(r"una corda|u\.\s?c\.|sotto voce", low):
                    # Valid until the music is louder than p again.
                    if lv <= 2.5 and not any(t < mt <= q and s > 2 for mt, s in self.marks):
                        return True
                    break
        soft = 2.0 if self.genre in ("nocturne", "berceuse", "ballade") else 1.0
        return lv <= soft + 0.01

    # ------------------------------------------------------------------- render
    def render(self) -> Performance:
        self.analyze()
        self.build_time_map()
        sc, st, cal, rng = self.sc, self.style, self.cal, self.rng
        exp = self.expressive
        perf = Performance(title=sc.title, qpm=sc.tempos[0][1] if sc.tempos else st["qpm"])
        lead = cal.get("melody_lead_ms", 7) / 1000.0
        spread = max(0.0, 1.6 * (cal.get("chord_spread_ms", 23) / 1000.0 - lead))
        mel_rub = st["mel_rubato"]

        # Melodic rubato over the steadier bass: inside each bar the melody may
        # lag (or press) and must realign by the next downbeat. Fioritura runs
        # start broader, hurry through the middle and settle into the arrival.
        bar_rub = [rng.uniform(-1.0, 1.0) * 0.025 * mel_rub for _ in self.bars]
        runs = self._runs()

        def mel_offset(n):
            if not exp:
                return 0.0
            b = self.bar_at(n.onset)
            s, length = self.bars[b][0], self.bars[b][1]
            u = (n.onset - s) / max(length, 1e-6)
            off = bar_rub[b] * math.sin(math.pi * u)
            if n.idx in runs:
                r0, r1, u2 = runs[n.idx]
                D = self.sec(r1) - self.sec(r0)
                # Time warp w(u) = u + a sin(2 pi u) / 2 pi: local speed 1 + a cos(2 pi u).
                a = min(0.45, 0.25 * mel_rub)
                off += a * D * math.sin(2 * math.pi * u2) / (2 * math.pi)
            return off

        # Overdotting for dotted figures in polonaise/mazurka: the short note
        # comes later and crisper.
        dotted_shift = {}
        if exp and self.genre in ("polonaise", "mazurka"):
            byv = defaultdict(list)
            for n in self.notes:
                if not n.grace:
                    byv[n.voice].append(n)
            for v, ns in byv.items():
                ons = sorted({round(n.onset, 6): n for n in ns}.values(), key=lambda n: n.onset)
                for a, b in zip(ons, ons[1:]):
                    if abs(a.dur - 3 * b.dur) < 1e-6 and abs(a.onset + a.dur - b.onset) < 1e-6 and b.dur <= 0.5:
                        dotted_shift[round(b.onset, 6), v] = b.dur * (0.3 if self.genre == "polonaise" else 0.2)

        grace_by_main = defaultdict(list)
        for n in self.notes:
            if n.grace:
                grace_by_main[n.grace_of].append(n)

        # Onset groups across voices, for melody lead and chord spreading.
        out = []
        group_jitter = {}
        next_mel = {}
        mel = self.melody
        for a, b in zip(mel, mel[1:]):
            next_mel[a.idx] = b
        for n in self.notes:
            if n.grace:
                continue
            role = self.role.get(n.idx, "inner")
            track = 0 if self.hand.get(n.voice.split("&")[0], 0) == 0 else 1
            q0 = n.onset + dotted_shift.get((round(n.onset, 6), n.voice), 0.0)
            q1 = n.onset + n.dur
            t0 = self.sec(q0)
            t1 = self.sec(q1, side="left")
            if exp:
                key = (round(n.onset, 6), track)
                if key not in group_jitter:
                    group_jitter[key] = rng.gauss(0, 0.006)
                t0 += group_jitter[key]
                # Chord asynchrony: every note of an onset group gets a random
                # offset in [0, S]; the melody leads by `lead` on average (calib
                # melody_lead_ms) and the bass tends to sound first.
                if role == "melody":
                    t0 += mel_offset(n) - lead + rng.uniform(0, 0.6 * spread)
                elif role == "middle":
                    # Half the bar rubato and half the lead of the melody:
                    # the lead grows with the velocity difference.
                    b_ = self.bar_at(n.onset)
                    u_ = (n.onset - self.bars[b_][0]) / max(self.bars[b_][1], 1e-6)
                    t0 += 0.5 * bar_rub[b_] * math.sin(math.pi * u_) - 0.5 * lead + rng.uniform(0, 0.4 * spread)
                elif role == "bass":
                    t0 += rng.uniform(0, 0.3 * spread)
                else:
                    t0 += rng.uniform(0, spread)
                if "arpeggio" in n.decos:
                    chord = sorted([m for m in self.notes if m.chord == n.chord], key=lambda m: m.pitch)
                    k = chord.index(n) if n in chord else 0
                    stepa = min(0.045, 0.25 * (t1 - t0) / max(1, len(chord) - 1))
                    t0 = self.sec(q0) + k * stepa
            # Articulation.
            dur = t1 - t0
            if "staccato" in n.decos:
                t1 = t0 + max(0.06, dur * 0.45)
            elif "staccatissimo" in n.decos:
                t1 = t0 + max(0.05, dur * 0.3)
            elif exp and ((role == "melody" and n.idx in next_mel) or (role == "middle" and n.idx in self.middle_next)):
                nx = next_mel[n.idx] if role == "melody" else self.middle_next[n.idx]
                nx_t = self.sec(nx.onset)
                legato = n.slur or st["cantabile"] or abs(nx.pitch - n.pitch) <= 2
                if abs(nx.onset - q1) < 1e-6 and legato and nx.pitch != n.pitch:
                    ov = cal.get("legato_overlap_frac", 0.0)
                    ov = max(0.04, ov if st["cantabile"] else ov + 0.06)
                    t1 = nx_t + min(0.06, max(0.008, ov * (nx_t - t0)))
                elif abs(nx.onset - q1) < 1e-6:
                    t1 = t1 - min(0.035, 0.12 * dur)
            elif exp:
                if self.genre == "waltz" and role == "inner" and track == 1:
                    b_, k_, fr_, nb_ = self.metric(n.onset)
                    if k_ > 0 and fr_ < 0.02:
                        t1 = t0 + dur * 0.55
                t1 -= min(0.02, 0.08 * dur)
            if not exp:
                t1 = t0 + dur * 0.95
            if q1 >= sc.end - 1e-6 and exp:
                t1 += 0.5
            v = self.velocity(n)
            if exp:
                v += rng.gauss(0, 2.0)
            pn = PNote(t0, max(t1, t0 + 0.04), n.pitch, int(round(min(118, max(22, v)))), track, n.idx, role)
            orn = self._ornament(n, pn) if exp or any(d in n.decos for d in ("trill", "lowermordent", "uppermordent", "turn")) else None
            gr = grace_by_main.get(n.chord, [])
            if gr and n.idx == max((m for m in self.notes if m.chord == n.chord and not m.grace), key=lambda m: m.pitch).idx:
                gnotes = self._graces(gr, pn, track)
                if gnotes:
                    shift = gnotes[-1].end - pn.start - 0.005 if exp else 0.0
                    if shift > 0:
                        pn.start += shift
                        pn.end = max(pn.end, pn.start + 0.06)
                    out.extend(gnotes)
            if orn:
                out.extend(orn)
            else:
                out.append(pn)

        if exp:
            # Keep the melody on top: accompaniment never louder than the
            # melody note it sounds with (minus a small margin).
            mel_by_t = {}
            for p in out:
                if p.role == "melody":
                    mel_by_t[round(p.start, 2)] = p.vel
            for p in out:
                if p.role in ("inner", "bass"):
                    mv = mel_by_t.get(round(p.start, 2))
                    if mv is not None and p.vel > mv - 4:
                        p.vel = max(10, mv - 4)
            # Middle lines: below the melody note that sounds (struck at the
            # same time or held), above the accompaniment struck with them.
            if self.middle_voices:
                src = {n.idx: n for n in self.notes}
                onset = {n.idx: round(n.onset, 6) for n in self.notes}
                mel_vel = {}
                for p in out:
                    if p.role == "melody":
                        mel_vel[p.src] = max(mel_vel.get(p.src, 0), p.vel)
                mel_on = [n.onset for n in self.melody]
                mid_q = {}
                for p in out:
                    if p.role != "middle":
                        continue
                    n = src[p.src]
                    i = bisect.bisect_right(mel_on, n.onset + 1e-6) - 1
                    if i >= 0:
                        m = self.melody[i]
                        hold = max(m.dur, self.beat_len(self.bar_at(m.onset)))
                        mv = mel_vel.get(m.idx)
                        if mv is not None and n.onset < m.onset + hold + 1e-6 and p.vel > mv - 3:
                            p.vel = max(10, mv - 3)
                    q = onset[p.src]
                    mid_q[q, p.track] = max(mid_q.get((q, p.track), 0), p.vel)
                for p in out:
                    mv = mid_q.get((onset.get(p.src), p.track))
                    if p.role in ("inner", "bass") and mv is not None and p.vel > mv - 2:
                        p.vel = max(10, mv - 2)
        out.sort(key=lambda p: (p.start, p.pitch))
        perf.notes = out
        perf.cc = self._pedal(out) if exp else []
        last_onset = max(n.onset for n in self.notes)
        perf.beat_times = [(q, self.sec(q)) for q in self.beats if q <= last_onset + 1e-6]
        return perf

    def _runs(self):
        """Melody notes in fast runs (>= 5 notes, each <= 1/4 beat or in tuplets)."""
        res, cur = {}, []
        mel = self.melody

        def flush():
            if len(cur) >= 5:
                r0, r1 = cur[0].onset, cur[-1].onset + cur[-1].dur
                for m in cur:
                    res[m.idx] = (r0, r1, (m.onset - r0) / max(r1 - r0, 1e-6))
        for n in mel:
            bl = self.beat_len(self.bar_at(n.onset))
            fast = n.dur <= bl / 4 + 1e-6 or (n.tuplet and n.dur <= bl / 3 + 1e-6)
            if fast and cur and abs(cur[-1].onset + cur[-1].dur - n.onset) < 1e-6:
                cur.append(n)
            else:
                flush()
                cur = [n] if fast else []
        flush()
        return res

    def _ornament(self, n, pn):
        d = pn.end - pn.start
        mk = lambda s, e, p, v: PNote(s, max(e, s + 0.03), p, int(max(10, min(120, v))), pn.track, n.idx, pn.role)
        up, lo = n.upper or n.pitch + 2, n.lower or n.pitch - 1
        if "trill" in n.decos:
            if d < 0.25:
                n.decos = n.decos | {"uppermordent"}
            else:
                # Main-note start, ~7 notes/s accelerating to ~11/s, with a
                # two-note termination when there is room.
                notes, t, k = [], pn.start, 0
                end_room = 0.16 if d > 0.6 else 0.0
                while t < pn.end - end_room - 0.05:
                    u = (t - pn.start) / max(d, 1e-6)
                    dt = 1.0 / (7 + 4 * min(1.0, u * 1.5))
                    p = n.pitch if k % 2 == 0 else up
                    v = pn.vel - (0 if k % 2 == 0 else 5) - 3 * u
                    notes.append(mk(t, t + dt * 1.05, p, v))
                    t += dt
                    k += 1
                if end_room:
                    notes.append(mk(t, t + 0.08, lo, pn.vel - 6))
                    notes.append(mk(t + 0.08, pn.end, n.pitch, pn.vel - 4))
                elif notes:
                    notes[-1].end = pn.end
                return notes
        if "lowermordent" in n.decos or "uppermordent" in n.decos:
            aux = lo if "lowermordent" in n.decos else up
            dt = min(0.055, d / 4)
            return [mk(pn.start, pn.start + dt, n.pitch, pn.vel), mk(pn.start + dt, pn.start + 2 * dt, aux, pn.vel - 6),
                    mk(pn.start + 2 * dt, pn.end, n.pitch, pn.vel - 2)]
        if "turn" in n.decos or "invertedturn" in n.decos:
            seq = [up, n.pitch, lo, n.pitch] if "turn" in n.decos else [lo, n.pitch, up, n.pitch]
            dt = min(0.09, d / 6)
            out = [mk(pn.start + i * dt, pn.start + (i + 1) * dt, p, pn.vel - (4 if i else 0)) for i, p in enumerate(seq[:3])]
            out.append(mk(pn.start + 3 * dt, pn.end, seq[3], pn.vel - 2))
            return out
        return None

    def _graces(self, gr, pn, track):
        """Grace notes on the beat (Chopin's practice: with the bass), main note delayed."""
        gr = sorted(gr, key=lambda g: g.idx)
        k = len(gr)
        if k <= 2:
            each = 0.045 if gr[0].acciaccatura else 0.075
        else:
            each = max(0.035, min(0.075, 0.45 * (pn.end - pn.start) / k))
        out, t = [], pn.start
        for i, g in enumerate(gr):
            u = i / max(1, k - 1)
            dt = each * (1.15 - 0.3 * math.sin(math.pi * u)) if k > 4 else each
            out.append(PNote(t, t + dt * 1.1, g.pitch, int(max(10, pn.vel - 6 - 2 * (i > 0))), track, g.idx, "grace"))
            t += dt
        return out

    def _pedal(self, notes):
        """CC64 changed with harmony (legato pedalling, calib latencies); CC67 una corda."""
        sc, cal = self.sc, self.cal
        press = cal.get("pedal_press_after_onset_ms", 90) / 1000
        release = max(0.0, cal.get("pedal_release_vs_onset_ms", 12)) / 1000
        # Written pedal marks (!ped! / !ped-up!) define where the pedal is down;
        # inside them it is still changed with the harmony. Outside them, the
        # automatic pedal is used only where the texture is not detached.
        marked = []
        if sc.pedal_marks:
            t_down = None
            for t, kind in sorted(sc.pedal_marks):
                if kind == "down":
                    if t_down is not None:
                        marked.append((t_down, t))
                    t_down = t
                elif t_down is not None:
                    marked.append((t_down, t))
                    t_down = None
            if t_down is not None:
                marked.append((t_down, sc.end))
        marked_ups = {t for t, k in sc.pedal_marks if k == "up"}
        changes = sorted(set(self.harmony_changes) | {ph["start"] for ph in self.phrases}
                         | {a for a, _ in marked} | marked_ups)
        staccato = defaultdict(lambda: [0, 0])
        for n in self.notes:
            i = bisect.bisect_right(changes, n.onset + 1e-9) - 1
            staccato[i][0] += 1
            staccato[i][1] += "staccato" in n.decos or "staccatissimo" in n.decos
        silent = self._silences()
        cc, down = [], False
        for i, q in enumerate(changes):
            t = self.sec(q)
            nxt = changes[i + 1] if i + 1 < len(changes) else None
            if down:
                cc.append((t + release, 64, 0))
                down = False
            tot, stc = staccato[i]
            in_mark = any(a - 1e-6 <= q < b - 1e-6 for a, b in marked)
            if marked and not in_mark and (q in marked_ups or (tot and stc / tot > 0.3)):
                continue
            if not in_mark and tot and stc / tot > 0.8 and not self.style["cantabile"]:
                continue
            if nxt is not None and self.sec(nxt) - t < 0.16:
                continue
            cc.append((t + press, 64, 127))
            down = True
            for s0, s1 in silent:
                if q <= s0 < (nxt if nxt is not None else 1e9):
                    cc.append((self.sec(s0) + 0.03, 64, 0))
                    down = False
                    break
        if down:
            last = max(p.end for p in notes)
            cc.append((last + 0.4, 64, 0))
        return cc + self._una_corda_cc()

    def _silences(self):
        """Score spans (>= 1 beat) where no note sounds."""
        iv = sorted((n.onset, n.onset + n.dur) for n in self.notes if not n.grace)
        out, cur = [], 0.0
        for a, b in iv:
            if a - cur >= 0.99 * self.beat_len(self.bar_at(cur)) and cur > 0:
                if not any(abs(t + d - cur) < 1e-6 for t, d in self.sc.fermatas):
                    out.append((cur, a))
            cur = max(cur, b)
        return out

    def _una_corda_cc(self):
        cc, on = [], False
        for q in self.beats[:-1]:
            u = self._una_corda(q)
            if u != on:
                cc.append((self.sec(q) - 0.05, 67, 127 if u else 0))
                on = u
        if on:
            cc.append((self.sec(self.sc.end) + 1.0, 67, 0))
        return cc
