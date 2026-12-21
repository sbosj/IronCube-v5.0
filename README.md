# IronCube 5.0

**IronCube 5.0 是一个研发中的大语言模型系列。** 它探索如何让每个词元按需调用不同数量的软计算单元（Soft CU），并让这些单元在保留各自分工的同时交换信息。

**IronCube 5.0 is a family of large language models under development.** Its architecture explores per-token routing over a variable number of Soft CUs, information exchange across blocks, and predictive weight loading.

[模型卡 · Model card](MODEL_CARD.md) · [研发进度](MODEL_CARD.md#研发进度) · [MIT 许可](LICENSE)

## 模型怎样处理一个词元

在一个路由层里，共享单元处理通用特征，路由器根据当前词元的表示选择额外的计算单元。模型将两路结果合并，在指定的层间位置交换信息，再进入下一层。

| 机制 | 在模型中的作用 |
| --- | --- |
| 按需路由 | 同时决定调用哪些 Soft CU 和调用多少个。不同词元、不同层的激活参数量可以不同。 |
| 信息交换 | 在多个层组的交界处融合上下文。实验分支支持在交换器内使用可学习的因果动态卷积（DCN）。 |
| 分支预测与权重预取 | 参考历史访问记录，提前准备可能用到的权重。实际参与计算的单元仍由当前词元的路由结果决定。 |

## 研发与发布状态

当前模型卡记录 **IronCube 5.0 Ultra 的 P8.1 研发快照**。已经完成小规模 CPU 测试，完整模型的训练效果、推理速度和独立基准成绩仍待验证。

本仓库公开模型设计说明和配套实验。模型主引擎、完整训练代码与模型权重尚未在这里发布，当前仓库无法直接运行 IronCube 对话或训练。

The public repository contains architecture notes and a companion experiment. The full model engine, training pipeline and weights have not been released here.

## 配套工具 · Trace Replay

[Trace Replay](trace-replay/) 是 IronCube 研发过程中衍生的独立工具。它用合成访问记录研究缓存和预取的代价。工具可以离线运行，实验结果只反映模拟读取次数。

[工具说明与运行命令](trace-replay/README.md) · [合成样例](trace-replay/examples/) · [工具测试](trace-replay/tests/)
