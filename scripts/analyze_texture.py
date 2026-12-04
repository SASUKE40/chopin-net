#!/usr/bin/env python3
"""Measure the left hand, the middle voices and the harmonic surprise in Chopin and in
our generated pieces.

Uses skills/chopin-composer/scripts/texture_metrics.py and harmony_metrics.py on the
primary encoding of each Ballade, Nocturne, Impromptu, Scherzo, Mazurka and Prelude
(Etudes only for the middle-voice study), and on the generated ABC pieces.
Writes results/analysis/texture.json, the RANGES blocks of both modules and the
chord-transition model skills/chopin-composer/scripts/harmony_model.json.
"""

from __future__ import annotations

import csv
import json
import re
import subprocess
import sys
import tempfile
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from music21 import converter

ROOT = Path(__file__).resolve().parents[1]
SKILL_SCRIPTS = ROOT / "skills" / "chopin-composer" / "scripts"
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(SKILL_SCRIPTS))
from analyze_corpus import load_score  # noqa: E402
import melody_metrics as MM  # noqa: E402
import texture_metrics as TM  # noqa: E402
import harmony_metrics as HM  # noqa: E402
from analyze_ballade_freedom import KRN, WORKS as BALLADES  # noqa: E402

GENRES = ("ballade", "nocturne", "impromptu", "scherzo", "mazurka", "prelude", "etude")
CALIBRATE = ("ballade", "nocturne", "impromptu", "scherzo", "mazurka", "prelude")
OUT = ROOT / "results" / "analysis" / "texture.json"
GENERATED = [
    "pieces/ballade-in-c-minor.abc",
    "skills/chopin-composer/examples/chopin-composer-ballade-in-d-minor.abc",
    "skills/chopin-composer/examples/chopin-composer-mazurka-in-a-minor.abc",
]


def middle_usage(score, x, t) -> dict:
    """Where the independent middle lines are: returns, climax, coda, register, hand, length."""
    bars, mel = x["bars"], x["mel"]
    nb = len(bars)
    mid = set(t["_middle"])
    returns = MM.return_bars(x)
    top = max(mel, key=lambda e: e["p"])["bar"] if mel else 0
    spans, cur = [], []
    for b in range(nb):
        if b in mid:
            cur.append(b)
        elif cur:
            spans.append(cur)
            cur = []
    if cur:
        spans.append(cur)
    notes = t["_mid_notes"]
    below = []
    for e, _ in notes:
        m = [q["p"] for q in mel if q["t"] <= e["t"] + MM.EPS < q["end"] + MM.EPS]
        if m:
            below.append(max(m) - e["p"])
    hands = Counter(h for _, h in notes)
    return {
        "middle_bars": len(mid),
        "spans": len(spans),
        "span_bars_median": float(np.median([len(s) for s in spans])) if spans else 0,
        "in_return": round(len(mid & returns) / len(mid), 3) if mid else 0,
        "return_share": round(len(returns) / nb, 3),
        "near_climax": round(sum(1 for b in mid if top - 8 <= b <= top + 2) / len(mid), 3) if mid else 0,
        "in_coda": round(sum(1 for b in mid if b >= 0.85 * nb) / len(mid), 3) if mid else 0,
        "in_opening": round(sum(1 for b in mid if b < 0.1 * nb) / len(mid), 3) if mid else 0,
        "start_on_2bar": round(sum(1 for s in spans if s[0] % 2 == 0) / len(spans), 3) if spans else 0,
        "below_melody_median": float(np.median(below)) if below else 0,
        "lh_share": round(hands["L"] / max(1, sum(hands.values())), 3),
        "deciles": [sum(1 for b in mid if int(10 * b / nb) == d) for d in range(10)],
    }


def places(x) -> dict:
    """Bars that tell where a surprise sits: returns, climax, coda."""
    mel, nb = x["mel"], len(x["bars"])
    return {"returns": sorted(MM.return_bars(x)), "climax": max(mel, key=lambda e: e["p"])["bar"] if mel else 0,
            "bars": nb}


