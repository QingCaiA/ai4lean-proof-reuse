# Recomputing Mathlib #24415 from the c1 graph

Run `python -I -B -X utf8 historical.py` from the project root. Add `--json`
for every changed root–label association and every strictly reversing pair.
The input graph is frozen. This command recomputes reachability and rankings,
without running Lean, downloading packages or accepting precomputed scores
as inputs. It does not rebuild the historical Lean objects.

## What changes

The baseline is [ProdLp.lean at the child commit of Mathlib #24415](https://github.com/leanprover-community/mathlib4/blob/7b2ce893c6a4d241027e71ff2535a992ba7fc645/Mathlib/Analysis/Normed/Lp/ProdLp.lean#L383-L410).
The two sides are **not** the parent and child commits. In the experimental
[split version](changes.diff) Codex separated a private proof of two
distance inequalities into two proofs. Each projection uses its own proof.
One other consumer reconstructs the conjunction explicitly. The upstream
source is unchanged.

| Archived source | SHA-256 |
|---|---|
| Original | `d0633e9c98e2e64ca97295e8b159350a92d3be7788850c03de2b5729787144b5` |
| Split | `5ffdcd8b1a9a5939524f1e71502979f2b3408fb80b021a9a231e8163b03cb5b5` |

The recorded builds used Lean 4.19.0 and Mathlib
`c44e0c8ee63ca166450922a373c7409c5d26b00b`, rather than reconstructing
the original release candidate toolchain. [The extractor](ValuePaths.lean.txt)
and [1,592 imported object hashes](objects_c1.tsv) document the source of
the frozen graph. No compiled objects are distributed. Matching the Lean
version alone does not establish identical compiler inputs.

## Inputs and checks

* `values_c1.tsv.gz` is the original compressed UTF-8 export. Its SHA-256
  is `f368c7d78c5d8157c0895a8eca679285314ea08e80bd4a9e1111f8d9e1c9b70f`.
  There are 11,748 actual and 11,751 split rows. Each tab-separated row
  contains the side, declaration name, owning module, kind, number N of
  references in the value, those N names, then all type references. Only
  reachable Mathlib declarations are included. Repeated names contribute
  all their edges. Ambiguously owned names cannot score as endpoints.
* [roots.tsv](roots.tsv) retains 87 public roots and the original count
  of T-reachable external modules for each root. Its SHA-256 is
  `a742969423b09d741cb6421e9ffd6eda4c7c878f0272d14817ff339bac26bf94`.
  The fixed sample is the 65 with positive counts. The 12 roots marked
  `fst` or `snd` are the corollaries studied in the paper.
* T traverses only theorem-to-theorem value references. V traverses value
  references through all kinds. E adds type references. For each root,
  only external theorems with one owner count. Deduplicate by name or by
  module within the root. The program compares a separate search from
  every root with propagation of root bitsets across the graph.
* Each omission query supplies every label except one in the union of
  labels reached by the fixed sample across the two versions. Its score
  equals 65 minus the number of fixed roots requiring the omitted label.
  Compare all unordered pairs by grouping identical score pairs, then
  recheck by comparing each changed score against all other scores. Ties
  do not count. The two algorithms share the input and scoring definition.
* The three reference tables are read only after computation. Verification
  checks [all six summaries](expected_incidence.tsv), [the full list of
  changes](expected_changes.tsv) and [the omitted names and all four scores
  in each reversal](expected_switches.tsv). Each table is compared as a
  multiset, including multiplicities.

For example, omitting `le_add_self` in T goes from 48 to 54 successes.
Omitting `nnnorm_zero` stays at 52. Their ordering reverses. The three
strict reversals are post hoc comparisons on this one frozen graph.
These paths measure recorded dependencies. They do not establish logical
necessity or performance gains for real search systems.

## Provenance and attribution

Extracted from the 2026-12-26 local revision of *Measuring Proof Reuse Under
Refactoring*. No access to that archive is needed for this computation.
For readers who already have the archive, the following identifies the
selections precisely.

| Source within the paper package | Selection |
|---|---|
| `sensitivity/mathlib/values_c1.tsv.gz`, `objects_c1.tsv`, `ValuePaths.lean` | Unchanged bytes, extractor shown as text |
| `evidence/bridge-branch/run1/changes.diff` | Unchanged experimental patch |
| `evidence/mathlib-evidence.zip` → `results/profiles.tsv` | Select case 98, scope full, side after. Sort by name and retain name and targets. |
| `evidence/bridge-audit/paths/counts.tsv` | Join on root with scope full. Mark unmatched roots other. |
| `sensitivity/mathlib/expanded/expanded_*.tsv` | Select cache 1 from incidence, changes and switches, then drop the cache column. |

The original evidence ZIP has SHA-256
`59cff743ef650af53da2a652fa39a235b71ebb4de24e8d925eb131d407e51e2f`.
The recorded manifest of the 1,592 objects has SHA-256
`bc7d940d518fccee1c4a9cc446d912f4613aa9975f26379e1b3f5427cf8a0600`.

Mathlib source portions are subject to the [Apache 2.0 license](LICENSE-mathlib.txt).
ProdLp.lean copyright (c) 2023 Moritz Doll. All rights reserved.
Original authors include Moritz Doll, Sébastien Gouëzel and Jireh Loreaux.
The experimental edits are not part of upstream Mathlib.

## 中文速读

运行项目根目录的 `python -I -B -X utf8 historical.py --json`，即可查看所有变动与排名翻转。
原件取自 #24415 的子提交 `7b2ce89`，拆写件由 Codex 在隔离副本中将合取证明拆开。
两侧都用 Lean 4.19.0 提取过依赖图。本命令从图开始复算，不会重新编译历史 Mathlib。

同一个公开根下，多个定理名可能来自同一模块。拆开证明后，即使少追踪到一个定理，
只要还有其他定理指向同一个模块，文件需求就不会变。原有 12 条推论按 T、V、E
三种规则分别减少 18、2、2 条定理名关联。三种规则下，全部 87 个根的文件集合均不变。
排名比较始终只使用固定的 65 个根。三次严格翻转仅见于 T 的定理名口径，
使用的是事后构造的单缺查询，不能外推到实际检索效果。
