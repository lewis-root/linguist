#!/usr/bin/env python3
"""Aggregate multi-project Rattle benchmark results.

Reads the per-case JSONL emitted by script/rattle-real-world-benchmark and
writes machine-readable summaries and failure inventories. No detection is
reimplemented here; every label comes from Linguist::Blob#language.
"""
import csv
import json
import math
import os
import re
from collections import Counter, defaultdict

ROOT = os.path.dirname(os.path.abspath(__file__))
RESULTS = os.path.join(ROOT, "results")
MANIFEST = json.load(open(os.path.join(ROOT, "repos.json")))
REPOS = {r["id"]: r for r in MANIFEST["positive"] + MANIFEST["negative"]}
IMPLS = ["current", "previous", "upstream"]


def load_cases(impl):
    path = os.path.join(RESULTS, f"{impl}.cases.jsonl")
    if not os.path.exists(path):
        return []
    out = []
    with open(path) as f:
        for line in f:
            line = line.strip()
            if line:
                out.append(json.loads(line))
    return out


def wilson(k, n, z=1.959963984540054):
    if n == 0:
        return [None, None]
    p = k / n
    den = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / den
    half = z * math.sqrt((p * (1 - p) + z * z / (4 * n)) / n) / den
    return [max(0.0, centre - half), min(1.0, centre + half)]


def metrics(rows, adjusted=False):
    rows = [r for r in rows if not (adjusted and r.get("intentional_override"))]
    tp = sum(1 for r in rows if r["expected_rattle"] and r["detected_rattle"])
    fn = sum(1 for r in rows if r["expected_rattle"] and not r["detected_rattle"])
    fp = sum(1 for r in rows if not r["expected_rattle"] and r["detected_rattle"])
    tn = sum(1 for r in rows if not r["expected_rattle"] and not r["detected_rattle"])
    n = tp + fn + fp + tn
    recall = tp / (tp + fn) if tp + fn else None
    precision = tp / (tp + fp) if tp + fp else None
    specificity = tn / (tn + fp) if tn + fp else None
    accuracy = (tp + tn) / n if n else None
    f1 = (2 * precision * recall / (precision + recall)) if precision is not None and recall is not None and precision + recall else None
    balanced = ((recall or 0) + (specificity or 0)) / 2 if recall is not None and specificity is not None else None
    denom = math.sqrt((tp + fp) * (tp + fn) * (tn + fp) * (tn + fn))
    mcc = ((tp * tn - fp * fn) / denom) if denom else None
    return {
        "n": n, "tp": tp, "fp": fp, "tn": tn, "fn": fn,
        "recall": recall, "precision": precision, "specificity": specificity,
        "accuracy": accuracy, "f1": f1, "balanced_accuracy": balanced, "mcc": mcc,
        "recall_ci95": wilson(tp, tp + fn), "precision_ci95": wilson(tp, tp + fp),
        "specificity_ci95": wilson(tn, tn + fp),
    }


def fmt(x):
    return "n/a" if x is None else f"{100*x:.2f}%"


def pct(x):
    return "n/a" if x is None else f"{100*x:.2f}"


def snippet_for(case, max_lines=30):
    data = case.get("data")
    if data is None:
        repo = REPOS.get(case.get("project_id"))
        if repo:
            p = repo["path"]
            if not os.path.isabs(p):
                p = os.path.join(MANIFEST["benchmark_root"], p)
            fp = os.path.join(p, case["source_path"])
            try:
                data = open(fp, "rb").read().decode("utf-8", "replace")
            except OSError:
                data = ""
    return "\n".join((data or "").splitlines()[:max_lines])


