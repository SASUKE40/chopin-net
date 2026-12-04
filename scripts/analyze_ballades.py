#!/usr/bin/env python3
"""Deep structural analysis of the four Ballades (Op. 23, 38, 47, 52).

For each Ballade (NIFC first-edition **kern, CC BY 4.0) this extracts, with bar
numbers as encoded in the first edition:
  * key-signature, meter and tempo/character-text changes (section map evidence)
  * windowed local keys (Temperley-Kostka-Payne) per bar
  * texture curves per 4-bar window: notes/bar, RH top pitch, LH lowest pitch,
    loudest written dynamic -> climax candidates
  * theme recurrences: each theme incipit (bars given below) is searched for in
    the beat-sampled top line, transposition-invariant and exact-pitch, and
    reported with the bar, local key and texture at each return
  * beat-1 onset patterns and LH figuration per section

Writes results/analysis/ballades.json.
"""

from __future__ import annotations

import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import analyze_corpus as A  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
DYN_LEVEL = {"ppp": 0, "pp": 1, "p": 2, "mp": 3, "mf": 4, "f": 5, "ff": 6, "fff": 7}

BALLADES = {
    "op23": {"title": "Ballade No. 1 in G minor, Op. 23", "themes": {"T1 (G minor waltz-song)": (8, 11), "T2 (Eb major cantabile)": (68, 71)}},
    "op38": {"title": "Ballade No. 2 in F major, Op. 38", "themes": {"T1 (F major siciliano)": (2, 5), "T2 (A minor Presto con fuoco)": (47, 50)}},
    "op47": {"title": "Ballade No. 3 in A-flat major, Op. 47", "themes": {"T1 (Ab major dialogue)": (1, 4), "T2 (F major dance)": (54, 57)}},
    "op52": {"title": "Ballade No. 4 in F minor, Op. 52", "themes": {"Intro (C major bell motif)": (1, 4), "T1 (F minor waltz-lament)": (8, 11), "T2 (Bb major chorale)": (84, 87)}},
}


def kern_events(path: Path) -> dict:
    """Bar-located key signatures, meters, tempo/expression texts and dynamics from raw **kern."""
    bar = 0
    out = {"keysig": [], "meter": [], "text": [], "dyn": defaultdict(list)}
    spines = []
    for line in path.read_text(errors="replace").splitlines():
        if line.startswith("**"):
            spines = line.split("\t")
            continue
        if line.startswith("="):
            m = re.match(r"=(\d+)", line)
            if m:
                bar = int(m.group(1))
            continue
        if line.startswith("!!!OMD:"):
            out["text"].append((bar, line.split(":", 1)[1].strip()))
            continue
        cols = line.split("\t")
        for i, tok in enumerate(cols):
            if tok.startswith("*k[") and (not out["keysig"] or out["keysig"][-1][1] != tok):
                out["keysig"].append((bar, tok))
            elif re.match(r"^\*M\d+/\d+$", tok) and (not out["meter"] or out["meter"][-1][1] != tok[2:]):
                out["meter"].append((bar, tok[2:]))
            elif tok.startswith("*MM") and False:
                pass
            if tok.startswith("!LO:TX") and "t=" in tok:
                t = re.search(r"t=([^:]+)", tok).group(1).strip()
                if not re.search(r"rozpoczyna|problem|^\d+$", t):
                    out["text"].append((bar, t))
            if i < len(spines) and spines[i] == "**dynam" and tok not in (".",) and not tok.startswith(("*", "!", "=")):
                for d in tok.split():
                    d = d.strip("()[]")
                    if d in DYN_LEVEL:
                        out["dyn"][bar].append(d)
    dedup = []
    for b, t in out["text"]:
        if not dedup or dedup[-1] != (b, t):
            dedup.append((b, t))
    out["text"] = dedup
    return out


