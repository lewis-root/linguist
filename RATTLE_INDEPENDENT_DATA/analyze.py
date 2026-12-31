#!/usr/bin/env python3
"""Audit independent Rattle results emitted by script/rattle-real-world-benchmark.

No language detection is implemented here. Every label comes from the per-case
JSONL, which the harness produces with Linguist::Blob#language.
"""
import csv
import json
import math
import os
import random
import re
from collections import Counter, defaultdict

ROOT = os.path.dirname(os.path.abspath(__file__))
RESULTS = os.path.join(ROOT, "results")
MANIFEST = json.load(open(os.path.join(ROOT, "repos.json")))
REPOS = {r["id"]: r for r in MANIFEST["positive"] + MANIFEST["negative"]}
IMPLS = ["current", "previous", "upstream"]
POSITIVE_SCENARIOS = {"positive_native"}
AMBIGUOUS_NEGATIVE_SCENARIOS = {"negative_rt", "negative_disguised"}
OTHER_NEGATIVE_SCENARIOS = {"negative_native", "positive_rust_native"}

MARKERS = {
    "contract": re.compile(r"(?m)^\s*(?:(?:requires|ensures|always|total_if|panics_only_if|canceled|spec)\b(?:\s*\*)?\s*(?:[A-Za-z_]\w*\s*)?\{)"),
    "safe_fn_contract": re.compile(r"(?m)^\s*(?:(?:pub(?:\s*\([^)]*\))?|default|async|unsafe|safe|const|extern\s+\"[^\"]*\")\s+)*fn\b[^\n{]*\n(?:[^\n{]*\n)*?[ \t]*(?:requires|ensures|always|total_if|panics_only_if|canceled|spec)\b(?:[ \t]*\*)?[ \t]*(?:[A-Za-z_]\w*[ \t]*)?\{"),
    "ghost": re.compile(r"(?m)^[ \t]*(?:[^/\"'\n]*?[,{][ \t]*)?ghost[ \t]*(?:\{|[A-Za-z_]\w*[ \t]*(?::|=)[ \t]*\{)"),
    "pin": re.compile(r"(?m)^[ \t]*(?:[^/\"'\n]*?[,{(][ \t]*)?(?:pub[ \t]+)?pin[ \t]+[A-Za-z_]\w*[ \t]*:"),
    "pin_type": re.compile(r"(?m)^[ \t]*(?:[^/\"'\n]*?[,{(][ \t]*)?(?:pub[ \t]+)?pin[ \t]+(?:[A-Za-z_]\w*|self)[ \t]*(?:[,)>\]\};]|$)"),
    "derive_drop": re.compile(r"(?m)^\s*#\[derive\([^)]*\bDrop\b[^)]*\)\]"),
    "derive_where_drop": re.compile(r"(?m)^\s*#\[derive_where\([^)]*\bDrop\b[^)]*\)\]"),
    "inner_attr": re.compile(r"(?m)^\s*#!\[(?:dialect|targets|total|never_panics)\b"),
    "outer_attr": re.compile(r"(?m)^\s*#\[(?:total|never_panics|partial|unconfined)\b"),
    "named_impl": re.compile(r"(?m)^\s*(?:unsafe\s+)?impl\b[^\n{]*\bas\s+[A-Za-z_]\w*\s*\{"),
    "main_u8": re.compile(r"(?m)^(?:pub\s+)?fn\s+main\s*\(\s*\)\s*->\s*u8\b"),
    "extern_rattle": re.compile(r'(?m)^\s*(?:unsafe\s+)?extern\s+"Rattle"'),
    "asm": re.compile(r"(?m)^\s*(?:pub\s+)?asm\s+fn\b"),
    "elim": re.compile(r"(?m)^\s*elim\b[ \t]+[A-Za-z_][\w.]*[ \t]*\["),
    "logic": re.compile(r"(?m)^\s*logic\s+[A-Za-z_]\w*\s*[,{]?\s*$"),
    "library_attr": re.compile(r"(?m)^\s*#\[(?:thread_local\(uses\(|unsafe\(defines\()"),
}


