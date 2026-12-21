# IronCube-v5.0

**[IronCube Trace Replay](trace-replay/)** 是一个离线的混合专家模型（MoE）访问轨迹回放工具。它让开发者在同一组请求、相同缓存容量下，比较按需加载和预测预取的代价。

**IronCube Trace Replay** is a standalone, offline simulator for mixture-of-experts access traces. Compare demand loading with speculative prefetching under the same requests and cache budget. Python 3.10+ is sufficient. No model weights, cloud accounts or GPU are needed.

## 快速运行 · Quick start

在仓库根目录运行以下命令。Run from the repository root.

```sh
cd trace-replay
python3 replay.py examples/shift.json --capacity 2
python3 -B -m unittest discover -s tests -v
```

## 读懂预取的代价 · Reading the results

| Synthetic trace | Demand only | Demand after prediction | Prefetched | Total with prediction |
| --- | ---: | ---: | ---: | ---: |
| [Cycle](trace-replay/examples/cycle.json) | 64 | 5 | 59 | 64 |
| [Shift](trace-replay/examples/shift.json) | 44 | 64 | 30 | 94 |
| [Variable width](trace-replay/examples/variable.json) | 112 | 71 | 56 | 127 |

每组回放包含 64 个词元，缓存可以容纳两个等大块。第一组的 59 次预取全部用到了，总读取量持平。第二组中，预测错误还会挤掉有用的块，导致按需读取增加。第三组中，按需读取减少，总读取量却上升了。

These are simulated block counts on synthetic traces. They do not measure hardware latency, model quality or training throughput. This release covers the replay tool, its examples and tests.

[使用说明与指标定义](trace-replay/README.md) · [测试](trace-replay/tests/) · [MIT License](LICENSE)
