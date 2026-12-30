<div align="center">

<img src="assets/banner.zh-CN.svg" alt="CalibRibbonKit · 阈值 0.75 一起保留两个同分样本，共保留四条预测" width="100%">

**在错误率预算内选择保留预测最多的置信度阈值，同分样本一起保留。**

[English](README.md) · **简体中文** · [持续集成](https://github.com/llwwx/CalibRibbonKit/actions/workflows/ci.yml)

[快速开始](#快速开始) · [集成示例](#集成示例) · [输入与输出](#输入与输出) · [命令行参考](#命令行参考) · [开发验证](#开发验证)

</div>

将低置信度样本送交复核后，自动保留的预测数量会减少。要求错误率不超过四分之一时，**最多能保留多少条**？

## 一分钟上手 · 在错误预算内选择阈值

5 个带标签的预测，要求错误率不超过 25%，覆盖率至少 70%。`"retention_target":{"max_risk":0.25,"min_coverage":0.7}` 会选出 0.75，即使展示阈值仅有 0.5 和 0.9。

在仓库根目录使用 Python 3.11+，无需安装。

```bash
python calibribbonkit.py examples/risk_budget.json --json
```

[完整输入](examples/risk_budget.json) · [完整报告](examples/risk_budget.report.json) · 退出码 `0` · `details.operating_point`

```json
{"threshold": 0.75, "retained": 4, "coverage": 0.8, "risk": 0.25}
```

从高到低扫描全部观测分数，同分样本一起保留。降低阈值后加入正确预测，风险仍可能回落。两个限制均在 [0,1] 内且包含边界。选择满足约束且保留样本最多的非空集合。无解时 `operating_point: null` 并要求复核。ECE 仍独立生效。请在校准集选阈值，并在独立留出集评价。

<img src="assets/demo.zh-CN.svg" alt="risk_budget.json 的终端结果及退出码 0" width="100%">

## 为什么用 CalibRibbonKit

- 错误预测仍有满分置信度。
- 平均准确率掩盖局部分箱偏差。
- 筛选改变保留样本的构成。

<img src="assets/concept.zh-CN.svg" alt="阈值 0.75 一起保留两个同分样本，共保留四条预测" width="100%">

前两条里有一条错误，风险为 50%。随后纳入的两个同分样本均正确，风险降至 **25%**，覆盖率升至 **80%**。降低阈值后风险也可能回落。

## 快速开始

在仓库根目录使用 **Python 3.11 或更高版本** 即可运行，只需标准库。

```bash
python calibribbonkit.py examples/clean.json
python -m pip install .
calibribbonkit examples/clean.json --json
```

下一条命令预期返回退出码 1。查看报告即可定位触发复核的原因。

```bash
calibribbonkit examples/flagged.json
```

## 工作原理

用等宽分箱中准确率与平均置信度之差的绝对值，按各箱样本占比加权得到期望校准误差（ECE）。Brier 分数是置信度相对二元正确性标签的均方误差。风险为置信度达到阈值的保留样本中出错的比例，无样本保留时为 `null`。曲线和选中的工作点都用错误数除以保留数。保留 10 条中有 3 条错误时，两处风险均为 `0.3`，恰好满足 `0.3` 的上限。

## 集成示例

### 只改一处，验证判定边界

在内存中修改通过检查的样例，观察判定如何改变。原文件保持不变。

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

预期摘要

```json
{
  "samples": 2,
  "accuracy": 0.0,
  "ece": 0.5,
  "brier": 0.5
}
```

### 持续集成检查

安装后可在流水线中运行通过样例并保存 JSON 报告。将输入路径换成自己的文件即可执行相同检查。

```bash
calibribbonkit examples/clean.json --json > report.json
```

## 输入与输出

非空列表 `records` 中每项提供取值在 [0, 1] 的 `confidence` 和布尔值 `correct`。整数 `bins` 可取 1 至 100，默认 10。可选的 `max_ece` 默认为 1，它和 `thresholds` 列表中的各个阈值都必须在 [0, 1] 内。

下表列出 [clean.json](examples/clean.json) 和 [flagged.json](examples/flagged.json) 的字段。括号内为集合大小，横线表示该样例未提供此字段。

| 输入字段 | clean | flagged |
| --- | --- | --- |
| `records` | 数组 (2) | 数组 (2) |
| `bins` | `2` | `2` |
| `max_ece` | `0.1` | `0.1` |
| `thresholds` | 数组 (2) | — |

报告包含版本 `schema_version`、布尔判定 `ok`、摘要 `summary` 和明细 `details`。以下为两份样例的实测摘要。

| 摘要字段 | clean | flagged |
| --- | --- | --- |
| `samples` | `2` | `2` |
| `accuracy` | `0.5` | `0.0` |
| `ece` | `0.0` | `1.0` |
| `brier` | `0.0` | `1.0` |

[clean.report.json](examples/clean.report.json) · [flagged.report.json](examples/flagged.report.json)

## 命令行参考

```text
calibribbonkit [-h] [--version] [--json] input
```

使用 `--json` 输出结构化报告，`--version` 查看版本，`-h` 显示帮助。

| 退出码 | 含义 |
| ---: | --- |
| 0 | 输入通过了所配置的检查。 |
| 1 | 输入有效，检查结果需要复核。请查看 `details`。 |
| 2 | 命令或输入有误。请查看标准错误流后再试。 |

## 适用范围与限制

高准确率无法单独说明置信度是否校准。结果只描述所给样本，选定的阈值仍需用独立验证集检查。

## 开发验证

<img src="assets/badges.zh-CN.svg" alt="Python 3.11+，零运行依赖，版本 0.1.0，Ruff 0.17.8，0BSD" height="22">

仓库的[工作流](.github/workflows/ci.yml)覆盖 Linux、Windows、macOS 和 Python 3.11、3.12。可在干净的环境中从仓库根目录用 Bash 复核。

```bash
python -m pip install build "ruff==0.17.8"
ruff check .
ruff format --check .
python -m build
python -m pip install dist/*.whl
python -m unittest discover -s tests -v
python tools/check_release.py
```

[测试](tests/) · [贡献指南](CONTRIBUTING.md) · [更新记录](CHANGELOG.md)

## 许可证

[Zero-Clause BSD (0BSD)](LICENSE)