def placement(events: list[int], pl: dict, keys: dict) -> dict:
    """Share of surprising changes at joins (key changes), before the climax, in the coda, at returns."""
    if not events:
        return {}
    nb, top, ret = pl["bars"], pl["climax"], set(pl["returns"])
    keys = {int(k): tuple(v) for k, v in keys.items()}
    joins = [4 * w for w in sorted(keys) if w and keys[w] != keys[w - 1]]
    n = len(events)
    return {
        "at_join": round(sum(1 for b in events if any(abs(b - j) <= 2 for j in joins)) / n, 3),
        "before_climax": round(sum(1 for b in events if top - 8 <= b <= top) / n, 3),
        "in_coda": round(sum(1 for b in events if b >= 0.85 * nb) / n, 3),
        "at_return": round(sum(1 for b in events if b in ret) / n, 3),
        "join_bar_share": round(min(1.0, sum(5 for _ in joins) / nb), 3),
        "climax_bar_share": round(9 / nb, 3),
        "return_bar_share": round(len(ret) / nb, 3),
    }


def ballade_sections(wid: str, own: dict | None) -> dict:
    """Per section of a Ballade: middle lines, LH melody, chromatic bass, surprising changes."""
    spec = BALLADES[wid]
    score, _ = load_score(KRN / spec["file"])
    x = MM.extract(score)
    t = TM.measure(score, x)
    an = HM.analyze(score, x)
    h = HM.profile(an, own)
    nums = x["numbers"]
    num = lambda b: nums[b] if b < len(nums) else nums[-1]
    mid = {num(b) for b in t["_middle"]}
    lhm = {num(e["bar"]) for e, hnd in t["_mid_notes"] if hnd == "L"}
    bass = t["_bass"]
    chrom = {num(q[2]) for p, q in zip(bass, bass[1:]) if abs(q[1] - p[1]) == 1}
    ev = [num(b) for b, _ in h["_events"]]
    rows = []
    for a, b, name, kind in spec["sections"]:
        n = b - a + 1
        rows.append({"bars": f"{a}-{b}", "name": name, "kind": kind, "length": n,
                     "middle": round(sum(1 for m in mid if a <= m <= b) / n, 3),
                     "lh_line": round(sum(1 for m in lhm if a <= m <= b) / n, 3),
                     "chromatic_bass": round(sum(1 for m in chrom if a <= m <= b) / n, 3),
                     "surprise_per10": round(10 * sum(1 for e in ev if a <= e <= b) / n, 2),
                     "middle_bar_list": sorted(m for m in mid if a <= m <= b)})
    starts = [a for a, _, _, _ in spec["sections"][1:]]
    near = sum(1 for e in ev if any(abs(e - s0) <= 2 for s0 in starts))
    return {"work": wid, "sections": rows, "events": ev,
            "events_at_joins": round(near / len(ev), 3) if ev else 0,
            "join_bar_share": round(min(1.0, 5 * len(starts) / len(nums)), 3)}


DCML = ROOT / "data" / "raw" / "DCMLab_chopin_mazurkas" / "harmonies"
THIRDS = {"III", "bIII", "iii", "biii", "VI", "bVI", "vi", "bvi", "#iii", "#vi", "#III", "#VI"}


