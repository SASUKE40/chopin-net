"""Minimal ABC 2.1 parser for piano scores.

Covers what generated pieces use: multiple voices (V: lines, [V:] inline,
%%score), voice overlays (&), chords, ties, slurs, tuplets, broken rhythm,
grace notes, decorations (!p!, !<(!, !fermata!, !trill!, ., ~, T, H, ...),
annotations ("^rit."), inline K:/M:/L:/Q: changes, repeats with 1st/2nd
endings (unfolded). Times in the returned Score are in quarter notes.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from fractions import Fraction as F

LETTER_PC = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}
LETTERS = "CDEFGAB"
SHARP_ORDER = "FCGDAEB"
TONIC_SHARPS = {"C": 0, "G": 1, "D": 2, "A": 3, "E": 4, "B": 5, "F#": 6, "C#": 7,
                "F": -1, "Bb": -2, "Eb": -3, "Ab": -4, "Db": -5, "Gb": -6, "Cb": -7,
                "G#": 8, "D#": 9, "A#": 10, "E#": 11, "B#": 12, "Fb": -8}
MODE_OFFSET = {"maj": 0, "ion": 0, "min": -3, "aeo": -3, "m": -3, "mix": -1,
               "dor": -2, "phr": -4, "lyd": 1, "loc": -5}
SHORTHAND_DECOS = {".": "staccato", "~": "turn", "H": "fermata", "L": "accent",
                   "M": "lowermordent", "O": "coda", "P": "uppermordent", "S": "segno",
                   "T": "trill", "u": "upbow", "v": "downbow"}
DECO_ALIASES = {">": "accent", "emphasis": "accent", "^": "marcato", "mordent": "lowermordent",
                "pralltriller": "uppermordent", "roll": "turn", "wedge": "staccatissimo",
                "<(": "crescendo(", "<)": "crescendo)", ">(": "diminuendo(", ">)": "diminuendo)",
                "cresc(": "crescendo(", "cresc)": "crescendo)", "dim(": "diminuendo(", "dim)": "diminuendo)",
                "decresc(": "diminuendo(", "decresc)": "diminuendo)",
                "invertedfermata": "fermata", "fermatainverted": "fermata", "turnx": "turn",
                "invertedturn": "invertedturn", "trill(": "trill(", "trill)": "trill)"}
DYNAMICS = ["pppp", "ppp", "pp", "p", "mp", "mf", "f", "ff", "fff", "ffff", "sfz", "sf", "sffz", "fp", "rfz", "fz"]


@dataclass
class Note:
    voice: str
    onset: float
    dur: float
    pitch: int
    decos: set = field(default_factory=set)
    chord: int = -1          # id shared by notes struck together in one voice
    grace: bool = False
    acciaccatura: bool = False
    grace_of: int = -1       # chord id of the main note a grace precedes
    slur: bool = False
    tuplet: bool = False
    bar: int = 0
    upper: int = 0           # diatonic neighbours (for trills, mordents, turns)
    lower: int = 0
    idx: int = -1


@dataclass
class Score:
    title: str = ""
    genre: str = ""
    header: dict = field(default_factory=dict)
    voices: list = field(default_factory=list)        # voice ids in score order
    staves: list = field(default_factory=list)        # voice ids per staff, from %%score
    voice_props: dict = field(default_factory=dict)
    notes: list = field(default_factory=list)
    bars: list = field(default_factory=list)          # (start, length, meter_num, meter_den)
    dynamics: list = field(default_factory=list)      # (t, mark, voice)
    hairpins: list = field(default_factory=list)      # (t0, t1, "cresc"|"dim", voice)
    texts: list = field(default_factory=list)         # (t, text, voice)
    fermatas: list = field(default_factory=list)      # (t, dur)
    tempos: list = field(default_factory=list)        # (t, qpm)
    keys: list = field(default_factory=list)          # (t, tonic_pc, minor)
    sections: list = field(default_factory=list)      # times of ||, |], key or meter changes
    pedal_marks: list = field(default_factory=list)   # (t, "down"|"up")
    rests: list = field(default_factory=list)         # (voice, t0, t1)
    end: float = 0.0


def strip_comment(line: str) -> str:
    out, i = [], 0
    while i < len(line):
        c = line[i]
        if c == "\\" and i + 1 < len(line) and line[i + 1] == "%":
            out.append("%")
            i += 2
            continue
        if c == "%":
            break
        out.append(c)
        i += 1
    return "".join(out)


class Key:
    def __init__(self, spec: str = "C"):
        self.alter = {L: 0 for L in LETTERS}
        self.tonic_pc, self.minor = 0, False
        s = spec.strip()
        s = re.sub(r"\b(clef|middle|transpose|octave|stafflines)=\S+", "", s).strip()
        if not s or s.lower().startswith("none") or s.startswith("H"):
            return
        m = re.match(r"([A-Ga-g])([#b]?)\s*([A-Za-z]*)\s*(.*)", s)
        if not m:
            return
        tonic = m.group(1).upper() + m.group(2)
        mode = m.group(3).lower()[:3]
        rest = m.group(4)
        if mode in ("", "maj"):
            off = 0
        elif mode == "m" or mode == "min":
            off = -3
        elif mode in MODE_OFFSET:
            off = MODE_OFFSET[mode]
        elif mode.startswith("m"):
            off = -3
        else:
            off, rest = 0, mode + " " + rest
        n = TONIC_SHARPS.get(tonic, 0) + off
        if n > 0:
            for L in SHARP_ORDER[:min(n, 7)]:
                self.alter[L] = 1
        elif n < 0:
            for L in SHARP_ORDER[::-1][:min(-n, 7)]:
                self.alter[L] = -1
        for acc, L in re.findall(r"(\^\^|\^|__|_|=)([A-Ga-g])", rest):
            self.alter[L.upper()] = {"^": 1, "^^": 2, "_": -1, "__": -2, "=": 0}[acc]
        self.tonic_pc = (LETTER_PC[tonic[0]] + (1 if "#" in tonic else -1 if "b" in tonic else 0)) % 12
        self.minor = off == -3


def has_tonic(spec: str) -> bool:
    """False for clef-only K: values such as "bass" or "clef=treble"."""
    first = spec.strip().split()[0] if spec.strip() else ""
    if not first or "=" in first:
        return False
    return first.lower() not in ("treble", "bass", "alto", "tenor", "perc", "bass3", "alto1", "alto2",
                                 "treble-8", "treble+8", "bass-8", "none")


def parse_len(s: str) -> F:
    if not s:
        return F(1)
    m = re.fullmatch(r"(\d*)(/*)(\d*)", s)
    num = int(m.group(1)) if m.group(1) else 1
    slashes = len(m.group(2))
    if m.group(3):
        return F(num, int(m.group(3)) * (2 ** (slashes - 1) if slashes > 1 else 1))
    return F(num, 2 ** slashes)


def parse_meter(s: str) -> tuple[int, int]:
    s = s.strip()
    if s in ("C", ""):
        return 4, 4
    if s == "C|":
        return 2, 2
    if s.lower() == "none":
        return 4, 4
    m = re.match(r"\(?([\d+]+)\)?/(\d+)", s)
    if not m:
        return 4, 4
    return sum(int(x) for x in m.group(1).split("+")), int(m.group(2))


def parse_tempo(s: str, unit: F) -> float | None:
    """Q: field -> quarter notes per minute."""
    s = re.sub(r'"[^"]*"', "", s).strip()
    m = re.search(r"((?:\d+/\d+\s*)+)=\s*(\d+(?:\.\d+)?)", s)
    if m:
        beat = sum(F(x) for x in m.group(1).split())
        return float(m.group(2)) * float(beat) * 4
    m = re.fullmatch(r"(\d+(?:\.\d+)?)", s)
    if m:
        return float(m.group(1)) * float(unit) * 4
    return None


TOKEN_RE = re.compile(r"""
  (?P<field>\[[A-Za-z]:[^\]]*\])
 |(?P<deco>![^!\n]*!|\+[^+\n]*\+)
 |(?P<text>"[^"]*")
 |(?P<bar>:*\[\|\]*|:*\|\]|:*\|\|:*|:*\|:*|::)(?P<ending>\[?\d+(?:[,-]\d+)*)?
 |(?P<ending2>\[\d+(?:[,-]\d+)*)
 |(?P<grace>\{/?[^}]*\})
 |(?P<chord>\[(?:[=^_]*[A-Ga-gz][,']*[\d/]*-?\s*)+\](?:\d*/*\d*)-?)
 |(?P<note>(?:\^\^|__|\^|_|=)?[A-Ga-g][,']*\d*/*\d*-?)
 |(?P<rest>[zx]\d*/*\d*)
 |(?P<mrest>[ZX]\d*)
 |(?P<tuplet>\(\d+(?::\d*)?(?::\d*)?)
 |(?P<slur>\.?\(|\))
 |(?P<broken>>{1,3}|<{1,3})
 |(?P<short>[.~HLMOPSTuv])
 |(?P<overlay>&)
 |(?P<other>.)
""", re.X)

NOTE_RE = re.compile(r"(\^\^|__|\^|_|=)?([A-Ga-g])([,']*)(\d*/*\d*)(-?)")


def tokenize(text: str) -> list[tuple[str, str]]:
    toks = []
    for m in TOKEN_RE.finditer(text):
        kind = m.lastgroup
        val = m.group(kind)
        if kind == "ending":
            kind, val = "bar", m.group("bar")
            toks.append(("bar", val))
            toks.append(("ending", m.group("ending").lstrip("[")))
            continue
        if kind == "ending2":
            toks.append(("ending", val.lstrip("[")))
            continue
        if kind == "other":
            if val.isspace() or val in "`y":
                continue
            continue
        toks.append((kind, val))
    return toks


@dataclass
class Bar:
    layers: list = field(default_factory=lambda: [[]])
    start_repeat: bool = False
    end_repeat: bool = False
    ending: set | None = None
    end_type: str = "|"


def split_bars(toks) -> list[Bar]:
    bars, cur = [], Bar()
    for kind, val in toks:
        if kind == "bar":
            has_content = any(t for t in cur.layers)
            if val.startswith(":") or val == "::":
                cur.end_repeat = True
            cur.end_type = val
            if has_content or cur.end_repeat:
                bars.append(cur)
                cur = Bar()
            if val.endswith(":") or val == "::":
                cur.start_repeat = True
            continue
        if kind == "ending":
            nums = set()
            for part in val.split(","):
                if "-" in part:
                    a, b = part.split("-")
                    nums.update(range(int(a), int(b) + 1))
                elif part:
                    nums.add(int(part))
            cur.ending = nums
            continue
        if kind == "overlay":
            cur.layers.append([])
            continue
        cur.layers[-1].append((kind, val))
    if any(t for t in cur.layers):
        bars.append(cur)
    return bars


def unfold(bars: list[Bar]) -> list[tuple[Bar, int]]:
    """Expand repeats and endings. Returns (bar, original_index) in play order."""
    out, i, start, passno, in_ending, guard = [], 0, 0, 1, None, 0
    repeated = set()
    while i < len(bars) and guard < 20000:
        guard += 1
        b = bars[i]
        if b.start_repeat and i != start:
            start, passno, in_ending = i, 1, None
        if b.ending is not None:
            in_ending = b.ending
        skip = in_ending is not None and passno not in in_ending
        if not skip:
            out.append((b, i))
        if b.end_repeat and not skip and i not in repeated:
            repeated.add(i)
            passno += 1
            in_ending = None
            i = start
            continue
        if b.end_type in ("||", "|]", "[|") or b.end_repeat:
            in_ending = None
        i += 1
    return out


def parse(text: str) -> Score:
    tunes = [m.start() for m in re.finditer(r"^X:", text, re.M)]
    if len(tunes) > 1:
        text = text[tunes[0]:tunes[1]]
    sc = Score()
    lines = text.splitlines()
    header, body_start = {}, len(lines)
    voice_decl: dict[str, str] = {}
    voice_unit: dict[str, F] = {}
    hdr_voice = None
    score_order: list[str] = []
    for i, raw in enumerate(lines):
        line = raw.strip()
        if line.startswith("%%score") or line.startswith("%%staves"):
            spec = line.split(None, 1)[1] if " " in line else ""
            score_order = re.findall(r"[A-Za-z0-9_]+", spec)
            # "(1 2)" puts two voices on one staff; other ids are one staff each.
            sc.staves = [re.findall(r"[A-Za-z0-9_]+", g) for g in re.findall(r"\([^)]*\)|[A-Za-z0-9_]+", spec)]
            continue
        line = strip_comment(line).strip()
        m = re.match(r"([A-Za-z]):\s*(.*)", line)
        if not m:
            continue
        k, v = m.group(1), m.group(2).strip()
        if k == "V":
            vid = v.split()[0] if v else "1"
            voice_decl[vid] = v
            hdr_voice = vid
            continue
        if k == "L" and hdr_voice is not None:
            voice_unit[hdr_voice] = F(v.split()[0])
            continue
        header.setdefault(k, v)
        if k == "K":
            body_start = i + 1
            break
    sc.header = header
    sc.title = header.get("T", "")
    sc.genre = header.get("R", "")
    meter = parse_meter(header.get("M", "4/4"))
    if "L" in header:
        unit = F(header["L"].strip())
    else:
        unit = F(1, 16) if meter[0] / meter[1] < 0.75 else F(1, 8)
    key0 = header.get("K", "C")

    # Distribute body text to voices.
    buffers: dict[str, list[str]] = {}
    order: list[str] = []
    cur = None

    def switch(v: str):
        nonlocal cur
        vid = v.split()[0] if v.split() else "1"
        if vid not in buffers:
            buffers[vid] = []
            order.append(vid)
        if len(v.split()) > 1:
            voice_decl.setdefault(vid, v)
        cur = vid

    for raw in lines[body_start:]:
        if raw.strip().startswith("%%"):
            continue
        line = strip_comment(raw).rstrip()
        if not line.strip():
            continue
        m = re.match(r"([A-Za-z]):\s*(.*)$", line.strip())
        if m and not line.strip().startswith("|"):
            k, v = m.group(1), m.group(2)
            if k == "V":
                switch(v)
            elif k in "KMLQ":
                if cur is None:
                    switch("1")
                buffers[cur].append(f"[{k}:{v}]")
            continue
        parts = re.split(r"(\[V:[^\]]*\])", line)
        for p in parts:
            vm = re.fullmatch(r"\[V:\s*([^\]]*)\]", p)
            if vm:
                switch(vm.group(1))
            elif p.strip():
                if cur is None:
                    switch("1")
                buffers[cur].append(p)
    voices = [v for v in score_order if v in buffers] + [v for v in order if v not in score_order]
    sc.voices = voices
    sc.voice_props = {v: voice_decl.get(v, "") for v in voices}

    chord_id = [0]
    global_bars: list = []
    for vi, vid in enumerate(voices):
        toks = tokenize(" ".join(buffers[vid]))
        bars = unfold(split_bars(toks))
        parse_voice(sc, vid, vi, bars, voice_unit.get(vid, unit), meter, key0, header, chord_id, global_bars)
    sc.bars = global_bars
    sc.notes.sort(key=lambda n: (n.onset, n.voice, n.pitch))
    for i, n in enumerate(sc.notes):
        n.idx = i
    sc.end = max([n.onset + n.dur for n in sc.notes] + [b[0] + b[1] for b in sc.bars] + [0])
    sc.dynamics.sort()
    sc.texts.sort()
    sc.tempos.sort()
    sc.fermatas.sort()
    sc.sections = sorted(set(round(t, 4) for t in sc.sections))
    return sc


def parse_voice(sc: Score, vid, vi, bars, unit0, meter0, key0, header, chord_id, global_bars):
    unit, meter, key = unit0, meter0, Key(key0)
    if vi == 0:
        sc.keys.append((0.0, key.tonic_pc, key.minor))
        q = parse_tempo(header.get("Q", ""), unit) if "Q" in header else None
        if q:
            sc.tempos.append((0.0, q))
    t = F(0)
    pending_ties: dict = {}
    hair_open: dict = {}
    trill_span = False
    notes_out = sc.notes
    carry = ([], [], [], 0)

    for bar_no, (bar, _orig) in enumerate(bars):
        bar_start = t
        bar_end = t
        for li, layer in enumerate(bar.layers):
            lt = bar_start
            acc: dict = {}
            decos: list = carry[0] if li == 0 else []
            texts: list = carry[1] if li == 0 else []
            slur = carry[3] if li == 0 else 0
            tup_left, tup_factor = 0, F(1)
            last_group = None   # (notes, start, dur)
            broken_next = None
            graces: list = carry[2] if li == 0 else []
            lvid = vid if li == 0 else f"{vid}&{li}"

            def pitch_of(letter, octs, accs, lt_acc):
                L = letter.upper()
                octave = 4 if letter.isupper() else 5
                octave += octs.count("'") - octs.count(",")
                if accs:
                    a = {"^": 1, "^^": 2, "_": -1, "__": -2, "=": 0}[accs]
                    lt_acc[(L, octave)] = a
                else:
                    a = lt_acc.get((L, octave), key.alter[L])
                return 12 * (octave + 1) + LETTER_PC[L] + a, L, octave

            def neighbour(L, octave, step, lt_acc):
                i = LETTERS.index(L) + step
                o = octave + (i // 7)
                L2 = LETTERS[i % 7]
                a = lt_acc.get((L2, o), key.alter[L2])
                return 12 * (o + 1) + LETTER_PC[L2] + a

            def length_factor():
                nonlocal tup_left
                f = F(1)
                if tup_left > 0:
                    f = tup_factor
                    tup_left -= 1
                return f

            def place(note_specs, mult, tie_flags, is_rest=False):
                nonlocal lt, decos, texts, last_group, broken_next, graces, trill_span
                f = length_factor()
                is_tup = f != 1
                dur = mult * unit * f
                if broken_next is not None:
                    dur *= broken_next
                    broken_next = None
                start = lt
                dset = set(decos)
                decos = []
                qstart = float(start * 4)
                for d in list(dset):
                    if d in DYNAMICS:
                        sc.dynamics.append((qstart, d, vid))
                    elif d in ("crescendo(", "diminuendo("):
                        hair_open[d[:-1]] = qstart
                    elif d in ("crescendo)", "diminuendo)"):
                        k = d[:-1]
                        if k in hair_open:
                            sc.hairpins.append((hair_open.pop(k), qstart, "cresc" if k == "crescendo" else "dim", vid))
                    elif d == "fermata":
                        sc.fermatas.append((qstart, float(dur * 4)))
                    elif d in ("ped", "ped-up"):
                        sc.pedal_marks.append((qstart, "down" if d == "ped" else "up"))
                    elif d == "trill(":
                        trill_span = True
                    elif d == "trill)":
                        trill_span = False
                        dset.add("trill")
                if trill_span:
                    dset.add("trill")
                for tx in texts:
                    sc.texts.append((qstart, tx, vid))
                texts = []
                group = []
                if is_rest:
                    sc.rests.append((lvid, qstart, float((start + dur) * 4)))
                    for p in list(pending_ties):
                        pending_ties.pop(p)
                else:
                    chord_id[0] += 1
                    cid = chord_id[0]
                    if graces:
                        gl = graces
                        graces = []
                        for gp, acci, gup, glo in gl:
                            notes_out.append(Note(lvid, qstart, 0.0, gp, set(), -1, True, acci, cid,
                                                  slur > 0, False, bar_no, gup, glo))
                    seen = set()
                    for (p, L, o, sub_mult, up, lo), tie in zip(note_specs, tie_flags):
                        if p in seen:
                            continue
                        seen.add(p)
                        nd = float(dur * 4 * (sub_mult if len(note_specs) == 1 else 1))
                        key_lo = (L, o)
                        prev = pending_ties.pop(key_lo, None)
                        if prev is not None and abs(prev.onset + prev.dur - qstart) < 1e-6:
                            prev.dur += nd
                            prev.decos |= {d for d in dset if d == "fermata"}
                            if tie:
                                pending_ties[key_lo] = prev
                            group.append(prev)
                            continue
                        n = Note(lvid, qstart, nd, p, set(dset), cid, False, False, -1, slur > 0, is_tup,
                                 bar_no, up, lo)
                        notes_out.append(n)
                        group.append(n)
                        if tie:
                            pending_ties[key_lo] = n
                lt = start + dur
                last_group = (group, start, dur)

            for kind, val in layer:
                if kind == "field":
                    k, v = val[1], val[3:-1].strip()
                    if k == "K":
                        if not has_tonic(v):
                            continue
                        key = Key(v)
                        if vi == 0:
                            sc.keys.append((float(lt * 4), key.tonic_pc, key.minor))
                            sc.sections.append(float(lt * 4))
                    elif k == "M":
                        meter = parse_meter(v)
                        if vi == 0:
                            sc.sections.append(float(lt * 4))
                    elif k == "L":
                        unit = F(v)
                    elif k == "Q":
                        q = parse_tempo(v, unit)
                        if q and vi == 0:
                            sc.tempos.append((float(lt * 4), q))
                    continue
                if kind == "deco":
                    name = val[1:-1].strip()
                    decos.append(DECO_ALIASES.get(name, name))
                    continue
                if kind == "short":
                    decos.append(SHORTHAND_DECOS[val])
                    continue
                if kind == "text":
                    s = val[1:-1]
                    if s[:1] in "^_<>@":
                        texts.append(s[1:])
                    elif not re.fullmatch(r"[A-G][#b]?(m|maj|min|dim|aug|sus|\+|°|ø)?\d*(/[A-G][#b]?)?", s.strip()):
                        texts.append(s)
                    continue
                if kind == "tuplet":
                    nums = [x for x in val[1:].split(":")]
                    p = int(nums[0])
                    q = int(nums[1]) if len(nums) > 1 and nums[1] else None
                    r = int(nums[2]) if len(nums) > 2 and nums[2] else p
                    if q is None:
                        compound = meter[0] % 3 == 0 and meter[0] > 3
                        q = {2: 3, 3: 2, 4: 3, 6: 2, 8: 3}.get(p, 3 if compound else 2)
                        if p > 9:
                            # ABC 2.1 gives no default above 9. Use the
                            # largest 2^k (3 * 2^k in compound meter) below p.
                            q = 3 if compound else 2
                            while q * 2 < p:
                                q *= 2
                    tup_left, tup_factor = r, F(q, p)
                    continue
                if kind == "slur":
                    slur = slur + 1 if val.endswith("(") else max(0, slur - 1)
                    if val == ")" and last_group:
                        for n in last_group[0]:
                            n.slur = True
                            n.decos.add("slur_end")
                    continue
                if kind == "broken":
                    if last_group:
                        n_ = len(val)
                        big = 2 - F(1, 2 ** n_)
                        small = F(1, 2 ** n_)
                        a, b = (big, small) if val[0] == ">" else (small, big)
                        group, start, dur = last_group
                        nd = dur * a
                        for n in group:
                            if abs(n.onset - float(start * 4)) < 1e-9:
                                n.dur = n.dur - float(dur * 4) + float(nd * 4)
                        for fm_i, (ft, fd) in enumerate(sc.fermatas):
                            if abs(ft - float(start * 4)) < 1e-9:
                                sc.fermatas[fm_i] = (ft, float(nd * 4))
                        lt = start + nd
                        broken_next = b
                    continue
                if kind == "grace":
                    acci = val.startswith("{/")
                    g_acc = dict(acc)
                    for gm in NOTE_RE.finditer(val):
                        p, L, o = pitch_of(gm.group(2), gm.group(3), gm.group(1), g_acc)
                        graces.append((p, acci, neighbour(L, o, 1, g_acc), neighbour(L, o, -1, g_acc)))
                    continue
                if kind == "note":
                    m = NOTE_RE.fullmatch(val)
                    p, L, o = pitch_of(m.group(2), m.group(3), m.group(1), acc)
                    place([(p, L, o, 1, neighbour(L, o, 1, acc), neighbour(L, o, -1, acc))],
                          parse_len(m.group(4)), [bool(m.group(5))])
                    continue
                if kind == "chord":
                    inner, _, outer = val[1:].rpartition("]")
                    tie_all = outer.endswith("-")
                    outer_len = parse_len(outer.rstrip("-"))
                    specs, ties = [], []
                    first_len = None
                    for nm in NOTE_RE.finditer(inner):
                        p, L, o = pitch_of(nm.group(2), nm.group(3), nm.group(1), acc)
                        ln = parse_len(nm.group(4))
                        if first_len is None:
                            first_len = ln
                        specs.append((p, L, o, 1, neighbour(L, o, 1, acc), neighbour(L, o, -1, acc)))
                        ties.append(bool(nm.group(5)) or tie_all)
                    if not specs:
                        place([], (first_len or 1) * outer_len, [], is_rest=True)
                        continue
                    place(specs, (first_len or 1) * outer_len, ties)
                    continue
                if kind == "rest":
                    place([], parse_len(val[1:]), [], is_rest=True)
                    continue
                if kind == "mrest":
                    nb = int(val[1:]) if len(val) > 1 else 1
                    bar_len = F(meter[0], meter[1])
                    sc.rests.append((lvid, float(lt * 4), float((lt + bar_len * nb) * 4)))
                    lt += bar_len * nb
                    continue
            if li == 0:
                bar_end = max(bar_end, lt)
                carry = (decos, texts, graces, slur)
        if bar_end == bar_start:
            continue
        if vi == 0:
            global_bars.append((float(bar_start * 4), float((bar_end - bar_start) * 4), meter[0], meter[1]))
            if bar.end_type in ("||", "|]", "[|") or bar.end_repeat:
                sc.sections.append(float(bar_end * 4))
        t = bar_end
    for k, t0 in hair_open.items():
        sc.hairpins.append((t0, t0 + 4.0 * meter[0] / meter[1], "cresc" if k == "crescendo" else "dim", vid))
