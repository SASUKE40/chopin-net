#!/usr/bin/env python3
"""Collect every encoding of the four Ballades and align their bar numbers.

The script parses each encoding (NIFC kern, ASAP and mac-marg MusicXML,
Mutopia MIDI, PDMX MusicXML, and the extra Op. 23 files in
data/raw/ballades_extra/). It aligns each encoding bar by bar with the ASAP
reference (modern bar numbers). The alignment uses dynamic
programming on pitch-class content. The reference for each Ballade is
the NIFC kern file whose bar count agrees with modern editions (Henle,
PWM): Op. 23 264 bars, Op. 38 pickup + 203, Op. 47 241, Op. 52 239.

Output: results/analysis/ballade_encodings.json and
results/analysis/ballade_bar_map.json (encoding bar number -> modern bar number).
"""

from __future__ import annotations

import csv
import json
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from analyze_corpus import load_score  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results" / "analysis"
EXTRA = ROOT / "data" / "raw" / "ballades_extra"
WORKS = ["op23", "op38", "op47", "op52"]
REFERENCE = {"op23": "023-1-BH.krn", "op38": "038-1-BH.krn", "op47": "047-1a-Sm.krn", "op52": "052-1-BH.krn"}
EXTRA_FILES = {
    "op23": [("musetrainer", EXTRA / "musetrainer-op23.mxl", "public domain"),
             ("noctave", EXTRA / "noctave-op23.mxl", "CC BY 4.0"),
             ("gttm", EXTRA / "gttm-op23.xml", "GTTM database (research use)")],
}


def bar_features(path: Path) -> dict:
    score, parser = load_score(path)
    parts = list(score.parts) if hasattr(score, "parts") and len(score.parts) else [score]
    ref = parts[0].getElementsByClass("Measure")
    n = len(ref)
    feats = np.zeros((n, 24))
    counts = np.zeros(n, dtype=int)
    numbers = [m.number for m in ref]
    meters = []
    for p in parts:
        for i, m in enumerate(p.getElementsByClass("Measure")):
            if i >= n:
                break
            for el in m.recurse().notes:
                d = float(el.duration.quarterLength) or 0.25
                for pit in el.pitches:
                    feats[i, pit.pitchClass + (12 if pit.midi >= 60 else 0)] += d
                    counts[i] += 1
    for m in ref:
        ts = m.timeSignature
        if ts is not None:
            meters.append((m.number, ts.ratioString))
    return {"feats": feats, "counts": counts, "numbers": numbers, "meters": meters, "parser": parser}


def align(a: np.ndarray, b: np.ndarray, gap: float = -0.25) -> list[tuple[int, int]]:
    """Global alignment of bar feature rows; returns matched (i, j) pairs."""
    an = a / (np.linalg.norm(a, axis=1, keepdims=True) + 1e-9)
    bn = b / (np.linalg.norm(b, axis=1, keepdims=True) + 1e-9)
    sim = an @ bn.T - 0.5
    n, m = sim.shape
    dp = np.zeros((n + 1, m + 1))
    dp[1:, 0] = gap * np.arange(1, n + 1)
    dp[0, 1:] = gap * np.arange(1, m + 1)
    bt = np.zeros((n + 1, m + 1), dtype=np.int8)
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            opts = (dp[i - 1, j - 1] + sim[i - 1, j - 1], dp[i - 1, j] + gap, dp[i, j - 1] + gap)
            k = int(np.argmax(opts))
            dp[i, j] = opts[k]
            bt[i, j] = k
    pairs = []
    i, j = n, m
    while i > 0 and j > 0:
        k = bt[i, j]
        if k == 0:
            if sim[i - 1, j - 1] > 0:
                pairs.append((i - 1, j - 1))
            i, j = i - 1, j - 1
        elif k == 1:
            i -= 1
        else:
            j -= 1
    return pairs[::-1]