def beat_top_line(events, measures, bar_index):
    rh = [e for e in events["rh"] if not e["grace"]]
    st = np.array([e["t"] for e in rh])
    en = np.array([e["t"] + e["dur"] for e in rh])
    samp = []
    for b, m in measures.items():
        bd = m["beat"] or 1.0
        t = m["offset"]
        k = 0
        while t + 1e-6 < m["offset"] + m["ql"]:
            idx = np.where((st <= t + 1e-6) & (en > t + 1e-6))[0]
            samp.append((b, k, max(rh[i]["mids"][-1] for i in idx) if len(idx) else None))
            t += bd
            k += 1
    return samp


def find_returns(samp, a, b, min_gap_bars=6):
    seg = [p for (bar, _, p) in samp if a <= bar <= b]
    seg_iv = [y - x for x, y in zip(seg, seg[1:]) if x is not None and y is not None]
    L = len(seg)
    hits = []
    for i in range(len(samp) - L):
        win = [p for (_, _, p) in samp[i:i + L]]
        if any(p is None for p in win[:3]):
            continue
        exact = sum(1 for x, y in zip(seg, win) if x is not None and x == y) / L
        ivs = [y - x for x, y in zip(win, win[1:]) if x is not None and y is not None]
        n = min(len(ivs), len(seg_iv))
        trans = sum(1 for x, y in zip(seg_iv[:n], ivs[:n]) if x == y) / max(1, n)
        contour = sum(1 for x, y in zip(seg_iv[:n], ivs[:n]) if np.sign(x) == np.sign(y)) / max(1, n)
        if exact >= 0.6 or trans >= 0.6 or contour >= 0.85:
            shift = (win[0] - seg[0]) if seg[0] is not None else 0
            hits.append({"bar": samp[i][0], "beat": samp[i][1], "exact": round(exact, 2), "transposed": round(trans, 2),
                         "contour": round(contour, 2), "shift_semitones": shift})
    merged = []
    for h in hits:
        if merged and h["bar"] - merged[-1]["bar"] < min_gap_bars:
            if h["exact"] + h["transposed"] > merged[-1]["exact"] + merged[-1]["transposed"]:
                merged[-1] = h
            continue
        merged.append(h)
    return merged


