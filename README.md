<div align="center">

<img src="assets/banner.svg" alt="CalibRibbonKit · A cutoff of 0.75 retains four predictions including both tied scores" width="100%">

**Choose a confidence cutoff that retains the most predictions within an error budget, keeping ties together.**

**English** · [简体中文](README.zh-CN.md) · [Actions](https://github.com/llwwx/CalibRibbonKit/actions/workflows/ci.yml)

[Quick start](#quick-start) · [Integration](#integration) · [Input and output](#input-and-output) · [CLI reference](#cli-reference) · [Development](#development)

</div>

Sending uncertain cases for review leaves a smaller prediction set. **How many can you keep** at an error rate of at most one in four?

## One minute · Choose a cutoff under an error budget

Accept at most 25% errors while retaining at least 70% of five labeled predictions. `"retention_target":{"max_risk":0.25,"min_coverage":0.7}` selects 0.75 even though the display thresholds are 0.5 and 0.9.

Run from the checkout with Python 3.11+. No install needed.

```bash
python calibribbonkit.py examples/risk_budget.json --json
```

[Input](examples/risk_budget.json) · [Full report](examples/risk_budget.report.json) · Exit `0` · `details.operating_point`

```json
{"threshold": 0.75, "retained": 4, "coverage": 0.8, "risk": 0.25}
```

A descending sweep considers every observed score and keeps equal scores together. Risk can fall after a lower cutoff adds correct predictions. Bounds are inclusive in [0,1]. The most inclusive feasible nonempty set wins. No solution produces `operating_point: null` and review. ECE still applies independently. Select the threshold on calibration data and evaluate it on a separate holdout.

<img src="assets/demo.svg" alt="risk_budget.json · CalibRibbonKit terminal output and exit 0" width="100%">

## Why CalibRibbonKit?

- Wrong predictions receive full confidence.
- Mean accuracy hides a weak bin.
- Filtering changes the retained sample.

<img src="assets/concept.svg" alt="A cutoff of 0.75 retains four predictions including both tied scores" width="100%">

One error among the top two gives 50% risk. Both tied predictions are correct, bringing that risk down to **25% at 80% coverage**. Lower cutoffs need not increase risk.

## Quick start

Run the script directly from the checkout with **Python 3.11+**. The runtime uses only the standard library.

```bash
python calibribbonkit.py examples/clean.json
python -m pip install .
calibribbonkit examples/clean.json --json
```

The next command intentionally exits with code 1. Inspect the report to see why the example needs review.

```bash
calibribbonkit examples/flagged.json
```

## How it works

Compute expected calibration error (ECE) by weighting the absolute gap between accuracy and mean confidence in each equal-width bin by its sample share. The Brier score is the mean squared error against binary correctness. Risk is the error rate among samples at or above the threshold, or `null` when none remain. The curve and selected operating point both divide the error count by the retained count. Three errors in ten yield `0.3` and meet a `0.3` risk ceiling.

## Integration

### A single change that triggers review

Modify the passing example in memory. The original file stays intact.

```python
import json
from pathlib import Path
from calibribbonkit import analyze

path = Path("examples/clean.json")
payload = json.loads(path.read_text(encoding="utf-8"))
assert analyze(payload, path.parent)["ok"]
payload["records"][0]["correct"] = False
report = analyze(payload, path.parent)
assert not report["ok"]
print(report["summary"])
```

Expected summary

```json
{
  "samples": 2,
  "accuracy": 0.0,
  "ece": 0.5,
  "brier": 0.5
}
```

### CI check

After installation, use a passing fixture for the job and save the JSON for inspection. Replace the path with your input to enforce the same check.

```bash
calibribbonkit examples/clean.json --json > report.json
```

## Input and output

Each item in the nonempty `records` list has `confidence` in [0, 1] and boolean `correct`. Use 1–100 integer `bins` (default 10). Optional `max_ece` (default 1) and all values in the `thresholds` list must lie in [0, 1].

The table describes [clean.json](examples/clean.json) and [flagged.json](examples/flagged.json). Counts in parentheses give collection sizes. A dash marks an omitted field.

| Input field | clean | flagged |
| --- | --- | --- |
| `records` | array (2) | array (2) |
| `bins` | `2` | `2` |
| `max_ece` | `0.1` | `0.1` |
| `thresholds` | array (2) | — |

The report contains `schema_version`, a boolean `ok`, measures in `summary` and supporting evidence in `details`.

| Summary field | clean | flagged |
| --- | --- | --- |
| `samples` | `2` | `2` |
| `accuracy` | `0.5` | `0.0` |
| `ece` | `0.0` | `1.0` |
| `brier` | `0.0` | `1.0` |

[clean.report.json](examples/clean.report.json) · [flagged.report.json](examples/flagged.report.json)

## CLI reference

```text
calibribbonkit [-h] [--version] [--json] input
```

Use `--json` for structured output, `--version` for the installed version and `-h` for help.

| Exit | Meaning |
| ---: | --- |
| 0 | The input passed the configured check. |
| 1 | A valid input needs review. Inspect `details`. |
| 2 | Usage or input error. Read stderr before retrying. |

## Scope and limits

High accuracy alone says little about calibration. The results describe the supplied sample. Check any chosen threshold on an independent validation set.

## Development

<img src="assets/badges.svg" alt="Python 3.11+, no dependencies, v0.1.0, Ruff 0.17.8, 0BSD" height="22">

The [workflow](.github/workflows/ci.yml) checks Python 3.11 and 3.12 on Linux, Windows and macOS. In a fresh environment, run these commands from the repository root in Bash.

```bash
python -m pip install build "ruff==0.17.8"
ruff check .
ruff format --check .
python -m build
python -m pip install dist/*.whl
python -m unittest discover -s tests -v
python tools/check_release.py
```

[Tests](tests/) · [Contributing](CONTRIBUTING.md) · [Changelog](CHANGELOG.md)

## License

[Zero-Clause BSD (0BSD)](LICENSE)