def encodings() -> list[dict]:
    rows = [r for r in csv.DictReader(open(ROOT / "results" / "catalog" / "encodings.csv"))
            if r["work_id"] in WORKS and r["format"] in ("krn", "musicxml", "mxl", "mid")]
    out = [{"work": r["work_id"], "source": r["source"], "path": r["path"], "license": r["license"],
            "title": r["title"]} for r in rows]
    for w, items in EXTRA_FILES.items():
        for src, p, lic in items:
            if p.exists():
                out.append({"work": w, "source": src, "path": str(p.relative_to(ROOT)), "license": lic, "title": p.name})
    return out


def features_job(enc: dict) -> tuple[dict, dict | None, str]:
    try:
        return enc, bar_features(ROOT / enc["path"]), ""
    except Exception as e:  # a broken file must not stop the survey
        return enc, None, f"{type(e).__name__}: {e}"[:200]


def main() -> None:
    encs = encodings()
    with ProcessPoolExecutor(4) as ex:
        results = list(ex.map(features_job, encs))
    feats = {}
    report = []
    for enc, f, err in results:
        feats[enc["path"]] = f
    bar_map = {}
    for w in WORKS:
        ref_enc = next(e for e in encs if e["work"] == w and e["path"].endswith(REFERENCE[w]))
        ref = feats[ref_enc["path"]]
        for enc, f, err in results:
            if enc["work"] != w:
                continue
            row = dict(enc)
            if f is None:
                row.update(status="unreadable", error=err)
                report.append(row)
                continue
            pairs = align(ref["feats"], f["feats"]) if enc["path"] != ref_enc["path"] else [(i, i) for i in range(len(ref["numbers"]))]
            offsets = Counter(ref["numbers"][i] - f["numbers"][j] for i, j in pairs
                              if isinstance(ref["numbers"][i], int) and isinstance(f["numbers"][j], int))
            coverage = len({i for i, _ in pairs}) / len(ref["numbers"])
            transitions, prev = [], None
            for i, j in pairs:
                off = ref["numbers"][i] - f["numbers"][j]
                if off != prev:
                    transitions.append({"modern_bar": ref["numbers"][i], "encoding_bar": f["numbers"][j], "offset": off})
                    prev = off
            matched = {i for i, _ in pairs}
            unmatched = [ref["numbers"][i] for i in range(len(ref["numbers"])) if i not in matched]
            status = "complete" if coverage >= 0.9 else "partial" if coverage >= 0.3 else "fragment or arrangement"
            row.update(parser=f["parser"], bars=len(f["numbers"]), first_bar=f["numbers"][0], last_bar=f["numbers"][-1],
                       notes=int(f["counts"].sum()), meters=f["meters"][:6], coverage=round(coverage, 3),
                       status=status, offsets=dict(offsets.most_common(4)),
                       offset_transitions=transitions[:12], modern_bars_unmatched=unmatched[:20],
                       reference=enc["path"] == ref_enc["path"])
            if status == "complete" and enc["source"] in ("nifc", "asap", "macmarg", "mutopia", "noctave"):
                bar_map.setdefault(w, {})[enc["source"] + ":" + Path(enc["path"]).name] = {
                    str(f["numbers"][j]): ref["numbers"][i] for i, j in pairs}
            report.append(row)
    for w in WORKS:
        ref = next(r for r in report if r["work"] == w and r.get("reference"))
        print(f"== {w}: reference {REFERENCE[w]} {ref['bars']} bars ({ref['first_bar']}-{ref['last_bar']})")
        for r in report:
            if r["work"] == w:
                print(f"  {r['source']:12s} {r.get('status'):24s} bars={r.get('bars')} range={r.get('first_bar')}-{r.get('last_bar')} "
                      f"notes={r.get('notes')} cover={r.get('coverage')} shifts={[(t['modern_bar'], t['offset']) for t in r.get('offset_transitions', [])][:4]} {Path(r['path']).name[:40]}")
    (OUT / "ballade_encodings.json").write_text(json.dumps(report, indent=1, ensure_ascii=False, default=str))
    (OUT / "ballade_bar_map.json").write_text(json.dumps(bar_map, indent=1))


if __name__ == "__main__":
    main()