def load_cases(impl):
    path = os.path.join(RESULTS, f"{impl}.cases.jsonl")
    if not os.path.exists(path):
        return []
    return [json.loads(line) for line in open(path) if line.strip()]


def wilson(k, n, z=1.959963984540054):
    if n == 0:
        return [None, None]
    p = k / n
    den = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / den
    half = z * math.sqrt((p * (1 - p) + z * z / (4 * n)) / n) / den
    return [max(0.0, centre - half), min(1.0, centre + half)]


def metrics(rows):
    tp = sum(1 for r in rows if r["expected_rattle"] and r["detected_rattle"])
    fn = sum(1 for r in rows if r["expected_rattle"] and not r["detected_rattle"])
    fp = sum(1 for r in rows if not r["expected_rattle"] and r["detected_rattle"])
    tn = sum(1 for r in rows if not r["expected_rattle"] and not r["detected_rattle"])
    n = len(rows)
    recall = tp / (tp + fn) if tp + fn else None
    precision = tp / (tp + fp) if tp + fp and tp + fn else None
    specificity = tn / (tn + fp) if tn + fp else None
    return {
        "n": n, "tp": tp, "fp": fp, "tn": tn, "fn": fn,
        "recall": recall, "precision": precision, "specificity": specificity,
        "recall_ci95": wilson(tp, tp + fn),
        "precision_ci95": wilson(tp, tp + fp) if tp + fn else [None, None],
    }


def _counts(rows):
    return {
        "tp": sum(1 for r in rows if r["expected_rattle"] and r["detected_rattle"]),
        "fn": sum(1 for r in rows if r["expected_rattle"] and not r["detected_rattle"]),
        "fp": sum(1 for r in rows if not r["expected_rattle"] and r["detected_rattle"]),
        "tn": sum(1 for r in rows if not r["expected_rattle"] and not r["detected_rattle"]),
    }


def cluster_bootstrap(pos_rows, neg_rows, iterations=2000, seed=20261231):
    """Project-cluster bootstrap over both classes; deterministic."""
    rng = random.Random(seed)
    pos_by_project = defaultdict(list)
    neg_by_project = defaultdict(list)
    for r in pos_rows:
        pos_by_project[r["project_id"]].append(r)
    for r in neg_rows:
        neg_by_project[r["project_id"]].append(r)
    pos_counts = {pid: _counts(rows) for pid, rows in pos_by_project.items()}
    neg_counts = {pid: _counts(rows) for pid, rows in neg_by_project.items()}
    pos_ids = sorted(pos_counts)
    neg_ids = sorted(neg_counts)
    out = {"iterations": iterations, "seed": seed, "positive_clusters": len(pos_ids), "negative_clusters": len(neg_ids)}
    for metric in ("recall", "precision"):
        values = []
        for _ in range(iterations):
            tp = fn = fp = tn = 0
            for pid in (rng.choice(pos_ids) for _ in pos_ids):
                c = pos_counts[pid]
                tp += c["tp"]; fn += c["fn"]
            for pid in (rng.choice(neg_ids) for _ in neg_ids):
                c = neg_counts[pid]
                fp += c["fp"]; tn += c["tn"]
            denominator = (tp + fn) if metric == "recall" else (tp + fp)
            if denominator:
                values.append(tp / denominator)
        values.sort()
        if values:
            out[metric] = {
                "ci95": [values[int(0.025 * (len(values) - 1))], values[int(0.975 * (len(values) - 1))]],
                "point": metrics(pos_rows + neg_rows)[metric],
            }
    return out


def repo_root(case):
    repo = REPOS[case["project_id"]]
    path = repo["path"]
    return path if os.path.isabs(path) else os.path.join(MANIFEST["benchmark_root"], path)


_DATA_CACHE = {}
_MARKER_CACHE = {}


def case_data(case, limit=None):
    key = (case["project_id"], case["source_path"])
    data = _DATA_CACHE.get(key)
    if data is None:
        try:
            data = open(os.path.join(repo_root(case), case["source_path"]), "rb").read().decode("utf-8", "replace")
        except OSError:
            data = ""
        _DATA_CACHE[key] = data
    return data[:limit] if limit else data