def dcml_catalog() -> dict:
    """Surprise devices in the DCML expert labels of the mazurkas, with bar numbers."""
    import pandas as pd
    from analyze_dcml import work_id
    seqs, per_piece, totals, bars_total = {}, {}, Counter(), 0
    examples: dict[str, list] = {}
    near_phrase, dev_total = 0, 0
    for f in sorted(DCML.glob("*.harmonies.tsv")):
        df = pd.read_csv(f, sep="\t", dtype=str).fillna("")
        wid = work_id(f.name)
        nb = int(pd.to_numeric(df["mn"], errors="coerce").max() or 1)
        bars_total += nb
        phr = {int(m) for m, pe in zip(df["mn"], df["phraseend"]) if pe and m.isdigit()}
        found: dict[str, list[int]] = {}
        toks = []
        prev_lk = None
        for _, r in df.iterrows():
            if not r["numeral"]:
                continue
            mn = int(r["mn"]) if r["mn"].isdigit() else 0
            lk, num = r["localkey"], r["numeral"]
            toks.append(f"{'m' if lk[-1:].islower() or lk.lstrip('b#').islower() else 'M'}:{r['relativeroot']}/{num}{r['form']}{r['figbass']}")
            major = not lk.lstrip("b#").islower()
            kinds = []
            if r["cadence"] in ("DC", "EC"):
                kinds.append("deceptive_or_evaded")
            if num == "bII" and not r["relativeroot"]:
                kinds.append("neapolitan")
            if num in ("Ger", "It", "Fr"):
                kinds.append("aug6")
            if r["chord_type"] == "o7":
                kinds.append("dim7")
            if r["relativeroot"]:
                kinds.append("applied")
            if not r["relativeroot"] and ((major and (num.startswith("b") or num in ("iv", "i"))) or
                                          (not major and num in ("I", "IV"))):
                kinds.append("mixture")
            if prev_lk is not None and lk != prev_lk:
                kinds.append("third_key_change" if lk.lstrip("b#") in THIRDS or lk in THIRDS else "key_change")
            prev_lk = lk
            for k in kinds:
                found.setdefault(k, []).append(mn)
                if k != "applied":
                    dev_total += 1
                    near_phrase += any(abs(mn - p) <= 1 for p in phr)
        seqs[wid] = toks
        per_piece[wid] = {"bars": nb, **{k: len(v) for k, v in found.items()}}
        for k, v in found.items():
            totals[k] += len(v)
            if len(examples.setdefault(k, [])) < 6:
                examples[k].append(f"{wid} m. {v[0]}")
    phrase_bar_share = 0.0
    model = HM.train(list(seqs.values()))
    saved = HM._MODEL
    HM._MODEL = model
    dsur = {w: float(np.mean(HM.surprisals(t, HM.counts([t])))) for w, t in seqs.items() if len(t) > 2}
    HM._MODEL = saved
    return {"pieces": len(seqs), "bars": bars_total,
            "per10": {k: round(10 * v / bars_total, 3) for k, v in totals.items()},
            "counts": dict(totals), "examples": examples,
            "devices_within_1_bar_of_phrase_end": round(near_phrase / max(1, dev_total), 3),
            "label_surprise": dsur, "per_piece": per_piece, "phrase_bar_share": phrase_bar_share}


def one_work(row: dict) -> dict:
    try:
        score, _ = load_score(ROOT / row["primary_path"])
        x = MM.extract(score)
        t = TM.measure(score, x)
        if t is None:
            return {"work_id": row["work_id"], "error": "no two-hand texture"}
        usage = middle_usage(score, x, t)
        return {"work_id": row["work_id"], "genre": row["genre"], "title": row["title"],
                **{k: v for k, v in t.items() if not k.startswith("_")}, "middle_usage": usage,
                "harmony": HM.analyze(score, x), "places": places(x)}
    except Exception as e:  # noqa: BLE001
        return {"work_id": row["work_id"], "error": f"{type(e).__name__}: {e}"[:200]}


def abc_score(rel: str):
    tmp = Path(tempfile.mkdtemp())
    subprocess.run([sys.executable, str(ROOT / "tools" / "abc2xml.py"), str(ROOT / rel), "-o", str(tmp)],
                   capture_output=True, check=True)
    return converter.parse(str(next(tmp.glob("*.xml"))))


def stats(rows: list[dict], keys) -> dict:
    out = {}
    for k in keys:
        v = np.array([r[k] for r in rows if k in r], dtype=float)
        if len(v):
            out[k] = {f"p{p}": round(float(np.percentile(v, p)), 3) for p in (10, 50, 90)}
    return out


def write_ranges(module: Path, families: dict) -> None:
    lines = ["RANGES: dict[str, dict[str, dict]] = {"]
    for fam, st in families.items():
        lines.append(f'    "{fam}": {{')
        lines += [f'        "{k}": {{"p10": {v["p10"]}, "p50": {v["p50"]}, "p90": {v["p90"]}}},' for k, v in st.items()]
        lines.append("    },")
    lines.append("}")
    text = re.sub(r"(# BEGIN RANGES\n).*?(# END RANGES)", lambda m: m.group(1) + "\n".join(lines) + "\n" + m.group(2),
                  module.read_text(), count=1, flags=re.S)
    module.write_text(text)


