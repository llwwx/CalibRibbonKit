# CalibRibbonKit

**Turn confidence scores into a reliability and retention audit.**

![Actual fixture results](assets/demo.svg)

[中文说明](README.zh-CN.md) · [Input examples](examples/) · [Tests](tests/) · [License](LICENSE)

## Why

High accuracy does not imply calibrated confidence. Compute equal-width expected calibration error, binary correctness Brier score, and risk at declared retention thresholds.

## Quick start

Python 3.11+, no runtime dependencies, GPU, API keys, or network calls.

```bash
python -m pip install .
calibribbonkit examples/clean.json
calibribbonkit examples/flagged.json --json
```

Or run without installing: `python calibribbonkit.py examples/clean.json`.

## Input contract

records: confidence in [0,1], correct (boolean); bins 1–100; optional max_ece, thresholds list in [0,1]. See [clean](examples/clean.json) and [flagged](examples/flagged.json).
The analysis API returns a JSON-serializable report with `schema_version`, `ok`, `summary`, and `details`.

```python
import json
from pathlib import Path
from calibribbonkit import analyze

path = Path("examples/clean.json")
result = analyze(json.loads(path.read_text(encoding="utf-8")), path.parent)
print(result["summary"])
```

## Real outputs (synthetic inputs)

### Clean fixture

```text
samples: 2
accuracy: 0.5
ece: 0.0
brier: 0.0
exit: 0
```
### Flagged fixture

```text
samples: 2
accuracy: 0.0
ece: 1.0
brier: 1.0
exit: 1
```


Exit codes: **0** means policy passed, **1** means valid input flagged a policy failure, **2** means invalid input.
Use `--json` for automation; reports are also committed in `examples/`.

## Limits

Calibration is descriptive on the supplied sample. It is not a substitute for an independent validation set.

## Development

```bash
python -m unittest discover -s tests -v
python -m pip install build
python -m build
```

The workflow tests Linux, Windows, and macOS after installing a built wheel. See [CONTRIBUTING](CONTRIBUTING.md).
No remote services or physical devices are required. Licensed 0BSD.
