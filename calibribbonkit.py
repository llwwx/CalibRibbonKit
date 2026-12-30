"""Turn confidence scores into a reliability and retention audit."""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

__version__ = "0.1.0"


def num(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError("expected finite number")
    return float(value)


def integer(value, lo, hi):
    if isinstance(value, bool) or not isinstance(value, int) or not lo <= value <= hi:
        raise ValueError(f"expected integer between {lo} and {hi}")
    return value


def rows(data, key):
    value = data[key]
    if not isinstance(value, list) or any(not isinstance(row, dict) for row in value):
        raise ValueError(f"{key} must be a list of objects")
    return value


def report(ok, summary, details):
    return {"schema_version": 1, "ok": bool(ok), "summary": summary, "details": details}


def _object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def _constant(value):
    raise ValueError(f"invalid JSON constant: {value}")


PROJECT = "CalibRibbonKit"
TAGLINE = "Turn confidence scores into a reliability and retention audit."


def _retention(points, data):
    """Sweep from highest confidence and include all ties at each cutoff."""
    requested = data.get("thresholds", [0, 0.5, 0.8, 0.9])
    if not isinstance(requested, list):
        raise ValueError("thresholds must be a list")
    thresholds = {num(v) for v in requested}
    if any(not 0 <= t <= 1 for t in thresholds):
        raise ValueError("threshold out of range")
    goal = "retention_target" in data
    if goal:
        target = data["retention_target"]
        if not isinstance(target, dict) or target.keys() != {"max_risk", "min_coverage"}:
            raise ValueError("retention_target needs max_risk and min_coverage")
        ceiling, floor = num(target["max_risk"]), num(target["min_coverage"])
        if not 0 <= ceiling <= 1 or not 0 <= floor <= 1:
            raise ValueError("invalid retention target")
    ordered = sorted(points, reverse=True)
    candidates = {p for p, _ in points} if goal else set()
    n = len(points)
    kept = correct = 0
    curve = []
    best = None
    for t in sorted(thresholds | candidates, reverse=True):
        while kept < n and ordered[kept][0] >= t:
            correct += ordered[kept][1]
            kept += 1
        coverage = kept / n
        if t in thresholds:
            curve.append(
                {
                    "threshold": t,
                    "retained": kept,
                    "coverage": coverage,
                    "risk": 1 - correct / kept if kept else None,
                }
            )
        if t in candidates:
            risk = (kept - correct) / kept
            if risk <= ceiling and coverage >= floor:
                best = {"threshold": t, "retained": kept, "coverage": coverage, "risk": risk}
    return list(reversed(curve)), best


def analyze(data, base_dir):
    rr = rows(data, "records")
    n = len(rr)
    if n == 0:
        raise ValueError("need labelled records")
    bins = integer(data.get("bins", 10), 1, 100)
    max_ece = num(data.get("max_ece", 1))
    if not 0 <= max_ece <= 1:
        raise ValueError("invalid ECE bound")
    points = []
    groups = [[] for _ in range(bins)]
    for r in rr:
        p = num(r["confidence"])
        y = r["correct"]
        if not 0 <= p <= 1 or not isinstance(y, bool):
            raise ValueError("invalid probability or label")
        points.append((p, int(y)))
        groups[min(bins - 1, int(p * bins))].append((p, int(y)))
    ece = 0
    stats = []
    for i, g in enumerate(groups):
        if not g:
            stats.append({"bin": i, "count": 0, "confidence": None, "accuracy": None})
            continue
        c = math.fsum(p for p, _ in g) / len(g)
        acc = sum(y for _, y in g) / len(g)
        ece += len(g) / n * abs(acc - c)
        stats.append({"bin": i, "count": len(g), "confidence": c, "accuracy": acc})
    curve, best = _retention(points, data)
    result = report(
        ece <= max_ece + 1e-12,
        {
            "samples": n,
            "accuracy": sum(y for _, y in points) / n,
            "ece": ece,
            "brier": math.fsum((p - y) ** 2 for p, y in points) / n,
        },
        {"bins": stats, "selective_risk": curve},
    )

    if "retention_target" in data:
        result["details"]["operating_point"] = best
        result["summary"]["target_met"] = best is not None
        result["ok"] = result["ok"] and best is not None
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=TAGLINE)
    parser.add_argument("--version", action="version", version=__version__)
    parser.add_argument("input", type=Path, help="UTF-8 JSON input")
    parser.add_argument("--json", action="store_true", help="machine-readable JSON")
    ns = parser.parse_args(argv)
    try:
        data = json.loads(
            ns.input.read_text(encoding="utf-8"),
            object_pairs_hook=_object,
            parse_constant=_constant,
        )
        if not isinstance(data, dict):
            raise ValueError("input must be JSON object")
        result = analyze(data, ns.input.parent)
        rendered = json.dumps(result, ensure_ascii=True, allow_nan=False, indent=2)
    except (ValueError, KeyError, TypeError, OverflowError, OSError, RecursionError) as exc:
        print(f"input error: {exc}", file=sys.stderr)
        return 2
    if ns.json:
        print(rendered)
    else:
        print(f"{PROJECT}  |  {'PASS' if result['ok'] else 'REVIEW'}")
        for key, val in result["summary"].items():
            print(f"  {key:<26} {val}")
        print("  use --json for diagnostic details")
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