def marker_labels(data):
    checks = {
        "contract": re.compile(r"(?m)^\s*(?:(?:requires|ensures|always|total_if|panics_only_if|canceled|spec)\b(?:\s*\*)?\s*(?:[A-Za-z_]\w*\s*)?\{)"),
        "ghost": re.compile(r"(?m)^[ \t]*(?:[^/\"'\n]*?[,{][ \t]*)?ghost[ \t]*(?:\{|[A-Za-z_]\w*[ \t]*(?::|=)[ \t]*\{)"),
        "pin": re.compile(r"(?m)^[ \t]*(?:[^/\"'\n]*?[,{(][ \t]*)?(?:pub[ \t]+)?pin[ \t]+[A-Za-z_]\w*[ \t]*:"),
        "pin_type": re.compile(r"(?m)^[ \t]*(?:[^/\"'\n]*?[,{(][ \t]*)?(?:pub[ \t]+)?pin[ \t]+(?:[A-Za-z_]\w*|self)[ \t]*(?:[,)>\]\};]|$)"),
        "derive": re.compile(r"(?m)^\s*#\[derive(?:_where)?\([^)]*\bDrop\b"),
        "inner_attr": re.compile(r"(?m)^\s*#!\[(?:dialect|targets|total|never_panics)\b"),
        "outer_attr": re.compile(r"(?m)^\s*#\[(?:total|never_panics|partial|unconfined)\b"),
        "named_impl": re.compile(r"(?m)^\s*(?:unsafe\s+)?impl\b[^\n{]*\bas\s+[A-Za-z_]\w*\s*\{"),
        "main_u8": re.compile(r"(?m)^(?:pub\s+)?fn\s+main\s*\(\s*\)\s*->\s*u8\b"),
        "extern_rattle": re.compile(r'(?m)^\s*(?:unsafe\s+)?extern\s+"Rattle"'),
        "asm": re.compile(r"(?m)^\s*(?:pub\s+)?asm\s+fn\b"),
        "elim": re.compile(r"(?m)^\s*elim\b[ \t]+[A-Za-z_][\w.]*[ \t]*\["),
        "logic": re.compile(r"(?m)^\s*logic\s+[A-Za-z_]\w*\s*[,{]?\s*$"),
        "project_attr": re.compile(r"(?m)^\s*#\[(?:rust_path|rust_name|intrinsic|system_call|dyn_form|ref_form|str_form|slice_form|tail_form|tail_ref_form|sized_form|form_in|keyed_by|uses|never_zero|derived|long_tuples|macro_derive)\b"),
    }
    return [name for name, rx in checks.items() if rx.search(data or "")]


def rule_catalog(impl):
    path = os.path.join(RESULTS, f"{impl}.rules.json")
    return json.load(open(path)) if os.path.exists(path) else []


def rule_label(impl, idx):
    cat = rule_catalog(impl)
    for r in cat:
        if r["rule_index"] == idx:
            return r.get("pattern") or r.get("kind") or f"rule {idx}"
    return f"rule {idx}"