def marker_labels(data):
    if data not in _MARKER_CACHE:
        _MARKER_CACHE[data] = [name for name, rx in MARKERS.items() if rx.search(data)]
    return _MARKER_CACHE[data]


def classify_fn(case):
    data = case_data(case)
    first = data[:50 * 1024]
    labels = marker_labels(first)
    if MARKERS["safe_fn_contract"].search(first):
        return "identifiable_safe_fn_contract", labels
    if not labels:
        after = [name for name, rx in MARKERS.items() if any(m.start() >= 50 * 1024 for m in rx.finditer(data))]
        if after:
            return "marker_only_after_50k:" + ",".join(after), labels
        return "no_marker_in_first_50k", labels
    return "identifiable_but_unmatched:" + ",".join(labels), labels


def pct(x):
    return "n/a" if x is None else f"{100*x:.2f}%"


def main():
    all_cases = {impl: load_cases(impl) for impl in IMPLS}
    aggregate = {}
    for impl, cases in all_cases.items():
        if not cases:
            continue
        pos = [r for r in cases if r["scenario"] in POSITIVE_SCENARIOS]
        neg_amb = [r for r in cases if r["scenario"] in AMBIGUOUS_NEGATIVE_SCENARIOS]
        neg_other = [r for r in cases if r["scenario"] in OTHER_NEGATIVE_SCENARIOS]
        neg = neg_amb + neg_other
        splits = {}
        for split in sorted({r["project_split"] for r in pos}):
            splits[split] = metrics([r for r in pos if r["project_split"] == split])

        by_project = {}
        for project in sorted({r["project_id"] for r in cases}):
            rows = [r for r in cases if r["project_id"] == project]
            p = [r for r in rows if r["scenario"] in POSITIVE_SCENARIOS]
            n = [r for r in rows if r["scenario"] in AMBIGUOUS_NEGATIVE_SCENARIOS]
            if p:
                by_project[project] = {
                    "kind": "positive",
                    "split": p[0]["project_split"],
                    "category": p[0]["project_category"],
                    "scale": p[0]["project_scale"],
                    "sha": p[0]["project_sha"],
                    **metrics(p),
                    "languages": dict(Counter(r["language"] for r in p)),
                }
            elif n:
                by_project[project] = {
                    "kind": "negative",
                    "category": n[0]["project_category"],
                    "scale": n[0]["project_scale"],
                    "sha": n[0]["project_sha"],
                    **metrics(n),
                    "languages": dict(Counter(r["language"] for r in n)),
                }

        fns = [r for r in pos if not r["detected_rattle"]]
        fps = [r for r in neg if r["detected_rattle"]]
        fn_reasons = Counter()
        for r in fns:
            reason, labels = classify_fn(r)
            r["_reason"] = reason
            r["_marker_labels"] = labels
            fn_reasons[reason] += 1

        tokens = ("requires", "ensures", "always", "ghost", "spec", "pin", "elim", "total", "never_panics")
        token_res = {token: re.compile(rf"\b{re.escape(token)}\b", re.I) for token in tokens}
        collisions = {}
        for project in sorted({r["project_id"] for r in neg}):
            rows = [r for r in neg if r["project_id"] == project]
            collisions[project] = {token: 0 for token in tokens}
            for r in rows:
                data = case_data(r, 50 * 1024)
                for token, rx in token_res.items():
                    if rx.search(data):
                        collisions[project][token] += 1
            collisions[project]["files"] = len(rows)
            collisions[project]["flagged"] = sum(1 for r in rows if r["detected_rattle"])

        positive_projects = [p for p in by_project.values() if p["kind"] == "positive"]
        negative_projects = [p for p in by_project.values() if p["kind"] == "negative"]
        macro_recall = sum(p["recall"] for p in positive_projects) / len(positive_projects)
        macro_specificity = sum(p["specificity"] for p in negative_projects) / len(negative_projects)
        aggregate[impl] = {
            "positive": metrics(pos),
            "combined": metrics(pos + neg_amb),
            "negative_ambiguous": metrics(neg_amb),
            "negative_all": metrics(neg),
            "negative_other": metrics(neg_other),
            "splits": splits,
            "macro": {"positive_projects": len(positive_projects), "recall": macro_recall,
                      "negative_projects": len(negative_projects), "specificity": macro_specificity},
            "projects": by_project,
            "bootstrap": cluster_bootstrap(pos, neg_amb),
            "failures": {
                "false_negatives": len(fns),
                "false_negative_by_project": dict(Counter(r["project_id"] for r in fns).most_common()),
                "false_negative_reasons": dict(fn_reasons.most_common()),
                "false_positives": len(fps),
                "false_positive_files": [
                    {"project_id": r["project_id"], "path": r["source_path"], "rules": r.get("matched_rules", [])}
                    for r in fps
                ],
            },
            "collisions": collisions,
            "marked_ceiling": {
                "with_marker": sum(1 for r in pos if marker_labels(case_data(r, 50 * 1024))),
                "detected_with_marker": sum(1 for r in pos if marker_labels(case_data(r, 50 * 1024)) and r["detected_rattle"]),
                "unmarked": sum(1 for r in pos if not marker_labels(case_data(r, 50 * 1024))),
                "detected_unmarked": sum(1 for r in pos if not marker_labels(case_data(r, 50 * 1024)) and r["detected_rattle"]),
            },
        }

    payload = {
        "manifest": MANIFEST,
        "implementations": aggregate,
        "conventions": {
            "positive": "natural .rt files from 13 projects not in the baseline manifest",
            "negative_ambiguous": "natural non-Rattle .rt files plus project .rs files renamed to .rt (content-only ambiguity test)",
            "negative_all": "negative_ambiguous plus native .rs files from negative and positive repositories",
            "splits": "validation projects were inspected during development; held-out projects were only measured",
            "rust_in_positive_repos": "positive_rust_native is a negative because those .rs files are Rust, not Rattle",
        },
    }
    with open(os.path.join(RESULTS, "aggregate.json"), "w") as f:
        json.dump(payload, f, indent=2)
        f.write("\n")

    with open(os.path.join(RESULTS, "false_negatives.json"), "w") as f:
        json.dump([{**r, "marker_labels": r.get("_marker_labels", []), "full_snippet": case_data(r, 12000)} for r in all_cases.get("current", []) if r["scenario"] in POSITIVE_SCENARIOS and not r["detected_rattle"]], f, indent=2)
        f.write("\n")
    with open(os.path.join(RESULTS, "false_positives.json"), "w") as f:
        json.dump([{**r, "full_snippet": case_data(r, 12000)} for r in all_cases.get("current", []) if r["scenario"] in AMBIGUOUS_NEGATIVE_SCENARIOS | OTHER_NEGATIVE_SCENARIOS and not r["expected_rattle"] and r["detected_rattle"]], f, indent=2)
        f.write("\n")

    with open(os.path.join(RESULTS, "projects.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["impl", "project", "kind", "split", "category", "scale", "n", "tp", "fp", "tn", "fn", "recall", "precision", "specificity"])
        for impl, agg in aggregate.items():
            for project, p in sorted(agg["projects"].items()):
                w.writerow([impl, project, p["kind"], p.get("split", "negative"), p["category"], p["scale"],
                            p["n"], p["tp"], p["fp"], p["tn"], p["fn"],
                            pct(p["recall"]), pct(p["precision"]), pct(p["specificity"])])

    print(json.dumps({impl: {
        "positive": {k: agg["positive"][k] for k in ("n", "tp", "fn", "recall")},
        "combined": {k: agg["combined"][k] for k in ("n", "tp", "fp", "tn", "fn", "recall", "precision", "specificity")},
        "negative_ambiguous": {k: agg["negative_ambiguous"][k] for k in ("n", "fp", "tn", "specificity")},
        "negative_all": {k: agg["negative_all"][k] for k in ("n", "fp", "tn", "specificity")},
        "splits": agg["splits"],
        "macro": agg["macro"],
        "failures": agg["failures"],
        "marked_ceiling": agg["marked_ceiling"],
    } for impl, agg in aggregate.items()}, indent=2))


if __name__ == "__main__":
    main()