def analyze(wid: str, spec: dict) -> dict:
    path = ROOT / "scores" / "nifc" / f"{wid}.krn"
    score, parser = A.load_score(path)
    events, measures = A.note_events(score)
    bars = list(measures)
    bar_index = {b: i for i, b in enumerate(bars)}
    n = len(bars)
    pc_bar = np.zeros((n, 12))
    dens = np.zeros(n)
    top = np.full(n, np.nan)
    low = np.full(n, np.nan)
    for h in ("rh", "lh"):
        for e in events[h]:
            if e["grace"] or e["bar"] not in bar_index:
                continue
            i = bar_index[e["bar"]]
            dens[i] += len(e["mids"])
            for p in e["mids"]:
                pc_bar[i, p % 12] += e["dur"]
            top[i] = np.nanmax([top[i], e["mids"][-1]]) if h == "rh" else top[i]
            low[i] = np.nanmin([low[i], e["mids"][0]]) if h == "lh" else low[i]
    keys = []
    for i in range(n):
        t, mode, _ = A.best_key(pc_bar[max(0, i - 3):i + 4].sum(0))
        keys.append(A.key_name(t, mode))
    areas = []
    for i, k in enumerate(keys):
        if areas and areas[-1]["key"] == k:
            areas[-1]["to_bar"] = bars[i]
        else:
            areas.append({"key": k, "from_bar": bars[i], "to_bar": bars[i]})
    areas = [a for a in areas if a["to_bar"] - a["from_bar"] >= 3]
    kev = kern_events(path)
    dyn_bar = {b: max(DYN_LEVEL[d] for d in ds) for b, ds in kev["dyn"].items()}
    # 4-bar windows
    windows = []
    for i in range(0, n, 4):
        sl = slice(i, min(n, i + 4))
        bs = bars[sl]
        windows.append({
            "bars": f"{bs[0]}-{bs[-1]}",
            "notes_per_bar": round(float(dens[sl].mean()), 1),
            "rh_top": int(np.nanmax(top[sl])) if not np.all(np.isnan(top[sl])) else None,
            "lh_low": int(np.nanmin(low[sl])) if not np.all(np.isnan(low[sl])) else None,
            "max_dyn": max((dyn_bar.get(b, -1) for b in bs), default=-1),
            "key": Counter(keys[sl]).most_common(1)[0][0],
        })
    thr = np.percentile([w["notes_per_bar"] for w in windows], 85)
    climaxes = [w for w in windows if w["notes_per_bar"] >= thr and w["max_dyn"] >= 6 or w["max_dyn"] >= 7]
    samp = beat_top_line(events, measures, bar_index)
    themes = {}
    for name, (a, b) in spec["themes"].items():
        rets = find_returns(samp, a, b)
        for r in rets:
            i = bar_index.get(r["bar"], 0)
            r["local_key"] = keys[i]
            r["notes_per_bar"] = round(float(dens[i:i + 4].mean()), 1)
            r["meter"] = measures[r["bar"]]["ts"]
        themes[name] = {"incipit_bars": [a, b], "occurrences": rets}
    # LH figuration and beat-1 rhythm per key area
    lh_by_bar = defaultdict(list)
    for e in events["lh"]:
        lh_by_bar[e["bar"]].append(e)
    for a in areas:
        bs = [b for b in bars if a["from_bar"] <= b <= a["to_bar"]]
        fig = Counter(A.classify_lh_bar(lh_by_bar.get(b, []), measures[b]["beat"]) for b in bs)
        a["lh_figuration"] = fig.most_common(2)
        a["notes_per_bar"] = round(float(np.mean([dens[bar_index[b]] for b in bs])), 1)
    return {
        "work_id": wid, "title": spec["title"], "parser": parser, "n_bars": n, "first_bar": bars[0], "last_bar": bars[-1],
        "meter_changes": kev["meter"], "key_signature_changes": kev["keysig"], "texts": kev["text"],
        "key_areas": areas, "windows": windows, "climax_windows": climaxes, "themes": themes,
        "dynamic_peaks": sorted(((b, max(ds, key=DYN_LEVEL.get)) for b, ds in kev["dyn"].items()
                                 if max(DYN_LEVEL[d] for d in ds) >= 6), key=lambda x: x[0]),
        "range": [int(np.nanmin(low)), int(np.nanmax(top))],
    }


def main() -> None:
    out = {wid: analyze(wid, spec) for wid, spec in BALLADES.items()}
    p = ROOT / "results" / "analysis" / "ballades.json"
    p.write_text(json.dumps(out, indent=1, ensure_ascii=False, default=str))
    for wid, r in out.items():
        print(f"\n=== {r['title']}: bars {r['first_bar']}-{r['last_bar']} ({r['n_bars']}), range {r['range']}")
        print(" meters:", r["meter_changes"])
        print(" keysigs:", r["key_signature_changes"])
        print(" texts:", [t for t in r["texts"] if len(t[1]) < 40][:40])
        print(" areas:", [(a["key"], a["from_bar"], a["to_bar"], a["lh_figuration"][0][0], a["notes_per_bar"]) for a in r["key_areas"]])
        print(" climax:", [(w["bars"], w["notes_per_bar"], w["max_dyn"], w["key"]) for w in r["climax_windows"]])
        print(" dyn peaks:", r["dynamic_peaks"])
        for name, t in r["themes"].items():
            print(" ", name, [(o["bar"], o["local_key"], o["shift_semitones"], o["exact"], o["transposed"], o["notes_per_bar"]) for o in t["occurrences"]])


if __name__ == "__main__":
    main()