def main():
    aggregates = {}
    all_cases = {}
    for impl in IMPLS:
        cases = load_cases(impl)
        all_cases[impl] = cases
        if not cases:
            continue
        by_scenario = defaultdict(list)
        for c in cases:
            by_scenario[c["scenario"]].append(c)

        agg = {"impl": impl, "n_cases": len(cases), "scenarios": {}, "projects": {}, "categories": {}}
        for scenario, rows in sorted(by_scenario.items()):
            agg["scenarios"][scenario] = {
                "raw": metrics(rows),
                "heuristic_adjusted": metrics(rows, adjusted=True),
                "languages": dict(Counter(r["language"] for r in rows).most_common()),
                "intentional_overrides": sum(1 for r in rows if r.get("intentional_override")),
            }

        # Per project: positive recall from positive_native, negative specificity
        # from negative_disguised. This keeps the two directions separate.
        for project in sorted(set(r["project_id"] for r in cases)):
            rows = [r for r in cases if r["project_id"] == project]
            pos = [r for r in rows if r["scenario"] == "positive_native"]
            neg = [r for r in rows if r["scenario"] == "negative_disguised"]
            if pos:
                agg["projects"][project] = {
                    "kind": "positive",
                    "url": pos[0]["project_url"],
                    "sha": pos[0]["project_sha"],
                    "category": pos[0]["project_category"],
                    "scale": pos[0]["project_scale"],
                    "raw": metrics(pos),
                    "heuristic_adjusted": metrics(pos, adjusted=True),
                    "detected_languages": dict(Counter(r["language"] for r in pos).most_common()),
                }
            elif neg:
                agg["projects"][project] = {
                    "kind": "negative",
                    "url": neg[0]["project_url"],
                    "sha": neg[0]["project_sha"],
                    "category": neg[0]["project_category"],
                    "scale": neg[0]["project_scale"],
                    "raw": metrics(neg),
                    "heuristic_adjusted": metrics(neg, adjusted=True),
                    "detected_languages": dict(Counter(r["language"] for r in neg).most_common()),
                }

        for category in sorted(set(r["project_category"] for r in cases)):
            rows = [r for r in cases if r["project_category"] == category]
            agg["categories"][category] = {
                "n": len(rows),
                "positive_native": metrics([r for r in rows if r["scenario"] == "positive_native"]),
                "negative_disguised": metrics([r for r in rows if r["scenario"] == "negative_disguised"]),
                "synthetic": metrics([r for r in rows if r["scenario"] == "synthetic"]),
            }

        # Keyword-collision view: natural Rust files that contain at least one
        # Rattle-like word, versus files that contain none.
        neg_rows = [r for r in cases if r["scenario"] == "negative_disguised"]
        kw_any = lambda r: any(v > 0 for v in r.get("keyword_hits", {}).values())
        for label, subset in [("contains_any_keyword", [r for r in neg_rows if kw_any(r)]),
                              ("contains_no_keyword", [r for r in neg_rows if not kw_any(r)])]:
            m = metrics(subset)
            m["label"] = label
            agg.setdefault("keyword_collisions", {})[label] = m
        pos_rows = [r for r in cases if r["scenario"] == "positive_native"]
        for label, subset in [("contains_any_keyword", [r for r in pos_rows if kw_any(r)]),
                              ("contains_no_keyword", [r for r in pos_rows if not kw_any(r)])]:
            m = metrics(subset, adjusted=True)
            m["label"] = label
            agg.setdefault("keyword_collisions", {}).setdefault("positive", {})[label] = m

        # Scale view: project-level micro metrics.
        for origin, scenario in [("positive", "positive_native"), ("negative", "negative_disguised")]:
            groups = defaultdict(list)
            for r in cases:
                if r["scenario"] == scenario:
                    groups[r["project_scale"]].append(r)
            agg.setdefault("scale", {}).setdefault(origin, {})
            for scale, rows in sorted(groups.items()):
                agg["scale"][origin][scale] = metrics(rows, adjusted=True)

        # Rule attribution: first matching Rattle rule for each positive detection
        # and each false positive. This is descriptive, not a causal proof.
        rule_stats = defaultdict(lambda: {"tp": 0, "fp": 0, "fn": 0, "tn": 0})
        for r in cases:
            rules = r.get("matched_rules") or []
            key = rules[0]["rule_index"] if rules else "none"
            label = rule_label(impl, key) if key != "none" else "no Rattle rule matched"
            if r["expected_rattle"] and r["detected_rattle"]:
                rule_stats[(key, label)]["tp"] += 1
            elif not r["expected_rattle"] and r["detected_rattle"]:
                rule_stats[(key, label)]["fp"] += 1
            elif r["expected_rattle"]:
                rule_stats[(key, label)]["fn"] += 1
            else:
                rule_stats[(key, label)]["tn"] += 1
        agg["rule_attribution"] = [
            {"rule_index": k[0], "rule": k[1], **v} for k, v in sorted(rule_stats.items(), key=lambda kv: -kv[1]["tp"])
        ]
        aggregates[impl] = agg

    # Extension-only baseline: .rt => Rattle, .rs => Rust.
    base = {}
    for scenario, rows in [("positive_native", [r for r in all_cases.get("current", []) if r["scenario"] == "positive_native"]),
                           ("negative_disguised", [r for r in all_cases.get("current", []) if r["scenario"] == "negative_disguised"]),
                           ("rattle_disguised", [r for r in all_cases.get("current", []) if r["scenario"] == "rattle_disguised"]),
                           ("negative_native", [r for r in all_cases.get("current", []) if r["scenario"] == "negative_native"])]:
        predicted = [r["name"].endswith(".rt") for r in rows]
        tp = sum(1 for r, p in zip(rows, predicted) if r["expected_rattle"] and p)
        fn = sum(1 for r, p in zip(rows, predicted) if r["expected_rattle"] and not p)
        fp = sum(1 for r, p in zip(rows, predicted) if not r["expected_rattle"] and p)
        tn = sum(1 for r, p in zip(rows, predicted) if not r["expected_rattle"] and not p)
        n = len(rows)
        base[scenario] = {"n": n, "tp": tp, "fp": fp, "tn": tn, "fn": fn,
                          "recall": tp / (tp + fn) if tp + fn else None,
                          "precision": tp / (tp + fp) if tp + fp else None,
                          "specificity": tn / (tn + fp) if tn + fp else None}

    # Failure inventories, using current as the reference implementation.
    current = all_cases.get("current", [])
    fps = [r for r in current if not r["expected_rattle"] and r["detected_rattle"]]
    fns = [r for r in current if r["scenario"] == "positive_native" and r["expected_rattle"] and not r["detected_rattle"] and not r.get("intentional_override")]
    fn_reasons = Counter()
    fn_project = Counter()
    for r in fns:
        labels = marker_labels(snippet_for(r, 200))
        r["_marker_labels"] = labels
        if labels:
            fn_reasons["identifiable:" + ",".join(labels)] += 1
        elif r.get("has_marker"):
            fn_reasons["marker_not_matched"] += 1
        else:
            fn_reasons["no_identifiable_marker"] += 1
        fn_project[r["project_id"]] += 1
    fp_causes = Counter()
    for r in fps:
        rules = r.get("matched_rules") or []
        if rules:
            fp_causes[f"rule:{rules[0]['rule_index']}:{rule_label('current', rules[0]['rule_index'])}"] += 1
        else:
            fp_causes["no_rule"] += 1

    payload = {
        "implementations": aggregates,
        "extension_only_baseline": base,
        "failure_summary": {
            "false_positives": len(fps),
            "false_negative_positive_native": len(fns),
            "false_negative_by_project": dict(fn_project.most_common()),
            "false_negative_reasons": dict(fn_reasons.most_common()),
            "false_positive_causes": dict(fp_causes.most_common()),
        },
    }
    with open(os.path.join(RESULTS, "aggregate.json"), "w") as f:
        json.dump(payload, f, indent=2)
        f.write("\n")

    with open(os.path.join(RESULTS, "false_positives.json"), "w") as f:
        json.dump([{**r, "snippet": snippet_for(r), "rule_labels": [rule_label("current", m["rule_index"]) for m in (r.get("matched_rules") or [])]} for r in fps], f, indent=2)
        f.write("\n")
    with open(os.path.join(RESULTS, "false_negatives.json"), "w") as f:
        json.dump([{**r, "snippet": snippet_for(r)} for r in fns], f, indent=2)
        f.write("\n")

    # CSV tables for spreadsheet use.
    with open(os.path.join(RESULTS, "project_results.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["impl", "project", "kind", "category", "scale", "n", "tp", "fp", "tn", "fn", "recall", "precision", "specificity", "f1", "balanced_accuracy", "mcc"])
        for impl, agg in aggregates.items():
            for project, p in sorted(agg["projects"].items()):
                m = p["raw"]
                w.writerow([impl, project, p["kind"], p["category"], p["scale"], m["n"], m["tp"], m["fp"], m["tn"], m["fn"], pct(m["recall"]), pct(m["precision"]), pct(m["specificity"]), pct(m["f1"]), pct(m["balanced_accuracy"]), pct(m["mcc"])])
    with open(os.path.join(RESULTS, "scenario_results.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["impl", "scenario", "n", "tp", "fp", "tn", "fn", "recall", "precision", "specificity", "f1", "balanced_accuracy", "mcc", "intentional_overrides"])
        for impl, agg in aggregates.items():
            for scenario, s in sorted(agg["scenarios"].items()):
                m = s["heuristic_adjusted"]
                w.writerow([impl, scenario, m["n"], m["tp"], m["fp"], m["tn"], m["fn"], pct(m["recall"]), pct(m["precision"]), pct(m["specificity"]), pct(m["f1"]), pct(m["balanced_accuracy"]), pct(m["mcc"]), s["intentional_overrides"]])
    with open(os.path.join(RESULTS, "category_results.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["impl", "category", "n", "positive_native_n", "positive_native_tp", "positive_native_fn", "negative_disguised_n", "negative_disguised_fp", "negative_disguised_tn"])
        for impl, agg in aggregates.items():
            for cat, c in sorted(agg["categories"].items()):
                p, n = c["positive_native"], c["negative_disguised"]
                w.writerow([impl, cat, c["n"], p["n"], p["tp"], p["fn"], n["n"], n["fp"], n["tn"]])
    with open(os.path.join(RESULTS, "rule_attribution.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["impl", "rule_index", "rule", "tp", "fp", "fn", "tn"])
        for impl, agg in aggregates.items():
            for r in agg["rule_attribution"]:
                w.writerow([impl, r["rule_index"], r["rule"], r["tp"], r["fp"], r["fn"], r["tn"]])

    print(json.dumps(payload["failure_summary"], indent=2))
    for impl, agg in aggregates.items():
        print(f"\n{impl}:")
        for scenario in ("positive_native", "negative_disguised", "synthetic", "mixed"):
            s = agg["scenarios"].get(scenario)
            if s:
                m = s["heuristic_adjusted"]
                print(f"  {scenario:20s} n={m['n']:6d} recall={fmt(m['recall'])} precision={fmt(m['precision'])} specificity={fmt(m['specificity'])} f1={fmt(m['f1'])}")


if __name__ == "__main__":
    main()
