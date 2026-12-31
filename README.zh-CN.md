# Lean 证明重构与依赖计数

[English](README.md) · [数据来源及表格定义](data/README.md) · [Lean 小例子](Example.lean)

本项目研究重构 Lean 证明后依赖计数的变化。T 只追踪定理间的值引用，V 允许经过任意声明的值，E 还包括类型引用。每种追踪方式都可以按定理名或文件统计。

小型 Lean 工程用于分析拆分合取命题的影响。历史复算使用 Mathlib #24415 的归档依赖图，核对《Measuring Proof Reuse Under Refactoring》2026 年 12 月 26 日本地修订稿中的六行汇总结果。

## 运行方式

解压到一个可写目录。三种方式可任选，直接运行完整检查就会包含 Python 数据复算。

| 核对内容 | 操作 | 成功标志 |
|---|---|---|
| 不安装软件，先看历史数字 | 用新版 Edge、Chrome 或 Firefox 打开本地 [ProofReuse.html](ProofReuse.html)，开启 JavaScript | 显示“核对通过”，可展开变化明细 |
| 用 Python 3.11 或以上版本独立复算图 | 在本目录运行 `python -I -B -X utf8 verify.py --data-only` | `PASS data-only` |
| 同时重编 Lean 和重放证明 | 安装官方 Lean 4.19.0，再按下面的命令运行 | `PASS full` |

已有 elan 时可先运行 `elan toolchain install leanprover/lean4:v4.19.0`。无需更改默认版本。
也可以从 [Lean 官方发行页](https://github.com/leanprover/lean4/releases/tag/v4.19.0) 下载适合系统的压缩包，解压后用第二条命令指定可执行文件。两条选一。

```text
python -I -B -X utf8 verify.py
python -I -B -X utf8 verify.py --lean "D:\Tools\lean-4.19.0-windows\bin\lean.exe"
```

第二条中的路径请换成实际安装位置。Linux 或 macOS 可用 `python3`，Windows 也可用 `py -3`。
所有 Python 脚本只用标准库。工具链就绪后可以断网运行。无需模型账号、API、Mathlib 缓存、私人对话或原论文存档。

完整报告保存在 `results/full.json`，数据报告保存在 `results/data-only.json`。检查相应报告的 `status` 和 `mode`，成功退出码为 0。缺少 Lean 时完整模式会报错。单看翻转和分数可运行 `python -I -B -X utf8 historical.py`，加 `--json` 可查看逐条变动。这个独立入口只核对图、名单和结果表。

## 拆分合取命题前后的依赖计数

[Facts.lean](Facts.lean) 里只有两个计分目标，分别证明 `n + 0 = n` 和 `0 + n = n`。它们都在同一个模块。打开 [Example.lean](Example.lean) 对照两种写法。

- 打包版用 `Packed.pair` 一次给出两个证明。两个下游定理都取第一项。沿着整个证明项追踪时，两个目标都能到达。
- 拆写版直接取 `Facts.right`。其中 `Split.chain` 还调用了一个定义 `bridge`，它的实现引用了 `Facts.left`。只沿定理走就会错过这条路径。

每条下游定理对每个可达目标只计一次。T 只追踪定理之间的值引用，V 允许经过定义等其他声明，E 再加入类型引用。

| 规则 | 定理名关联 | 文件关联 | 拆写后失去左侧证明的下游定理 |
|---|---:|---:|---|
| T | 4 → 2 | 2 → 2 | direct 和 chain |
| V | 4 → 3 | 2 → 2 | direct |
| E | 4 → 3 | 2 → 2 | direct |

[ComponentLoss.lean](ComponentLoss.lean) 证明了一个一般判据。在同一归属映射下，如果新需求是旧需求的子集，文件集合保持不变，当且仅当每个被移除的名字所属的文件仍有保留下来的名字代表。[Separation.lean](Separation.lean) 讨论每次只缺一个标签的查询能区分什么。这两个文件从《证明重构下的复用度量》2026-12-26 本地修订稿逐字节复制。小例子是为本次复现新写的。

## 复算 Mathlib #24415

上游子提交中的一条辅助定理同时证明两个距离不等式。对照版本在隔离副本里把这条合取证明拆开。上游没有改动。两边此前提取的声明和有向边均在 c1 图中，网页和 Python 会重新计算可达集合。

| 规则 | 12 条推论的定理名关联 | 87 个公开根中发生变化的数量 | 固定 65 个根的严格翻转数 / 查询对数 |
|---|---:|---:|---:|
| T | 49,422 → 49,404 | 12 | 3 / 9,238,551 |
| V | 94,680 → 94,678 | 1 | 0 / 32,703,828 |
| E | 96,052 → 96,050 | 1 | 0 / 33,730,791 |

三个口径下，逐根比较的文件集合全都不变。把定理名当作供给单位时，试着在 T 下只缺 `le_add_self`，能满足的根从 48 个增加到 54 个。只缺 `nnnorm_zero` 时始终能满足 52 个。两者顺序对调，形成一次严格翻转。平局不计入。分母始终采用原 T 口径有外部目标的 65 个根来构造查询，避免因换样本产生假差异。

## 自动检查范围

1. `SHA256SUMS` 检查分发内容。校验和用于发现改动，来源真实性还要靠可信渠道提供的外部摘要。请保留原包，另开副本做修改。
2. Python 逐根搜索并用位集传播复查，比较分数组合并逐个复查得分变化的查询。网页用另一套 JavaScript 程序广度优先遍历、逐对枚举。两套程序共享同一冻结图，核对六行汇总、22 条按口径列出的变化和三对翻转的名称与分数。
3. [Audit.lean](Audit.lean) 检查两个下游定理在两个版本中陈述相同。四个模块在临时目录重编，25 个声明全部在只导入 Std 的新环境中交给同一 Lean 内核重放，包括 19 个定理和 6 个定义。传递公理只允许 `propext`、`Classical.choice`、`Quot.sound`。小例子的八个声明不依赖任何公理。
4. 五项 Python 测试覆盖环、归属歧义、类型边、排名、输入损坏、同数量错名字等场景。完整模式另在临时目录故意留下证明空洞、添加公理、替换成另一条可证命题。三次都必须按预期失败。
5. [GitHub Actions](.github/workflows/verify.yml) 在仓库启用 Actions 且工作流已推送后，由推送、拉取请求或手动操作触发。它还会比对两个 Python 入口、用 Node 重建并核对网页，保留报告与页面。可选的本地网页重建命令是 `node browser/build.cjs` 和 `node browser/check.cjs`，建议使用 Node 22 或更新版。

**结论边界**　本包保留一个历史缓存 c1，从已提取的依赖图开始，没有重建历史 Mathlib 或原工具链候选版。Lean 验证一般定理和小例子。图提取、Python、JavaScript 及论文其余部分不在形式化证明覆盖范围内。语法可达性不能说明逻辑必需性，事后构造的查询也不能说明真实检索收益。

研究由 QingCaiA 发起和指导，OpenAI Codex 编写证明、实验和验证程序。第三方材料的出处和许可见 [data](data/README.md)。这份材料不声称已有外部人类复现或同行评审。如愿反馈，提供系统、版本、所用命令、清单摘要及第一处差异即可。分享日志前请检查私人路径，程序不会主动发送结果。