def main() -> None:
    rows = [r for r in csv.DictReader(open(ROOT / "results" / "catalog" / "works.csv"))
            if r["genre"] in GENRES and not r["primary_path"].endswith(".mscx")]
    with ProcessPoolExecutor() as ex:
        works = list(ex.map(one_work, rows))
    ok = [w for w in works if "error" not in w]
    cal = [w for w in ok if w["genre"] in CALIBRATE]

    model = HM.train([w["harmony"]["tokens"] for w in cal])
    HM.MODEL_PATH.write_text(json.dumps(model, separators=(",", ":")))
    HM.load_model(force=True)
    own = {w["work_id"]: HM.counts([w["harmony"]["tokens"]]) for w in cal}
    thr = float(np.percentile([v for w in cal for v in HM.surprisals(w["harmony"]["tokens"], own[w["work_id"]])], 90))
    model["threshold"] = round(thr, 3)
    HM.MODEL_PATH.write_text(json.dumps(model, separators=(",", ":")))
    HM.load_model(force=True)
    devices_cat = {}
    for w in ok:
        h = HM.profile(w["harmony"], own.get(w["work_id"]))
        w["placement"] = placement([b for b, _ in h.pop("_events")], w["places"], w["harmony"]["keys"])
        h.pop("_surprisals")
        devs = h.pop("_devices")
        devices_cat[w["work_id"]] = {k[:-6]: [b + 1 for b in v] for k, v in devs.items() if v}
        w.update(h)
    tkeys = [k for k in TM.LABELS]
    hkeys = [k for k in HM.LABELS]
    fam_of = lambda g: TM.family(g)
    families_t = {"all": stats(cal, tkeys)}
    families_h = {"all": stats(cal, hkeys)}
    for fam in ("lyrical", "mazurka", "prelude"):
        fw = [w for w in cal if fam_of(w["genre"]) == fam]
        families_t[fam] = stats(fw, tkeys)
        families_h[fam] = stats(fw, hkeys)
    by_genre = {g: stats([w for w in ok if w["genre"] == g], tkeys + hkeys) for g in GENRES}

    gen = []
    for g in GENERATED:
        score = abc_score(g)
        x = MM.extract(score)
        t = TM.measure(score, x)
        an = HM.analyze(score, x)
        hs = HM.profile(an)
        hs.pop("_surprisals")
        ev = hs.pop("_events")
        devs = hs.pop("_devices")
        gen.append({"file": g, **{k: v for k, v in t.items() if not k.startswith("_")}, **hs,
                    "middle_usage": middle_usage(score, x, t),
                    "placement": placement([b for b, _ in ev], places(x), an["keys"]),
                    "events": [(b + 1, v) for b, v in ev],
                    "devices": {k[:-6]: [b + 1 for b in v] for k, v in devs.items() if v}})

    ballades = [ballade_sections(w, own.get(w)) for w in BALLADES]
    dcml = dcml_catalog()
    heur = {w["work_id"]: w["surprise_mean"] for w in ok if w["genre"] == "mazurka"}
    common = [w for w in dcml["label_surprise"] if w in heur]
    if len(common) > 5:
        a = np.argsort(np.argsort([dcml["label_surprise"][w] for w in common]))
        b = np.argsort(np.argsort([heur[w] for w in common]))
        dcml["spearman_label_vs_heuristic"] = round(float(np.corrcoef(a, b)[0, 1]), 3)
        dcml["n_common"] = len(common)
    kinds = {}
    for bsec in ballades:
        for r in bsec["sections"]:
            k = kinds.setdefault(r["kind"], {"bars": 0, "middle": 0.0, "lh_line": 0.0, "chromatic_bass": 0.0, "surprise": 0.0})
            k["bars"] += r["length"]
            for f in ("middle", "lh_line", "chromatic_bass"):
                k[f] += r[f] * r["length"]
            k["surprise"] += r["surprise_per10"] * r["length"] / 10
    for k in kinds.values():
        for f in ("middle", "lh_line", "chromatic_bass"):
            k[f] = round(k[f] / k["bars"], 3)
        k["surprise_per10"] = round(10 * k.pop("surprise") / k["bars"], 2)

    usage_keys = ["in_return", "near_climax", "in_coda", "in_opening", "start_on_2bar", "below_melody_median",
                  "lh_share", "span_bars_median"]
    usage = {}
    for fam in ("lyrical", "mazurka", "prelude", "etude"):
        fw = [w["middle_usage"] for w in ok if (fam_of(w["genre"]) == fam or w["genre"] == fam) and w["middle_usage"]["middle_bars"] >= 4]
        usage[fam] = {k: round(float(np.median([u[k] for u in fw])), 3) for k in usage_keys} if fw else {}
        usage[fam]["n_works"] = len(fw)
        usage[fam]["return_share"] = round(float(np.median([u["return_share"] for u in fw])), 3) if fw else 0
        dec = np.sum([u["deciles"] for u in fw], axis=0) if fw else np.zeros(10)
        usage[fam]["deciles"] = [round(float(d / max(1, dec.sum())), 3) for d in dec]

    place_keys = ["at_join", "before_climax", "in_coda", "at_return", "join_bar_share", "climax_bar_share",
                  "return_bar_share"]
    placement_stats = {}
    for fam in ("lyrical", "mazurka", "prelude"):
        fw = [w["placement"] for w in cal if fam_of(w["genre"]) == fam and w["placement"]]
        placement_stats[fam] = {k: round(float(np.median([p[k] for p in fw])), 3) for k in place_keys}
    for w in ok:
        for k in ("harmony", "places"):
            w.pop(k, None)
    OUT.write_text(json.dumps({"n_works": len(ok), "errors": [w for w in works if "error" in w],
                               "surprise_threshold_bits": round(thr, 3),
                               "texture_families": families_t, "harmony_families": families_h,
                               "by_genre": by_genre, "middle_usage": usage, "surprise_placement": placement_stats,
                               "devices": devices_cat, "ballade_sections": ballades,
                               "ballade_section_kinds": kinds, "dcml": dcml, "generated": gen, "works": ok}, indent=1))
    write_ranges(SKILL_SCRIPTS / "texture_metrics.py", families_t)
    write_ranges(SKILL_SCRIPTS / "harmony_metrics.py", families_h)
    print(f"{len(ok)} works, {len(works) - len(ok)} errors; surprise threshold {thr:.2f} bits")
    for name, fams, keys in (("texture", families_t, tkeys), ("harmony", families_h, hkeys)):
        print(f"\n{name}: lyrical p10/p50/p90 | genre medians | generated")
        print(f"{'measure':28s} {'p10':>6} {'p50':>6} {'p90':>6} | " + " ".join(f"{g[:5]:>6}" for g in GENRES)
              + " | " + " ".join(f"{Path(g['file']).stem[-8:]:>8}" for g in gen))
        for k in keys:
            v = fams["lyrical"].get(k)
            if not v:
                continue
            print(f"{k:28s} {v['p10']:6} {v['p50']:6} {v['p90']:6} | "
                  + " ".join(f"{by_genre[g].get(k, {}).get('p50', '-')!s:>6}" for g in GENRES) + " | "
                  + " ".join(f"{g.get(k, '-')!s:>8}" for g in gen))
    print("\nmiddle-voice usage:", json.dumps(usage))
    print("surprise placement:", json.dumps(placement_stats))
    print("ballade section kinds:", json.dumps(kinds))
    print("dcml:", json.dumps({k: v for k, v in dcml.items() if k not in ("per_piece", "label_surprise")}))
    for bsec in ballades:
        print(bsec["work"], "events at joins", bsec["events_at_joins"], "join bar share", bsec["join_bar_share"])
    for g in gen:
        print(g["file"], "placement", g["placement"], "events", g["events"][:40])


if __name__ == "__main__":
    main()
